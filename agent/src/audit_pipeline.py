from __future__ import annotations

import structlog

from src.auditors.access import AccessAuditor
from src.auditors.backup import BackupAuditor
from src.auditors.base import BaseAuditor
from src.auditors.config_auditor import ConfigAuditor
from src.auditors.cve import CVEAuditor
from src.auditors.encryption import EncryptionAuditor
from src.auditors.network import NetworkAuditor
from src.auditors.monitoring import MonitoringAuditor
from src.compliance.report import build_compliance_report, serialize_compliance_report
from src.connectors.base import BaseConnector
from src.models import AuditFinding, AuditResult, ComplianceReport, ScanReport
from src.sync.signing import derive_signing_key, sign_payload

logger = structlog.get_logger()


class AuditPipeline:
    def __init__(
        self,
        connector: BaseConnector,
        agent_id: str,
        agent_key: str,
        discovery_report: ScanReport | None = None,
        auditors: list[BaseAuditor] | None = None,
    ):
        self._connector = connector
        self._agent_id = agent_id
        self._agent_key = agent_key
        self._discovery_report = discovery_report
        self._auditors = auditors or [
            EncryptionAuditor(),
            AccessAuditor(),
            ConfigAuditor(),
            CVEAuditor(),
            BackupAuditor(),
            NetworkAuditor(),
            MonitoringAuditor(),
        ]

    async def run(self) -> ComplianceReport:
        results = []
        for auditor in self._auditors:
            result = await auditor.audit(self._connector)
            results.append(result)
            logger.info(
                "audit_complete",
                auditor=result.auditor,
                findings=len(result.findings),
                failed=sum(item.status == "fail" for item in result.findings),
            )
        if self._discovery_report is not None:
            summary = self._discovery_report.summary
            results.append(
                AuditResult(
                    auditor="discovery",
                    findings=[
                        AuditFinding(
                            "discovery",
                            "pii_classified",
                            "pass",
                            "info",
                            f"Classified {summary.pii_columns_found} PII columns across {summary.total_tables} tables",
                            {
                                "tables": summary.total_tables,
                                "columns": summary.total_columns,
                                "pii_columns": summary.pii_columns_found,
                                "high_risk_tables": len(summary.high_risk_tables),
                            },
                            ["PDPL art-22"],
                        )
                    ],
                )
            )
        report = build_compliance_report(self._agent_id, results)
        payload = serialize_compliance_report(report)
        report.signature = sign_payload(payload, derive_signing_key(self._agent_key))
        return report
