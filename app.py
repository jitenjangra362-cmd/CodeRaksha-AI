import streamlit as st
import streamlit.components.v1 as components
from supabase import create_client
from pygments import highlight
from pygments.lexers import PythonLexer
from pygments.formatters import HtmlFormatter

from config import settings
from agent.workflow import build_review_graph
from evaluation.benchmark import run_benchmark, load_test_cases


def display_issue_code(source_code, line_number, context=2):
    """Display source code around a finding; uploaded code is never executed."""
    if (
        not isinstance(line_number, int)
        or isinstance(line_number, bool)
        or line_number < 1
    ):
        st.info("Source line is unavailable.")
        return

    lines = source_code.splitlines()
    if line_number > len(lines):
        st.info("Reported line number is outside the source file.")
        return

    start = max(0, line_number - 1 - context)
    end = min(len(lines), line_number + context)
    snippet = "\n".join(lines[start:end])

    formatter = HtmlFormatter(
        style="monokai",
        linenos="inline",
        linenostart=start + 1,
        hl_lines=[line_number - start],
        cssclass="highlight",
    )
    highlighted_code = highlight(snippet, PythonLexer(), formatter)

    custom_css = f"""
    <style>
    {formatter.get_style_defs('.highlight')}
    .highlight {{
        background-color: #272822;
        color: #f8f8f2;
        overflow-x: auto;
        padding: 12px;
        border-radius: 8px;
    }}
    .highlight pre {{ margin: 0; }}
    .highlight .hll {{
        background-color: #5b4b18;
        display: block;
    }}
    .highlight .linenos {{
        display: inline-block;
        min-width: 2.5em;
        padding-right: 1em;
        color: #9ca3af;
        user-select: none;
    }}
    </style>
    """

    st.caption(f"Source code around line {line_number}")
    components.html(
        custom_css + highlighted_code,
        height=max(150, (end - start) * 30 + 40),
        scrolling=True,
    )


def get_supabase_client():
    """Create a server-side Supabase client for database operations only."""
    if not settings.supabase_url or not settings.supabase_service_role_key:
        return None

    if "supabase_client" not in st.session_state:
        st.session_state.supabase_client = create_client(
            settings.supabase_url,
            settings.supabase_service_role_key.get_secret_value(),
        )
    return st.session_state.supabase_client


def require_google_login():
    """Authenticate users with Google through Streamlit's native OIDC flow."""
    if not st.user.is_logged_in:
        st.title("🛡️ CodeRaksha AI")
        st.subheader("Sign in to access your code reviews")
        st.write("Use your Google account to continue.")
        if st.button("Continue with Google", type="primary"):
            st.login()
        st.stop()

    # Google OIDC subject is the stable user identifier. Do not use email
    # as the database key because users can change their email address.
    google_user_id = st.user.get("sub")
    if not google_user_id:
        st.error("Google did not return a user identifier. Please sign in again.")
        st.logout()
        st.stop()

    return str(google_user_id), st.user.get("email", "")


def save_review(client, user_id, user_email, filename, source_code, report):
    """Save a review under the authenticated user's ID."""
    payload = {
        "user_id": user_id,
        "user_email": user_email,
        "filename": filename,
        "source_code": source_code,
        "report": report,
    }
    client.table("review_history").insert(payload).execute()


