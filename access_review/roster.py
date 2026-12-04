from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
from typing import Dict, List

from .models import HRRecord

REQUIRED = {"employee_id", "full_name", "username", "email", "role", "status"}


def _rows(path: Path):
    with open(path, newline="", encoding="utf-8") as fh:
        lines = [ln for ln in fh if ln.strip() and not ln.lstrip().startswith("#")]
    return csv.DictReader(lines)


def load_roster(path) -> List[HRRecord]:
    """Load an HR roster CSV. Lines starting with '#' are comments (used for the FAKE DATA banner)."""
    path = Path(path)
    reader = _rows(path)
    missing = REQUIRED - set(reader.fieldnames or [])
    if missing:
        raise ValueError(f"{path}: roster is missing columns: {sorted(missing)}")
    records = []
    for r in reader:
        term = (r.get("termination_date") or "").strip()
        records.append(
            HRRecord(
                employee_id=r["employee_id"].strip(),
                full_name=r["full_name"].strip(),
                username=r["username"].strip(),
                email=r["email"].strip(),
                role=r["role"].strip().lower(),
                status=r["status"].strip().lower(),
                termination_date=date.fromisoformat(term) if term else None,
                department=(r.get("department") or "").strip(),
                job_title=(r.get("job_title") or "").strip(),
                alt_ids=tuple(x.strip() for x in (r.get("alt_ids") or "").split(";") if x.strip()),
            )
        )
    return records


def build_index(records: List[HRRecord]) -> Dict[str, HRRecord]:
    """Map normalized identifiers to HR records. Ambiguous keys (shared by two people) are dropped."""
    index: Dict[str, HRRecord] = {}
    ambiguous = set()
    for rec in records:
        for key in rec.keys():
            if key in index and index[key].employee_id != rec.employee_id:
                ambiguous.add(key)
            index[key] = rec
    for key in ambiguous:
        index.pop(key, None)
    return index
