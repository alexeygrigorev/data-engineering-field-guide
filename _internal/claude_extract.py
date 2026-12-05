"""Use the Z.AI integration for Claude Code as the extraction backend."""
from __future__ import annotations

import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

ZAI_BASE_URL = "https://api.z.ai/api/anthropic"


class FatalProviderError(RuntimeError):
    """The configured provider cannot currently perform requests."""


class RateLimited(ConnectionError):
    """The provider requested a rate-limit retry."""


@dataclass(frozen=True)
class ProviderReply:
    text: str
    usage: dict
    request_id: str | None
    model: str
    finish_reason: str | None


class ClaudeCodeProvider:
    def __init__(self, key: str, model: str):
        self.model = model
        self.env = {
            **{name: os.environ[name] for name in (
                "PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "TEMP", "TMP", "APPDATA",
                "LOCALAPPDATA", "PATHEXT", "COMSPEC",
            ) if name in os.environ},
            "LANG": "C.UTF-8",
            "ANTHROPIC_AUTH_TOKEN": key,
            "ANTHROPIC_BASE_URL": ZAI_BASE_URL,
            "ANTHROPIC_DEFAULT_OPUS_MODEL": model,
            "ANTHROPIC_DEFAULT_SONNET_MODEL": model,
            "ANTHROPIC_DEFAULT_HAIKU_MODEL": model,
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "DISABLE_TELEMETRY": "1",
            "API_TIMEOUT_MS": "120000",
        }

    def complete(self, system: str, user: str) -> ProviderReply:
        try:
            with TemporaryDirectory(prefix="field-guide-claude-") as directory:
                workdir = Path(directory)
                prompt = workdir / "prompt.txt"
                prompt.write_text(system, encoding="utf-8")
                command = [
                    "claude", "--print", "--output-format", "json", "--model", self.model,
                    "--effort", "low", "--tools", "", "--strict-mcp-config",
                    "--setting-sources", "", "--no-session-persistence", "--system-prompt-file", str(prompt),
                ]
                proc = subprocess.run(
                    command, input=user, encoding="utf-8", capture_output=True,
                    cwd=workdir, env={**self.env, "CLAUDE_CONFIG_DIR": str(workdir / "config")},
                    timeout=160,
                )
        except subprocess.TimeoutExpired as exc:
            raise ConnectionError("Claude Code request timed out") from exc
        except FileNotFoundError as exc:
            raise FatalProviderError("Claude Code CLI is unavailable") from exc
        try:
            reply = json.loads(proc.stdout)
        except ValueError:
            reply = {}
        if proc.returncode or reply.get("is_error"):
            status_text = (str(reply.get("result") or "") + proc.stderr).lower()
            quota = re.search(r"\b(1113|1308|1309|1310|1311|1313|1316|1317|1318|1319|1320|1321)\b", status_text)
            if quota and ("429" in status_text or "usage limit" in status_text):
                raise FatalProviderError(f"Z.AI usage is unavailable (code {quota.group(1)})")
            if "429" in status_text or "rate limit" in status_text or "overloaded" in status_text:
                raise RateLimited("HTTP 429 rate limited")
            if "401" in status_text or "403" in status_text or "invalid api key" in status_text:
                raise FatalProviderError("Claude Code provider refused the credential")
            raise ConnectionError(f"Claude Code extraction failed (exit {proc.returncode})")
        models = reply.get("modelUsage", {})
        if self.model not in models:
            raise FatalProviderError("Claude Code did not report usage for the configured model")
        usage = reply.get("usage", {})
        return ProviderReply(reply.get("result", ""), {
            "prompt_tokens": sum(usage.get(key, 0) for key in
                                 ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")),
            "completion_tokens": usage.get("output_tokens", 0),
        }, None, self.model, None)
