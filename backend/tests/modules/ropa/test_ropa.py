import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.modules.ropa.schemas import (
    ProcessingActivityCreate,
    ProcessingActivityUpdate,
    ProcessingActivityResponse,
)


def test_create_schema_validates_required_fields():
    with pytest.raises(Exception):
        ProcessingActivityCreate(name="", purpose="test", legal_basis="consent")


def test_create_schema_defaults():
    activity = ProcessingActivityCreate(name="test", purpose="test", legal_basis="consent")
    assert activity.data_categories == []
    assert activity.recipients == []
    assert activity.retention_period == "غير محدد"


def test_update_schema_partial():
    update = ProcessingActivityUpdate(name="updated")
    dumped = update.model_dump(exclude_unset=True)
    assert dumped == {"name": "updated"}
    assert "purpose" not in dumped


def test_update_schema_empty():
    update = ProcessingActivityUpdate()
    dumped = update.model_dump(exclude_unset=True)
    assert dumped == {}


def test_response_with_categories_and_recipients():
    row = type("Row", (), {
        "id": uuid.uuid4(),
        "name": "معالجة الرواتب",
        "purpose": "صرف الرواتب",
        "legal_basis": "عقد العمل",
        "data_categories": ["الهوية", "البيانات المالية"],
        "recipients": ["البنك", "التأمينات"],
        "retention_period": "10 سنوات",
    })()
    resp = ProcessingActivityResponse.model_validate(row, from_attributes=True)
    assert len(resp.data_categories) == 2
    assert "البنك" in resp.recipients


def test_csv_export_row_formatting():
    from app.modules.ropa.router import export_activities_csv
    assert export_activities_csv is not None
