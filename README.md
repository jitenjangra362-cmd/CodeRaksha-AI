# CodeRaksha AI

**AI-Powered Python Code Review and Quality Analysis Platform**

CodeRaksha AI analyzes Python source code to help identify potential
security vulnerabilities, code-quality problems, and other review
findings. It combines static-analysis tools with an LLM-powered review
workflow and presents the results through a Streamlit dashboard.

> **Safety note:** Uploaded or pasted Python source code is analyzed as
> text. The application does not execute the submitted source code.

## Features

-   Upload a `.py` file or paste Python source code.
-   Validate Python syntax.
-   Run static code analysis using Ruff.
-   Run security analysis using Bandit.
-   Perform AI-powered code review using a Groq-hosted language model.
-   Validate structured review output with Pydantic.
-   Orchestrate the review process with LangGraph.
-   Aggregate and deduplicate findings.
-   Display severity, evidence, recommendations, and highlighted
    source-code context.
-   Evaluate performance against a predefined benchmark dataset.
-   Trace supported LLM and workflow operations with LangSmith.

## Technology Stack

  -----------------------------------------------------------------------
  Area                                Technology
  ----------------------------------- -----------------------------------
  Programming language                Python

  User interface                      Streamlit

  Workflow orchestration              LangGraph

  LLM integration                     LangChain Groq

  Language model                      Groq-supported model configured
                                      through `MODEL_NAME`

  Static code analysis                Ruff

  Security analysis                   Bandit

  Output validation                   Pydantic

  Observability                       LangSmith

  Code highlighting                   Pygments

  Testing                             Pytest
  -----------------------------------------------------------------------

## Application Sections

### Code Review

The Code Review section accepts a Python file or pasted source code. The
workflow validates syntax, runs Ruff and Bandit, performs an LLM review,
validates and aggregates findings, and displays the review summary and
issue details.

### Evaluation

The Evaluation section runs the predefined test cases in
`evaluation/test_cases.json`. It compares detected findings with
expected findings and reports:

-   **Precision:** proportion of detected findings that were correct.
-   **Recall:** proportion of expected findings that were detected.
-   **F1 score:** harmonic mean of precision and recall.
-   **Line accuracy:** proportion of matched findings reported on the
    expected line.

Benchmark results describe performance on this predefined dataset; they
do not guarantee the same accuracy on arbitrary external projects.

## Project Structure

``` text
CodeRaksha-AI/
├── app.py
├── config.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── DEVELOPMENT_LOG.md
├── core/
│   ├── analyzer.py
│   ├── llm_reviewer.py
│   ├── prompt.py
│   ├── schemas.py
│   └── validator.py
├── agent/
│   ├── __init__.py
│   ├── state.py
│   └── workflow.py
├── tools/
│   ├── __init__.py
│   ├── ruff_tool.py
│   └── bandit_tool.py
├── evaluation/
│   ├── test_cases.json
│   ├── benchmark.py
│   └── metrics.py
├── utils/
│   └── __init__.py
└── tests/
```

## Getting Started

### Prerequisites

-   Python installed.
-   A Groq API key.
-   A LangSmith API key if tracing is required.
-   Git, if cloning the repository.

### 1. Clone the repository

``` bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd CodeRaksha-AI
```

Replace the placeholder with your actual GitHub repository URL.

### 2. Create and activate a virtual environment

**Windows PowerShell:**

``` powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

``` bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

``` bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a
template:

``` env
GROQ_API_KEY=your_groq_api_key

LANGSMITH_API_KEY=your_langsmith_api_key
LANGSMITH_TRACING=true
LANGSMITH_PROJECT=CodeRaksha-AI

MODEL_NAME=your_supported_groq_model
```

Set `MODEL_NAME` to a model supported by your Groq account. Keep real
API keys in `.env`; never commit `.env` to GitHub.

### 5. Run the application

``` bash
streamlit run app.py
```

Open the local URL printed by Streamlit in your terminal.

## Running Tests

Run the test suite from the project root:

``` bash
pytest -v
```

## LangSmith Tracing

CodeRaksha AI uses LangSmith to trace supported LangChain and LangGraph
operations. Configure `LANGSMITH_API_KEY`, `LANGSMITH_TRACING`, and
`LANGSMITH_PROJECT` to view traces in your LangSmith workspace.

Do not expose API keys in screenshots, logs, or source control.

## Deployment

The application can be deployed using [Streamlit Community
Cloud](https://share.streamlit.io/).

1.  Push the project to a GitHub repository.
2.  Connect the repository in Streamlit Community Cloud.
3.  Select `app.py` as the application entry point.
4.  Add the required environment variables in the app's Secrets
    settings, using the same names as `.env.example`.
5.  Deploy the application.
6.  Test both Code Review and Evaluation on the deployed URL.

Ensure `requirements.txt` is committed and `.env` is excluded from
source control. Check deployment logs if dependency installation or
application startup fails.

## Security and Limitations

-   Submitted Python source code is analyzed as text and is not executed
    by the application.
-   Static-analysis tools and LLMs can produce false positives or miss
    issues. Review findings before acting on them.
-   Benchmark metrics apply to the included predefined test cases only.
-   LLM-powered review requires a valid Groq API key.
-   API usage, rate limits, and model availability depend on the
    configured Groq account and model.
-   The current application does not provide user login, account
    management, or persistent per-user review history.

## Future Enhancements

-   Export review results as downloadable reports.
-   Save review history.
-   Add authentication if multi-user access is required.
-   Expand benchmark coverage.
-   Support additional languages and analysis tools.

## License

No license has been specified. Add a license file before distributing
the project for reuse.
