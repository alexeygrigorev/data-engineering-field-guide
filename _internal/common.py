"""Helpers shared by the raw conversion and the LLM extraction."""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "job-market" / "data"
RAW_DIR = ROOT / "job-market" / "data_raw"
STRUCTURED_DIR = ROOT / "job-market" / "data_structured"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    data = path.read_bytes()
    if path.suffix in {".csv", ".json", ".jsonl", ".md", ".yaml"}:
        data = data.replace(b"\r\n", b"\n")
    return sha256_bytes(data)


class _Dumper(yaml.SafeDumper):
    pass


def _str_representer(dumper: yaml.SafeDumper, value: str):
    style = "|" if "\n" in value else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


_Dumper.add_representer(str, _str_representer)


def dump_yaml(data: dict) -> str:
    return yaml.dump(data, Dumper=_Dumper, allow_unicode=True, sort_keys=False,
                     default_flow_style=False, width=10_000)


def atomic_write_text(path: Path, text: str) -> None:
    """Write beside the target and rename, so a crash never leaves a partial file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def as_of_status(valid_through: str | None, as_of: str) -> str:
    """Whether Built In's end date is on or after the collection date (date part only)."""
    text = (valid_through or "").strip()
    if not re.match(r"\d{4}-\d{2}-\d{2}", text):
        return "unknown"
    return "valid_on_as_of" if text[:10] >= as_of else "expired_before_as_of"
