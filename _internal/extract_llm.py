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
  (enum values, literal evidence excerpts, no contact data). A reply that fails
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
from common import (RAW_DIR, ROOT, STRUCTURED_DIR, as_of_status, atomic_write_text, dump_yaml, sha256_bytes,  # noqa: E402
                    sha256_file)
from extract_prompt import SYSTEM_PROMPT, prompt_sha  # noqa: E402
from extract_schema import SCHEMA_VERSION, SENIORITY, Invalid, redact, text_sha256, validate_record, validate_reply  # noqa: E402

MODEL = "glm-5.3-flash"
ENDPOINT = "https://api.z.ai/api/coding/paas/v4/chat/completions"
TAXONOMY_FILE = Path(__file__).resolve().parent / "data-engineering-taxonomy.md"
MIN_DESCRIPTION_CHARS = 200
MAX_TOKENS = 12_000
MAX_RATE_WAITS = 15
LEDGER = "run-ledger.jsonl"
MANIFEST = "manifest.json"


# ---------- provider ----------

class FatalProviderError(RuntimeError):
    """Credential or access failure. Retrying cannot help; the run stops."""


class RateLimited(ConnectionError):
    """HTTP 429. Retried on a separate budget from invalid replies."""


class ProviderReply:
    def __init__(self, text: str, usage: dict, request_id: str | None, model: str, finish_reason: str | None):
        self.text, self.usage, self.request_id, self.model, self.finish_reason = text, usage, request_id, model, finish_reason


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


