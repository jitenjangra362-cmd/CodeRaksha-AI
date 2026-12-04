# CodeRaksha AI

**AI-Powered Python Code Review and Quality Analysis Platform**

CodeRaksha AI analyzes Python source code to help identify potential security vulnerabilities, code-quality problems, and other review findings. It combines static-analysis tools with an LLM-powered review workflow and presents the results through a Streamlit dashboard.

> **Safety note:** Uploaded or pasted Python source code is analyzed as text. The application does not execute the submitted source code.

## Features

- Google sign-in using Streamlit OpenID Connect.
- Upload a `.py` file or paste Python source code.
- Validate Python syntax.
- Run static code analysis using Ruff and security analysis using Bandit.
- Perform AI-powered code review using a Groq-hosted language model.
- Orchestrate the review process with LangGraph.
- Validate structured review output with Pydantic.
- Aggregate and deduplicate findings.
- Display severity, evidence, recommendations, and highlighted source-code context.
- Save completed reviews and source code to Supabase PostgreSQL.
- View review history associated with the signed-in Google account.
- Evaluate performance against a predefined benchmark dataset.
- Trace supported LLM and workflow operations with LangSmith.

## Technology Stack

| Area | Technology |
|---|---|
| Programming language | Python |
| User interface | Streamlit |
| Authentication | Streamlit OpenID Connect with Google |
| Database | Supabase PostgreSQL |
| Workflow orchestration | LangGraph |
| LLM integration | LangChain Groq |
| Language model | Groq-supported model configured through `MODEL_NAME` |
| Static code analysis | Ruff |
| Security analysis | Bandit |
| Output validation | Pydantic |
| Observability | LangSmith |
| Code highlighting | Pygments |
| Testing | Pytest |

## Application Sections

### Google Sign-In

Users authenticate with their Google account. The application uses the authenticated identity to associate saved reviews with the corresponding user.

### Code Review

The Code Review section accepts a Python file or pasted source code. The workflow validates syntax, runs Ruff and Bandit, performs an LLM review, validates and aggregates findings, and displays the review summary and issue details.

### Evaluation

The Evaluation section runs predefined test cases in `evaluation/test_cases.json`. It compares detected findings with expected findings and reports:

- **Precision:** proportion of detected findings that were correct.
- **Recall:** proportion of expected findings that were detected.
- **F1 score:** harmonic mean of precision and recall.
- **Line accuracy:** proportion of matched findings reported on the expected line.

Benchmark results describe performance on this predefined dataset; they do not guarantee the same accuracy on arbitrary external projects.

### Review History

Completed reviews are stored in Supabase PostgreSQL with the signed-in user's identity, source filename, submitted source code, report, and creation timestamp. The application filters history by the authenticated user so each user sees their own saved reviews.

**Security note:** The current server-side database integration uses a Supabase secret/service-role key, which bypasses Supabase Row Level Security (RLS). User separation currently depends on application-side filtering. Before unrestricted public use, enforce user isolation at the database layer or replace the service-role access pattern with a properly verified per-user access design. Never expose the service-role key to browser-side code or commit it to source control.

## Project Structure

The following is the intended project layout. Keep the actual filenames in the repository aligned with the entry point selected during deployment.

```text
CodeRaksha-AI/
├── app.py                  # Streamlit application entry point
├── config.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── .streamlit/
│   ├── config.toml
│   └── secrets.toml         # Local only; do not commit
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

If the working Streamlit file is currently named `app3.py`, either rename it to `app.py` before committing and use `app.py` as the Streamlit Cloud entry point, or select `app3.py` as the entry point in Streamlit Cloud. The filename and deployment setting must match.

## Getting Started

### Prerequisites

- Python installed.
- A Groq API key.
- A Google account for sign-in.
- A Supabase project with the review-history table and required database configuration.
- A LangSmith API key if tracing is required.
- Git, if cloning the repository.

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd CodeRaksha-AI
```

Replace the placeholder with your actual GitHub repository URL.

### 2. Create and activate a virtual environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

