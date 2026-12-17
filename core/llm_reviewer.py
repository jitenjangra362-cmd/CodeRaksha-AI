import json
import tiktoken
from config import settings

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from core.prompt import SYSTEM_PROMPT, build_review_prompt
from core.validator import validate_review_report

def estimate_tokens(text: str) -> int:
    """Estimate tokens using the GPT-OSS tokenizer."""
    encoding = tiktoken.get_encoding("o200k_harmony")
    return len(encoding.encode(text))

def review_python_code(source_code: str, static_findings: dict):
    """
    Review Python source code using Groq.

    Combines the system prompt and static-analysis findings,
    invokes the LLM, and validates its JSON response.

    Returns:
        A validated ReviewReport object.
    """
    if not isinstance(source_code, str):
        raise TypeError("source code must be a string")

    llm = ChatGroq(
        model=settings.model_name,
        temperature=0.2,
        max_tokens=4096,
        reasoning_effort= "low",
        api_key=settings.groq_api_key.get_secret_value()
    )

    compact_static_findings = {
        "ruff": [
            {
                "code": finding.get("code"),
                "message": finding.get("message"),
                "line": finding.get("location", {}).get("row"),
                "column": finding.get("location", {}).get("column"),
                "severity": finding.get("severity")
            }
            for finding in static_findings.get("ruff", [])
        ],
        "bandit": [
            {
                "test_id": finding.get("test_id"),
                "issue_text": finding.get("issue_text"),
                "line": finding.get("line_number"),
                "severity": finding.get("issue_severity"),
                "confidence": finding.get("issue_confidence")
            }
            for finding in static_findings.get("bandit", [])
        ]
    }
    original_static_tokens = estimate_tokens(
        json.dumps(static_findings, ensure_ascii=False)
    )
    compact_static_tokens = estimate_tokens(
        json.dumps(compact_static_findings, ensure_ascii=False)
    )
    human_prompt = build_review_prompt(
        source_code, compact_static_findings
    )
    estimated_input_tokens = estimate_tokens(
        SYSTEM_PROMPT + "\n" + human_prompt
    )
    print("\n--- OPTIMIZATION RESULTS ---")
    print("Original static findings:", original_static_tokens)
    print("Compact static findings:", compact_static_tokens)
    print(
        "Tokens saved:",
        original_static_tokens - compact_static_tokens
    )
    print("Estimated complete input:", estimated_input_tokens)

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        # HumanMessage(
        #     content=build_review_prompt(source_code, static_findings)
        # )
        HumanMessage(content=human_prompt)
    ]
################
    human_prompt = build_review_prompt(source_code, static_findings)

    system_tokens = estimate_tokens(SYSTEM_PROMPT)
    source_tokens = estimate_tokens(source_code)
    static_findings_tokens = estimate_tokens(json.dumps(static_findings, ensure_ascii=False))
    human_prompt_tokens = estimate_tokens(human_prompt)

    print("\n--- STATIC ANALYSIS TOKEN BREAKDOWN ---")

    ruff_findings = static_findings.get("ruff", [])
    bandit_findings = static_findings.get("bandit", [])

    if ruff_findings:
            print("\n--- SAMPLE RUFF FINDING ---")
            print(json.dumps(
                ruff_findings[0],
                indent=2,
                ensure_ascii=False
            ))

    print("Ruff finding count:", len(ruff_findings))
    print(
        "Ruff tokens:",
        estimate_tokens(json.dumps(ruff_findings, ensure_ascii=False))
    )

    print("Bandit finding count:", len(bandit_findings))
    print(
        "Bandit tokens:",
        estimate_tokens(json.dumps(bandit_findings, ensure_ascii=False))
    )

    print(
        "Total static findings:",
        estimate_tokens(json.dumps(static_findings, ensure_ascii=False))
    )

    input_text = SYSTEM_PROMPT + "\n" + human_prompt
    estimated_tokens = estimate_tokens(input_text)

    print("\n--- TOKEN BREAKDOWN ---")
    print("System prompt:", system_tokens)
    print("Source code:", source_tokens)
    print("Static findings:", static_findings_tokens)
    print("Human prompt:", human_prompt_tokens)
    print("Estimated total input:", estimated_tokens)
    print("Configured model:", settings.model_name)
#########################
    response = llm.invoke(messages)
    # print("\n--- GROQ DEBUG ---")
    # print("Content:", repr(response.content))
    # print("Finish reason:", response.response_metadata.get("finish_reason"))
    # print("Model:", response.response_metadata.get("model_name"))
    # print("Tool calls:", response.tool_calls)
    # print("Invalid tool calls:", response.invalid_tool_calls)
    # print("--- END DEBUG ---\n")

    response_content = response.content

    if not isinstance(response_content, str):
        raise TypeError("LLM returned an unexpexted response format")

    # review_data = json.loads(response_content)
    # if review_data.get("overall_status") == "issue_found":
    #     review_data["overall_status"] = "issues_found"
    # validated_report = validate_review_report(review_data)

    review_data = json.loads(response_content)

    if not isinstance(review_data, dict):
        raise ValueError("LLM response must be a JSON object")
    if review_data.get("overall_status") == "issue_found":
        review_data["overall_status"] = "issues_found"

    summary = review_data.get("summary")

    if not isinstance(summary, str) or not summary.strip():
        issues = review_data.get("issues", [])

        if issues:
            review_data["summary"] = (
                "Code review completed. Findings are listed below."
            )
        else:
            review_data["summary"] = (
                "Code review completed. No findings were returned."
            )

    validated_report = validate_review_report(review_data)

    return validated_report