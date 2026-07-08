from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from src.connectors.base import BaseConnector
from src.models import MonitorEvent
from src.monitors.access_monitor import AccessMonitor
from src.monitors.alert_pipeline import AlertPipeline
from src.monitors.anomaly_detector import Anomaly, calculate_risk_score
from src.monitors.export_file_monitor import ExportFileMonitor
from src.monitors.query_monitor import QueryMonitor

_SELECT_RE = re.compile(r"\bselect\s+(.*?)\s+from\s+([\w.\"]+)", re.IGNORECASE | re.DOTALL)
_FROM_RE = re.compile(r"\b(?:from|join)\s+([\w.\"]+)", re.IGNORECASE)
_EXPORT_RE = re.compile(r"\b(copy\s+.+\s+to|select\s+.+\s+into\s+(?:out)?file|pg_dump|mysqldump|\\copy)\b", re.IGNORECASE | re.DOTALL)
_TENANT_FILTER_RE = re.compile(r"\b(tenant_id|tenant_schema|company_id|organization_id|org_id)\b", re.IGNORECASE)
_SENSITIVE_COLUMN_RE = re.compile(
    r"\b(national_id|iqama|id_number|passport|phone|mobile|email|date_of_birth|dob|salary|iban|credit_card|card_number|medical|diagnosis|patient|health|children|child)\b",
    re.IGNORECASE,
)
_PII_TABLE_RE = re.compile(r"\b(customer|client|patient|employee|user|subject|person|payment|salary|medical|health)\w*\b", re.IGNORECASE)
_CONTROL_MAP = {
    "mass_select": ["ECC 2-2-3", "PDPL art-14"],
    "frequency": ["ECC 2-6-1", "PDPL art-19"],
    "wildcard_select": ["ECC 2-2-3", "PDPL art-14"],
    "new_column": ["PDPL art-14", "PDPL art-19"],
    "new_accessor": ["ECC 2-2-1", "PDPL art-14"],
    "off_hours": ["ECC 2-6-1", "PDPL art-19"],
    "privilege_escalation": ["ECC 2-2-3", "PDPL art-19"],
    "data_export": ["ECC 2-2-3", "PDPL art-14", "PDPL art-19"],
    "tenantless_pii_read": ["ECC 2-2-1", "PDPL art-14"],
    "sensitive_column_read": ["PDPL art-14", "PDPL art-19"],
    "pii_table_join": ["ECC 2-2-3", "PDPL art-14"],
    "schema_pii_change": ["PDPL art-14", "PDPL art-19"],
    "export_file_created": ["ECC 2-6-1", "PDPL art-19"],
}


@dataclass
class MonitorCycle:
    events: list[MonitorEvent]
    metrics: dict


