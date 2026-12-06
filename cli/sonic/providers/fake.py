"""Fake provider for testing plan/apply engine before hardware writes.

This provider simulates target lock acquisition/release, destructive steps with
configurable failure injection, and records operation receipts to the spool.
It supports interruption/resume simulation and reconnect state reconstruction.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import time
from typing import Any

from sonic.lib.catalog import DeviceModel
from sonic.lib.plan import Plan
from sonic.lib.spool import write_spool
from sonic.providers.base import (
    BaseProvider,
    NormalizedDevice,
    ProbeResult,
    ProbeStatus,
    ScanReport,
    ScanStatus,
)


class FakeProviderError(Exception):
    """Raised when fake provider encounters a simulated failure."""
    pass


class FakeProvider(BaseProvider):
    """Fake provider that simulates hardware operations for testing.

    Features:
    - Simulates target lock acquisition/release
    - Simulates destructive steps with configurable failure injection
    - Records operation receipts to spool
    - Supports interruption/resume simulation
    - Reconnect reconstructs state from receipts, never restarts write
    """

    def __init__(
        self,
        fail_at_step: int | None = None,
        fail_reason: str = "simulated-failure",
        simulate_interruption: bool = False,
        interruption_step: int | None = None,
    ):
        """
        Args:
            fail_at_step: Step order (1-based) at which to inject failure; None = no failure
            fail_reason: Reason for the simulated failure
            simulate_interruption: If True, simulate interruption at interruption_step
            interruption_step: Step at which to simulate interruption (1-based)
        """
        self.fail_at_step = fail_at_step
        self.fail_reason = fail_reason
        self.simulate_interruption = simulate_interruption
        self.interruption_step = interruption_step
        self._locks: dict[str, dict] = {}
        self._operation_state: dict[str, Any] = {}

    def scan(self, catalog: dict[str, DeviceModel] | None = None) -> ScanReport:
        """Return a minimal successful scan report for testing."""
        observed_at = datetime.now(timezone.utc).isoformat()
        return ScanReport(
            schema_version=1,
            platform="linux",
            execution_host="fake-host",
            observed_at=observed_at,
            overall_status="ok",
            probes=[
                ProbeResult(
                    probe="usb",
                    tool="lsusb",
                    status="ok",
                    duration_ms=1.0,
                    device_count=0,
                ),
                ProbeResult(
                    probe="pci",
                    tool="lspci",
                    status="ok",
                    duration_ms=1.0,
                    device_count=0,
                ),
                ProbeResult(
                    probe="block",
                    tool="lsblk",
                    status="ok",
                    duration_ms=1.0,
                    device_count=1,
                ),
            ],
            devices=[
                NormalizedDevice(
                    bus="block",
                    hardware_id="block:fake-target",
                    vendor="Fake",
                    product="Target Device",
                    device_node="/dev/fake-target",
                    size_bytes=16000000000,
                ),
            ],
        )

    def acquire_lock(self, target_id: str, operation_id: str) -> bool:
        """Simulate acquiring an exclusive lock on the target."""
        if target_id in self._locks:
            existing = self._locks[target_id]
            # Allow acquisition if lock is not active (released) or same operation
            if existing.get("active", False) and existing["operation_id"] != operation_id:
                return False
        self._locks[target_id] = {
            "operation_id": operation_id,
            "acquired_at": datetime.now(timezone.utc).isoformat(),
            "active": True,
        }
        return True

    def release_lock(self, target_id: str, operation_id: str) -> bool:
        """Simulate releasing the lock on the target."""
        if target_id in self._locks:
            existing = self._locks[target_id]
            if existing["operation_id"] == operation_id:
                existing["active"] = False
                existing["released_at"] = datetime.now(timezone.utc).isoformat()
                return True
        return False

    def execute_plan(
        self,
        plan: Plan,
        confirmed: bool = False,
        spool_dir: Path | None = None,
    ) -> dict[str, Any]:
        """Execute a plan with simulated steps, recording receipts to spool."""
        if not confirmed:
            return {
                "schema": "sonic.fake-apply-report/1",
                "plan_id": plan.plan_id,
                "status": "confirmation_missing",
                "error": "Plan requires explicit confirmation",
                "steps_executed": 0,
                "steps_failed": 0,
                "receipts": [],
            }

        # Check for existing operation state (reconnect scenario)
        op_key = f"{plan.plan_id}:{plan.target_id}"
        if op_key in self._operation_state:
            state = self._operation_state[op_key]
            if state.get("status") == "interrupted":
                resume_step = state.get("next_step", 1)
                return self._resume_execution(plan, resume_step, spool_dir)

        # Acquire lock
        if not self.acquire_lock(plan.target_id, plan.plan_id):
            return {
                "schema": "sonic.fake-apply-report/1",
                "plan_id": plan.plan_id,
                "status": "target_locked",
                "error": f"Target {plan.target_id} is locked by another operation",
                "steps_executed": 0,
                "steps_failed": 0,
                "receipts": [],
            }

        # Initialize operation state
        self._operation_state[op_key] = {
            "plan_id": plan.plan_id,
            "target_id": plan.target_id,
            "status": "running",
            "current_step": 0,
            "next_step": 1,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "receipts": [],
        }

        receipts = []
        steps_executed = 0
        steps_failed = 0

        try:
            for step in plan.steps:
                self._operation_state[op_key]["current_step"] = step.order
                self._operation_state[op_key]["next_step"] = step.order + 1

                step_start = time.perf_counter()

                if self.fail_at_step and step.order == self.fail_at_step:
                    raise FakeProviderError(f"Step {step.order} ({step.action}): {self.fail_reason}")

                if self.simulate_interruption and self.interruption_step and step.order == self.interruption_step:
                    self._operation_state[op_key]["status"] = "interrupted"
                    self._operation_state[op_key]["interrupted_at"] = datetime.now(timezone.utc).isoformat()
                    raise FakeProviderError(f"Simulated interruption at step {step.order}")

                time.sleep(0.001)
                elapsed_ms = round((time.perf_counter() - step_start) * 1000.0, 2)

                receipt = {
                    "schema": "sonic.step-receipt/1",
                    "plan_id": plan.plan_id,
                    "target_id": plan.target_id,
                    "step_order": step.order,
                    "action": step.action,
                    "description": step.description,
                    "destructive": step.destructive,
                    "status": "completed",
                    "started_at": datetime.fromtimestamp(time.time() - elapsed_ms / 1000.0, tz=timezone.utc).isoformat(),
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "elapsed_ms": elapsed_ms,
                }
                receipts.append(receipt)

                if spool_dir:
                    write_spool(
                        module="sonic.fake-provider",
                        message=f"Step {step.order}: {step.action} completed",
                        level="INFO",
                        tags=["fake-provider", "apply", plan.recipe_id],
                        metadata={"plan_id": plan.plan_id, "step_order": step.order, "receipt": receipt},
                        spool_dir=spool_dir,
                    )

                steps_executed += 1

            self._operation_state[op_key]["status"] = "succeeded"
            self._operation_state[op_key]["completed_at"] = datetime.now(timezone.utc).isoformat()
            self._operation_state[op_key]["receipts"] = receipts
            self.release_lock(plan.target_id, plan.plan_id)

            return {
                "schema": "sonic.fake-apply-report/1",
                "plan_id": plan.plan_id,
                "status": "success",
                "steps_executed": steps_executed,
                "steps_failed": steps_failed,
                "receipts": receipts,
            }

        except FakeProviderError as exc:
            # Preserve "interrupted" status for resume capability
            if self.simulate_interruption and "interruption" in str(exc).lower():
                self._operation_state[op_key]["status"] = "interrupted"
                self._operation_state[op_key]["interrupted_at"] = datetime.now(timezone.utc).isoformat()
            else:
                self._operation_state[op_key]["status"] = "failed"
                self._operation_state[op_key]["failed_at"] = datetime.now(timezone.utc).isoformat()
            self._operation_state[op_key]["error"] = str(exc)
            self._operation_state[op_key]["receipts"] = receipts
            self.release_lock(plan.target_id, plan.plan_id)

            return {
                "schema": "sonic.fake-apply-report/1",
                "plan_id": plan.plan_id,
                "status": "failed" if not self.simulate_interruption else "interrupted",
                "error": str(exc),
                "steps_executed": steps_executed,
                "steps_failed": steps_failed + 1,
                "receipts": receipts,
            }

    def _resume_execution(self, plan: Plan, resume_step: int, spool_dir: Path | None) -> dict[str, Any]:
        """Resume execution from a previously interrupted step."""
        op_key = f"{plan.plan_id}:{plan.target_id}"
        state = self._operation_state[op_key]
        state["status"] = "running"
        state["resumed_at"] = datetime.now(timezone.utc).isoformat()

        receipts = list(state.get("receipts", []))
        steps_executed = len(receipts)
        steps_failed = 0

        # Determine actual resume step from completed receipts
        # The receipts contain step_order of completed steps
        completed_steps = {r["step_order"] for r in receipts}
        # Resume from the first incomplete step
        actual_resume_step = 1
        for step in plan.steps:
            if step.order not in completed_steps:
                actual_resume_step = step.order
                break

        # Re-acquire lock
        if not self.acquire_lock(plan.target_id, plan.plan_id):
            return {
                "schema": "sonic.fake-apply-report/1",
                "plan_id": plan.plan_id,
                "status": "target_locked",
                "error": f"Target {plan.target_id} is locked by another operation",
                "steps_executed": steps_executed,
                "steps_failed": 0,
                "receipts": receipts,
            }

        try:
            # Skip already completed steps
            remaining_steps = [s for s in plan.steps if s.order >= actual_resume_step]

            for step in remaining_steps:
                state["current_step"] = step.order
                state["next_step"] = step.order + 1

                step_start = time.perf_counter()

                # Check for failure injection on resume
                if self.fail_at_step and step.order == self.fail_at_step:
                    raise FakeProviderError(f"Step {step.order} ({step.action}): {self.fail_reason}")

                time.sleep(0.001)
                elapsed_ms = round((time.perf_counter() - step_start) * 1000.0, 2)

                receipt = {
                    "schema": "sonic.step-receipt/1",
                    "plan_id": plan.plan_id,
                    "target_id": plan.target_id,
                    "step_order": step.order,
                    "action": step.action,
                    "description": step.description,
                    "destructive": step.destructive,
                    "status": "completed",
                    "started_at": datetime.fromtimestamp(time.time() - elapsed_ms / 1000.0, tz=timezone.utc).isoformat(),
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "elapsed_ms": elapsed_ms,
                }
                receipts.append(receipt)

                if spool_dir:
                    write_spool(
                        module="sonic.fake-provider",
                        message=f"Step {step.order}: {step.action} completed (resumed)",
                        level="INFO",
                        tags=["fake-provider", "apply", "resume", plan.recipe_id],
                        metadata={"plan_id": plan.plan_id, "step_order": step.order, "receipt": receipt},
                        spool_dir=spool_dir,
                    )

                steps_executed += 1

            state["status"] = "succeeded"
            state["completed_at"] = datetime.now(timezone.utc).isoformat()
            state["receipts"] = receipts
            self.release_lock(plan.target_id, plan.plan_id)

            return {
                "schema": "sonic.fake-apply-report/1",
                "plan_id": plan.plan_id,
                "status": "success",
                "steps_executed": steps_executed,
                "steps_failed": steps_failed,
                "receipts": receipts,
                "resumed": True,
            }

        except FakeProviderError as exc:
            state["status"] = "failed"
            state["error"] = str(exc)
            state["failed_at"] = datetime.now(timezone.utc).isoformat()
            state["receipts"] = receipts
            self.release_lock(plan.target_id, plan.plan_id)

            return {
                "schema": "sonic.fake-apply-report/1",
                "plan_id": plan.plan_id,
                "status": "failed",
                "error": str(exc),
                "steps_executed": steps_executed,
                "steps_failed": steps_failed + 1,
                "receipts": receipts,
                "resumed": True,
            }

    def get_operation_state(self, plan_id: str, target_id: str) -> dict[str, Any] | None:
        """Get the current state of an operation (for reconnect scenarios)."""
        op_key = f"{plan_id}:{target_id}"
        return self._operation_state.get(op_key)

    def clear_operation_state(self, plan_id: str, target_id: str) -> bool:
        """Clear operation state after successful completion or manual cleanup."""
        op_key = f"{plan_id}:{target_id}"
        if op_key in self._operation_state:
            del self._operation_state[op_key]
            return True
        return False