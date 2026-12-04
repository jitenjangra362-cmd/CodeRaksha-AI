from pydantic import BaseModel, Field
from typing import Literal

class CodeIssue(BaseModel):
    """represents a single issue found during code review"""

    category: Literal[
        "bug",
        "security",
        "performance",
        "maintainability",
        "style"
    ]
    severity: Literal[
        "critical",
        "high",
        "medium",
        "low"
    ]

    source: Literal["Ruff", "Bandit", "LLM"]

    rule_code: str | None = None

    title: str = Field(min_length=1)
    description: str = Field(min_length=1)

    line_number: int | None = Field(default=None, ge=1)

    evidence: str | None=None
    recommendation: str = Field(min_length=1)

class ReviewReport(BaseModel):
    """represents the complete code review report."""

    overall_status: Literal[
        "passed",
        "issues_found",
        "failed"
    ]

    summary: str = Field(min_length=1)
    issues: list[CodeIssue] = Field(default_factory=list)
    total_issues: int = Field(default=0, ge=0)

    def model_post_init(self, __context):
        """ensure issue count matches the actual findings"""
        self.total_issues = len(self.issues)