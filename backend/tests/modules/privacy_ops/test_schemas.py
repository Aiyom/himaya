from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.modules.privacy_ops.schemas import IncidentCreate, VendorCreate


def test_incident_accepts_pdpl_severity():
    item = IncidentCreate(
        title="Customer data exposure",
        severity="critical",
        discovered_at=datetime.now(UTC),
    )
    assert item.severity == "critical"


def test_cross_border_vendor_requires_safeguards():
    with pytest.raises(ValidationError):
        VendorCreate(vendor_name="External processor", cross_border=True)


def test_cross_border_vendor_accepts_transfer_controls():
    item = VendorCreate(
        vendor_name="External processor",
        cross_border=True,
        transfer_country="Bahrain",
        safeguards="Approved transfer assessment and contractual clauses",
    )
    assert item.cross_border is True
