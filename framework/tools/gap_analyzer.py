import json
from typing import List, Dict
from models.brd_models import BRDDocument
from models.story_models import UserStoryOutput
from rich.console import Console
from rich.panel import Panel

console = Console()


class GapAnalyzer:
    """
    Analyzes gaps between requirements and generated stories
    Ensures complete coverage
    """

    def analyze_coverage(
        self,
        brd_doc: BRDDocument,
        story_output: UserStoryOutput
    ) -> Dict:
        """Analyze coverage of requirements by stories"""

        req_ids = {
            req.req_id
            for req in brd_doc.functional_requirements
        }
        covered_reqs = set()

        for story in story_output.all_stories:
            for req_id in story.source_requirement_ids:
                covered_reqs.add(req_id)

        uncovered = req_ids - covered_reqs
        coverage_pct = (
            (len(covered_reqs) / len(req_ids) * 100)
            if req_ids else 100
        )

        # Check business rules coverage
        br_ids = {br.rule_id for br in brd_doc.context.business_rules}
        covered_rules = set()

        for story in story_output.all_stories:
            for rule in story.business_rules:
                covered_rules.add(rule)

        uncovered_rules = br_ids - covered_rules

        # Check integration coverage
        integration_systems = {
            ip.system_name
            for ip in brd_doc.context.integration_points
        }
        covered_integrations = set()

        for story in story_output.all_stories:
            for integration in story.integration_touchpoints:
                covered_integrations.add(integration)

        uncovered_integrations = integration_systems - covered_integrations

        return {
            "requirement_coverage": {
                "total": len(req_ids),
                "covered": len(covered_reqs),
                "uncovered": list(uncovered),
                "percentage": round(coverage_pct, 2)
            },
            "business_rule_coverage": {
                "total": len(br_ids),
                "covered": len(covered_rules),
                "uncovered": list(uncovered_rules)
            },
            "integration_coverage": {
                "total": len(integration_systems),
                "covered": len(covered_integrations),
                "uncovered": list(uncovered_integrations)
            },
            "overall_coverage": round(coverage_pct, 2)
        }

    def generate_gap_report(
        self,
        coverage: Dict,
        context_score: float
    ) -> str:
        """Generate human readable gap report"""
        report_lines = [
            "=" * 60,
            "COVERAGE & GAP ANALYSIS REPORT",
            "=" * 60,
            f"\nContext Completeness: {context_score}%",
            f"Requirement Coverage: "
            f"{coverage['requirement_coverage']['percentage']}%",
            f"\nUncovered Requirements: "
            f"{len(coverage['requirement_coverage']['uncovered'])}",
        ]

        if coverage['requirement_coverage']['uncovered']:
            report_lines.append("Missing Stories for:")
            for req in coverage['requirement_coverage']['uncovered']:
                report_lines.append(f"  - {req}")

        if coverage['business_rule_coverage']['uncovered']:
            report_lines.append(
                f"\nUncovered Business Rules: "
                f"{len(coverage['business_rule_coverage']['uncovered'])}"
            )
            for rule in coverage['business_rule_coverage']['uncovered']:
                report_lines.append(f"  - {rule}")

        if coverage['integration_coverage']['uncovered']:
            report_lines.append(
                f"\nUncovered Integrations: "
                f"{len(coverage['integration_coverage']['uncovered'])}"
            )
            for integration in coverage['integration_coverage']['uncovered']:
                report_lines.append(f"  - {integration}")

        return '\n'.join(report_lines)
