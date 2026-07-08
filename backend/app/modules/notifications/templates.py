SUBJECTS = {
    "scan_complete": "Himaya — فحص مكتمل | Scan Complete",
    "critical_finding": "🚨 Himaya — نتيجة حرجة | Critical Finding",
    "audit_alert": "⚠️ Himaya — تنبيه أمني | Security Alert",
    "remediation_request": "Himaya — طلب معالجة | Remediation Request",
    "test": "Himaya — إشعار تجريبي | Test Notification",
}

EMAIL_STYLE = """
<style>
body { font-family: 'Segoe UI', sans-serif; direction: ltr; margin: 0; padding: 0; background: #f5f5f5; }
.container { max-width: 600px; margin: 20px auto; background: #fff; border-radius: 8px; overflow: hidden; }
.header { background: #1a1b2e; color: #fff; padding: 24px; text-align: center; }
.header h1 { margin: 0; font-size: 22px; }
.body { padding: 24px; }
.alert-badge { display: inline-block; padding: 4px 12px; border-radius: 12px; font-size: 12px; font-weight: 600; }
.badge-critical { background: #fee2e2; color: #dc2626; }
.badge-warning { background: #fef3c7; color: #d97706; }
.badge-info { background: #dbeafe; color: #2563eb; }
.badge-success { background: #d1fae5; color: #059669; }
.metric { display: inline-block; margin: 8px 16px 8px 0; }
.metric-value { font-size: 28px; font-weight: 700; color: #1a1b2e; }
.metric-label { font-size: 12px; color: #6b7280; }
.footer { padding: 16px 24px; background: #f9fafb; color: #9ca3af; font-size: 12px; text-align: center; }
.ar { direction: rtl; text-align: right; color: #6b7280; margin-top: 12px; font-size: 14px; }
</style>
"""


def render_email(event_type: str, ctx: dict) -> tuple[str, str]:
    subject = SUBJECTS.get(event_type, "Himaya Notification")

    if event_type == "test":
        body = f"""<html><head>{EMAIL_STYLE}</head><body>
        <div class="container">
            <div class="header"><h1>حماية Himaya</h1></div>
            <div class="body">
                <p>✅ Email notifications are working correctly.</p>
                <p class="ar">✅ إشعارات البريد الإلكتروني تعمل بشكل صحيح.</p>
            </div>
            <div class="footer">Himaya PDPL Compliance Platform</div>
        </div></body></html>"""
        return subject, body

    if event_type == "scan_complete":
        body = f"""<html><head>{EMAIL_STYLE}</head><body>
        <div class="container">
            <div class="header"><h1>حماية Himaya — Scan Complete</h1></div>
            <div class="body">
                <span class="alert-badge badge-info">Scan Report</span>
                <h2>{ctx.get('source_name', 'Database')}</h2>
                <div class="metric">
                    <div class="metric-value">{ctx.get('total_findings', 0)}</div>
                    <div class="metric-label">PII Findings</div>
                </div>
                <div class="metric">
                    <div class="metric-value">{ctx.get('critical_count', 0)}</div>
                    <div class="metric-label">Critical</div>
                </div>
                <div class="metric">
                    <div class="metric-value">{ctx.get('tables_scanned', 0)}</div>
                    <div class="metric-label">Tables Scanned</div>
                </div>
                <p class="ar">تم إكمال الفحص بنجاح. عدد النتائج: {ctx.get('total_findings', 0)}</p>
            </div>
            <div class="footer">Himaya PDPL Compliance Platform</div>
        </div></body></html>"""
        return subject, body

    if event_type == "critical_finding":
        body = f"""<html><head>{EMAIL_STYLE}</head><body>
        <div class="container">
            <div class="header"><h1>🚨 حماية Himaya — Critical Finding</h1></div>
            <div class="body">
                <span class="alert-badge badge-critical">Critical</span>
                <h2>{ctx.get('finding_type', 'PII Exposure')}</h2>
                <p><strong>Table:</strong> {ctx.get('table_name', 'N/A')}</p>
                <p><strong>Column:</strong> {ctx.get('column_name', 'N/A')}</p>
                <p><strong>PII Type:</strong> {ctx.get('pii_type', 'N/A')}</p>
                <p><strong>Records affected:</strong> {ctx.get('count', 'N/A')}</p>
                <p class="ar">تم اكتشاف بيانات شخصية حرجة تتطلب اتخاذ إجراء فوري.</p>
            </div>
            <div class="footer">Himaya PDPL Compliance Platform</div>
        </div></body></html>"""
        return subject, body

    if event_type == "audit_alert":
        body = f"""<html><head>{EMAIL_STYLE}</head><body>
        <div class="container">
            <div class="header"><h1>⚠️ حماية Himaya — Security Alert</h1></div>
            <div class="body">
                <span class="alert-badge badge-warning">Security</span>
                <h2>{ctx.get('alert_title', 'Security Issue')}</h2>
                <p>{ctx.get('description', '')}</p>
                <p><strong>Severity:</strong> {ctx.get('severity', 'medium')}</p>
                <p><strong>Category:</strong> {ctx.get('category', 'general')}</p>
                <p class="ar">تم اكتشاف مشكلة أمنية تتطلب المراجعة.</p>
            </div>
            <div class="footer">Himaya PDPL Compliance Platform</div>
        </div></body></html>"""
        return subject, body

    if event_type == "remediation_request":
        body = f"""<html><head>{EMAIL_STYLE}</head><body>
        <div class="container">
            <div class="header"><h1>حماية Himaya — Remediation Request</h1></div>
            <div class="body">
                <span class="alert-badge badge-info">Remediation</span>
                <h2>{ctx.get('remediation_type', 'Action Required')}</h2>
                <p>{ctx.get('description', '')}</p>
                <p><strong>Target:</strong> {ctx.get('target', 'N/A')}</p>
                <p><strong>Risk level:</strong> {ctx.get('risk_level', 'medium')}</p>
                <p class="ar">طلب معالجة جديد بانتظار الموافقة.</p>
            </div>
            <div class="footer">Himaya PDPL Compliance Platform</div>
        </div></body></html>"""
        return subject, body

    body = f"""<html><head>{EMAIL_STYLE}</head><body>
    <div class="container">
        <div class="header"><h1>حماية Himaya</h1></div>
        <div class="body"><p>{ctx.get('message', 'Notification from Himaya')}</p></div>
        <div class="footer">Himaya PDPL Compliance Platform</div>
    </div></body></html>"""
    return subject, body


