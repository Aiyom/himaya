from __future__ import annotations

from src.auditors.base import BaseAuditor
from src.connectors.base import BaseConnector
from src.models import AuditFinding, AuditResult


class BackupAuditor(BaseAuditor):
    async def audit(self, connector: BaseConnector) -> AuditResult:
        return AuditResult(
            auditor="backup",
            findings=[
                await self._check_wal_archiving(connector),
                await self._check_archive_command(connector),
                await self._check_archiver_health(connector),
                await self._check_data_checksums(connector),
                self._restore_test_required(),
            ],
        )

    def controls_covered(self) -> list[str]:
        return ["ECC 2-8-1", "NCNICC 5-1-1"]

    async def _check_wal_archiving(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW archive_mode")
            value = rows[0].get("setting", rows[0].get("archive_mode", "off")) if rows else "off"
            passed = value == "on"
            return AuditFinding(
                "backup",
                "wal_archiving",
                "pass" if passed else "fail",
                "info" if passed else "high",
                f"WAL archiving: {value}",
                {"archive_mode": value},
                ["ECC 2-8-1"],
            )
        except Exception as exc:
            return AuditFinding(
                "backup", "wal_archiving", "error", "warning", str(exc), {}, ["ECC 2-8-1"]
            )

    async def _check_archive_command(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW archive_command")
            value = rows[0].get("setting", rows[0].get("archive_command", "")) if rows else ""
            passed = bool(value.strip()) and value.strip() != "(disabled)"
            return AuditFinding(
                "backup",
                "archive_command",
                "pass" if passed else "fail",
                "info" if passed else "high",
                "Archive command configured" if passed else "Archive command is empty",
                {"configured": passed},
                ["ECC 2-8-1", "NCNICC 5-1-1"],
            )
        except Exception as exc:
            return AuditFinding(
                "backup", "archive_command", "error", "warning", str(exc), {}, ["ECC 2-8-1"]
            )

    async def _check_archiver_health(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT archived_count, failed_count, last_archived_time, last_failed_time FROM pg_stat_archiver"
            )
            row = rows[0] if rows else {}
            archived = int(row.get("archived_count") or 0)
            failed = int(row.get("failed_count") or 0)
            healthy = archived > 0 and failed == 0
            return AuditFinding(
                "backup",
                "archiver_health",
                "pass" if healthy else "fail",
                "info" if healthy else "high",
                f"Archived WAL files: {archived}; failed: {failed}",
                {
                    "archived_count": archived,
                    "failed_count": failed,
                    "last_archived_time": str(row.get("last_archived_time") or ""),
                    "last_failed_time": str(row.get("last_failed_time") or ""),
                },
                ["ECC 2-8-1", "NCNICC 5-1-1"],
            )
        except Exception as exc:
            return AuditFinding(
                "backup", "archiver_health", "error", "warning", str(exc), {}, ["ECC 2-8-1"]
            )

    async def _check_data_checksums(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW data_checksums")
            value = rows[0].get("setting", rows[0].get("data_checksums", "off")) if rows else "off"
            passed = value == "on"
            return AuditFinding(
                "backup",
                "data_checksums",
                "pass" if passed else "fail",
                "info" if passed else "warning",
                f"Data checksums: {value}",
                {"data_checksums": value},
                ["ECC 2-8-1"],
            )
        except Exception as exc:
            return AuditFinding(
                "backup", "data_checksums", "error", "warning", str(exc), {}, ["ECC 2-8-1"]
            )

    def _restore_test_required(self) -> AuditFinding:
        return AuditFinding(
            "backup",
            "backup_restore_test",
            "manual",
            "high",
            "A successful isolated restore test must be recorded by the DPO/operations team",
            {"automatable_from_read_only_connection": False},
            ["ECC 2-8-1", "NCNICC 5-1-1"],
        )
