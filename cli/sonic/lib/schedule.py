"""`sonic schedule` — generate OS timers from Cronova-style jobs.toml.

Cronova duplicated the OS scheduler: one daemon-ish runner plus a
15-minute due-check timer. This module retires that layer without
retiring the jobs. Sonic reads the same jobs.toml declarations and
generates native units instead:

  linux  -> systemd user service + timer per job
  macos  -> launchd plist per job (StartInterval)

Each generated unit calls the dispatch helper (`sonic schedule run
<job-id>`), which preserves Cronova's exact semantics so shadow
equivalence is provable receipt-for-receipt:

  linux               run locally, only if shadow_safe = true
  apple-intelligence  dispatch to the SnackMachine bridge on the iMac
                      (tailnet-only); unreachable -> fail-closed queue
  macos / apple-*     no executor yet -> fail-closed queue
  email/social/send/publish/post kinds are refused, live or shadow

Receipts land in the same spool layout with the same fields as
Cronova's (job/capability/kind/mode/status/detail/host/ran_at/
duration_ms); mode is "live" only for live_approved jobs, else
"shadow". Generated timers are installed DISABLED by default:
Cronova keeps running for rollback until Fred enables the native
timers and disables cronova-shadow.timer.
"""
from __future__ import annotations

import json
import os
import plistlib
import shlex
import socket
import subprocess
import sys
import time
import tomllib
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

FORBIDDEN_KINDS = {"email", "social", "send", "publish", "post"}
DEFAULT_JOBS = Path.home() / "Code" / "cronova" / "jobs.toml"
UNIT_PREFIX = "sonic-sched"
LAUNCHD_PREFIX = "au.agentdigital.sonic-sched"
BRIDGE_TIMEOUT = 150  # Apple Intelligence ops observed at 1-12s


def load_jobs(jobs_file: str | Path | None = None) -> tuple[Path, dict]:
    path = Path(jobs_file).expanduser() if jobs_file else DEFAULT_JOBS
    if not path.exists():
        raise FileNotFoundError(f"jobs file not found: {path}")
    with path.open("rb") as fh:
        return path, tomllib.load(fh)


def validate(config: dict) -> list[str]:
    """Refuse anything Cronova would refuse, before generating units."""
    errors: list[str] = []
    mode = str(config.get("cronova", {}).get("mode", "")).lower()
    if mode != "shadow":
        errors.append(f"cronova mode must stay 'shadow' (got {mode!r})")
    seen: set[str] = set()
    for job in config.get("jobs", []):
        jid = job.get("id")
        if not jid:
            errors.append("job without id")
            continue
        if jid in seen:
            errors.append(f"duplicate job id: {jid}")
        seen.add(jid)
        kind = str(job.get("kind", "")).lower()
        if kind in FORBIDDEN_KINDS:
            errors.append(f"{jid}: kind '{kind}' is forbidden, live or shadow")
        capability = str(job.get("capability", "")).lower()
        if capability == "linux":
            if not job.get("shadow_safe"):
                errors.append(f"{jid}: linux job not marked shadow_safe")
            if not job.get("command"):
                errors.append(f"{jid}: linux job declares no command")
        elif capability == "apple-intelligence":
            if not job.get("op"):
                errors.append(f"{jid}: apple-intelligence job declares no bridge op")
        elif capability != "macos" and not capability.startswith("apple-"):
            errors.append(f"{jid}: unknown capability '{capability}'")
        interval = job.get("interval_minutes")
        if not isinstance(interval, (int, float)) or interval <= 0:
            errors.append(f"{jid}: interval_minutes must be positive")
    return errors


def enabled_jobs(config: dict) -> list[dict]:
    return [j for j in config.get("jobs", []) if j.get("enabled", True)]


def _dispatch_argv(jobs_path: Path, job_id: str) -> tuple[list[str], Path]:
    """How a generated unit invokes the dispatch helper.

    Uses the interpreter + package location that generated the unit,
    so units work on hosts where `sonic` is not on PATH (older
    machines, cut-down installs) with no extra install step.
    """
    cli_dir = Path(__file__).resolve().parent.parent.parent
    return [sys.executable, "-m", "sonic", "schedule",
            "--jobs", str(jobs_path), "run", job_id], cli_dir


