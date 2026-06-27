TITLES = {
    "privacy": "سياسة الخصوصية",
    "consent": "نموذج الموافقة",
    "retention": "سياسة الاحتفاظ وحذف البيانات",
    "incident": "سياسة الاستجابة لحوادث البيانات",
    "employee": "إشعار خصوصية الموظفين",
}


def generate_policy(policy_type: str, company_name: str, sector: str, data_categories: list[str]) -> dict:
    title = TITLES[policy_type]
    categories = "، ".join(data_categories) if data_categories else "البيانات الشخصية اللازمة لتقديم الخدمة"
    content = f"""# {title}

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
    return {"title": title, "language": "ar", "content": content}
