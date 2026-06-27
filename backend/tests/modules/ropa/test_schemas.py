import uuid

from app.modules.ropa.schemas import ProcessingActivityResponse


def test_processing_activity_response_from_attributes():
    row = type(
        "Row",
        (),
        {
            "id": uuid.uuid4(),
            "name": "إدارة المرضى",
            "purpose": "تقديم الرعاية",
            "legal_basis": "موافقة",
            "data_categories": ["بيانات صحية"],
            "recipients": [],
            "retention_period": "5 سنوات",
        },
    )()
    response = ProcessingActivityResponse.model_validate(row, from_attributes=True)
    assert response.name == "إدارة المرضى"
