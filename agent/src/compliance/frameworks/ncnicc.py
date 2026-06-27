NCNICC_CONTROLS: dict[str, dict] = {
    "2-2-1": {"title": "إدارة الهويات والصلاحيات", "check": "access", "check_name": "superuser_accounts", "pass_if": "least privilege enforced", "maps_to_ecc": "2-2-1"},
    "3-1-1": {"title": "تشفير البيانات", "check": "encryption", "check_name": "ssl_enabled", "pass_if": "encryption at rest and in transit", "maps_to_ecc": "2-3-1"},
    "3-2-1": {"title": "أمن الاتصالات", "check": "network", "check_name": "ssl_connections", "pass_if": "all connections SSL", "maps_to_ecc": "2-3-2"},
    "4-1-1": {"title": "إدارة الثغرات", "check": "cve", "check_name": "db_version", "pass_if": "no known CVEs", "maps_to_ecc": "2-4-1"},
    "5-1-1": {"title": "النسخ الاحتياطي والاستعادة", "check": "backup", "check_name": "wal_archiving", "pass_if": "backup configured", "maps_to_ecc": "2-8-1"},
    "2-2-2": {"title": "تقييد الصلاحيات العامة", "check": "access", "check_name": "public_schema_create", "pass_if": "PUBLIC CREATE revoked", "maps_to_ecc": "2-2-3"},
    "3-2-2": {"title": "تقييد الوصول الشبكي", "check": "network", "check_name": "open_network_access", "pass_if": "restricted CIDRs", "maps_to_ecc": "2-5-1"},
    "4-2-1": {"title": "المراقبة المستمرة", "check": "monitor", "check_name": "anomaly_detection", "pass_if": "activity telemetry visible", "maps_to_ecc": "2-6-1"},
    "5-1-2": {"title": "اختبار الاستعادة", "check": "backup", "check_name": "backup_restore_test", "pass_if": "restore tested", "maps_to_ecc": "2-8-1"},
}
