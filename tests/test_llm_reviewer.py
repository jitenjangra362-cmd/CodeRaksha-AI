import json
from types import SimpleNamespace
import pytest
from pydantic import ValidationError

import core.llm_reviewer as reviewer

def test_review_python_code_successfully(monkeypatch):
    """Test successful LLM response and Pydantic validation."""

    mock_response = SimpleNamespace(
        content=json.dumps({
            "overall_status": "passed",
            "summary": "No issues found",
            "issues": [],
            "total_issues": 0
        })
    )

    class MockChatGroq:
        def __init__(self, **kwargs):
            pass
        def invoke(self, messages):
            return mock_response

    monkeypatch.setattr(reviewer, "ChatGroq", MockChatGroq)

    report = reviewer.review_python_code(
        "def add(a, b): return a + b",
        {"ruff": [], "bandit": []}
    )

    assert report.overall_status == "passed"
    assert report.summary == "No issues found"
    assert report.total_issues == 0
    assert report.issues == []


def test_review_python_code_rejects_non_string(monkeypatch):
    """Test that non-string source code is rejected."""

    with pytest.raises(TypeError, match="(?i)source code must be a string"):
        reviewer.review_python_code(
            123,
            {"ruff": [], "bandit": []}
        )


def test_review_python_code_handles_invalid_json(monkeypatch):
    """Test that malformed JSON from the LLM raises an error."""

    class MockChatGroq:
        def __init__(self, **kwargs):
            pass

        def invoke(self, messages):
            return SimpleNamespace(content="This is not valid JSON")

    monkeypatch.setattr(reviewer, "ChatGroq", MockChatGroq)

    with pytest.raises(json.JSONDecodeError):
        reviewer.review_python_code(
            "print('Hello')",
            {"ruff": [], "bandit": []}
        )


def test_review_python_code_rejects_invalid_schema(monkeypatch):
    """Test that invalid LLM output fails Pydantic validation."""

    invalid_response = {
        "overall_status": "unknown_status",
        "summary": "Some review summary.",
        "issues": [],
        "total_issues": 0
    }

    class MockChatGroq:
        def __init__(self, **kwargs):
            pass

        def invoke(self, messages):
            return SimpleNamespace(content=json.dumps(invalid_response))

    monkeypatch.setattr(reviewer, "ChatGroq", MockChatGroq)

    with pytest.raises(ValidationError):
        reviewer.review_python_code(
            "print('Hello')",
            {"ruff": [], "bandit": []}
        )
