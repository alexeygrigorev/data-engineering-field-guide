"""Z.AI backends for the extraction: Claude Code (v1) and a direct HTTP client (v2)."""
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


ZAI_MESSAGES_URL = f"{ZAI_BASE_URL}/v1/messages"


class ZaiProvider:
    """Direct HTTP call to the Z.AI Anthropic-compatible endpoint (the route Claude Code used in v1).

    One request per call, no tools. The key travels only in the request header.
    """

    def __init__(self, key: str, model: str, max_tokens: int = 16000, timeout: float = 240.0, thinking: bool = True):
        self.model, self._key, self.max_tokens, self.timeout = model, key, max_tokens, timeout
        self.thinking = thinking

    def complete(self, system: str, user: str) -> ProviderReply:
        import urllib.error
        import urllib.request
        payload = {"model": self.model, "max_tokens": self.max_tokens, "system": system,
                   "messages": [{"role": "user", "content": user}]}
        if not self.thinking:
            payload["thinking"] = {"type": "disabled"}
        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(ZAI_MESSAGES_URL, data=body, headers={
            "x-api-key": self._key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                reply = json.loads(response.read())
                request_id = response.headers.get("request-id") or response.headers.get("x-request-id")
        except urllib.error.HTTPError as exc:
            text = exc.read()[:400].decode("utf-8", "replace").lower()
            quota = re.search(r"\b(1113|1308|1309|1310|1311|1313|1316|1317|1318|1319|1320|1321)\b", text)
            if exc.code == 429 and quota and "usage limit" in text:
                raise FatalProviderError(f"Z.AI usage is unavailable (code {quota.group(1)})") from None
            if exc.code in (429, 500, 502, 503, 504, 529) or "overloaded" in text:
                raise RateLimited(f"HTTP {exc.code}") from None
            if exc.code in (401, 403):
                raise FatalProviderError("Z.AI refused the credential") from None
            raise ConnectionError(f"Z.AI HTTP {exc.code}: {text[:120]}") from None
        except (OSError, ValueError) as exc:  # timeouts, resets, a cut-off body
            raise ConnectionError(f"Z.AI request failed: {type(exc).__name__}") from None
        text = "".join(block.get("text", "") for block in reply.get("content", []) if block.get("type") == "text")
        usage = reply.get("usage", {})
        finish = "length" if reply.get("stop_reason") == "max_tokens" else reply.get("stop_reason")
        return ProviderReply(text, {
            "prompt_tokens": usage.get("input_tokens", 0) + usage.get("cache_read_input_tokens", 0),
            "completion_tokens": usage.get("output_tokens", 0),
        }, request_id, reply.get("model", ""), finish)
