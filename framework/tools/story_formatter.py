import json
import csv
import os
from typing import List, Dict
from datetime import datetime
from models.story_models import UserStoryOutput, Epic, UserStory
from rich.console import Console

console = Console()


class StoryFormatter:
    """
    Formats and exports user stories in multiple formats
    """

    def to_markdown(self, output: UserStoryOutput) -> str:
        """Convert stories to Markdown format"""
        lines = []
        lines.append(f"# User Stories: {output.project_name}")
        lines.append(f"\n**Generated:** {output.generated_at}")
        lines.append(f"**Total Epics:** {output.total_epics}")
        lines.append(f"**Total Stories:** {output.total_stories}")
        lines.append(f"**Total Story Points:** {output.total_story_points}")
        lines.append(
            f"**Context Completeness:** {output.context_completeness_score}%"
        )

        if output.gaps_identified:
            lines.append("\n## ⚠️ Identified Gaps")
            for gap in output.gaps_identified:
                lines.append(f"- {gap}")

        if output.assumptions:
            lines.append("\n## 📝 Assumptions Made")
            for assumption in output.assumptions:
                lines.append(f"- {assumption}")

        for epic in output.epics:
            lines.append(f"\n---\n## Epic: {epic.epic_id} - {epic.title}")
            lines.append(f"**Module:** {epic.module}")
            lines.append(f"**Business Objective:** {epic.business_objective}")
            lines.append(f"**Priority:** {epic.priority}")
            lines.append(
                f"**Estimated Sprints:** {epic.estimated_sprints}"
            )

            for story in epic.user_stories:
                lines.append(
                    f"\n### {story.story_id}: {story.title}"
                )
                lines.append(
                    f"**Story:** {story.story_statement}"
                )
                lines.append(
                    f"**Priority:** {story.priority} | "
                    f"**Points:** {story.story_points} | "
                    f"**Complexity:** {story.complexity}"
                )

                if story.in_scope:
                    lines.append("\n**✅ In Scope:**")
                    for item in story.in_scope:
                        lines.append(f"- {item}")

                if story.out_of_scope:
                    lines.append("\n**❌ Out of Scope:**")
                    for item in story.out_of_scope:
                        lines.append(f"- {item}")

                if story.acceptance_criteria:
                    lines.append("\n**Acceptance Criteria:**")
                    for i, ac in enumerate(story.acceptance_criteria, 1):
                        lines.append(
                            f"\n**Scenario {i}:** {ac.scenario}"
                        )
                        lines.append(f"- **Given:** {ac.given}")
                        lines.append(f"- **When:** {ac.when}")
                        lines.append(f"- **Then:** {ac.then}")
                        if ac.edge_cases:
                            lines.append("- **Edge Cases:**")
                            for ec in ac.edge_cases:
                                lines.append(f"  - {ec}")

                if story.technical_notes:
                    lines.append("\n**Technical Notes:**")
                    for note in story.technical_notes:
                        lines.append(
                            f"- [{note.category}] {note.note}"
                        )
                        if note.implementation_hint:
                            lines.append(
                                f"  → Hint: {note.implementation_hint}"
                            )

                if story.business_rules:
                    lines.append(
                        f"\n**Business Rules:** "
                        f"{', '.join(story.business_rules)}"
                    )

                if story.depends_on:
                    lines.append(
                        f"**Depends On:** {', '.join(story.depends_on)}"
                    )

                if story.definition_of_done:
                    lines.append("\n**Definition of Done:**")
                    for dod in story.definition_of_done:
                        lines.append(f"- [ ] {dod}")

                if story.assumptions:
                    lines.append("\n**Assumptions:**")
                    for assumption in story.assumptions:
                        lines.append(f"- ⚠️ {assumption}")

        return '\n'.join(lines)

    def to_json(self, output: UserStoryOutput) -> str:
        """Convert to JSON"""
        return output.model_dump_json(indent=2)

    def to_csv(self, output: UserStoryOutput) -> str:
        """Convert stories to CSV for Excel/Jira import"""
        import io
        buffer = io.StringIO()
        writer = csv.writer(buffer)

        headers = [
            "Story ID", "Epic ID", "Type", "Title", "Story Statement",
            "Role", "Goal", "Benefit", "Priority", "Story Points",
            "Complexity", "Module", "In Scope", "Out of Scope",
            "Acceptance Criteria", "Business Rules", "Dependencies",
            "Technical Notes", "Definition of Done", "Assumptions"
        ]
        writer.writerow(headers)

        for story in output.all_stories:
            ac_text = " | ".join([
                f"Given:{ac.given} When:{ac.when} Then:{ac.then}"
                for ac in story.acceptance_criteria
            ])

            writer.writerow([
                story.story_id,
                story.epic_id or "",
                story.story_type,
                story.title,
                story.story_statement,
                story.role,
                story.goal,
                story.benefit,
                story.priority,
                story.story_points or "",
                story.complexity,
                story.module,
                "; ".join(story.in_scope),
                "; ".join(story.out_of_scope),
                ac_text,
                "; ".join(story.business_rules),
                "; ".join(story.depends_on),
                "; ".join([n.note for n in story.technical_notes]),
                "; ".join(story.definition_of_done),
                "; ".join(story.assumptions)
            ])

        return buffer.getvalue()

    def save_outputs(self, output: UserStoryOutput, output_dir: str):
        """Save all output formats"""
        os.makedirs(output_dir, exist_ok=True)
        os.makedirs(f"{output_dir}/user_stories", exist_ok=True)
        os.makedirs(f"{output_dir}/context_maps", exist_ok=True)
        os.makedirs(f"{output_dir}/gap_reports", exist_ok=True)

        project_name = output.project_name.replace(" ", "_").lower()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_name = f"{project_name}_{timestamp}"

        # Save Markdown
        md_path = f"{output_dir}/user_stories/{base_name}.md"
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(self.to_markdown(output))
        console.print(f"[green]✅ Markdown saved: {md_path}[/green]")

        # Save JSON
        json_path = f"{output_dir}/user_stories/{base_name}.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            f.write(self.to_json(output))
        console.print(f"[green]✅ JSON saved: {json_path}[/green]")

        # Save CSV
        csv_path = f"{output_dir}/user_stories/{base_name}.csv"
        with open(csv_path, 'w', encoding='utf-8', newline='') as f:
            f.write(self.to_csv(output))
        console.print(f"[green]✅ CSV saved: {csv_path}[/green]")

        return {
            "markdown": md_path,
            "json": json_path,
            "csv": csv_path
        }