Ensure the installed Streamlit version supports authentication. If needed:

```bash
pip install "streamlit[auth]"
```

### 4. Configure local secrets

Create `.streamlit/secrets.toml` locally and provide the actual values expected by the current application and `config.py`.

A typical Streamlit authentication section is:

```toml
[auth]
redirect_uri = "http://localhost:8501/oauth2callback"
cookie_secret = "REPLACE_WITH_A_LONG_RANDOM_SECRET"
client_id = "YOUR_GOOGLE_OAUTH_CLIENT_ID"
client_secret = "YOUR_GOOGLE_OAUTH_CLIENT_SECRET"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

The Supabase URL, Supabase secret/service-role key, Groq API key, and LangSmith API key must also be configured using the exact names read by the project's configuration code. Do not put real credentials in this README, `.env.example`, or any tracked file.

For local development, the project may also use a root `.env` file for Groq and LangSmith settings if `config.py` loads it. Keep `.env` out of Git.

### 5. Configure Google OAuth

1. Create a Google OAuth web client in Google Cloud Console.
2. Configure the Google identity provider and consent screen.
3. Add the local callback URL to the Google OAuth client's authorized redirect URIs: `http://localhost:8501/oauth2callback`.
4. Configure the matching redirect URI for the deployed Streamlit application.
5. Keep the Google client secret private.

### 6. Run the application

Use the filename of the working Streamlit application:

```bash
streamlit run app.py
```

If the working file is named `app3.py`, run `streamlit run app3.py` instead. Open the local URL printed by Streamlit.

## Running Tests

Run the test suite from the project root:

```bash
pytest -v
```

## LangSmith Tracing

CodeRaksha AI uses LangSmith to trace supported LangChain and LangGraph operations. Configure `LANGSMITH_API_KEY`, `LANGSMITH_TRACING`, and `LANGSMITH_PROJECT` to view traces in your LangSmith workspace. Do not expose API keys in screenshots, logs, or source control.

## Deployment — Streamlit Community Cloud

The application can be deployed using [Streamlit Community Cloud](https://share.streamlit.io/).

1. Push the project to a GitHub repository.
2. Connect the repository in Streamlit Community Cloud.
3. Select the actual Streamlit entry point (`app.py` or `app3.py`).
4. Add the required Google OAuth, Supabase, Groq, and optional LangSmith values in the app's **Secrets** settings.
5. Configure the deployed OAuth callback/redirect URL in Google Cloud and Streamlit authentication settings.
6. Deploy the application.
7. Test Google sign-in, code analysis, review saving, review-history isolation, and Evaluation on the deployed URL.

Do not commit `.env`, `.streamlit/secrets.toml`, Google OAuth client secrets, or Supabase secret/service-role keys. Ensure `requirements.txt` is committed. Check Streamlit deployment logs if dependency installation or application startup fails.

## Security and Limitations

- Submitted Python source code is analyzed as text and is not executed by the application.
- Static-analysis tools and LLMs can produce false positives or miss issues. Review findings before acting on them.
- Benchmark metrics apply to the included predefined test cases only.
- LLM-powered review requires a valid Groq API key.
- API usage, rate limits, and model availability depend on the configured Groq account and model.
- Google OAuth redirect URLs must be configured for both local and deployed environments.
- Review history contains submitted source code and generated reports. Users should only submit code they are permitted to store.
- The current service-role database access pattern bypasses RLS. Application-side user filtering has been tested, but database-enforced per-user authorization should be implemented before unrestricted public deployment.
- Free-tier service limits, sleeping/pausing policies, model quotas, and provider availability may affect demonstrations and uptime.

## Future Enhancements

- Enforce database-level per-user authorization without exposing a service-role credential to ordinary application operations.
- Export review results as downloadable reports.
- Expand benchmark coverage and evaluate against a broader set of real-world code samples.
- Add richer review-history search and filtering.
- Support additional languages and analysis tools.

## License

No license has been specified. Add a license file before distributing the project for reuse.
