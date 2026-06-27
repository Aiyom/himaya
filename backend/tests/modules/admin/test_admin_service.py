from app.modules.admin.service import company_status, compliance_score


def test_company_status_prioritizes_high_risk():
    assert company_status(1, 5, 2) == "critical"
    assert company_status(1, 1, 0) == "attention"
    assert company_status(1, 0, 0) == "clear"
    assert company_status(0, 0, 0) == "not_scanned"


def test_compliance_score_is_bounded():
    assert compliance_score(0) == 100.0
    assert compliance_score(2) == 84.0
    assert compliance_score(100) == 35.0
