from typing import TypedDict, Any

class CodeReviewState(TypedDict):
    """Shared state for the Coderaksha AI review workflow"""

    source_code: str

    syntax_valid: bool
    syntax_error: str | None

    ruff_findings: list[dict[str,Any]]
    bandit_findings: list[dict[str,Any]]

    llm_review: dict[str, Any] | None

    final_report: dict[str, Any] | None

    error: str | None