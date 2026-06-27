import pytest
from unittest.mock import AsyncMock, patch

from app.modules.policy.service import generate_policy, generate_policy_llm, _build_discovery_context
from app.modules.policy.export import export_docx, export_txt


def test_generate_policy_arabic_content():
    policy = generate_policy("privacy", "عيادة المثال", "الصحة", ["الهوية", "الهاتف"])
    assert policy["language"] == "ar"
    assert "سياسة الخصوصية" in policy["title"]
    assert "عيادة المثال" in policy["content"]
    assert "الهوية" in policy["content"]
    assert policy["source"] == "template"


@pytest.mark.asyncio
async def test_generate_policy_llm_uses_jais_when_available():
    with patch("app.modules.policy.service.generate_chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = "سياسة مولدة بالذكاء الاصطناعي"
        result = await generate_policy_llm("privacy", "شركة تقنية", "التقنية", ["البريد"])
        assert result["source"] == "jais"
        assert "سياسة مولدة بالذكاء الاصطناعي" in result["content"]
        mock_chat.assert_awaited_once()


@pytest.mark.asyncio
async def test_generate_policy_llm_falls_back_to_template():
    with patch("app.modules.policy.service.generate_chat", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = None
        result = await generate_policy_llm("privacy", "شركة تقنية", "التقنية", ["البريد"])
        assert result["source"] == "template"
        assert "شركة تقنية" in result["content"]


def test_build_discovery_context_empty():
    assert _build_discovery_context(None) == ""
    assert _build_discovery_context({}) == ""
    assert _build_discovery_context({"tables": []}) == ""


def test_build_discovery_context_with_findings():
    summary = {
        "tables": [
            {
                "table_name": "public.users",
                "findings": [
                    {"pii_type": "email", "count": 100},
                    {"pii_type": "phone", "count": 50},
                ],
            }
        ]
    }
    context = _build_discovery_context(summary)
    assert "public.users" in context
    assert "email" in context


def test_export_txt():
    data = export_txt("سياسة الخصوصية", "محتوى السياسة")
    text = data.decode("utf-8")
    assert "سياسة الخصوصية" in text
    assert "محتوى السياسة" in text


def test_export_docx():
    data = export_docx("سياسة الخصوصية", "# عنوان\n\nمحتوى السياسة", "شركة حماية")
    assert len(data) > 100
    assert data[:2] == b"PK"


def test_generate_policy_all_types():
    for ptype in ["privacy", "consent", "retention", "incident", "employee"]:
        policy = generate_policy(ptype, "شركة", "عام", [])
        assert policy["language"] == "ar"
        assert len(policy["content"]) > 50
