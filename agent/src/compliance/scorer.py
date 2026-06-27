from __future__ import annotations

from src.compliance.mapper import map_findings_to_controls
from src.models import AuditResult, ControlResult, FrameworkScore


class ComplianceScorer:
    def calculate(
        self,
        audit_results: list[AuditResult],
        controls: dict[str, dict],
        framework_name: str = "",
    ) -> FrameworkScore:
        lookup = map_findings_to_controls(audit_results)
        results: list[ControlResult] = []
        manual_count = 0

        for control_id, control in controls.items():
            if control.get("check") == "manual":
                manual_count += 1
                results.append(ControlResult(control_id=control_id, title=control["title"], status="manual_review"))
                continue

            finding = lookup.get(control.get("check_name", ""))
            if finding is None:
                results.append(ControlResult(control_id=control_id, title=control["title"], status="not_checked"))
            elif finding.status == "manual":
                manual_count += 1
                results.append(ControlResult(control_id=control_id, title=control["title"], status="manual_review", evidence=finding.evidence, remediation_hint=finding.detail))
            elif finding.status in ("pass", "info"):
                results.append(ControlResult(control_id=control_id, title=control["title"], status="pass", evidence=finding.evidence))
            else:
                results.append(ControlResult(control_id=control_id, title=control["title"], status="fail", evidence=finding.evidence, remediation_hint=finding.detail))

        auto = [r for r in results if r.status != "manual_review"]
        passed = sum(1 for r in auto if r.status == "pass")
        failed = sum(1 for r in auto if r.status == "fail")
        total_auto = passed + failed
        score_pct = round(passed / total_auto * 100, 1) if total_auto > 0 else 0.0

        return FrameworkScore(
            framework=framework_name,
            total_controls=len(controls),
            automatable=len(auto),
            manual=manual_count,
            passed=passed,
            failed=failed,
            score_percent=score_pct,
        )