class ZaiProvider:
    """Z.ai Coding Plan chat completions, the route the Agentic extractor uses."""

    def __init__(self, key: str, model: str = MODEL, endpoint: str = ENDPOINT, timeout: float = 180.0):
        import requests
        self._requests, self._key = requests, key
        self.model, self.endpoint, self.timeout = model, endpoint, timeout

    def complete(self, system: str, user: str) -> ProviderReply:
        try:
            resp = self._requests.post(
                self.endpoint, headers={"Authorization": "Bearer " + self._key},
                json={"model": self.model,
                      "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                      "response_format": {"type": "json_object"}, "reasoning_effort": "low", "max_tokens": MAX_TOKENS},
                timeout=self.timeout)
        except self._requests.RequestException as exc:
            raise ConnectionError(type(exc).__name__) from None
        if resp.status_code in (401, 403):
            raise FatalProviderError(f"provider refused the credential (HTTP {resp.status_code})")
        if resp.status_code == 429:
            raise RateLimited("HTTP 429 rate limited")
        if resp.status_code >= 400:
            raise ConnectionError(f"HTTP {resp.status_code}")
        body = resp.json()
        choice = (body.get("choices") or [{}])[0]
        return ProviderReply((choice.get("message") or {}).get("content") or "", body.get("usage") or {},
                             body.get("request_id") or body.get("id"), body.get("model") or "", choice.get("finish_reason"))


# ---------- input ----------

def load_raw(date: str) -> dict[str, tuple[str, dict]]:
    """job_id -> (file name, raw record) for every raw YAML of the date."""
    out = {}
    for path in sorted((RAW_DIR / date).glob("*.yaml")):
        rec = yaml.safe_load(path.read_text(encoding="utf-8"))
        out[rec["job_id"]] = (path.name, rec)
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


# ---------- reply normalization ----------

ALIASES = {"google cloud platform": "GCP", "google cloud": "GCP", "amazon web services": "AWS",
           "microsoft azure": "Azure", "amazon s3": "S3", "aws s3": "S3", "amazon redshift": "Redshift",
           "apache spark": "Spark", "apache kafka": "Kafka", "apache airflow": "Airflow", "apache flink": "Flink",
           "apache beam": "Beam", "postgres": "PostgreSQL", "k8s": "Kubernetes", "iceberg": "Apache Iceberg",
           "ci/cd pipelines": "CI/CD", "rest api": "REST APIs", "rest apis": "REST APIs", "restful apis": "REST APIs",
           "power bi": "Power BI", "powerbi": "Power BI", "dbt core": "dbt", "dbt cloud": "dbt"}
PRE_RENAME_NOTE = "skill names mapped to one spelling"


def normalize_reply(reply):
    """Deterministic clean-up before validation: aliases and duplicate skill entries."""
    if not isinstance(reply, dict) or not isinstance(reply.get("skills"), list):
        return reply, []
    notes, merged, order = [], {}, []
    for s in reply["skills"]:
        if not isinstance(s, dict) or not isinstance(s.get("name"), str):
            return reply, []
        name = " ".join(s["name"].split())
        canon = ALIASES.get(name.casefold(), name)
        if canon != name:
            notes.append(f"skill name {name!r} mapped to {canon!r}")
        key = canon.casefold()
        s = {**s, "name": canon}
        if key not in merged:
            merged[key] = s
            order.append(key)
            continue
        seen = {m.get("context") for m in merged[key].get("mentions", []) if isinstance(m, dict)}
        extra = [m for m in s.get("mentions", []) if isinstance(m, dict) and m.get("context") not in seen]
        merged[key] = {**merged[key], "mentions": list(merged[key].get("mentions", [])) + extra}
        notes.append(f"duplicate skill entry {canon!r} merged")
    return {**reply, "skills": [merged[k] for k in order]}, notes


_LEVEL_WORDS = {"intern": r"intern|apprentice|working student|werkstudent", "junior": r"\bjuniors?\b|\bjr\b|entry[- ]level|graduate",
                "mid": r"\bmid(?:dle)?[ -]?(?:level)?\b|\bintermediate\b", "senior": r"\bseniors?\b|\bsr\b",
                "staff": r"\bstaff\b", "principal": r"\bprincipal\b", "lead": r"\blead\b",
                "manager": r"\bmanager\b|\bmanaging\b|\bhead of\b", "director": r"\bdirector\b|\bvp\b|\bvice president\b"}


def guard_reply(clean: dict, title: str) -> list[str]:
    """Reset a stated seniority that neither the title nor its own excerpt supports."""
    sen = clean["seniority"]
    pattern = _LEVEL_WORDS.get(sen["level"])
    if pattern and not re.search(pattern, f"{title} {sen['evidence'] or ''}", re.I):
        clean["seniority"] = {"level": "unknown", "evidence": None}
        return [f"seniority {sen['level']} not supported by its excerpt or the title; reset to unknown"]
    return []


# ---------- one posting ----------

def parse_json(text: str):
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    return json.loads(text)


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
                raise Invalid("the reply was cut off; return fewer skills and shorter excerpts")
            try:
                parsed = parse_json(r.text)
            except ValueError:
                raise Invalid("the reply was not valid JSON") from None
            parsed, notes = normalize_reply(parsed)
            clean = validate_reply(parsed, raw["title"], source)
            notes += guard_reply(clean, raw["title"])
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
    reply, (_, source) = result["reply"], model_input(raw)
    focus = reply["company_focus"]
    meta = {
        "job_id": raw["job_id"], "url": raw["url"], "scraped_date": raw["scraped_date"], "raw_file": raw_name,
        "role_class": raw["role_class"], "title_rule": raw["title_rule"],
        "date_posted": raw["date_posted"], "valid_through": raw["valid_through"],
        "coverage": {"as_of": as_of, "status": as_of_status(raw["valid_through"], as_of)},
        "locations": raw["locations"], "remote": raw["remote"], "work_type": raw["work_type"],
        "model": model, "prompt_sha": prompt_sha(), "schema_version": SCHEMA_VERSION,
        "text_sha256": text_sha256(source), "extracted_at": result["extracted_at"], "attempts": result["attempts"],
    }
    if result.get("notes"):
        meta["normalization_notes"] = result["notes"]
    position = {"title": raw["title"], **{k: v for k, v in reply.items() if k != "company_focus"}}
    return {"company": {"name": raw["company"], "focus": focus}, "position": position, "meta": meta}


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
    if meta["model"] != model or meta["prompt_sha"] != prompt_sha():
        return "stale", f"model {meta['model']}, prompt {meta['prompt_sha'][:12]}"
    return "done", ""


def cache_path(cache: Path, raw: dict) -> Path:
    return cache / f"{raw['job_id']}-{text_sha256(model_input(raw)[1])[:12]}-{prompt_sha()[:12]}.json"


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
        wanted = set(a.ids.split(","))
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
    provider = provider or ZaiProvider(load_key(a.env_file), a.model, a.endpoint)
    ledger.add({"event": "run_start", "model": a.model, "prompt_sha": prompt_sha(), "schema_version": SCHEMA_VERSION,
                "targets": len(todo), "to_extract": len(pending), "workers": a.workers, "limit": a.limit or None})
    started, results, fatal = time.time(), Counter(), []
    stop = threading.Event()

    def work(item):
        name, rec = item
        if stop.is_set():
            return name, rec, None
        cp = cache_path(cache, rec)
        if cp.exists():
            result = {**json.loads(cp.read_text(encoding="utf-8")), "ok": True, "usage": [], "from_cache": True}
        else:
            t0 = time.time()
            result = extract_posting(rec, provider, a.attempts)
            if result["ok"]:
                atomic_write_text(cp, json.dumps(result, ensure_ascii=False))
            ledger.add({"event": "posting", "job_id": rec["job_id"], "ok": result["ok"], "attempts": result["attempts"],
                        "request_id": result.get("request_id"), "usage": result["usage"], "seconds": round(time.time() - t0, 1),
                        **({} if result["ok"] else {"error": result["error"]})})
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
    by = lambda f: tally(f(r) for r in records)
    cover = lambda r: r["meta"]["coverage"]["status"]
    skill_counts = [len(r["position"]["skills"]) for r in records]
    in_window = [r for r in records if cover(r) == "valid_on_as_of"]
    return {
        "schema_version": SCHEMA_VERSION, "date": date, "as_of": date,
        "model": model, "endpoint": ENDPOINT, "prompt_sha256": prompt_sha(),
        "taxonomy": {"file": "_internal/data-engineering-taxonomy.md", "version": 1,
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
            "role_type": by(lambda r: r["position"]["role_type"]),
            "role_type_within_valid_through": tally(r["position"]["role_type"] for r in in_window),
            "family": by(lambda r: r["position"]["family"] or "n/a"),
            "support_activity": by(lambda r: r["position"]["support_activity"] or "n/a"),
            "title_screen_class_by_role_type": tally(f"{r['meta']['role_class']} -> {r['position']['role_type']}" for r in records),
            "seniority": by(lambda r: r["position"]["seniority"]["level"]),
            "management": by(lambda r: r["position"]["management"]),
            "customer_facing": by(lambda r: r["position"]["customer_facing"]),
            "tags": tally(t["tag"] for r in records for t in r["position"]["tags"]),
            "with_experience_years": sum(1 for r in records if r["position"]["experience"]),
            "with_degree_stated": sum(1 for r in records if r["position"]["education"]["degree"] != "none_stated"),
            "with_alternative_groups": sum(1 for r in records if any(
                m["alternative_group"] for s in r["position"]["skills"] for m in s["mentions"])),
            "with_normalization_notes": sum(1 for r in records if r["meta"].get("normalization_notes")),
            "skills_per_posting": {"min": min(skill_counts, default=0), "max": max(skill_counts, default=0),
                                   "mean": round(sum(skill_counts) / len(skill_counts), 1) if skill_counts else 0},
        },
        "run": {
            "runs": sum(1 for e in ledger if e.get("event") == "run_start"),
            "postings_requested": len(posts),
            "requests": sum(e.get("attempts", 0) for e in posts),
            "request_failures": sum(1 for e in posts if not e["ok"]),
            "retried_postings": sum(1 for e in posts if e.get("attempts", 1) > 1),
            "prompt_tokens": sum(u.get("prompt_tokens", 0) for u in usage),
            "completion_tokens": sum(u.get("completion_tokens", 0) for u in usage),
            "billing": "existing Z.ai Coding Plan subscription; no purchase made",
        },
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
    ap.add_argument("--endpoint", default=ENDPOINT)
    ap.add_argument("--env-file", help="dotenv file holding ZAI_API_KEY when it is not exported")
    ap.add_argument("--limit", type=int, help="process only the first N pending postings by id")
    ap.add_argument("--ids", help="comma-separated job ids")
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