def render_review_history(client, user_id):
    st.header("Review History")
    st.caption(
        "Only your own saved reviews are shown. Source code and reports "
        "are stored in your Supabase account."
    )

    try:
        response = (
            client.table("review_history")
            .select("id, filename, report, source_code, created_at")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(50)
            .execute()
        )
        reviews = response.data or []
    except Exception:
        st.error(
            "Could not load review history. Check that the review_history "
            "table and its Row Level Security policies have been created."
        )
        return

    if not reviews:
        st.info("You have no saved reviews yet. Analyze some Python code first.")
        return

    st.write(f"Showing your latest {len(reviews)} review(s).")
    for review in reviews:
        report = review.get("report") or {}
        created_at = review.get("created_at", "Date unavailable")
        filename = review.get("filename") or "Python code"
        status = str(report.get("overall_status", "unknown")).replace(
            "_", " "
        ).title()
        issue_count = report.get("total_issues", 0)

        with st.expander(
            f"{filename} · {created_at} · {status} · {issue_count} issue(s)"
        ):
            st.write(report.get("summary", "No summary available."))
            st.subheader("Saved source code")
            st.code(review.get("source_code") or "", language="python")
            st.subheader("Saved findings")
            issues = report.get("issues") or []
            if issues:
                for index, issue in enumerate(issues, start=1):
                    st.markdown(
                        f"**{index}. {issue.get('title', 'Finding')}** "
                        f"({issue.get('severity', 'unknown')})"
                    )
                    st.write(issue.get("description", ""))
                    st.write(
                        "Line:",
                        issue.get("line_number")
                        if issue.get("line_number") is not None
                        else "Unavailable",
                    )
                    st.write(
                        "Recommendation:",
                        issue.get("recommendation", "Not provided"),
                    )
            else:
                st.success("No issues were reported in this review.")


