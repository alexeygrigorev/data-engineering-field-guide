#!/usr/bin/env python3
"""Raw posting YAML -> structured YAML, one LLM call per posting.

  python _internal/extract_llm.py plan     2026-12-05                     counts only, no network
  python _internal/extract_llm.py run      2026-12-05 --limit 1 --out .local/smoke
  python _internal/extract_llm.py run      2026-12-05                     the full, resumable run
  python _internal/extract_llm.py validate 2026-12-05                     check every stored record
  python _internal/extract_llm.py manifest 2026-12-05                     rebuild manifest.json

Input is job-market/data_raw/<date>/ from `raw_yaml.py`; output is
job-market/data_structured/<date>/<same file name>. The extraction targets are
the primary postings with a description of at least 200 characters; the
cross-posted copies and the short descriptions are listed in the manifest with
the reason, not extracted.

Safety properties:

* A record is written only after the reply passes `extract_schema.validate_reply`
  (enum values, skills and duties supported by the text, no contact data). A reply that fails
  goes back to the model with the error, up to --attempts times. After that the
  posting is recorded as failed and no file is written. Nothing is filled in.
* Writes are atomic. A killed run leaves whole files or none.
* Resuming skips every posting whose stored record validates against its raw
  record. A record from another model or prompt is reported as stale and is
  replaced only with --redo-stale.
* Validated replies are cached per posting, text and prompt, so a rerun after a
  crash or a normalizer change makes no new request.
* Every request, retry and failure goes to run-ledger.jsonl. The manifest is
  computed from the files and the ledger, so its counts are the actual ones.

Credential: ZAI_API_KEY from the environment, or --env-file naming a dotenv
file that holds it. The key is read in memory and never printed or logged.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import random
import re
import sys
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from claude_extract import FatalProviderError, ProviderReply, RateLimited, ZAI_BASE_URL, ZaiProvider  # noqa: E402
from common import (RAW_DIR, ROOT, STRUCTURED_DIR, as_of_status, atomic_write_text, dump_yaml, sha256_bytes,  # noqa: E402
                    sha256_file)
from extract_prompt import SYSTEM_PROMPT, prompt_sha  # noqa: E402
from extract_schema import (SCHEMA_VERSION, SKILL_CATEGORIES, Invalid, redact, text_sha256, to_structured,  # noqa: E402
                            validate_record, validate_reply)
from normalize_extraction import normalize_reply  # noqa: E402

MODEL = "glm-5.3-flash"
ROUTE = ZAI_BASE_URL.removeprefix("https://")
TAXONOMY_FILE = Path(__file__).resolve().parent / "data-engineering-taxonomy.md"
MIN_DESCRIPTION_CHARS = 200
MAX_RATE_WAITS = 15
LEDGER = "run-ledger.jsonl"
MANIFEST = "manifest.json"


# ---------- provider ----------

def read_dotenv_value(path: Path, name: str) -> str | None:
    """One value from a dotenv file without exporting the others."""
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(rf"\s*(?:export\s+)?{re.escape(name)}\s*=\s*(.*?)\s*$", line)
        if m:
            value = m.group(1)
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
                value = value[1:-1]
            return value or None
    return None


def load_key(env_file: str | None) -> str:
    key = os.environ.get("ZAI_API_KEY")
    if not key and env_file:
        key = read_dotenv_value(Path(env_file).expanduser(), "ZAI_API_KEY")
    if not key:
        raise SystemExit("ZAI_API_KEY is not set; export it or pass --env-file")
    return key


# ---------- input ----------

def load_raw(date: str) -> dict[str, tuple[str, dict]]:
    """job_id -> (file name, raw record) for every raw YAML of the date."""
    out = {}
    for path in sorted((RAW_DIR / date).glob("*.yaml")):
        rec = yaml.safe_load(path.read_text(encoding="utf-8"))
        out[rec["job_id"]] = (path.name, rec)
    if not out:
        raise SystemExit(f"No raw YAML for {date}. First run: python _internal/raw_yaml.py build {date}")
    return out


def targets(raw: dict[str, tuple[str, dict]]) -> tuple[list[tuple[str, dict]], dict[str, list[str]]]:
    """Postings to extract, and the ids set aside with their reason."""
    todo, skipped = [], {"cross_posted_copy": [], "short_description": []}
    for jid in sorted(raw, key=int):
        name, rec = raw[jid]
        if not rec["is_primary"]:
            skipped["cross_posted_copy"].append(jid)
        elif rec["description_chars"] < MIN_DESCRIPTION_CHARS:
            skipped["short_description"].append(jid)
        else:
            todo.append((name, rec))
    return todo, skipped


def model_input(raw: dict) -> tuple[str, str]:
    """(user message, source text). Contact details are redacted before the text leaves."""
    source = redact(raw["description"])
    user = f"Title: {raw['title']}\nCompany: {raw['company']}\n\nDescription:\n{source}"
    return user, source


def parse_json(text):
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    return json.loads(text)


def record_model(model: str) -> str:
    """meta.model: the model id and the route that served it."""
    return f"{model} via {ROUTE}"


# ---------- one posting ----------

def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def extract_posting(raw: dict, provider, attempts: int, sleep=time.sleep) -> dict:
    """Call the provider until a reply validates. Returns {'ok': True, 'reply', ...} or {'ok': False, 'error', ...}."""
    user, source = model_input(raw)
    feedback, usage, errors, request_ids = "", [], [], []
    attempt, waits = 0, 0
    while attempt < attempts:
        attempt += 1
        try:
            r = provider.complete(SYSTEM_PROMPT + feedback, user)
            usage.append(r.usage)
            if r.request_id:
                request_ids.append(r.request_id)
            if r.model != provider.model:
                raise FatalProviderError(f"provider answered with model {r.model!r}, expected {provider.model!r}")
            if r.finish_reason == "length":
                raise Invalid("the reply was cut off; return the JSON object only, without commentary")
            try:
                parsed = parse_json(r.text)
            except ValueError:
                raise Invalid("the reply was not valid JSON") from None
            parsed, notes = normalize_reply(parsed, raw["title"], source)
            # the last attempts remove unsupported items instead of failing the posting
            dropped = [] if attempt >= attempts - 1 and attempts > 2 else None
            clean = validate_reply(parsed, raw["title"], source, dropped)
            notes += [f"dropped: {d}" for d in dropped or []]
            return {"ok": True, "reply": clean, "notes": notes, "attempts": attempt, "usage": usage,
                    "request_id": request_ids[-1] if request_ids else None, "extracted_at": utc_now(), "errors": errors}
        except FatalProviderError:
            raise
        except RateLimited:
            # a rate limit says nothing about the reply: wait and retry without spending an attempt
            waits += 1
            attempt -= 1
            errors.append("HTTP 429 rate limited")
            if waits > MAX_RATE_WAITS:
                return {"ok": False, "error": "rate limited too long", "errors": errors, "attempts": attempt, "usage": usage,
                        "request_id": request_ids[-1] if request_ids else None}
            sleep(min(90.0, 8.0 * 1.6 ** (waits - 1)) + random.uniform(0, 2))
        except (Invalid, TypeError, KeyError, AttributeError) as exc:
            errors.append(str(exc)[:200] if isinstance(exc, Invalid) else f"{type(exc).__name__}: {exc}"[:200])
            feedback = f"\n\nYour previous reply was rejected: {exc}. Return the corrected JSON object only."
        except ConnectionError as exc:
            errors.append(str(exc)[:200])
            if attempt < attempts:
                sleep(min(60.0, 3.0 * 2 ** (attempt - 1)) + random.uniform(0, 1))
    return {"ok": False, "error": errors[-1] if errors else "no reply", "errors": errors, "attempts": attempts, "usage": usage,
            "request_id": request_ids[-1] if request_ids else None}


def build_record(raw: dict, raw_name: str, result: dict, model: str, as_of: str) -> dict:
    _, source = model_input(raw)
    company, position = to_structured(result["reply"], raw)
    meta = {
        "job_id": raw["job_id"], "url": raw["url"], "scraped_date": raw["scraped_date"],
        "locations": raw["locations"], "date_posted": raw["date_posted"], "valid_through": raw["valid_through"],
        "coverage": {"as_of": as_of, "status": as_of_status(raw["valid_through"], as_of)},
        "remote": raw["remote"], "work_type": raw["work_type"],
        "role_class": raw["role_class"], "title_rule": raw["title_rule"],
        "model": record_model(model), "prompt_sha": prompt_sha(), "schema_version": SCHEMA_VERSION,
        "text_sha256": text_sha256(source), "extracted_at": result["extracted_at"],
    }
    return {"company": company, "position": position, "meta": meta}


# ---------- state ----------

class Ledger:
    """Append-only JSONL of every request outcome; the manifest counts from it."""

    def __init__(self, path: Path):
        self.path, self._lock = path, threading.Lock()

    def add(self, event: dict) -> None:
        line = json.dumps({"ts": utc_now(), **event}, ensure_ascii=False, sort_keys=True)
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "a", encoding="utf-8", newline="\n") as f:
                f.write(line + "\n")
                f.flush()
                os.fsync(f.fileno())

    def read(self) -> list[dict]:
        if not self.path.exists():
            return []
        events = []
        for line in self.path.read_text(encoding="utf-8").split("\n"):
            try:
                events.append(json.loads(line))
            except ValueError:  # a blank line or a line cut off by a crash
                continue
        return events


def stored_status(path: Path, raw: dict, model: str) -> tuple[str, str]:
    """('done'|'stale'|'invalid'|'missing', detail) for one structured file."""
    if not path.exists():
        return "missing", ""
    try:
        record = yaml.safe_load(path.read_text(encoding="utf-8"))
        validate_record(record, raw, model_input(raw)[1])
    except (Invalid, yaml.YAMLError, KeyError, TypeError, AttributeError) as exc:
        return "invalid", str(exc)[:160]
    meta = record["meta"]
    if meta["model"] != record_model(model) or meta["prompt_sha"] != prompt_sha():
        return "stale", f"model {meta['model']}, prompt {meta['prompt_sha'][:12]}"
    return "done", ""


def cache_path(cache: Path, raw: dict, provider) -> Path:
    stamp = text_sha256(json.dumps([provider.model, prompt_sha(), SCHEMA_VERSION, getattr(provider, "thinking", True)]))[:12]
    return cache / f"{raw['job_id']}-{text_sha256(model_input(raw)[1])[:12]}-{stamp}.json"


def out_dir_for(date: str, out: str | None) -> Path:
    return Path(out) / date if out else STRUCTURED_DIR / date


# ---------- commands ----------

def cmd_plan(a) -> int:
    raw = load_raw(a.date)
    todo, skipped = targets(raw)
    out = out_dir_for(a.date, a.out)
    counts = Counter(stored_status(out / name, rec, a.model)[0] for name, rec in todo)
    print(json.dumps({"date": a.date, "raw_records": len(raw), "targets": len(todo),
                      "set_aside": {k: len(v) for k, v in skipped.items()}, "stored": dict(counts),
                      "model": a.model, "prompt_sha": prompt_sha()[:12], "out": str(out)}, indent=2))
    return 0


def select(todo, a):
    if a.ids:
        ids = Path(a.ids[1:]).read_text(encoding="utf-8") if a.ids.startswith("@") else a.ids
        wanted = set(ids.replace("\n", ",").split(","))
        todo = [t for t in todo if t[1]["job_id"] in wanted]
    if a.limit:
        todo = todo[:a.limit]
    return todo


def cmd_run(a, provider=None) -> int:
    raw = load_raw(a.date)
    todo, skipped = targets(raw)
    todo = select(todo, a)
    out = out_dir_for(a.date, a.out)
    out.mkdir(parents=True, exist_ok=True)
    cache = Path(a.cache) if a.cache else out / ".cache"
    cache.mkdir(parents=True, exist_ok=True)
    ledger = Ledger(out / LEDGER)
    pending, state = [], Counter()
    for name, rec in todo:
        status, detail = stored_status(out / name, rec, a.model)
        state[status] += 1
        if status == "done" or (status == "stale" and not a.redo_stale):
            continue
        pending.append((name, rec))
    if state["stale"] and not a.redo_stale:
        print(f"{state['stale']} stored records come from another model or prompt; they are kept. Use --redo-stale to replace them.")
    print(json.dumps({"targets": len(todo), "already_done": state["done"], "to_extract": len(pending),
                      "stale": state["stale"], "invalid_stored": state["invalid"]}), flush=True)
    if a.dry_run or not pending:
        return 0
    if provider is None:
        provider = ZaiProvider(load_key(a.env_file), a.model, thinking=not a.no_thinking)
    ledger.add({"event": "run_start", "model": a.model, "prompt_sha": prompt_sha(), "schema_version": SCHEMA_VERSION,
                "targets": len(todo), "to_extract": len(pending), "workers": a.workers, "limit": a.limit or None,
                "thinking": getattr(provider, "thinking", True)})
    started, results, fatal = time.time(), Counter(), []
    stop = threading.Event()

    def work(item):
        name, rec = item
        if stop.is_set():
            return name, rec, None
        cp = cache_path(cache, rec, provider)
        if cp.exists():
            result = {**json.loads(cp.read_text(encoding="utf-8")), "ok": True, "usage": [], "from_cache": True}
            # re-apply the current deterministic normalizer, so a cached reply follows its latest version
            _, source = model_input(rec)
            try:
                result["reply"] = validate_reply(normalize_reply(result["reply"], rec["title"], source)[0],
                                                 rec["title"], source)
            except Invalid:
                cp.unlink()
                return work(item)
        else:
            t0 = time.time()
            result = extract_posting(rec, provider, a.attempts)
            if result["ok"]:
                atomic_write_text(cp, json.dumps(result, ensure_ascii=False))
            ledger.add({"event": "posting", "job_id": rec["job_id"], "ok": result["ok"], "attempts": result["attempts"],
                        "request_id": result.get("request_id"), "usage": result["usage"], "seconds": round(time.time() - t0, 1),
                        "errors": result.get("errors", [])[:5],
                        **({"notes": result.get("notes", [])} if result["ok"] else {"error": result["error"]})})
        if result["ok"]:
            record = build_record(rec, name, result, a.model, a.date)
            atomic_write_text(out / name, dump_yaml(record))
        return name, rec, result

    with cf.ThreadPoolExecutor(max_workers=a.workers) as pool:
        futures = [pool.submit(work, item) for item in pending]
        for i, fut in enumerate(cf.as_completed(futures), 1):
            try:
                name, rec, result = fut.result()
            except FatalProviderError as exc:
                fatal.append(str(exc))
                stop.set()
                continue
            if result is None:
                continue
            results["ok" if result["ok"] else "failed"] += 1
            if not result["ok"]:
                print(f"failed {rec['job_id']}: {result['error']}", flush=True)
            if i % 25 == 0:
                print(f"{i}/{len(pending)} done, {results['failed']} failed, {round(time.time() - started)}s", flush=True)
    ledger.add({"event": "run_end", "ok": results["ok"], "failed": results["failed"], "stopped_early": bool(fatal),
                "seconds": round(time.time() - started)})
    print(json.dumps({"ok": results["ok"], "failed": results["failed"], "stopped_early": fatal[:1],
                      "seconds": round(time.time() - started)}), flush=True)
    if not a.out or a.publish_manifest:
        write_manifest(a.date, out, a.model)
    return 1 if (fatal or results["failed"]) else 0


def validate_all(date: str, out: Path, model: str) -> tuple[dict, list[str]]:
    raw = load_raw(date)
    todo, _ = targets(raw)
    expected = {name for name, _ in todo}
    problems, counts = [], Counter()
    for name, rec in todo:
        status, detail = stored_status(out / name, rec, model)
        counts[status] += 1
        if status in ("invalid", "stale"):
            problems.append(f"{name}: {status} {detail}")
    extra = sorted(p.name for p in out.glob("*.yaml") if p.name not in expected)
    problems += [f"unexpected file {n}" for n in extra]
    return dict(counts), problems


def cmd_validate(a) -> int:
    out = out_dir_for(a.date, a.out)
    counts, problems = validate_all(a.date, out, a.model)
    print(json.dumps(counts))
    if not a.allow_missing:
        problems += [f"{counts['missing']} postings have no record"] if counts.get("missing") else []
    mp = out / MANIFEST
    if a.check_manifest:
        expected = json.dumps(build_manifest(a.date, out, a.model), indent=2, ensure_ascii=False) + "\n"
        if not mp.exists() or mp.read_text(encoding="utf-8") != expected:
            problems.append("manifest.json differs from the files and the ledger")
    if problems:
        print(f"{len(problems)} problems", *problems[:20], sep="\n  ")
        return 1
    print("ok")
    return 0


def tally(items) -> dict:
    return dict(sorted(Counter(items).items(), key=lambda kv: (-kv[1], kv[0])))


def build_manifest(date: str, out: Path, model: str) -> dict:
    raw = load_raw(date)
    todo, skipped = targets(raw)
    raw_manifest = RAW_DIR / date / "manifest.json"
    records, failures, files = [], [], []
    ledger = Ledger(out / LEDGER).read()
    last_error = {}
    for e in ledger:
        if e.get("event") == "posting":
            last_error[e["job_id"]] = e.get("error") if not e["ok"] else None
    status_counts = Counter()
    for name, rec in todo:
        status, detail = stored_status(out / name, rec, model)
        status_counts[status] += 1
        if status in ("done", "stale"):
            records.append(yaml.safe_load((out / name).read_text(encoding="utf-8")))
            files.append((name, sha256_file(out / name)))
        else:
            failures.append({"job_id": rec["job_id"], "file": name, "state": status,
                             "last_error": last_error.get(rec["job_id"]) or (detail or "not attempted")})
    posts = [e for e in ledger if e.get("event") == "posting"]
    usage = [u for e in posts for u in e.get("usage", [])]
    if not ledger and (out / MANIFEST).is_file():
        run = json.loads((out / MANIFEST).read_text(encoding="utf-8"))["run"]
    else:
        run = {
            "runs": sum(1 for e in ledger if e.get("event") == "run_start"),
            "postings_requested": len(posts),
            "requests": sum(e.get("attempts", 0) for e in posts),
            "request_failures": sum(1 for e in posts if not e["ok"]),
            "retried_postings": sum(1 for e in posts if e.get("attempts", 1) > 1),
            "prompt_tokens": sum(
                u.get("prompt_tokens", 0) if "prompt_tokens" in u else
                sum(u.get(k, 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
                for u in usage
            ),
            "completion_tokens": sum(u.get("completion_tokens", u.get("output_tokens", 0)) for u in usage),
        }
    by = lambda f: tally(f(r) for r in records)
    cover = lambda r: r["meta"]["coverage"]["status"]
    pos = lambda r: r["position"]
    skill_counts = [sum(map(len, pos(r)["skills"].values())) for r in records]
    in_window = [r for r in records if cover(r) == "valid_on_as_of"]
    return {
        "schema_version": SCHEMA_VERSION, "date": date, "as_of": date,
        "model": record_model(model), "provider_tool": "direct HTTP (Anthropic Messages API)", "endpoint": ZAI_BASE_URL,
        "thinking": sorted({e.get("thinking", True) for e in ledger if e.get("event") == "run_start"}) or None,
        "prompt_sha256": prompt_sha(),
        "taxonomy": {"file": "_internal/data-engineering-taxonomy.md", "version": 2,
                     "sha256": sha256_file(TAXONOMY_FILE)},
        "inputs": {"raw_manifest_sha256": sha256_file(raw_manifest), "raw_records": len(raw)},
        "counts": {"raw_records": len(raw), "targets": len(todo), "structured": len(records),
                   "failed_or_missing": len(failures),
                   "set_aside_cross_posted_copy": len(skipped["cross_posted_copy"]),
                   "set_aside_short_description": len(skipped["short_description"]),
                   "stored_state": dict(sorted(status_counts.items()))},
        "set_aside": {k: v for k, v in skipped.items()},
        "failures": failures,
        "coverage": {"visible": len(records), "within_valid_through": len(in_window),
                     "by_status": by(cover)},
        "distributions": {
            "de_type": by(lambda r: pos(r)["de_type"]["type"]),
            "de_type_within_valid_through": tally(pos(r)["de_type"]["type"] for r in in_window),
            "family": by(lambda r: pos(r)["family"] or "n/a"),
            "title_screen_class_by_de_type": tally(f"{r['meta']['role_class']} -> {pos(r)['de_type']['type']}" for r in records),
            "seniority": by(lambda r: pos(r)["seniority"]),
            "is_management": by(lambda r: str(pos(r)["is_management"]).lower()),
            "is_customer_facing": by(lambda r: str(pos(r)["is_customer_facing"]).lower()),
            "tags": tally(t for r in records for t in pos(r)["tags"]),
            "with_years_experience": sum(1 for r in records if pos(r)["years_experience"]["min"] is not None
                                         or pos(r)["years_experience"]["max"] is not None),
            "with_use_cases": sum(1 for r in records if pos(r)["use_cases"]),
            "with_company_stage": sum(1 for r in records if r["company"]["stage"]),
            "skills_per_posting": {"min": min(skill_counts, default=0), "max": max(skill_counts, default=0),
                                   "mean": round(sum(skill_counts) / len(skill_counts), 1) if skill_counts else 0},
            "skills_by_category": {c: sum(len(pos(r)["skills"][c]) for r in records) for c in SKILL_CATEGORIES},
        },
        "run": run,
        "files": {"count": len(files), "tree_sha256": sha256_bytes("".join(f"{n} {h}\n" for n, h in files).encode())},
    }


def write_manifest(date: str, out: Path, model: str) -> dict:
    man = build_manifest(date, out, model)
    atomic_write_text(out / MANIFEST, json.dumps(man, indent=2, ensure_ascii=False) + "\n")
    return man


def cmd_manifest(a) -> int:
    man = write_manifest(a.date, out_dir_for(a.date, a.out), a.model)
    print(json.dumps(man["counts"], indent=2))
    return 0


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["plan", "run", "validate", "manifest"])
    ap.add_argument("date")
    ap.add_argument("--out", help="staging root (dated subfolder inside); default job-market/data_structured")
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--env-file", help="dotenv file holding ZAI_API_KEY when it is not exported")
    ap.add_argument("--no-thinking", action="store_true", help="ask the model to answer without its reasoning step")
    ap.add_argument("--limit", type=int, help="process only the first N pending postings by id")
    ap.add_argument("--ids", help="comma-separated job ids, or @file holding them")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--attempts", type=int, default=5, help="requests per posting before it is recorded as failed")
    ap.add_argument("--cache", help="reply cache folder; default <out>/.cache")
    ap.add_argument("--redo-stale", action="store_true", help="re-extract records from another model or prompt")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--allow-missing", action="store_true", help="validate: do not fail on postings without a record")
    ap.add_argument("--check-manifest", action="store_true", help="validate: manifest.json must equal a rebuild")
    ap.add_argument("--publish-manifest", action="store_true", help="run with --out: also write manifest.json there")
    return ap


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    return {"plan": cmd_plan, "run": cmd_run, "validate": cmd_validate, "manifest": cmd_manifest}[a.command](a)


if __name__ == "__main__":
    sys.exit(main())
