ECC_CONTROLS: dict[str, dict] = {
    "2-2-1": {"title": "إدارة هويات المستخدمين", "check": "access", "check_name": "superuser_accounts", "pass_if": "no extra superusers"},
    "2-2-3": {"title": "إدارة الصلاحيات", "check": "access", "check_name": "password_encryption", "pass_if": "scram-sha-256"},
    "2-3-1": {"title": "تشفير البيانات المخزنة", "check": "encryption", "check_name": "pgcrypto_available", "pass_if": "pgcrypto installed"},
    "2-3-2": {"title": "تشفير البيانات المنقولة", "check": "encryption", "check_name": "ssl_enabled", "pass_if": "ssl = on"},
    "2-4-1": {"title": "إدارة الثغرات الأمنية", "check": "cve", "check_name": "db_version", "pass_if": "no critical CVEs, not EOL"},
    "2-5-1": {"title": "أمن الشبكات", "check": "network", "check_name": "pg_hba_rules", "pass_if": "no trust/password auth"},
    "2-6-1": {"title": "إدارة سجلات الأحداث", "check": "config", "check_name": "audit_logging", "pass_if": "log_statement != none"},
    "2-8-1": {"title": "إدارة النسخ الاحتياطية", "check": "backup", "check_name": "wal_archiving", "pass_if": "archive_mode = on"},
    "2-1-3": {"title": "أمن إعدادات الأنظمة", "check": "config", "check_name": "listen_addresses", "pass_if": "not *"},
    "2-3-3": {"title": "إدارة مفاتيح التشفير", "check": "encryption", "check_name": "ssl_min_version", "pass_if": ">= TLSv1.2"},
}
