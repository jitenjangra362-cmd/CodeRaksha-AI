import pytest
from core.analyzer import validate_python_syntax, analyze_python_code
from tools.ruff_tool import analyze_with_ruff
from tools.bandit_tool import analyze_with_bandit

def test_valid_python_syntax():
    source_code = """
def add(a,b):
    return a+b
"""

    is_valid, error = validate_python_syntax(source_code)

    assert is_valid is True
    assert error is None

def test_invalid_python_systax():
    source_code = """
def add(a,b)
    return a+b
"""
    is_valid, error = validate_python_syntax(source_code)

    assert is_valid is False
    assert error is not None
    assert "Syntax error" in error

def test_empty_source_code():
    is_valid, error = validate_python_syntax("")

    assert is_valid is True
    assert error is None

def test_non_string_input():
    with pytest.raises(TypeError):
        validate_python_syntax(123)

def test_syntax_validation_does_not_execute_code():
    source_code = """
raise RuntimeError("This code must never execute")
"""

    is_valid, error = validate_python_syntax(source_code)

    assert is_valid is True
    assert error is None

def test_ruff_detects_unused_import():
    source_code = "import os\n"

    findinds = analyze_with_ruff(source_code)
    error_codes = [finding["code"] for finding in findinds]
    assert "F401" in error_codes

def test_ruff_accepts_clean_code():
    source_code = """
def add(a,b):
    return a+b
"""
    findings = analyze_with_ruff(source_code)
    assert findings == []

def test_ruff_rejects_non_string_input():
    with pytest.raises(TypeError):
        analyze_with_ruff(123)

def test_analyze_python_code_with_valid_synatx():
    source_code = """
def add(a, b):
    return a + b
"""
    result = analyze_python_code(source_code)

    assert result["syntax_valid"] is True
    assert result["syntax_error"] is None
    assert result["ruff_findings"] == []

def test_analyze_python_code_with_invalid_syntax():
    source_code = """
def add(a, b)
    return a + b
"""

    result = analyze_python_code(source_code)

    assert result["syntax_valid"] is False
    assert result["syntax_error"] is not None
    assert result["ruff_findings"] == []

def test_bandit_detects_eval():
    source_code = """
user_input = input()
result = eval(user_input)
"""
    findings = analyze_with_bandit(source_code)
    test_ids = [finding["test_id"] for finding in findings]

    assert "B307" in test_ids

def test_bandit_accept_clean_code():
    source_code = """
def add(a, b):
    return a + b
"""
    findings = analyze_with_bandit(source_code)
    assert findings == []

def test_bandit_rejects_non_string_input():
    with pytest.raises(TypeError):
        analyze_with_bandit(123)

def test_analyzer_detects_security_issue():
    source_code = (
        "user_input = input()\n"
        "result = eval(user_input)\n"
    )
    result = analyze_python_code(source_code)

    bandit_ids = [
        finding["test_id"]
        for finding in result["bandit_findings"]
    ]

    assert result["syntax_valid"] is True
    assert "B307" in bandit_ids

def test_analyzer_returns_both_analysis_results():
    source_code = (
        "import os\n"
        "user_input = input()\n"
        "result = eval(user_input)\n"
    )

    result = analyze_python_code(source_code)

    assert "ruff_findings" in result
    assert "bandit_findings" in result
    assert len(result["ruff_findings"]) > 0
    assert len(result["bandit_findings"]) > 0
