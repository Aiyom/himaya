NCNICC_CONTROLS: dict[str, dict] = {
    "2-2-1": {"title": "إدارة الهويات والصلاحيات", "check": "access", "check_name": "superuser_accounts", "pass_if": "least privilege enforced", "maps_to_ecc": "2-2-1"},
    "3-1-1": {"title": "تشفير البيانات", "check": "encryption", "check_name": "ssl_enabled", "pass_if": "encryption at rest and in transit", "maps_to_ecc": "2-3-1"},
    "3-2-1": {"title": "أمن الاتصالات", "check": "network", "check_name": "ssl_connections", "pass_if": "all connections SSL", "maps_to_ecc": "2-3-2"},
    "4-1-1": {"title": "إدارة الثغرات", "check": "cve", "check_name": "db_version", "pass_if": "no known CVEs", "maps_to_ecc": "2-4-1"},
    "5-1-1": {"title": "النسخ الاحتياطي والاستعادة", "check": "backup", "check_name": "wal_archiving", "pass_if": "backup configured", "maps_to_ecc": "2-8-1"},
}
