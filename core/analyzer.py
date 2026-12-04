import ast
from tools.ruff_tool import analyze_with_ruff
from tools.bandit_tool import analyze_with_bandit


def validate_python_syntax(source_code: str) -> tuple[bool, str | None]:
    """
    Validate Python source code syntax without executing it.

    Args:
        source_code: Python source code as a string.

    Returns:
        A tuple containing:
        - True and None if syntax is valid.
        - False and an error message if syntax is invalid.
    """

    if not isinstance(source_code, str):
        raise TypeError("Source code must be a string.")

    try:
        ast.parse(source_code)
        return True, None

    except SyntaxError as error:
        error_message = (
            f"Syntax error at line {error.lineno}: {error.msg}"
        )
        return False, error_message

# def analyze_python_code(source_code: str) -> dict:
#     """
#     Perform syntax validation and Ruff static analysis.

#     Ruff analysis runs only when Python syntax is valid.
#     Uploaded code is never executed.
#     """

#     is_valid, syntax_error = validate_python_syntax(source_code)
#     if not is_valid:
#         return {
#             "syntax_valid": False,
#             "syntax_error": syntax_error,
#             "ruff_findings": []
#         }

#     ruff_findings = analyze_with_ruff(source_code)
#     return {
#         "syntax_valid": True,
#         "syntax_error": None,
#         "ruff_findings": ruff_findings
#     }

def analyze_python_code(source_code: str) -> dict:
    """
    Perform syntax validation, Ruff analysis,
    and Bandit security analysis.

    Uploaded Python code is never executed.
    """
    is_valid, syntax_error = validate_python_syntax(source_code)
    if not is_valid:
        return {
            "syntax_valid": False,
            "syntax_error": syntax_error,
            "ruff_findings": [],
            "bandit_findings": []
        }

    ruff_findings = analyze_with_ruff(source_code)
    bandit_findings = analyze_with_bandit(source_code)

    return {
        "syntax_valid": True,
        "syntax_error": None,
        "ruff_findings": ruff_findings,
        "bandit_findings": bandit_findings
    }