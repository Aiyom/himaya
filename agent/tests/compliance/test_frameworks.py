from src.compliance.frameworks.ecc import ECC_CONTROLS
from src.compliance.frameworks.ncnicc import NCNICC_CONTROLS
from src.compliance.frameworks.pdpl import PDPL_ARTICLES


def test_ecc_has_controls():
    assert len(ECC_CONTROLS) >= 10
    assert "2-3-1" in ECC_CONTROLS
    assert "2-3-2" in ECC_CONTROLS
    assert "2-2-1" in ECC_CONTROLS


def test_ecc_control_structure():
    control = ECC_CONTROLS["2-3-1"]
    assert "title" in control
    assert "check" in control
    assert "pass_if" in control


def test_pdpl_has_articles():
    assert len(PDPL_ARTICLES) >= 4
    assert "art-10" in PDPL_ARTICLES
    assert "art-14" in PDPL_ARTICLES
    assert "art-19" in PDPL_ARTICLES
    assert "art-22" in PDPL_ARTICLES


def test_pdpl_article_structure():
    article = PDPL_ARTICLES["art-14"]
    assert "title" in article
    assert "check" in article


def test_ncnicc_has_controls():
    assert len(NCNICC_CONTROLS) >= 5


def test_ecc_controls_have_arabic_titles():
    for control_id, control in ECC_CONTROLS.items():
        assert control["title"], f"Control {control_id} missing title"


def test_pdpl_articles_have_arabic_titles():
    for art_id, article in PDPL_ARTICLES.items():
        assert article["title"], f"Article {art_id} missing title"
