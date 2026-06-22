import json
from typing import Dict, List, Any
from models.brd_models import BRDContext
from rich.console import Console
from rich.table import Table

console = Console()


class ContextBuilder:
    """
    Builds and validates the MANDATORY CONTEXT
    This is the KEY to eliminating ambiguity in story generation
    """

    MANDATORY_FIELDS = {
        "project_name": {"tier": 1, "weight": 10},
        "project_objective": {"tier": 1, "weight": 10},
        "business_domain": {"tier": 1, "weight": 8},
        "project_scope": {"tier": 1, "weight": 9},
        "user_roles": {"tier": 2, "weight": 9},
        "business_rules": {"tier": 2, "weight": 8},
        "technical_stack": {"tier": 3, "weight": 7},
        "integration_points": {"tier": 3, "weight": 8},
        "data_entities": {"tier": 3, "weight": 7},
        "non_functional_requirements": {"tier": 4, "weight": 6},
        "regulatory_constraints": {"tier": 4, "weight": 7},
    }

    def calculate_completeness(self, context: BRDContext) -> float:
        """Calculate context completeness score"""
        total_weight = 0
        achieved_weight = 0

        for field, config in self.MANDATORY_FIELDS.items():
            weight = config["weight"]
            total_weight += weight
            value = getattr(context, field, None)

            if value is None:
                continue
            elif isinstance(value, str) and len(value.strip()) > 10:
                achieved_weight += weight
            elif isinstance(value, list) and len(value) > 0:
                achieved_weight += weight
            elif isinstance(value, dict) and len(value) > 0:
                achieved_weight += weight * 0.5

        score = (achieved_weight / total_weight) * 100 if total_weight > 0 else 0
        return round(score, 2)

    def identify_gaps(self, context: BRDContext) -> List[Dict]:
        """Identify critical gaps in context"""
        gaps = []

        for field, config in self.MANDATORY_FIELDS.items():
            value = getattr(context, field, None)
            is_empty = (
                value is None
                or (isinstance(value, str) and len(value.strip()) < 5)
                or (isinstance(value, list) and len(value) == 0)
                or (isinstance(value, dict) and len(value) == 0)
            )

            if is_empty:
                gaps.append({
                    "field": field,
                    "tier": config["tier"],
                    "weight": config["weight"],
                    "impact": "CRITICAL" if config["tier"] <= 2 else "HIGH",
                    "description": self._get_gap_description(field),
                    "resolution": self._get_gap_resolution(field)
                })

        return sorted(gaps, key=lambda x: (x["tier"], -x["weight"]))

    def _get_gap_description(self, field: str) -> str:
        """Get human readable gap description"""
        descriptions = {
            "project_name": "Project name not identified",
            "project_objective": "Business objective unclear - stories will lack purpose",
            "business_domain": "Domain context missing - wrong assumptions possible",
            "project_scope": "Scope not defined - stories may be out of bounds",
            "user_roles": "No user roles - cannot write 'As a...' statements",
            "business_rules": "Business rules missing - acceptance criteria will be generic",
            "technical_stack": "Tech stack unknown - technical notes will be generic",
            "integration_points": "Integrations unknown - dependency stories will be missed",
            "data_entities": "Data model unknown - data stories will be missed",
            "non_functional_requirements": "NFRs missing - performance/security stories absent",
            "regulatory_constraints": "Compliance needs unknown - regulatory stories missed",
        }
        return descriptions.get(field, f"Missing: {field}")

    def _get_gap_resolution(self, field: str) -> str:
        """Get resolution suggestion"""
        resolutions = {
            "user_roles": "Add: System Administrator, End User, Manager, API Consumer",
            "business_rules": "Review BRD for validation rules, calculations, workflows",
            "technical_stack": "Specify: Frontend (React/Angular), Backend (Java/Python), DB (Oracle/PostgreSQL)",
            "integration_points": "List all external systems this connects to",
            "data_entities": "Identify main business objects (Customer, Order, Product, etc.)",
            "non_functional_requirements": "Add performance SLAs, security requirements, uptime targets",
            "regulatory_constraints": "Specify applicable standards: GDPR, HIPAA, PCI-DSS, SOX",
        }
        return resolutions.get(field, f"Provide information for: {field}")

    def build_context_summary(self, context: BRDContext) -> str:
        """Build a concise context summary for prompts"""
        summary_parts = []

        summary_parts.append(
            f"PROJECT: {context.project_name}"
        )
        summary_parts.append(
            f"OBJECTIVE: {context.project_objective}"
        )
        summary_parts.append(
            f"DOMAIN: {context.business_domain}"
        )
        summary_parts.append(
            f"SCOPE: {context.project_scope}"
        )

        if context.user_roles:
            roles = [r.role_name for r in context.user_roles]
            summary_parts.append(f"USER ROLES: {', '.join(roles)}")

        if context.business_rules:
            rule_count = len(context.business_rules)
            summary_parts.append(
                f"BUSINESS RULES: {rule_count} rules defined"
            )

        if context.integration_points:
            integrations = [i.system_name for i in context.integration_points]
            summary_parts.append(
                f"INTEGRATIONS: {', '.join(integrations)}"
            )

        if context.technical_stack:
            stack = context.technical_stack
            tech = []
            if stack.backend:
                tech.extend(stack.backend)
            if stack.frontend:
                tech.extend(stack.frontend)
            if stack.database:
                tech.extend(stack.database)
            summary_parts.append(f"TECH STACK: {', '.join(tech)}")

        return '\n'.join(summary_parts)

    def display_context_report(self, context: BRDContext):
        """Display rich context analysis report"""
        score = self.calculate_completeness(context)
        gaps = self.identify_gaps(context)

        # Context Score Table
        table = Table(title="📊 MANDATORY CONTEXT ANALYSIS REPORT")
        table.add_column("Field", style="cyan")
        table.add_column("Tier", style="yellow")
        table.add_column("Status", style="green")
        table.add_column("Impact", style="red")

        for field, config in self.MANDATORY_FIELDS.items():
            value = getattr(context, field, None)
            has_value = (
                value is not None
                and not (isinstance(value, str) and len(value.strip()) < 5)
                and not (isinstance(value, list) and len(value) == 0)
            )
            status = "✅ Present" if has_value else "❌ Missing"
            impact = "CRITICAL" if config["tier"] <= 2 else "HIGH"
            table.add_row(
                field.replace("_", " ").title(),
                f"Tier {config['tier']}",
                status,
                impact if not has_value else "-"
            )

        console.print(table)
        console.print(
            f"\n[bold]Context Completeness Score: "
            f"[{'green' if score > 70 else 'red'}]{score}%[/]"
        )

        if gaps:
            console.print(f"\n[red]⚠️  {len(gaps)} Gaps Identified:[/red]")
            for gap in gaps:
                console.print(
                    f"  [{gap['impact']}] {gap['description']}"
                )
                console.print(
                    f"    → Resolution: {gap['resolution']}"
                )
