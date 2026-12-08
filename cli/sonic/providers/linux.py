"""Real read-only Linux hardware discovery provider."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
import platform
import re
import subprocess
import sys
import time
from typing import Any

from sonic.lib.catalog import DeviceModel
from sonic.lib.device_calc import (
    calc_display_capability,
    calc_storage_capacity,
    detect_host_display,
)
from sonic.providers.base import (
    BaseProvider,
    NormalizedDevice,
    ProbeResult,
    ProbeStatus,
    ScanReport,
    ScanStatus,
)

PROBE_TIMEOUT_SECONDS = 5.0

# ``lspci -nnmm`` emits one machine-readable record per device:
#   00:01.0 "Ethernet controller [0200]" "Red Hat, Inc. [1af4]" "Virtio ... [1041]" -r01 -p00 "..." "..."
# Slot, class, vendor and device are mandatory; revision/prog-if flags and the
# subsystem pair are optional. Empty quoted fields mean "not reported".
_LSPCI_MM_LINE_RE = re.compile(r'^[0-9A-Fa-f]{2,4}(?::[0-9A-Fa-f]{2}){1,2}\.[0-7]\s+"')
_LSPCI_MM_FIELD_RE = re.compile(r'"([^"]*)"')
_LSPCI_MM_REVISION_RE = re.compile(r"(?:^|\s)-r([0-9A-Fa-f]{2})(?=\s|$)")
_LSPCI_MM_PROGIF_RE = re.compile(r"(?:^|\s)-p([0-9A-Fa-f]{2})(?=\s|$)")
_LSPCI_ID_RE = re.compile(r"\[([0-9A-Fa-f]{4})\]")


def _pci_id(value: str) -> str | None:
    """Return the numeric ``[abcd]`` identifier in a field, if reported."""
    match = _LSPCI_ID_RE.search(value or "")
    return match.group(1).lower() if match else None


def _pci_name(value: str) -> str | None:
    """Return the human name with the numeric identifier removed."""
    cleaned = re.sub(r"\s*\[[0-9A-Fa-f]{4}\]", "", value or "").strip()
    return cleaned or None


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _match_catalog_models(
    device: NormalizedDevice, catalog: dict[str, DeviceModel] | None
) -> list[str]:
    if not catalog:
        return []
    candidates: list[str] = []
    hid = device.hardware_id.lower()
    vendor_lower = (device.vendor or "").lower()
    product_lower = (device.product or "").lower()

    for model_id, model in catalog.items():
        # Check if hardware_id or vendor/model appears in model definition or legacy claims
        model_vendor = model.vendor.lower()
        model_name = model.model.lower()
        legacy = model.legacy_claims

        # Exact ID match in legacy claims
        claimed_ids = [str(x).lower() for x in legacy.get("hardware_ids", [])]
        if hid in claimed_ids:
            candidates.append(model_id)
            continue

        # Substring/heuristic candidate matching
        if model_vendor in vendor_lower and model_name in product_lower:
            candidates.append(model_id)

    return sorted(set(candidates))


class LinuxProvider(BaseProvider):
    def __init__(self, timeout: float = PROBE_TIMEOUT_SECONDS):
        self.timeout = timeout

    def scan(self, catalog: dict[str, DeviceModel] | None = None) -> ScanReport:
        observed_at = _utc_now_iso()
        exec_host = platform.node() or "unknown"
        current_platform = sys.platform

        if not current_platform.startswith("linux"):
            unsupported_probe = ProbeResult(
                probe="host_platform",
                tool="os_detector",
                tool_version=platform.release(),
                status="unsupported",
                duration_ms=0.0,
                error=f"Linux discovery provider is not supported on platform '{current_platform}'. Real hardware probes require Linux.",
                device_count=0,
            )
            return ScanReport(
                schema_version=1,
                platform=current_platform,
                execution_host=exec_host,
                observed_at=observed_at,
                overall_status="unsupported",
                probes=[unsupported_probe],
                devices=[],
            )

        probes: list[ProbeResult] = []
        devices: list[NormalizedDevice] = []

        # Probe 1: USB
        usb_probe, usb_devices = self._probe_usb()
        probes.append(usb_probe)
        devices.extend(usb_devices)

        # Probe 2: PCI
        pci_probe, pci_devices = self._probe_pci()
        probes.append(pci_probe)
        devices.extend(pci_devices)

        # Probe 3: Block storage
        block_probe, block_devices = self._probe_block()
        probes.append(block_probe)
        devices.extend(block_devices)

        # Correlate candidates
        for dev in devices:
            dev.model_candidates = _match_catalog_models(dev, catalog)

        # Calculate overall status
        ok_count = sum(1 for p in probes if p.status == "ok")
        if ok_count == len(probes):
            overall: ScanStatus = "ok"
        elif ok_count > 0:
            overall = "partial"
        else:
            overall = "failed"

        # Display/storage capability is derived, optional context — never a
        # substitute for observed inventory. When the display cannot be
        # detected, report no capability instead of inventing a resolution;
        # storage is computed only from observed block devices.
        w, h = detect_host_display()
        display_cap = calc_display_capability(w, h) if (w, h) != (None, None) else None
        total_block_bytes = sum(dev.size_bytes for dev in devices if dev.bus == "block" and dev.size_bytes)
        storage_cap = calc_storage_capacity(total_block_bytes) if total_block_bytes > 0 else None

        return ScanReport(
            schema_version=1,
            platform=current_platform,
            execution_host=exec_host,
            observed_at=observed_at,
            overall_status=overall,
            probes=probes,
            devices=devices,
            display_capability=display_cap,
            storage_capacity=storage_cap,
        )

    def _run_tool(self, argv: list[str]) -> tuple[str | None, ProbeStatus, str | None, float]:
        start = time.perf_counter()
        try:
            res = subprocess.run(
                argv,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                shell=False,
                check=False,
            )
            duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
            if res.returncode != 0:
                err = res.stderr.strip() or f"Process exited with code {res.returncode}"
                status: ProbeStatus = "permission-denied" if "permission denied" in err.lower() else "failed"
                return None, status, err, duration_ms
            return res.stdout, "ok", None, duration_ms
        except FileNotFoundError:
            duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
            return None, "missing-tool", f"Executable '{argv[0]}' not found in PATH", duration_ms
        except subprocess.TimeoutExpired:
            duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
            return None, "timeout", f"Probe timed out after {self.timeout}s", duration_ms
        except PermissionError as exc:
            duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
            return None, "permission-denied", str(exc), duration_ms
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
            return None, "failed", str(exc), duration_ms

    def _probe_usb(self) -> tuple[ProbeResult, list[NormalizedDevice]]:
        stdout, status, error, duration = self._run_tool(["lsusb"])
        if status != "ok" or stdout is None:
            return (
                ProbeResult(
                    probe="usb",
                    tool="lsusb",
                    status=status,
                    duration_ms=duration,
                    error=error,
                    device_count=0,
                ),
                [],
            )

        devices, parse_error = self.parse_lsusb(stdout)
        if parse_error:
            return (
                ProbeResult(
                    probe="usb",
                    tool="lsusb",
                    status="parse-error",
                    duration_ms=duration,
                    error=parse_error,
                    device_count=0,
                ),
                [],
            )

        return (
            ProbeResult(
                probe="usb",
                tool="lsusb",
                status="ok",
                duration_ms=duration,
                device_count=len(devices),
            ),
            devices,
        )

    def _probe_pci(self) -> tuple[ProbeResult, list[NormalizedDevice]]:
        stdout, status, error, duration = self._run_tool(["lspci", "-nnmm"])
        if status != "ok" or stdout is None:
            return (
                ProbeResult(
                    probe="pci",
                    tool="lspci",
                    status=status,
                    duration_ms=duration,
                    error=error,
                    device_count=0,
                ),
                [],
            )

        devices, parse_error = self.parse_lspci(stdout)
        if parse_error:
            return (
                ProbeResult(
                    probe="pci",
                    tool="lspci",
                    status="parse-error",
                    duration_ms=duration,
                    error=parse_error,
                    device_count=0,
                ),
                [],
            )

        return (
            ProbeResult(
                probe="pci",
                tool="lspci",
                status="ok",
                duration_ms=duration,
                device_count=len(devices),
            ),
            devices,
        )

    def _probe_block(self) -> tuple[ProbeResult, list[NormalizedDevice]]:
        argv = ["lsblk", "-J", "-b", "-o", "NAME,SIZE,TYPE,MOUNTPOINT,MODEL,SERIAL,TRAN"]
        stdout, status, error, duration = self._run_tool(argv)
        if status != "ok" or stdout is None:
            return (
                ProbeResult(
                    probe="block",
                    tool="lsblk",
                    status=status,
                    duration_ms=duration,
                    error=error,
                    device_count=0,
                ),
                [],
            )

        devices, parse_error = self.parse_lsblk(stdout)
        if parse_error:
            return (
                ProbeResult(
                    probe="block",
                    tool="lsblk",
                    status="parse-error",
                    duration_ms=duration,
                    error=parse_error,
                    device_count=0,
                ),
                [],
            )

        return (
            ProbeResult(
                probe="block",
                tool="lsblk",
                status="ok",
                duration_ms=duration,
                device_count=len(devices),
            ),
            devices,
        )

    @classmethod
    def parse_lsusb(cls, output: str) -> tuple[list[NormalizedDevice], str | None]:
        devices: list[NormalizedDevice] = []
        # Matches: Bus 001 Device 002: ID 046d:c52b Logitech, Inc. Unifying Receiver
        pattern = re.compile(
            r"^Bus\s+(\d+)\s+Device\s+(\d+):\s+ID\s+([0-9a-fA-F]{4}):([0-9a-fA-F]{4})(?:\s+(.*))?$"
        )
        for line in output.strip().splitlines():
            line = line.strip()
            if not line:
                continue
            match = pattern.match(line)
            if not match:
                # Any non-empty line that is not a well-formed lsusb record
                # is a parse error — never silently drop observed hardware.
                return [], f"Malformed lsusb line: {line[:120]}"
            bus_num, dev_num, vid, pid, desc = match.groups()
            vid = vid.lower()
            pid = pid.lower()
            desc = (desc or "").strip()
            vendor = vid
            product = pid
            if desc:
                parts = desc.split(None, 1)
                vendor = parts[0]
                product = parts[1] if len(parts) > 1 else desc

            devices.append(
                NormalizedDevice(
                    bus="usb",
                    hardware_id=f"usb:{vid}:{pid}",
                    vendor=vendor,
                    product=product,
                    device_node=f"/dev/bus/usb/{bus_num}/{dev_num}",
                )
            )
        return devices, None

    @classmethod
    def parse_lspci(cls, output: str) -> tuple[list[NormalizedDevice], str | None]:
        """Parse ``lspci -nnmm`` output (machine-readable, one record per line).

        The verbose ``Slot:``/``Class:`` stanza flavour is still accepted for
        callers that pass it, but the record shape actually produced by the
        probe is the quoted single-line form. Lines in neither shape, and
        records without numeric vendor/device IDs, are parse errors: inventory
        is never silently dropped and IDs are never invented.
        """
        lines = [line.strip() for line in output.splitlines()]
        if any(_LSPCI_MM_LINE_RE.match(line) for line in lines if line):
            return cls._parse_lspci_machine_readable(lines)
        return cls._parse_lspci_stanzas(output)

    @classmethod
    def _parse_lspci_machine_readable(
        cls, lines: list[str]
    ) -> tuple[list[NormalizedDevice], str | None]:
        devices: list[NormalizedDevice] = []
        for line in lines:
            if not line:
                continue
            slot, _, rest = line.partition(" ")
            if not _LSPCI_MM_LINE_RE.match(line):
                return [], f"Malformed lspci line: {line[:120]}"
            fields = _LSPCI_MM_FIELD_RE.findall(rest)
            residual = _LSPCI_MM_FIELD_RE.sub(" ", rest)
            residual = _LSPCI_MM_PROGIF_RE.sub(" ", _LSPCI_MM_REVISION_RE.sub(" ", residual))
            if residual.strip() or len(fields) < 3:
                return [], f"Malformed lspci line: {line[:120]}"

            vendor_id = _pci_id(fields[1])
            device_id = _pci_id(fields[2])
            if vendor_id is None or device_id is None:
                return [], f"Malformed lspci line without numeric IDs (needs -n): {line[:120]}"

            svendor_id = _pci_id(fields[3]) if len(fields) > 3 else None
            sdevice_id = _pci_id(fields[4]) if len(fields) > 4 else None
            revision = _LSPCI_MM_REVISION_RE.search(rest)

            devices.append(
                NormalizedDevice(
                    bus="pci",
                    hardware_id=f"pci:{vendor_id}:{device_id}",
                    vendor=_pci_name(fields[1]) or vendor_id,
                    product=_pci_name(fields[2]) or device_id,
                    subsystem=(
                        f"{svendor_id}:{sdevice_id}" if svendor_id and sdevice_id else None
                    ),
                    revision=revision.group(1).lower() if revision else None,
                    device_node=f"pci:{slot}",
                )
            )
        return devices, None

    @classmethod
    def _parse_lspci_stanzas(cls, output: str) -> tuple[list[NormalizedDevice], str | None]:
        devices: list[NormalizedDevice] = []
        # The verbose flavour prints key/value stanzas separated by blank lines:
        # Slot:\t00:1f.6 / Class:\t... / Vendor:\t... / Device:\t... / Rev:\t...
        stanzas = [s.strip() for s in re.split(r"\n\s*\n", output.strip()) if s.strip()]
        for stanza in stanzas:
            data: dict[str, str] = {}
            for line in stanza.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    data[k.strip().lower()] = v.strip().strip('"')

            if "slot" not in data:
                # A stanza without Slot: is truncated/corrupt lspci output.
                return [], "Malformed lspci output: stanza without Slot: line"

            vendor_id = _pci_id(data.get("vendor", ""))
            device_id = _pci_id(data.get("device", ""))
            if vendor_id is None or device_id is None:
                return [], "Malformed lspci output: stanza without numeric vendor/device IDs (needs -n)"

            svendor_id = _pci_id(data.get("svendor", ""))
            sdevice_id = _pci_id(data.get("sdevice", ""))

            devices.append(
                NormalizedDevice(
                    bus="pci",
                    hardware_id=f"pci:{vendor_id}:{device_id}",
                    vendor=_pci_name(data.get("vendor", "")) or vendor_id,
                    product=_pci_name(data.get("device", "")) or device_id,
                    subsystem=(
                        f"{svendor_id}:{sdevice_id}" if svendor_id and sdevice_id else None
                    ),
                    revision=data.get("rev") or None,
                    device_node=f"pci:{data.get('slot')}",
                )
            )
        return devices, None

    @classmethod
    def parse_lsblk(cls, output: str) -> tuple[list[NormalizedDevice], str | None]:
        devices: list[NormalizedDevice] = []
        try:
            parsed = json.loads(output)
        except Exception as exc:
            return [], f"Invalid lsblk JSON output: {str(exc)}"

        if not isinstance(parsed, dict) or "blockdevices" not in parsed:
            return [], "Invalid lsblk JSON output: missing 'blockdevices' key"
        block_list = parsed.get("blockdevices", [])
        if not isinstance(block_list, list):
            return [], "Invalid lsblk JSON output: 'blockdevices' is not a list"

        def _traverse(node: Any) -> str | None:
            if not isinstance(node, dict):
                return "Invalid lsblk JSON output: block device entry is not an object"
            name = node.get("name")
            if not name or not isinstance(name, str):
                return "Invalid lsblk JSON output: block device entry missing 'name'"
            size_raw = node.get("size")
            size_bytes = None
            if size_raw is not None:
                try:
                    size_bytes = int(size_raw)
                except (ValueError, TypeError):
                    return f"Invalid lsblk JSON output: non-integer size for {name!r}"
                if size_bytes < 0:
                    return f"Invalid lsblk JSON output: negative size for {name!r}"

            model_raw, tran_raw = node.get("model"), node.get("tran")
            if (model_raw is not None and not isinstance(model_raw, str)) or (
                tran_raw is not None and not isinstance(tran_raw, str)
            ):
                return f"Invalid lsblk JSON output: non-string model/tran for {name!r}"
            model = (model_raw or "").strip() or None
            tran = (tran_raw or "").strip() or None
            # Exclude serial numbers from output to protect private instance data!
            devices.append(
                NormalizedDevice(
                    bus="block",
                    hardware_id=f"block:{name}",
                    vendor=tran,
                    product=model,
                    device_node=f"/dev/{name}",
                    size_bytes=size_bytes,
                )
            )
            children = node.get("children") or []
            if not isinstance(children, list):
                return f"Invalid lsblk JSON output: 'children' is not a list for {name!r}"
            for child in children:
                err = _traverse(child)
                if err:
                    return err
            return None

        for blk in block_list:
            err = _traverse(blk)
            if err:
                return [], err

        return devices, None
