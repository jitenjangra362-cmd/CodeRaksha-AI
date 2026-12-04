import pytest
from pydantic import ValidationError

from core.schemas import CodeIssue, ReviewReport
from core.validator import validate_review_report

def test_valid_code_issue():
    issue = CodeIssue(
        category="security",
        severity="high",
        source="Bandit",
        title="Hardcoded password",
        description="A password is directly written in the source code.",
        line_number=10,
        evidence="password = 'admin123'",
        recommendation="Use environment variables to store credentials."
    )
    assert issue.category == "security"
    assert issue.severity == "high"
    assert issue.line_number == 10

def test_invalid_severity():
    with pytest.raises(ValidationError):
        CodeIssue(
            category="security",
            severity="urgent",
            source="Bandit",
            title="Test issue",
            description="Testing invalid severity.",
            recommendation="Fix the issue."
        )

def test_invalid_category():
    with pytest.raises(ValidationError):
        CodeIssue(
            category="database",
            severity="high",
            source="LLM",
            title="Test issue",
            description="Testing invalid category.",
            recommendation="Fix the issue."
        )

def test_invalid_line_number():
    with pytest.raises(ValidationError):
        CodeIssue(
            category="bug",
            severity="medium",
            source="Ruff",
            title="Test issue",
            description="Testing invalid line number.",
            line_number=0,
            recommendation="Fix the issue."
        )

def test_review_report_total_issue():
    issue1 = CodeIssue(
        category="security",
        severity="high",
        source="Bandit",
        title="Hardcoded password",
        description="Password found in source code.",
        recommendation="Use environment variables."
    )

    issue2 = CodeIssue(
        category="style",
        severity="low",
        source="Ruff",
        title="Unused import",
        description="An imported module is unused.",
        recommendation="Remove the unused import."
    )

    report = ReviewReport(
        overall_status="issues_found",
        summary="Two issues detected.",
        issues=[issue1, issue2]
    )

    assert report.total_issues == 2


def test_empty_review_report():
    report = ReviewReport(
        overall_status="passed",
        summary="No issues detected."
    )

    assert report.issues == []
    assert report.total_issues == 0


def test_valid_review_report_validation():
    data = {
        "overall_status": "issues_found",
        "summary": "One security issue detected.",
        "issues": [
            {
                "category": "security",
                "severity": "high",
                "source": "Bandit",
                "title": "Hardcoded password",
                "description": "Password found in source code.",
                "line_number": 10,
                "evidence": "password = 'admin123'",
                "recommendation": "Use environment variables."
            }
        ]
    }

    report = validate_review_report(data)

    assert report.overall_status == "issues_found"
    assert report.total_issues == 1
    assert isinstance(report, ReviewReport)


def test_invalid_review_report_validation():
    data = {
        "overall_status": "issues_found",
        "summary": "Invalid review report.",
        "issues": [
            {
                "category": "security",
                "severity": "urgent",
                "source": "Bandit",
                "title": "Invalid severity",
                "description": "Testing invalid data.",
                "recommendation": "Fix the issue."
            }
        ]
    }

    with pytest.raises(ValidationError):
        validate_review_report(data)