class ContinuousMonitor:
    def __init__(
        self,
        agent_id: str,
        client_timezone: str = "UTC",
        business_hours: tuple[int, int] = (8, 18),
        export_watch_paths: list[str] | None = None,
    ):
        self._agent_id = agent_id
        self._timezone_name = client_timezone
        self._business_hours = business_hours
        self._initialized = False
        self._query_counters: dict[str, tuple[int, int]] = {}
        self._accessors: set[str] = set()
        self._role_state: dict[str, tuple[bool, bool, bool, bool]] = {}
        self._columns: dict[str, set[str]] = {}
        self._schema_columns: set[str] = set()
        self._export_files: set[str] = set()
        self._alerts = AlertPipeline(agent_id=agent_id)
        self._export_files_monitor = ExportFileMonitor(export_watch_paths)

    async def collect(self, connector: BaseConnector) -> MonitorCycle:
        query_monitor = QueryMonitor()
        queries = await query_monitor.collect(connector)
        connections = await AccessMonitor().collect(connector)
        roles = await self._collect_roles(connector)
        schema_columns = await self._collect_schema_columns(connector)
        export_files = await self._export_files_monitor.collect(connector)
        anomalies = (
            []
            if not self._initialized
            else self._analyze(queries, connections, roles, schema_columns, export_files)
        )
        self._update_baseline(queries, connections, roles, schema_columns, export_files)
        self._initialized = True

        events = []
        for anomaly in anomalies:
            if self._alerts.is_duplicate(anomaly):
                continue
            self._alerts.record_seen(anomaly)
            event = self._alerts.build_event(anomaly, calculate_risk_score(anomaly))
            event.related_controls = _CONTROL_MAP.get(anomaly.type, [])
            event.recommended_action = self._recommendation(anomaly.type)
            events.append(event)

        return MonitorCycle(
            events=events,
            metrics={
                "database_reachable": True,
                "tracked_queries": len(queries),
                "active_connections": len(connections),
                "query_monitor_available": query_monitor.available,
                "export_file_monitor_available": self._export_files_monitor.available,
                "baseline_ready": self._initialized,
                "anomalies_detected": len(anomalies),
                "events_sent": len(events),
                "rules_enabled": len(_CONTROL_MAP),
            },
        )

    async def _collect_roles(self, connector: BaseConnector) -> list[dict]:
        try:
            return await connector.execute_query(
                "SELECT rolname, rolsuper, rolcreaterole, rolcreatedb, rolbypassrls "
                "FROM pg_roles WHERE rolcanlogin"
            )
        except Exception:
            return []

    async def _collect_schema_columns(self, connector: BaseConnector) -> list[dict]:
        try:
            return await connector.execute_query(
                "SELECT table_schema, table_name, column_name "
                "FROM information_schema.columns "
                "WHERE table_schema NOT IN ('pg_catalog', 'information_schema')"
            )
        except Exception:
            return []

    def _analyze(
        self,
        queries: list[dict],
        connections: list[dict],
        roles: list[dict],
        schema_columns: list[dict],
        export_files: list[dict],
    ) -> list[Anomaly]:
        anomalies = []
        local_now = self._local_now()
        current_hour = local_now.hour
        for row in queries:
            query = str(row.get("query") or "")
            fingerprint = hashlib.sha256(query.encode()).hexdigest()[:16]
            calls = int(row.get("calls") or 0)
            rows = int(row.get("rows") or 0)
            previous_calls, previous_rows = self._query_counters.get(fingerprint, (calls, rows))
            delta_calls = max(calls - previous_calls, 0)
            delta_rows = max(rows - previous_rows, 0)
            user = str(row.get("user_name") or row.get("userid") or "unknown")
            match = _SELECT_RE.search(query)
            table = match.group(2).strip('"') if match else "unknown"
            columns = self._extract_columns(match.group(1)) if match else set()
            tables = self._extract_tables(query)
            sensitive_columns = sorted(col for col in columns if _SENSITIVE_COLUMN_RE.search(col))
            pii_tables = sorted(table for table in tables if _PII_TABLE_RE.search(table))
            nca_level = 4 if sensitive_columns else 3
            if delta_rows >= 10_000:
                anomalies.append(
                    Anomaly(
                        "mass_select",
                        nca_level,
                        delta_rows / 10_000,
                        detail=self._detail(
                            fingerprint=fingerprint,
                            user=user,
                            rows=delta_rows,
                            tables=",".join(tables[:5]) or table,
                            sensitive_columns=len(sensitive_columns),
                        ),
                    )
                )
            if delta_calls >= 500:
                anomalies.append(
                    Anomaly(
                        "frequency",
                        nca_level,
                        delta_calls / 500,
                        detail=self._detail(fingerprint=fingerprint, user=user, calls=delta_calls),
                    )
                )
            if _EXPORT_RE.search(query):
                anomalies.append(
                    Anomaly(
                        "data_export",
                        4,
                        max(delta_rows / 10_000, 1),
                        detail=self._detail(
                            fingerprint=fingerprint,
                            user=user,
                            rows=delta_rows,
                            tables=",".join(tables[:5]) or table,
                        ),
                    )
                )
            if match and "*" in match.group(1):
                anomalies.append(
                    Anomaly(
                        "wildcard_select",
                        nca_level,
                        detail=self._detail(fingerprint=fingerprint, user=user, table=table),
                    )
                )
            if match and sensitive_columns:
                anomalies.append(
                    Anomaly(
                        "sensitive_column_read",
                        4,
                        detail=self._detail(
                            fingerprint=fingerprint,
                            user=user,
                            table=table,
                            columns=",".join(sensitive_columns[:8]),
                        ),
                    )
                )
            if match and pii_tables and not _TENANT_FILTER_RE.search(query):
                anomalies.append(
                    Anomaly(
                        "tenantless_pii_read",
                        4,
                        detail=self._detail(
                            fingerprint=fingerprint,
                            user=user,
                            tables=",".join(pii_tables[:6]),
                        ),
                    )
                )
            if len(pii_tables) >= 2:
                anomalies.append(
                    Anomaly(
                        "pii_table_join",
                        4,
                        detail=self._detail(
                            fingerprint=fingerprint,
                            user=user,
                            tables=",".join(pii_tables[:6]),
                        ),
                    )
                )
            if match and "*" not in match.group(1):
                key = f"{user}:{table}"
                previous = self._columns.get(key)
                new_columns = columns - previous if previous is not None else set()
                if new_columns:
                    anomalies.append(
                        Anomaly(
                            "new_column",
                            4 if any(_SENSITIVE_COLUMN_RE.search(col) for col in new_columns) else 3,
                            detail=self._detail(
                                user=user,
                                table=table,
                                new_columns=",".join(sorted(new_columns)[:8]),
                            ),
                        )
                    )

        for row in connections:
            key = self._access_key(row)
            if key not in self._accessors:
                anomalies.append(Anomaly("new_accessor", 3, is_new_user=True, detail=key))
                if not self._is_business_hour(current_hour):
                    anomalies.append(
                        Anomaly(
                            "off_hours",
                            3,
                            detail=self._detail(
                                accessor=key,
                                hour=current_hour,
                                timezone=self._timezone_name,
                            ),
                        )
                    )
            query = str(row.get("query") or "")
            application = str(row.get("application_name") or "")
            if _EXPORT_RE.search(query) or "pg_dump" in application.lower():
                anomalies.append(
                    Anomaly(
                        "data_export",
                        4,
                        detail=self._detail(
                            accessor=key,
                            application=application,
                            source="active_connection",
                        ),
                    )
                )

        for row in roles:
            name = str(row.get("rolname") or "")
            state = self._role_tuple(row)
            previous = self._role_state.get(name)
            if previous is not None and any(
                current and not old for current, old in zip(state, previous, strict=True)
            ):
                anomalies.append(
                    Anomaly("privilege_escalation", 4, deviation=100, detail=f"role={name}")
                )
        for row in schema_columns:
            key = self._schema_key(row)
            if key in self._schema_columns:
                continue
            column = str(row.get("column_name") or "")
            table = str(row.get("table_name") or "")
            if _SENSITIVE_COLUMN_RE.search(column) or _PII_TABLE_RE.search(table):
                anomalies.append(
                    Anomaly(
                        "schema_pii_change",
                        4 if _SENSITIVE_COLUMN_RE.search(column) else 3,
                        detail=self._detail(table=table, column=column),
                    )
                )
        for row in export_files:
            path = str(row.get("path") or "")
            if path in self._export_files:
                continue
            anomalies.append(
                Anomaly(
                    "export_file_created",
                    4,
                    deviation=max(int(row.get("size_bytes") or 0) / 10_000_000, 1),
                    detail=self._detail(
                        path=path,
                        extension=str(row.get("extension") or ""),
                        size_bytes=int(row.get("size_bytes") or 0),
                    ),
                )
            )
        return anomalies

    def _update_baseline(
        self,
        queries: list[dict],
        connections: list[dict],
        roles: list[dict],
        schema_columns: list[dict],
        export_files: list[dict],
    ) -> None:
        for row in queries:
            query = str(row.get("query") or "")
            fingerprint = hashlib.sha256(query.encode()).hexdigest()[:16]
            self._query_counters[fingerprint] = (
                int(row.get("calls") or 0),
                int(row.get("rows") or 0),
            )
            match = _SELECT_RE.search(query)
            if match and "*" not in match.group(1):
                user = str(row.get("user_name") or row.get("userid") or "unknown")
                table = match.group(2).strip('"')
                columns = self._extract_columns(match.group(1))
                self._columns.setdefault(f"{user}:{table}", set()).update(columns)
        self._accessors.update(self._access_key(row) for row in connections)
        self._role_state = {str(row.get("rolname") or ""): self._role_tuple(row) for row in roles}
        self._schema_columns.update(self._schema_key(row) for row in schema_columns)
        self._export_files.update(str(row.get("path") or "") for row in export_files)

    def _access_key(self, row: dict) -> str:
        user = str(row.get("usename") or "unknown")
        address = str(row.get("client_addr") or "local")
        application = str(row.get("application_name") or "unknown")
        return f"{user}@{address}:{application}"

    def _role_tuple(self, row: dict) -> tuple[bool, bool, bool, bool]:
        return tuple(
            bool(row.get(name))
            for name in ("rolsuper", "rolcreaterole", "rolcreatedb", "rolbypassrls")
        )

    def _local_now(self) -> datetime:
        try:
            return datetime.now(ZoneInfo(self._timezone_name))
        except ZoneInfoNotFoundError:
            return datetime.now(UTC)

    def _is_business_hour(self, hour: int) -> bool:
        start, end = self._business_hours
        if start == end:
            return True
        if start < end:
            return start <= hour < end
        return hour >= start or hour < end

    def _extract_columns(self, select_clause: str) -> set[str]:
        columns = set()
        for part in select_clause.split(","):
            cleaned = part.strip().split()[-1].strip('"')
            if "." in cleaned:
                cleaned = cleaned.rsplit(".", 1)[-1].strip('"')
            if cleaned and cleaned != "*":
                columns.add(cleaned)
        return columns

    def _extract_tables(self, query: str) -> list[str]:
        seen = []
        for match in _FROM_RE.finditer(query):
            table = match.group(1).strip('"')
            short = table.rsplit(".", 1)[-1].strip('"')
            if short not in seen:
                seen.append(short)
        return seen

    def _schema_key(self, row: dict) -> str:
        return ".".join(
            str(row.get(name) or "")
            for name in ("table_schema", "table_name", "column_name")
        )

    def _detail(self, **parts: object) -> str:
        return "; ".join(f"{key}={value}" for key, value in parts.items() if value not in (None, ""))

    def _recommendation(self, anomaly_type: str) -> str:
        return {
            "mass_select": "Validate the bulk read and temporarily restrict the account if unauthorized",
            "frequency": "Review query volume and application rate limits",
            "wildcard_select": "Use explicit columns and verify least-privilege access",
            "new_column": "Confirm the newly accessed personal-data fields are authorized",
            "new_accessor": "Verify the new database accessor and source address",
            "off_hours": "Confirm the off-hours access with the account owner",
            "privilege_escalation": "Immediately verify and revoke unauthorized role elevation",
            "data_export": "Treat as possible data exfiltration; verify purpose and pause the account if unauthorized",
            "tenantless_pii_read": "Verify tenant isolation and add tenant/company filters before allowing this query",
            "sensitive_column_read": "Confirm the business purpose for reading sensitive personal-data fields",
            "pii_table_join": "Review whether combining personal-data tables is authorized and minimized",
            "schema_pii_change": "Register the new personal-data field/table in ROPA and update retention/legal basis",
            "export_file_created": "Review the export file owner, location and retention; remove it if unauthorized",
        }.get(anomaly_type, "Review and investigate")
