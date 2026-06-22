"""
User Story Data Models - BMAD Method Based
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum
from datetime import datetime


class StoryType(str, Enum):
    EPIC = "Epic"
    USER_STORY = "User Story"
    TASK = "Task"
    SPIKE = "Spike"
    BUG = "Bug"


class StoryStatus(str, Enum):
    DRAFT = "Draft"
    READY = "Ready"
    IN_PROGRESS = "In Progress"
    DONE = "Done"


class AcceptanceCriteria(BaseModel):
    scenario: str
    given: str
    when: str
    then: str
    edge_cases: List[str] = Field(default_factory=list)


class TechnicalNote(BaseModel):
    category: str  # API, DB, UI, Security, Performance
    note: str
    implementation_hint: str = ""


class UserStory(BaseModel):
    """
    Complete User Story - BMAD Compliant
    Zero ambiguity, clear boundaries, clear scope
    """

    # Identity
    story_id: str
    epic_id: Optional[str] = None
    story_type: StoryType = StoryType.USER_STORY

    # Core Story
    title: str
    role: str
    goal: str
    benefit: str

    # Formatted Story
    story_statement: str = ""  # As a [role] I want [goal] so that [benefit]

    # Scope Definition
    in_scope: List[str] = Field(default_factory=list)
    out_of_scope: List[str] = Field(default_factory=list)

    # Acceptance Criteria (BDD Format)
    acceptance_criteria: List[AcceptanceCriteria] = Field(default_factory=list)

    # Dependencies
    depends_on: List[str] = Field(default_factory=list)
    blocks: List[str] = Field(default_factory=list)
    integration_touchpoints: List[str] = Field(default_factory=list)

    # Technical Context
    technical_notes: List[TechnicalNote] = Field(default_factory=list)
    data_entities: List[str] = Field(default_factory=list)
    api_endpoints_hint: List[str] = Field(default_factory=list)

    # Business Context
    business_rules: List[str] = Field(default_factory=list)
    regulatory_notes: List[str] = Field(default_factory=list)

    # Estimation
    story_points: Optional[int] = None
    estimated_hours: Optional[float] = None
    complexity: str = "Medium"
    priority: str = "High"

    # Traceability
    source_requirement_ids: List[str] = Field(default_factory=list)
    module: str = ""
    segment: str = ""

    # Definition of Done
    definition_of_done: List[str] = Field(default_factory=list)

    # Metadata
    status: StoryStatus = StoryStatus.DRAFT
    created_at: str = Field(
        default_factory=lambda: datetime.now().isoformat()
    )
    confidence_score: float = 0.0
    assumptions: List[str] = Field(default_factory=list)


class Epic(BaseModel):
    """Epic containing multiple User Stories"""
    epic_id: str
    title: str
    description: str
    module: str
    business_objective: str
    user_stories: List[UserStory] = Field(default_factory=list)
    total_story_points: int = 0
    estimated_sprints: int = 0
    priority: str = "High"
    dependencies: List[str] = Field(default_factory=list)


class UserStoryOutput(BaseModel):
    """Final Output Model"""
    project_name: str
    generated_at: str = Field(
        default_factory=lambda: datetime.now().isoformat()
    )
    total_epics: int = 0
    total_stories: int = 0
    total_story_points: int = 0
    estimated_timeline_weeks: float = 0.0
    epics: List[Epic] = Field(default_factory=list)
    all_stories: List[UserStory] = Field(default_factory=list)
    context_completeness_score: float = 0.0
    gaps_identified: List[str] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    processing_summary: Dict[str, Any] = Field(default_factory=dict)