def render_code_review(client, user_id, user_email):
    st.divider()
    st.header("Submit Python Code")

    files_to_analyze = []

    input_method = st.radio(
        "Choose your input method:",
        ["Upload Python File", "Paste Python Code"],
        horizontal=True,
    )

    if input_method == "Upload Python File":
        uploaded_files = st.file_uploader(
            "Upload Python files (maximum 1 MB per file)",
            type=["py"],
            accept_multiple_files=True,
        )

        if uploaded_files:
            for uploaded_file in uploaded_files:
                if uploaded_file.size > 1_000_000:
                    st.error(f"{uploaded_file.name} exceeds the 1 MB limit.")
                    return

                try:
                    source_code = uploaded_file.getvalue().decode("utf-8")
                except UnicodeDecodeError:
                    st.error(f"{uploaded_file.name} must use UTF-8 encoding.")
                    return

                files_to_analyze.append({
                    "filename": uploaded_file.name,
                    "source_code": source_code,
                })

            st.success(
                f"{len(files_to_analyze)} Python file(s) uploaded successfully."
            )

            for file_data in files_to_analyze:
                with st.expander(file_data["filename"]):
                    st.code(file_data["source_code"], language="python")

    else:
        source_code = st.text_area(
            "Paste your Python source code:",
            height=300,
            placeholder="Write or paste your Python code here...",
        )

        if source_code.strip():
            files_to_analyze.append({
                "filename": "Pasted code",
                "source_code": source_code,
            })

    st.divider()

    if st.button("Analyze Code", type="primary"):
        if not files_to_analyze:
            st.warning("Please upload or enter Python code first.")
            return

        for file_data in files_to_analyze:
            if not file_data["source_code"].strip():
                st.warning(
                    f"{file_data['filename']} contains empty Python code."
                )
                return

            if len(file_data["source_code"].encode("utf-8")) > 1_000_000:
                st.error(f"{file_data['filename']} exceeds the 1 MB limit.")
                return

        with st.spinner("Analyzing your Python file(s)..."):
            try:
                graph = build_review_graph()
                analysis_results = []

                for file_data in files_to_analyze:
                    initial_state = {
                        "source_code": file_data["source_code"],
                        "syntax_valid": False,
                        "syntax_error": None,
                        "ruff_findings": [],
                        "bandit_findings": [],
                        "llm_review": None,
                        "final_report": None,
                        "error": None,
                    }

                    result = graph.invoke(initial_state)

                    if result.get("error"):
                        st.error(
                            f"Analysis failed for {file_data['filename']}."
                        )
                        st.caption(
                            "Check the application logs for technical details."
                        )
                        return

                    if result.get("final_report") is None:
                        st.error(
                            f"Unable to generate a report for "
                            f"{file_data['filename']}."
                        )
                        return

                    analysis_results.append({
                        "filename": file_data["filename"],
                        "source_code": file_data["source_code"],
                        "result": result,
                    })

                st.success(
                    f"Analysis completed for {len(analysis_results)} file(s)!"
                )

                for analysis in analysis_results:
                    source_filename = analysis["filename"]
                    source_code = analysis["source_code"]
                    result = analysis["result"]
                    report = result["final_report"]

                    st.divider()
                    st.header(f"Code Review: {source_filename}")

                    try:
                        save_review(
                            client,
                            user_id,
                            user_email,
                            source_filename,
                            source_code,
                            report,
                        )
                        st.caption(
                            f"Review for {source_filename} saved to your history."
                        )
                    except Exception:
                        st.warning(
                            f"Analysis completed for {source_filename}, "
                            "but its review could not be saved to history."
                        )

                    st.subheader("Code Review Summary")

                    llm_findings = result.get("llm_review") or {}
                    llm_issue_count = len(llm_findings.get("issues", []))

                    col1, col2, col3, col4, col5 = st.columns(5)
                    col1.metric(
                        "Overall Status",
                        report["overall_status"].replace("_", " ").title(),
                    )
                    col2.metric("Total Issues", report["total_issues"])
                    col3.metric("Ruff Findings", len(result["ruff_findings"]))
                    col4.metric(
                        "Bandit Findings", len(result["bandit_findings"])
                    )
                    col5.metric("LLM Findings", llm_issue_count)

                    st.write(report["summary"])

                    st.subheader("Syntax validation")
                    if result["syntax_valid"]:
                        st.success("Python syntax is valid.")
                    else:
                        st.error(
                            result.get("syntax_error")
                            or "Python syntax validation failed"
                        )

                    st.header("Security Overview")
                    severity_counts = {
                        "critical": 0,
                        "high": 0,
                        "medium": 0,
                        "low": 0,
                    }

                    for issue in report["issues"]:
                        severity = issue["severity"].lower()
                        if severity in severity_counts:
                            severity_counts[severity] += 1

                    col1, col2, col3, col4 = st.columns(4)
                    col1.metric("🔴 Critical", severity_counts["critical"])
                    col2.metric("🟠 High", severity_counts["high"])
                    col3.metric("🟡 Medium", severity_counts["medium"])
                    col4.metric("🟢 Low", severity_counts["low"])

                    st.header("Detected Issues")

                    if report["issues"]:

                        severity_order = {
                            "critical": 4,
                            "high": 3,
                            "medium": 2,
                            "low": 1
                        }
                        sorted_issues = sorted(
                            report["issues"],
                            key=lambda issue: severity_order.get(str(issue.get("severity", "")).lower(),0),
                            reverse=True)
                    
                        security_issues = [
                            issue
                            for issue in sorted_issues
                            if issue["source"] == "Bandit"
                        ]
                        quality_issues = [
                            issue
                            for issue in sorted_issues
                            if issue["source"] in ["Ruff", "LLM"]
                        ]

                        st.subheader("Security Findings")
                        if security_issues:
                            for index, issue in enumerate(security_issues, 1):
                                severity_icons = {
                                    "critical": "🔴",
                                    "high": "🟠",
                                    "medium": "🟡",
                                    "low": "🟢",
                                }
                                severity = issue["severity"].lower()
                                icon = severity_icons.get(severity, "⚪")
                                with st.expander(
                                    f"{index}. {icon} {issue['title']} "
                                    f"({issue['severity'].upper()})"
                                ):
                                    st.write(
                                        "**Description:**", issue["description"]
                                    )
                                    st.write(
                                        "**Line Number:**", issue["line_number"]
                                    )
                                    st.write("**Evidence:**", issue["evidence"])
                                    display_issue_code(
                                        source_code, issue["line_number"]
                                    )
                                    st.write(
                                        "**Recommendation:**",
                                        issue["recommendation"],
                                    )
                        else:
                            st.success("No security issue detected!")

                        st.divider()
                        st.subheader("Code Quality & AI Findings")
                        if quality_issues:
                            for index, issue in enumerate(quality_issues, 1):
                                severity_icons = {
                                    "critical": "🔴",
                                    "high": "🟠",
                                    "medium": "🟡",
                                    "low": "🟢",
                                }
                                severity = issue["severity"].lower()
                                icon = severity_icons.get(severity, "⚪")
                                with st.expander(
                                    f"{index}. {icon} {issue['title']} "
                                    f"({issue['severity'].upper()})"
                                ):
                                    st.write("**Category:**", issue["category"])
                                    st.write("**Source:**", issue["source"])
                                    st.write(
                                        "**Description:**", issue["description"]
                                    )
                                    st.write(
                                        "**Line Number:**", issue["line_number"]
                                    )
                                    st.write("**Evidence:**", issue["evidence"])
                                    display_issue_code(
                                        source_code, issue["line_number"]
                                    )
                                    st.write(
                                        "**Recommendation:**",
                                        issue["recommendation"],
                                    )
                        else:
                            st.success(
                                "No code quality or AI findings detected."
                            )
                    else:
                        st.success("No issues detected!")

            except Exception as e:
                st.error("Code analysis failed.")
                st.exception(e)
                st.caption(
                    "Check the application logs and LangSmith trace for details."
                )


