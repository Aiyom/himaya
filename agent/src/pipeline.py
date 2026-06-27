from __future__ import annotations

import structlog

from src.connectors.base import BaseConnector
from src.detectors.base import BaseDetector
from src.detectors.classifier import NCAClassifier
from src.detectors.confidence import calculate_confidence
from src.detectors.ner_detector import NER_SQL_PATTERNS
from src.detectors.regex_detector import SAUDI_PATTERNS
from src.detectors.secrets_detector import SECRETS_PATTERNS
from src.models import ColumnScan, PIIDetection, ScanReport, TableInfo, TableScan
from src.report import build_scan_report, serialize_report
from src.sync.signing import derive_signing_key, sign_payload

logger = structlog.get_logger()
classifier = NCAClassifier()


class DiscoveryPipeline:
    def __init__(
        self,
        connector: BaseConnector,
        detectors: list[BaseDetector],
        agent_id: str,
        agent_key: str,
    ):
        self._connector = connector
        self._detectors = detectors
        self._agent_id = agent_id
        self._agent_key = agent_key

    async def run(self) -> ScanReport:
        version_rows = await self._connector.execute_query("SELECT version()")
        db_version = version_rows[0].get("version", "unknown") if version_rows else "unknown"
        db_type = "postgresql" if "PostgreSQL" in db_version else "mysql"

        tables = await self._connector.list_tables()
        logger.info("discovery_start", tables=len(tables))

        table_scans: list[TableScan] = []
        for table in tables:
            column_scans = await self._scan_table(table)
            table_scans.append(
                TableScan(
                    schema_name=table.schema_name,
                    table_name=table.table_name,
                    row_count=table.row_count,
                    columns=column_scans,
                )
            )

        report = build_scan_report(
            agent_id=self._agent_id,
            database_type=db_type,
            database_version=db_version,
            tables=table_scans,
        )
        payload = serialize_report(report)
        report.signature = sign_payload(payload, derive_signing_key(self._agent_key))

        logger.info(
            "discovery_complete",
            pii_columns=report.summary.pii_columns_found,
            high_risk=len(report.summary.high_risk_tables),
        )
        return report

    async def _scan_table(self, table: TableInfo) -> list[ColumnScan]:
        column_scans: list[ColumnScan] = []

        for col_name in table.columns:
            samples = await self._connector.sample_rows(table.table_name, col_name, limit=100)
            detections: list[PIIDetection] = []
            seen_types: set[str] = set()

            for detector in self._detectors:
                matches = detector.detect(samples)
                for match in matches:
                    if match.pii_type in seen_types:
                        continue
                    if match.pii_type == "date_of_birth":
                        hints = SAUDI_PATTERNS["date_of_birth"]["column_hints"]
                        if not any(hint.lower() in col_name.lower() for hint in hints):
                            continue
                    seen_types.add(match.pii_type)

                    regex = SAUDI_PATTERNS.get(match.pii_type, {}).get("regex")
                    if regex is None:
                        regex = SECRETS_PATTERNS.get(match.pii_type, "")
                    if not regex:
                        regex = NER_SQL_PATTERNS.get(match.pii_type, "")
                    if not regex:
                        continue
                    match_count = await self._connector.count_pattern(
                        table.table_name,
                        col_name,
                        regex,
                    )
                    sample_rate = self._sample_match_rate(detector, samples, match.pii_type)
                    confidence = calculate_confidence(
                        column_name=col_name,
                        pii_type=match.pii_type,
                        match_count=match_count,
                        total_rows=table.row_count,
                        sample_match_rate=sample_rate,
                    )
                    nca_level = classifier.classify(match.pii_type)

                    detections.append(
                        PIIDetection(
                            pii_type=match.pii_type,
                            detector=match.detector,
                            confidence=confidence,
                            match_count=match_count,
                            sample_match_rate=sample_rate,
                            nca_level=nca_level,
                            nca_category=classifier.get_category(match.pii_type),
                        )
                    )

            column_scans.append(
                ColumnScan(
                    column_name=col_name,
                    data_type="varchar",
                    pii_types=detections,
                )
            )

        return column_scans

    def _sample_match_rate(
        self,
        detector: BaseDetector,
        samples: list[str],
        pii_type: str,
    ) -> float:
        if not samples:
            return 0.0
        matched = 0
        for sample in samples:
            if any(match.pii_type == pii_type for match in detector.detect([sample])):
                matched += 1
        return matched / len(samples)
