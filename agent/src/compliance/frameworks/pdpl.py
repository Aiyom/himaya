PDPL_ARTICLES: dict[str, dict] = {
    "art-5": {"title": "الأساس النظامي لمعالجة البيانات", "check": "manual", "pass_if": "documented legal basis"},
    "art-10": {"title": "الإفصاح عن البيانات الشخصية", "check": "monitor", "check_name": "data_flow_monitoring", "pass_if": "external transfers documented"},
    "art-14": {"title": "حماية البيانات الشخصية", "check": "encryption+access", "check_name": "ssl_enabled", "pass_if": "encrypted AND access controlled"},
    "art-19": {"title": "الإبلاغ عن حوادث تسريب البيانات", "check": "monitor", "check_name": "anomaly_detection", "pass_if": "monitoring active"},
    "art-22": {"title": "تقييم الأثر", "check": "discovery", "check_name": "pii_classified", "pass_if": "all PII classified with NCA levels"},
    "art-24": {"title": "البيانات الشخصية الحساسة", "check": "encryption", "check_name": "pgcrypto_available", "pass_if": "NCA 4 data encrypted"},
}
