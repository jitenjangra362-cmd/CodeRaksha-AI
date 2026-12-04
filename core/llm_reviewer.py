import json
from config import settings

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from core.prompt import SYSTEM_PROMPT, build_review_prompt
from core.validator import validate_review_report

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

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(
            content=build_review_prompt(source_code, static_findings)
        )
    ]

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