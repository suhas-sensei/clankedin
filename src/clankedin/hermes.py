from __future__ import annotations

import json
import os
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


@dataclass
class HermesReporter:
    """Small adapter for the Rubric/Hermes workflow event endpoint."""

    events_url: str | None = os.environ.get("RUBRIC_EVENTS_URL")
    workflow_id: str = "linkedin-easy-apply-search"

    def emit(self, event: str, **payload: Any) -> None:
        if not self.events_url:
            return
        body = json.dumps({"event": event, **payload}).encode("utf-8")
        request = urllib.request.Request(
            self.events_url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            urllib.request.urlopen(request, timeout=1.5).read()
        except (urllib.error.URLError, TimeoutError):
            return

    def start(self) -> None:
        self.emit("workflow:start", workflowId=self.workflow_id)

    def step(self, index: int, text: str | None = None) -> None:
        self.emit("step:start", stepIndex=index)
        if text:
            self.action(text)

    def action(self, text: str) -> None:
        self.emit("step:action", text=text)

    def complete_step(self, index: int) -> None:
        self.emit("step:complete", stepIndex=index)

    def error(self, index: int, text: str) -> None:
        self.emit("step:error", stepIndex=index, text=text)

    def complete(self) -> None:
        self.emit("workflow:complete")


def run_hermes_hook(job: dict[str, Any]) -> dict[str, Any] | None:
    """Optional enrichment hook.

    The linked Hermes-Migration repository exposes a Rubric workflow UI, not a
    LinkedIn-specific package. This hook lets a local Hermes-derived workflow or
    command enrich each job by reading a job JSON object on stdin and returning
    JSON on stdout.
    """

    command = os.environ.get("HERMES_HOOK_CMD")
    if not command:
        return None

    try:
        result = subprocess.run(
            command,
            input=json.dumps(job),
            text=True,
            capture_output=True,
            shell=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "error": str(exc)}

    if result.returncode != 0:
        return {"ok": False, "error": result.stderr.strip() or f"exit {result.returncode}"}

    stdout = result.stdout.strip()
    if not stdout:
        return {"ok": True}

    try:
        parsed = json.loads(stdout)
    except json.JSONDecodeError:
        return {"ok": True, "text": stdout}
    return {"ok": True, "data": parsed}