def render_slack_blocks(event_type: str, ctx: dict) -> tuple[str, list[dict]]:
    if event_type == "scan_complete":
        text = f"✅ Scan complete: {ctx.get('source_name', 'database')} — {ctx.get('total_findings', 0)} findings"
        blocks = [
            {"type": "header", "text": {"type": "plain_text", "text": "✅ Scan Complete | فحص مكتمل"}},
            {"type": "section", "fields": [
                {"type": "mrkdwn", "text": f"*Source:*\n{ctx.get('source_name', 'N/A')}"},
                {"type": "mrkdwn", "text": f"*Findings:*\n{ctx.get('total_findings', 0)}"},
                {"type": "mrkdwn", "text": f"*Critical:*\n{ctx.get('critical_count', 0)}"},
                {"type": "mrkdwn", "text": f"*Tables:*\n{ctx.get('tables_scanned', 0)}"},
            ]},
        ]
        return text, blocks

    if event_type == "critical_finding":
        text = f"🚨 Critical PII found: {ctx.get('pii_type', 'unknown')} in {ctx.get('table_name', 'N/A')}"
        blocks = [
            {"type": "header", "text": {"type": "plain_text", "text": "🚨 Critical Finding | نتيجة حرجة"}},
            {"type": "section", "fields": [
                {"type": "mrkdwn", "text": f"*Table:*\n`{ctx.get('table_name', 'N/A')}`"},
                {"type": "mrkdwn", "text": f"*Column:*\n`{ctx.get('column_name', 'N/A')}`"},
                {"type": "mrkdwn", "text": f"*PII Type:*\n{ctx.get('pii_type', 'N/A')}"},
                {"type": "mrkdwn", "text": f"*Records:*\n{ctx.get('count', 'N/A')}"},
            ]},
        ]
        return text, blocks

    if event_type == "audit_alert":
        text = f"⚠️ Security alert: {ctx.get('alert_title', 'issue detected')}"
        blocks = [
            {"type": "header", "text": {"type": "plain_text", "text": "⚠️ Security Alert | تنبيه أمني"}},
            {"type": "section", "text": {"type": "mrkdwn", "text": f"*{ctx.get('alert_title', 'Alert')}*\n{ctx.get('description', '')}"}},
            {"type": "section", "fields": [
                {"type": "mrkdwn", "text": f"*Severity:*\n{ctx.get('severity', 'medium')}"},
                {"type": "mrkdwn", "text": f"*Category:*\n{ctx.get('category', 'general')}"},
            ]},
        ]
        return text, blocks

    if event_type == "remediation_request":
        text = f"🔧 Remediation request: {ctx.get('remediation_type', 'action needed')}"
        blocks = [
            {"type": "header", "text": {"type": "plain_text", "text": "🔧 Remediation | طلب معالجة"}},
            {"type": "section", "text": {"type": "mrkdwn", "text": f"*{ctx.get('remediation_type', 'Request')}*\n{ctx.get('description', '')}"}},
            {"type": "section", "fields": [
                {"type": "mrkdwn", "text": f"*Target:*\n{ctx.get('target', 'N/A')}"},
                {"type": "mrkdwn", "text": f"*Risk:*\n{ctx.get('risk_level', 'medium')}"},
            ]},
        ]
        return text, blocks

    text = ctx.get("message", "Himaya notification")
    blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": text}}]
    return text, blocks
