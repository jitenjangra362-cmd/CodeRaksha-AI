
import json
from pathlib import Path

from agent.workflow import build_review_graph
from evaluation.metrics import (
    calculate_metrics,
    calculate_aggregate_metrics
)


def load_test_cases():
    """Load benchmark test cases from JSON."""

    test_cases_path = Path(__file__).parent / "test_cases.json"

    with open(test_cases_path, "r", encoding="utf-8") as file:
        return json.load(file)



def normalize_issue_type(issue):
    """Convert analyzer findings into standardized issue types."""

    source = issue.get("source", "")
    rule_code = issue.get("rule_code", "")

    text = (
        issue.get("title", "") + " " +
        issue.get("description", "")
    ).casefold()

    # Ruff
    if source == "Ruff" and rule_code == "F401":
        return "unused_import"

    # Bandit
    bandit_rules = {
        "B105": "hardcoded_password",
        "B307": "dangerous_eval",
        "B324": "weak_crypto",
        "B608": "sql_injection"
    }

    if source == "Bandit" and rule_code in bandit_rules:
        return bandit_rules[rule_code]
    if source == "Ruff" and rule_code == "I001":
        return "import_formatting"

    # Text-based normalization for LLM findings
    if "unused import" in text:
        return "unused_import"

    if "hardcoded password" in text or "hardcoded credential" in text:
        return "hardcoded_password"

    if "unused function" in text or "unused_function" in text:
        return "unused_function"

    if "sql injection" in text or "sql-injection" in text:
        return "sql_injection"

    if "eval()" in text or "dangerous eval" in text or "arbitrary code execution" in text or "eval(" in text or "use of eval" in text:
        return "dangerous_eval"

    if "weak cryptography" in text or "weak hash" in text or "md5" in text:
        return "weak_crypto"

    return "unknown"



def run_benchmark():
    """
    Run benchmark test cases through the existing
    CodeRaksha AI LangGraph workflow.
    """

    test_cases = load_test_cases()
    graph = build_review_graph()

    total_tp = 0
    total_fp = 0
    total_fn = 0
    total_correct_lines = 0

    failed_cases = 0
    failed_clean_cases = 0
    successful_cases = 0

    for test_case in test_cases:
        print(f"\nRunning: {test_case['id']} - {test_case['name']}")

        initial_state = {
            "source_code": test_case["code"],
            "syntax_valid": False,
            "syntax_error": None,
            "ruff_findings": [],
            "bandit_findings": [],
            "llm_review": None,
            "final_report": None,
            "error": None
        }

        expected_findings = test_case["expected_findings"]

        try:
            result = graph.invoke(initial_state)

        except Exception as error:
            print(f"Error: {error}")
            print("Status: FAILED")

            failed_cases += 1

            if not expected_findings:
                failed_clean_cases += 1

            continue

        if result.get("error"):
            print(f"Error: {result['error']}")
            print("Status: FAILED")

            failed_cases += 1

            if not expected_findings:
                failed_clean_cases += 1

            continue

        report = result.get("final_report")

        if report is None:
            print("No final report generated.")
            print("Status: FAILED")

            failed_cases += 1

            if not expected_findings:
                failed_clean_cases += 1

            continue

        actual_findings = [
            {
                "issue_type": normalize_issue_type(issue),
                "line_number": issue.get("line_number")
            }
            for issue in report.get("issues", [])
        ]

        print("\nDetailed finding sources:")

        for issue in report.get("issues", []):
            print(
                f"Source: {issue.get('source')} | "
                f"Rule: {issue.get('rule_code')} | "
                f"Title: {issue.get('title')} | "
                f"Description: {issue.get('description')} | "
                f"Line: {issue.get('line_number')} | "
                f"Evidence: {issue.get('evidence')}"
            )

        print("\nExpected findings:")
        for finding in expected_findings:
            print(
                f"  - {finding['issue_type']} "
                f"(Line {finding['line_number']})"
            )

            print("\nActual findings:")
            for finding in actual_findings:
                print(
                    f"  - {finding['issue_type']} "
                    f"(Line {finding['line_number']})"
                )

            print("\nDetailed finding sources:")
            for issue in report.get("issues", []):
                print(
                    f"  - Source: {issue.get('source')} | "
                    f"Rule: {issue.get('rule_code')} | "
                    f"Title: {issue.get('title')} | "
                    f"Line: {issue.get('line_number')}"
                )

        case_metrics = calculate_metrics(
            expected_findings,
            actual_findings
        )

        total_tp += case_metrics["true_positives"]
        total_fp += case_metrics["false_positives"]
        total_fn += case_metrics["false_negatives"]
        total_correct_lines += case_metrics["correct_lines"]

        successful_cases += 1

        print(f"Expected findings: {len(expected_findings)}")
        print(f"Detected findings: {len(actual_findings)}")
        print("Status: COMPLETED")

    metrics = calculate_aggregate_metrics(
        total_tp,
        total_fp,
        total_fn,
        total_correct_lines
    )

    print("\n========== BENCHMARK RESULTS ==========")

    print(f"Total test cases: {len(test_cases)}")
    print(f"Successful test cases: {successful_cases}")
    print(f"Failed test cases: {failed_cases}/{len(test_cases)}")
    print(f"Failed clean-code cases: {failed_clean_cases}")

    print("\nDetection Metrics:")

    for metric, value in metrics.items():
        if isinstance(value, float):
            print(f"{metric}: {value:.2%}")
        else:
            print(f"{metric}: {value}")

    return metrics


if __name__ == "__main__":
    run_benchmark()
