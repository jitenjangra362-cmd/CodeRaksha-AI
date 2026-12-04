from agent.workflow import llm_review_node, final_report_node, build_review_graph

def test_llm_review_node_successfully(monkeypatch):
    """Test successful LLM review using a mock"""

    mock_report = {
        "overall_status": "passed",
        "summary": "No issues found.",
        "issues": [],
        "total_issues": 0
    }

    def mock_review_python_code(source_code, static_findings):
        assert source_code == "print('Hello')"
        assert static_findings == {"ruff": [], "bandit": []}

        class MockReport:
            def model_dump(self):
                return mock_report
        return MockReport()

    monkeypatch.setattr("agent.workflow.review_python_code", mock_review_python_code)

    state = {
        "source_code": "print('Hello')",
        "syntax_valid": True,
        "syntax_error": None,
        "ruff_findings": [],
        "bandit_findings": [],
        "llm_review": None,
        "final_report": None,
        "error": None
    }
    result = llm_review_node(state)
    print("NODE RESULT:", result)

    assert result["llm_review"] == mock_report
    assert result["error"] is None

def test_llm_review_node_skips_invalid_syntax(monkeypatch):
    """Test that invalid syntax prevents an LLM call."""

    def mock_review_python_code(*args, **kwargs):
        raise AssertionError("LLM should not be called")

    monkeypatch.setattr(
        "agent.workflow.review_python_code",
        mock_review_python_code
    )

    state = {
        "source_code": "def add(:",
        "syntax_valid": False,
        "syntax_error": "Invalid syntax",
        "ruff_findings": [],
        "bandit_findings": [],
        "llm_review": None,
        "final_report": None,
        "error": None
    }

    result = llm_review_node(state)

    assert result["llm_review"] is None
    assert result["error"] == (
        "LLM review skipped because python syntax is invalid"
    )


def test_llm_review_node_handles_api_failure(monkeypatch):
    """Test handling of an LLM API failure."""

    def mock_review_python_code(*args, **kwargs):
        raise RuntimeError("Groq API unavailable")

    monkeypatch.setattr(
        "agent.workflow.review_python_code",
        mock_review_python_code
    )

    state = {
        "source_code": "print('Hello')",
        "syntax_valid": True,
        "syntax_error": None,
        "ruff_findings": [],
        "bandit_findings": [],
        "llm_review": None,
        "final_report": None,
        "error": None
    }

    result = llm_review_node(state)

    assert result["error"] == "LLM review failed: Groq API unavailable"


def test_final_report_node_successfully():
    """Test combining Ruff, Bandit, and LLM findings."""

    state = {
        "source_code": "import os",
        "syntax_valid": True,
        "syntax_error": None,

        "ruff_findings": [
            {
                "code": "F401",
                "message": "Unused import: os",
                "location": {"row": 1}
            }
        ],

        "bandit_findings": [
            {
                "test_name": "blacklist",
                "issue_severity": "HIGH",
                "issue_text": "Use of potentially insecure function.",
                "line_number": 5,
                "code": "eval(user_input)"
            }
        ],

        "llm_review": {
            "overall_status": "passed",
            "summary": "Additional review completed.",
            "issues": [],
            "total_issues": 0
        },

        "final_report": None,
        "error": None
    }

    result = final_report_node(state)

    assert result["error"] is None

    report = result["final_report"]

    assert report["overall_status"] == "issues_found"
    assert report["total_issues"] == 2
    assert len(report["issues"]) == 2

    assert report["issues"][0]["source"] == "Ruff"
    assert report["issues"][1]["source"] == "Bandit"


def test_final_report_node_handles_invalid_syntax():
    """Test final report generation when syntax is invalid."""

    state = {
        "source_code": "def add(:",
        "syntax_valid": False,
        "syntax_error": "Invalid syntax at line 1",
        "ruff_findings": [],
        "bandit_findings": [],
        "llm_review": None,
        "final_report": None,
        "error": None
    }

    result = final_report_node(state)

    assert result["error"] is None
    assert result["final_report"]["overall_status"] == "failed"
    assert result["final_report"]["total_issues"] == 0
    assert "Invalid syntax" in result["final_report"]["summary"]


def test_final_report_node_handles_previous_error():
    """Test that an earlier workflow error stops report generation."""

    state = {
        "source_code": "print('Hello')",
        "syntax_valid": True,
        "syntax_error": None,
        "ruff_findings": [],
        "bandit_findings": [],
        "llm_review": None,
        "final_report": None,
        "error": "Groq API unavailable"
    }

    result = final_report_node(state)

    assert result["final_report"] is None


def test_complete_graph_with_valid_syntax(monkeypatch):
    """Test complete workflow with valid Python code."""

    mock_report = {
        "overall_status": "passed",
        "summary": "No issues found.",
        "issues": [],
        "total_issues": 0
    }

    class MockReport:
        def model_dump(self):
            return mock_report

    def mock_review_python_code(source_code, static_findings):
        return MockReport()

    monkeypatch.setattr(
        "agent.workflow.review_python_code",
        mock_review_python_code
    )

    graph = build_review_graph()

    initial_state = {
        "source_code": "print('Hello')",
        "syntax_valid": False,
        "syntax_error": None,
        "ruff_findings": [],
        "bandit_findings": [],
        "llm_review": None,
        "final_report": None,
        "error": None
    }

    result = graph.invoke(initial_state)
    #print("\nCOMPLETE GRAPH RESULT:", result)

    assert result["syntax_valid"] is True
    assert result["llm_review"] is not None
    assert result["final_report"]["overall_status"] == "passed"
    assert result["error"] is None


def test_complete_graph_with_invalid_syntax(monkeypatch):
    """Test that invalid syntax skips the LLM node."""

    def mock_review_python_code(*args, **kwargs):
        raise AssertionError("LLM should not be called")

    monkeypatch.setattr(
        "agent.workflow.review_python_code",
        mock_review_python_code
    )

    graph = build_review_graph()

    initial_state = {
        "source_code": "def add(:",
        "syntax_valid": False,
        "syntax_error": None,
        "ruff_findings": [],
        "bandit_findings": [],
        "llm_review": None,
        "final_report": None,
        "error": None
    }

    result = graph.invoke(initial_state)
    #print("\nGRAPH RESULT:", result)

    assert result["syntax_valid"] is False
    assert result["llm_review"] is None
    assert result["final_report"]["overall_status"] == "failed"
    assert result["error"] is None
