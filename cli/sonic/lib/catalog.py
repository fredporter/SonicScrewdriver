"""Validated model catalog. Model identity never authorizes device writes."""
from datetime import datetime
from pathlib import Path
import re
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ID = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
_ID_RE = re.compile(ID)
# VID:PID shaped hardware IDs (usb/pci); block nodes use name grammar instead.
_HW_ID_RE = re.compile(r"^(?:usb|pci):[0-9a-fA-F]{4}(?::[0-9a-fA-F]{4}){1,2}$")
_BLOCK_ID_RE = re.compile(r"^block:[A-Za-z0-9._-]+$")


def _validate_tz_iso(value: str) -> str:
    try:
        dt = datetime.fromisoformat(value)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"Invalid ISO-8601 timestamp: {value!r}") from exc
    if dt.tzinfo is None:
        raise ValueError("Timestamp must be timezone-aware")
    if not value.endswith(("Z", "z")) and dt.utcoffset() is None:
        raise ValueError("Timestamp must be timezone-aware")
    return value


def _validate_hardware_ids(values: list[str]) -> list[str]:
    if len(values) != len(set(values)):
        raise ValueError("Hardware IDs must be unique")
    for hid in values:
        if not hid or not hid.strip():
            raise ValueError("Hardware ID must be non-empty")
        if hid != hid.strip():
            raise ValueError(f"Hardware ID must not have surrounding whitespace: {hid!r}")
        if not (_HW_ID_RE.match(hid) or _BLOCK_ID_RE.match(hid)):
            raise ValueError(f"Malformed hardware ID (expected usb:/pci: VID:PID or block:<name>): {hid!r}")
    return values


def _validate_model_candidates(values: list[str]) -> list[str]:
    if len(values) != len(set(values)):
        raise ValueError("Model candidates must be unique")
    for cand in values:
        if not _ID_RE.match(cand or ""):
            raise ValueError(f"Invalid model candidate ID: {cand!r}")
    return values


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Provenance(Record):
    source: str = Field(min_length=1)
    revision: str = Field(min_length=1)
    verification: Literal["unverified"] = "unverified"


class Capacity(Record):
    value: int = Field(gt=0)
    unit: Literal["bytes"]


class DeviceModel(Record):
    id: str = Field(pattern=ID)
    vendor: str = Field(min_length=1)
    model: str = Field(min_length=1)
    type: Literal["pc", "laptop", "router", "esp32", "phone", "other"]
    hardware_revision: str | None = None
    provenance: Provenance
    ram: Capacity | None = None
    storage: Capacity | None = None
    legacy_claims: dict = Field(default_factory=dict)
    flash_eligible: Literal[False] = False


class EvidenceRecord(Record):
    kind: Literal["probe", "log", "manual", "fixture"]
    detail: str = Field(min_length=1)
    observed_at: str = Field(min_length=1)

    @field_validator("observed_at")
    @classmethod
    def validate_iso_tz(cls, v: str) -> str:
        return _validate_tz_iso(v)


class DeviceInstance(Record):
    id: str = Field(pattern=ID)
    model_candidates: list[str] = Field(default_factory=list)
    hardware_ids: list[str] = Field(default_factory=list)
    observed_at: str = Field(min_length=1)
    provenance: Provenance
    evidence: list[EvidenceRecord] = Field(default_factory=list)

    @field_validator("observed_at")
    @classmethod
    def validate_iso_tz(cls, v: str) -> str:
        return _validate_tz_iso(v)

    @field_validator("hardware_ids")
    @classmethod
    def validate_hardware_ids(cls, v: list[str]) -> list[str]:
        return _validate_hardware_ids(v)

    @field_validator("model_candidates")
    @classmethod
    def validate_model_candidates(cls, v: list[str]) -> list[str]:
        return _validate_model_candidates(v)

    @model_validator(mode="after")
    def _evidence_not_after_observation(self) -> "DeviceInstance":
        observed = datetime.fromisoformat(self.observed_at.replace("Z", "+00:00") if self.observed_at.endswith(("Z", "z")) else self.observed_at)
        for ev in self.evidence:
            seen = datetime.fromisoformat(ev.observed_at.replace("Z", "+00:00") if ev.observed_at.endswith(("Z", "z")) else ev.observed_at)
            if seen > observed:
                raise ValueError("Evidence observed_at must not be after instance observed_at")
        return self


class DriverRecord(Record):
    id: str = Field(pattern=ID)
    operating_system: str = Field(min_length=1)
    hardware_ids: list[str] = Field(min_length=1)
    provenance: Provenance
    # ``verified`` is reserved for records backed by a qualified review; it
    # must not be asserted by a seed/provenance alone (see model validator).
    review_status: Literal["unverified", "quarantined", "candidate", "verified"] = "unverified"
    evidence: list[EvidenceRecord] = Field(default_factory=list)

    @field_validator("hardware_ids")
    @classmethod
    def validate_hardware_ids(cls, v: list[str]) -> list[str]:
        return _validate_hardware_ids(v)

    @model_validator(mode="after")
    def _verified_requires_evidence(self) -> "DriverRecord":
        if self.review_status == "verified" and not self.evidence:
            raise ValueError(
                "review_status 'verified' requires evidence records; "
                "provenance alone does not verify a driver"
            )
        return self


class Catalog(Record):
    schema_version: Literal[1]
    devices: list[DeviceModel]


def load_catalog(directory: Path | None = None) -> dict[str, DeviceModel]:
    """Load validated seed catalog(s) from *directory* (default: packaged seeds).

    Duplicate IDs across/within files are rejected. An explicit directory
    that does not exist is an error, never silently empty.
    """
    directory = directory or Path(__file__).parent.parent / "data" / "devices"
    if not directory.is_dir():
        raise FileNotFoundError(f"Catalog directory not found: {directory}")
    records: dict[str, DeviceModel] = {}
    for path in sorted(directory.glob("*.yaml")):
        try:
            parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            raise ValueError(f"Invalid YAML in catalog file {path}: {exc}") from exc
        catalog = Catalog.model_validate(parsed)
        for item in catalog.devices:
            if item.id in records:
                raise ValueError(f"Duplicate device ID: {item.id}")
            records[item.id] = item
    return records
