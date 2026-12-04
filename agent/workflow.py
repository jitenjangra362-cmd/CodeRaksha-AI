from typing import Any
from langgraph.graph import StateGraph, START, END

from agent.state import CodeReviewState
from core.analyzer import analyze_python_code
from core.llm_reviewer import review_python_code
from core.validator import validate_review_report

def static_analysis_node(state: CodeReviewState) -> dict[str, Any]:
    """
    Run syntax validation, Ruff, and Bandit analysis.

    This node updates the shared LangGraph state.
    """
    source_code = state["source_code"]

    try:
        analysis_results = analyze_python_code(source_code)

        if not analysis_results["syntax_valid"]:
            return{
                "syntax_valid": False,
                "syntax_error": analysis_results["syntax_error"],
                "ruff_findings": [],
                "bandit_findings": [],
                "error": None
            }
        return {
            "syntax_valid": True,
            "syntax_error": None,
            "ruff_findings": analysis_results["ruff_findings"],
            "bandit_findings": analysis_results["bandit_findings"],
            "error": None
        }
    except Exception as e:
        return {
            "error": f"Static analysis failed: {str(e)}"
        }

def llm_review_node(state: CodeReviewState) -> dict[str, any]:
    """
    Review Python source code using the Groq LLM.
    """
    if not state["syntax_valid"]:
        return {
            "llm_review": None,
            "error": "LLM review skipped because python syntax is invalid"
        }

    try:
        static_findings = {
            "ruff": state["ruff_findings"],
            "bandit": state["bandit_findings"]
        }

        report = review_python_code(
            source_code=state["source_code"],
            static_findings=static_findings
        )
        return{
            "llm_review": report.model_dump(),
            "error": None
        }

    except Exception as e:
        return{
            "error": f"LLM review failed: {str(e)}"
        }

def deduplicate_issues(issues: list[dict]) -> list[dict]:
    """
    Remove exact duplicates and known cross-source duplicates.
    Preserve static-analysis findings over matching LLM findings.
    """

    unique_issues = []
    seen = set()

    static_rules = {
        ("Ruff", "F401"): ("unused import",),
        ("Ruff", "I001"): (
            "unsorted import",
            "import formatting",
        ),
        ("Bandit", "B105"): (
            "hardcoded password",
            "hardcoded credential"
        ),
        ("Bandit", "B307"): (
        "eval",
        "arbitrary code execution"
        ),
        ("Bandit", "B608"): (
        "sql injection",
        "unsafe sql query"
        ),
        ("Bandit", "B324"): (
        "weak cryptography",
        "weak hash",
        "md5"
        )
    }

    for issue in issues:
        source = issue.get("source", "")
        title = issue.get("title", "").strip().casefold()
        description = issue.get("description", "").strip().casefold()
        line_number = issue.get("line_number")
        evidence = (issue.get("evidence") or "").strip()

        key = (source, title, line_number, description)

        if key in seen:
            continue

        is_duplicate = False

        if source == "LLM" and line_number is not None and evidence:
            llm_text = f"{title} {description}"

            for existing in unique_issues:
                rule = (
                    existing.get("source"),
                    existing.get("rule_code")
                )

                duplicate_terms = static_rules.get(rule, ())

                if (
                    existing.get("line_number") == line_number
                    and (existing.get("evidence") or "").strip() == evidence
                    and any(term in llm_text for term in duplicate_terms)
                ):
                    is_duplicate = True
                    break

        if not is_duplicate:
            seen.add(key)
            unique_issues.append(issue)

    return unique_issues

def get_ruff_severity(rule_code: str) -> str:
    severity_mapping = {
        "I001": "low",
        "F401": "low",
        "SIM115": "medium"
    }
    return severity_mapping.get(rule_code, "low")

def get_ruff_recommendation(rule_code: str) -> str:
    recommendations = {
        "I001": "Reorder imports alphabetically and organize them into the appropriate import groups.",
        "F401": "Remove the unused import or use it in the code.",
        "F841": "Remove the unused local variable or use it where required.",
        "E501": "Break the line into shorter lines to satisfy the configured line-length limit.",
    }

    return recommendations.get(
        rule_code,
        "Review the Ruff finding and apply the appropriate code-quality fix."
    )

def get_verified_evidence(source_lines: list[str],line_number: int | None) -> str | None:
    """
    Retrieve evidence directly from the uploaded source code.
    Never trust model-generated or analyzer-generated snippets.
    """
    if (
        not isinstance(line_number, int)
        or isinstance(line_number, bool)
        or line_number < 1
        or line_number > len(source_lines)
    ):
        return None

    evidence = source_lines[line_number - 1]

    return evidence if evidence.strip() else None

