from app.core.llm import generate_chat
from app.modules.policy.prompts import POLICY_PROMPTS, SYSTEM_PROMPT

TITLES = {
    "privacy": "سياسة الخصوصية",
    "consent": "نموذج الموافقة",
    "retention": "سياسة الاحتفاظ وحذف البيانات",
    "incident": "سياسة الاستجابة لحوادث البيانات",
    "employee": "إشعار خصوصية الموظفين",
}


def _build_discovery_context(discovery_summary: dict | None) -> str:
    if not discovery_summary or not discovery_summary.get("tables"):
        return ""
    lines = ["بيانات تم اكتشافها في أنظمة الشركة:"]
    for table in discovery_summary["tables"][:10]:
        findings = table.get("findings", [])
        pii_types = set(f.get("pii_type", "") for f in findings)
        lines.append(f"- جدول {table['table_name']}: {', '.join(pii_types)}")
    return "\n".join(lines)


def _fallback_template(policy_type: str, company_name: str, sector: str, categories: str) -> str:
    title = TITLES[policy_type]
    return f"""# {title}

تلتزم {company_name} العاملة في قطاع {sector} بحماية البيانات الشخصية وفق نظام حماية البيانات الشخصية في المملكة العربية السعودية.

## نطاق البيانات
تشمل هذه السياسة: {categories}.

## مبادئ المعالجة
تتم معالجة البيانات لغرض محدد ومشروع، وبالقدر اللازم فقط، مع تطبيق ضوابط الوصول والتشفير والمراجعة الدورية.

## حقوق صاحب البيانات
يحق لصاحب البيانات طلب الوصول أو التصحيح أو الحذف أو سحب الموافقة وفق الإجراءات النظامية.

## الاحتفاظ والإتلاف
تحتفظ {company_name} بالبيانات للمدة اللازمة فقط، ثم يتم حذفها أو إخفاء هويتها بطريقة آمنة.
"""


async def generate_policy_llm(
    policy_type: str,
    company_name: str,
    sector: str,
    data_categories: list[str],
    discovery_summary: dict | None = None,
) -> dict:
    title = TITLES[policy_type]
    categories = "، ".join(data_categories) if data_categories else "البيانات الشخصية اللازمة لتقديم الخدمة"
    discovery_context = _build_discovery_context(discovery_summary)

    prompt_template = POLICY_PROMPTS.get(policy_type)
    if not prompt_template:
        return {"title": title, "language": "ar", "content": _fallback_template(policy_type, company_name, sector, categories), "source": "template"}

    user_prompt = prompt_template.format(
        company_name=company_name,
        sector=sector,
        categories=categories,
        discovery_context=discovery_context,
    )

    content = await generate_chat(
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=3000,
        temperature=0.3,
    )

    if content:
        return {"title": title, "language": "ar", "content": content, "source": "jais"}

    return {"title": title, "language": "ar", "content": _fallback_template(policy_type, company_name, sector, categories), "source": "template"}


def generate_policy(policy_type: str, company_name: str, sector: str, data_categories: list[str]) -> dict:
    """Synchronous fallback — used when LLM is not available."""
    title = TITLES[policy_type]
    categories = "، ".join(data_categories) if data_categories else "البيانات الشخصية اللازمة لتقديم الخدمة"
    return {"title": title, "language": "ar", "content": _fallback_template(policy_type, company_name, sector, categories), "source": "template"}