def render_systemd(job: dict, jobs_path: Path) -> tuple[str, str]:
    """(service, timer) unit text for one job."""
    argv, cli_dir = _dispatch_argv(jobs_path, job["id"])
    exec_start = " ".join(shlex.quote(a) for a in argv)
    interval = int(job["interval_minutes"])
    mode = "live" if job.get("live_approved") else "shadow"
    service = f"""[Unit]
Description=Sonic schedule: {job['id']} ({job.get('capability')}, {mode}, generated from jobs.toml)
After=network-online.target tailscaled.service
Wants=network-online.target

[Service]
Type=oneshot
WorkingDirectory={jobs_path.parent}
Environment=PYTHONPATH={cli_dir}
Environment=CRONOVA_MODE=shadow
ExecStart={exec_start}
NoNewPrivileges=true
PrivateTmp=true
"""
    timer = f"""[Unit]
Description=Run sonic schedule job {job['id']} every {interval} minutes

[Timer]
OnBootSec=5min
OnUnitActiveSec={interval}min
Persistent=true
Unit={UNIT_PREFIX}-{job['id']}.service

[Install]
WantedBy=timers.target
"""
    return service, timer


def render_launchd(job: dict, jobs_path: Path) -> bytes:
    """launchd plist bytes for one job (macOS template)."""
    argv, cli_dir = _dispatch_argv(jobs_path, job["id"])
    log_dir = jobs_path.parent / "spool" / "launchd"
    plist = {
        "Label": f"{LAUNCHD_PREFIX}.{job['id']}",
        "ProgramArguments": argv,
        "WorkingDirectory": str(jobs_path.parent),
        "EnvironmentVariables": {
            "PYTHONPATH": str(cli_dir),
            "CRONOVA_MODE": "shadow",
        },
        "StartInterval": int(job["interval_minutes"]) * 60,
        "RunAtLoad": False,
        "StandardOutPath": str(log_dir / f"{job['id']}.out.log"),
        "StandardErrorPath": str(log_dir / f"{job['id']}.err.log"),
    }
    return plistlib.dumps(plist, fmt=plistlib.FMT_XML, sort_keys=True)


def generate(config: dict, jobs_path: Path, out_dir: Path,
             platform: str = "both") -> list[Path]:
    """Write generated units to out_dir. Never enables anything."""
    errors = validate(config)
    if errors:
        raise ValueError("; ".join(errors))
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for job in enabled_jobs(config):
        if platform in ("systemd", "both"):
            service, timer = render_systemd(job, jobs_path)
            for suffix, text in (("service", service), ("timer", timer)):
                path = out_dir / f"{UNIT_PREFIX}-{job['id']}.{suffix}"
                path.write_text(text, encoding="utf-8")
                written.append(path)
        if platform in ("launchd", "both"):
            path = out_dir / f"{LAUNCHD_PREFIX}.{job['id']}.plist"
            path.write_bytes(render_launchd(job, jobs_path))
            written.append(path)
    return written


# --- dispatch helper: Cronova semantics, receipt-identical -----------

def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