def final_report_node(state: CodeReviewState) -> dict[str, any]:
    """
    Combine static-analysis and LLM findings
    and validate the final review report.
    """
    if state["error"]:
        return {"final_report": None}

    if not state["syntax_valid"]:
        report_data = {
            "overall_status": "failed",
            "summary": (
                f"Python syntax validation failed: "
                f"{state['syntax_error']}"
            ),
            "issues": [],
            "total_issues": 0
        }
    else:
        try:
            llm_review = state["llm_review"]

            if llm_review is None:
                return{
                    "error": "Final report cannot be generated without an LLM review",
                    "final_report": None
                }
            combined_issues = []
            source_lines = state["source_code"].splitlines()

            for finding in state["ruff_findings"]:
                line_number = finding.get("location", {}).get("row")
                evidence = get_verified_evidence(source_lines, line_number)

                # if (isinstance(line_number, int) and 1 <= line_number <= len(source_lines)):
                #     evidence = source_lines[line_number - 1]
                
                combined_issues.append({
                    "category": "style",
                    "severity": get_ruff_severity(finding.get("code", "")),
                    "source": "Ruff",
                    "rule_code": finding.get("code"),
                    "title": finding.get("message", "Ruff finding"),
                    "description": finding.get("message", ""),
                    "line_number": (
                        finding.get("location", {}).get("row")
                    ),
                    "evidence": evidence,
                    "recommendation": get_ruff_recommendation(finding.get("code", ""))
                })
            for finding in state["bandit_findings"]:
                line_number = finding.get("line_number")
                evidence = get_verified_evidence(source_lines, line_number)
                combined_issues.append({
                    "category": "security",
                    "severity": finding.get(
                        "issue_severity", "MEDIUM"
                    ).lower(),
                    "source": "Bandit",
                    "rule_code": finding.get("test_id"),
                    #"title": finding.get("test_name", "Security finding"),
                    "title": finding.get("issue_text", "Security finding"),
                    "description": finding.get("issue_text", ""),
                    "line_number": line_number,
                    "evidence": evidence,
                    "recommendation": finding.get("more_info", "Review the Bandit security finding and apply the recommended fix.")
                })
            #combined_issues.extend(llm_review.get("issues", []))
            llm_issues = []
            for issue in llm_review.get("issues", []):
                verified_issue = issue.copy()
                line_number = verified_issue.get("line_number")

                if (
                    not isinstance(line_number, int)
                    or isinstance(line_number, bool)
                    or line_number < 1
                    or line_number > len(source_lines)
                ):
                    verified_issue["line_number"] = None

                verified_issue["evidence"] = get_verified_evidence(source_lines, verified_issue.get("line_number"))
                llm_issues.append(verified_issue)

            combined_issues.extend(llm_issues)
            combined_issues = deduplicate_issues(combined_issues)

            report_data = {
                "overall_status": ("issues_found" if combined_issues else "passed"),
                "summary": llm_review.get("summary", "Code review completed."),
                "issues": combined_issues,
                "total_issues": len(combined_issues)
            }
        except Exception as e:
            return {
                "error": f"Final report generation failed: {str(e)}",
                "final_report": None
            }
    try:
        validated_report = validate_review_report(report_data)

        return {
            "final_report": validated_report.model_dump(),
            "error": None
        }
    except Exception as e:
        return{
            "error": f"Final report validation failed: {str(e)}",
            "final_report": None
        }

#GRAPH
def build_review_graph():
    """
    Build and compile the CodeRaksha AI LangGraph workflow.
    """
    graph = StateGraph(CodeReviewState)

    graph.add_node("static_analysis", static_analysis_node)
    graph.add_node("llm_review", llm_review_node)
    graph.add_node("final_report", final_report_node)

    graph.add_edge(START, "static_analysis")

    graph.add_conditional_edges(
        "static_analysis",
        route_after_static_analysis,
        {
            "llm_review": "llm_review",
            "final_report": "final_report",
            "end": END
        }
    )

    graph.add_edge("llm_review", "final_report")
    graph.add_edge("final_report", END)

    return graph.compile()

def route_after_static_analysis(state: CodeReviewState) -> str:
    """Decide the next node after static analysis"""

    if state["error"]:
        return "end"

    if not state["syntax_valid"]:
        return "final_report"

    return "llm_review"