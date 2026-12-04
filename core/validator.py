from typing import Any

from core.schemas import ReviewReport


def validate_review_report(data: dict[str, Any]) -> ReviewReport:
    """
    Validate structured review data using the ReviewReport schema.

    Args:
        data: Dictionary containing the generated code review.

    Returns:
        A validated ReviewReport object.

    Raises:
        pydantic.ValidationError: If the review data is invalid.
    """

    report = ReviewReport.model_validate(data)

    return report