def render_evaluation():
    st.header("Evaluation Benchmark")
    st.write(
        "Evaluate CodeRaksha AI using the predefined "
        "Python code-review test cases."
    )

    if st.button("Run Evaluation Benchmark"):
        with st.spinner("Running benchmark test cases..."):
            try:
                metrics = run_benchmark()
                test_cases = load_test_cases()

                st.success("Benchmark execution completed!")
                st.subheader("Benchmark Overview")
                st.metric("Total Test Cases", len(test_cases))
                st.subheader("Detection Metrics")

                col1, col2, col3 = st.columns(3)
                col1.metric(
                    "Precision",
                    f"{metrics['precision']:.2%}"
                    if metrics["precision"] is not None
                    else "N/A",
                )
                col2.metric(
                    "Recall",
                    f"{metrics['recall']:.2%}"
                    if metrics["recall"] is not None
                    else "N/A",
                )
                col3.metric(
                    "F1 Score",
                    f"{metrics['f1_score']:.2%}"
                    if metrics["f1_score"] is not None
                    else "N/A",
                )

                col1, col2, col3 = st.columns(3)
                col1.metric(
                    "Line Accuracy",
                    f"{metrics['line_accuracy']:.2%}"
                    if metrics["line_accuracy"] is not None
                    else "N/A",
                )
                col2.metric("True Positives", metrics["true_positives"])
                col3.metric("False Positives", metrics["false_positives"])

                col1, col2 = st.columns(2)
                col1.metric("False Negatives", metrics["false_negatives"])

            except Exception:
                st.error("Benchmark execution failed.")
                st.caption(
                    "Check the application logs for technical details."
                )


# Page configuration must be the first Streamlit command.
st.set_page_config(
    page_title="CodeRaksha AI",
    page_icon="🛡️",
    layout="wide",
)

# Streamlit Google OIDC authenticates the user. Supabase is used only as the
# server-side PostgreSQL/API store for review history.
user_id, user_email = require_google_login()
client = get_supabase_client()
if client is None:
    st.error(
        "Supabase database configuration is missing. Set SUPABASE_URL and "
        "SUPABASE_SERVICE_ROLE_KEY in your local .env or deployment secrets."
    )
    st.stop()

with st.sidebar:
    st.write("**Signed in with Google**")
    st.caption(user_email or "Google user")
    if st.button("Log out", use_container_width=True):
        st.logout()

st.title("🛡️ CodeRaksha AI")
st.subheader("AI-Powered Python Code Review Platform")
st.write(
    "Analyze Python code for bugs, security vulnerabilities, performance "
    "issues, maintainability problems, and coding style violations using "
    "AI and static analysis."
)

code_review_tab, evaluation_tab, history_tab = st.tabs(
    ["📝 Code Review", "📊 Evaluation", "🕘 Review History"]
)

with code_review_tab:
    render_code_review(client, user_id, user_email)

with evaluation_tab:
    render_evaluation()

with history_tab:
    render_review_history(client, user_id)