class Dispatcher:
    def __init__(self, config: dict, jobs_path: Path,
                 spool: Path | None = None):
        self.config = config
        self.jobs_path = jobs_path
        self.spool = spool or (jobs_path.parent / "spool")
        self.bridge_base = os.environ.get(
            "CRONOVA_BRIDGE_BASE",
            config.get("cronova", {}).get(
                "bridge", "https://freddy-imac.tailc7bdeb.ts.net:8490"))

    def _queue_job(self, job: dict, reason: str) -> Path:
        queue = self.spool / "queue"
        queue.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
        path = queue / f"{stamp}-{job['id']}.json"
        path.write_text(json.dumps({
            "job": job["id"], "capability": job.get("capability"),
            "op": job.get("op"), "text": job.get("text"),
            "queued_at": _now_iso(), "reason": reason, "mode": "shadow",
            "fail_closed": True,
        }, indent=2) + "\n", encoding="utf-8")
        return path

    def _run_linux(self, job: dict) -> tuple[str, str]:
        if not job.get("shadow_safe"):
            return ("shadow-skipped",
                    "linux job not marked shadow_safe; not run in shadow mode")
        cmd = job.get("command") or []
        if not cmd:
            return "failed", "no command declared"
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        detail = (out.stdout or out.stderr).strip()[:2000]
        return ("ok" if out.returncode == 0 else "failed"), detail

    def _run_bridge_op(self, job: dict) -> tuple[str, str]:
        op = job.get("op")
        if not op:
            path = self._queue_job(job, "apple-intelligence job declares no bridge op")
            return "queued", f"fail-closed queue: {path}"
        try:
            sys.path.insert(0, str(Path.home() / "Code" / "SnackMachine"))
            from snackbar.linux_secret_store import load_bridge_token
            token = load_bridge_token()
        except Exception as exc:  # token unavailable -> fail closed
            path = self._queue_job(job, f"bridge token unavailable: {exc}")
            return "queued", f"fail-closed queue: {path}"
        text = job.get("text", "")
        if job.get("text_command"):
            out = subprocess.run(job["text_command"], capture_output=True,
                                 text=True, timeout=60)
            if out.returncode != 0:
                path = self._queue_job(
                    job, f"text_command failed: {out.stderr.strip()[:300]}")
                return "queued", f"fail-closed queue: {path}"
            text = out.stdout.strip()[:8000]
        req = urllib.request.Request(
            f"{self.bridge_base}/op/{op}",
            data=json.dumps({"text": text}).encode(),
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {token}"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=BRIDGE_TIMEOUT) as resp:
                body = json.loads(resp.read().decode())
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            path = self._queue_job(job, f"bridge unreachable: {exc}")
            return "queued", f"fail-closed queue: {path} ({exc})"
        if body.get("fail_closed") or "result" not in body:
            path = self._queue_job(
                job, f"bridge fail-closed: {body.get('error', body)}")
            return "queued", f"fail-closed queue: {path}"
        return "ok", str(body["result"])[:2000]

    def run(self, job_id: str) -> dict:
        mode = str(self.config.get("cronova", {}).get("mode", "")).lower()
        if mode != "shadow" or os.environ.get("CRONOVA_MODE", "shadow") != "shadow":
            raise ValueError("REFUSED: schedule is shadow-only; mode must be 'shadow'")
        job = next((j for j in self.config.get("jobs", [])
                    if j.get("id") == job_id), None)
        if job is None:
            raise KeyError(f"unknown job: {job_id}")
        started = time.monotonic()
        kind = str(job.get("kind", "")).lower()
        capability = str(job.get("capability", "")).lower()
        if kind in FORBIDDEN_KINDS:
            status, detail = ("shadow-skipped",
                              f"kind '{kind}' forbidden in shadow and live mode")
        elif capability == "linux":
            status, detail = self._run_linux(job)
        elif capability == "apple-intelligence":
            status, detail = self._run_bridge_op(job)
        elif capability == "macos" or capability.startswith("apple-"):
            path = self._queue_job(
                job, f"no shadow executor for capability '{capability}'")
            status, detail = "queued", f"fail-closed queue: {path}"
        else:
            status, detail = "failed", f"unknown capability '{capability}'"
        receipt = {
            "job": job["id"], "capability": capability, "kind": kind or None,
            "mode": "live" if job.get("live_approved") else "shadow",
            "status": status, "detail": detail,
            "host": socket.gethostname(), "ran_at": _now_iso(),
            "duration_ms": round((time.monotonic() - started) * 1000),
        }
        receipts = self.spool / "receipts"
        receipts.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
        path = receipts / f"{stamp}-{job['id']}.json"
        path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        receipt["_receipt_path"] = str(path)
        return receipt
