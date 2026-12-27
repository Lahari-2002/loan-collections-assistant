# Loan Collections Assistant

A secure, AI-powered loan collections chatbot demo built using synthetic banking data. The application contains 20 customers, 25 loans and 60 payment records across Hyderabad and Mumbai.

**This is an independent portfolio project. It contains no TCS code, customer data or credentials.**

## Key Features

- **Conversational assistant:** Ask natural-language questions about collections, loans and payments.
- **AI agent:** LangGraph ReAct agent with fixed LangChain tools when an OpenAI API key is configured.
- **Deterministic fallback:** Supports predefined queries without requiring an LLM API key.
- **Backend:** FastAPI REST API with a Streamlit frontend.
- **Database:** SQLite with parameterized queries.
- **Authentication:** PBKDF2 password hashing and server-side session tokens.
- **Login protection:** Configurable failed-login limits and temporary lockout.
- **Role-based access control:** Admin, bank user and customer roles.
- **Data isolation:** Branch-level and customer-level restrictions enforced in repository queries.
- **Read-only analytics:** No arbitrary SQL execution or database mutation through chat.
- **Observability:** Rotating logs, execution modes, latency and token/fallback metrics.
- **Testing:** 30 passing automated tests.

## Application Screenshots

### Login Page
![Login Page](screenshots/login.png)

### Collections Analytics
![Collections Analytics](screenshots/collection_analytics.png)

### Customer Payment Details
![Customer Details](screenshots/customer_details.png)

### Branch-Level Access Control
![Branch Limitations](screenshots/branch_limitations.png)

### Customer-Level Access Control
![Customer Limitations](screenshots/customer_limitations.png)

### Input Validation and Security
![Validations](screenshots/validations.png)

## Architecture

```text
                 Streamlit Frontend
                         |
                         v
                    FastAPI Backend
                         |
              Authentication Layer
                         |
               Chat Controller
                         |
                  LangGraph Agent
                         |
                  Fixed Tools
                         |
               Service / Repository
                         |
                  SQLite Database
                         |
                 Query Results
                         |
                Assistant Response
```

The LLM interprets user questions and selects from predefined tools. Financial calculations are performed by parameterized SQL queries, not invented or calculated by the language model.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | Streamlit |
| Backend | FastAPI |
| Language | Python |
| Database | SQLite |
| AI orchestration | LangGraph |
| LLM integration | OpenAI API |
| Tool integration | LangChain |
| Authentication | PBKDF2, SHA-256 session-token hashing |
| Validation | Pydantic |
| Testing | Pytest |

## Run Locally on Windows

### 1. Create a virtual environment

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

### 3. Configure environment variables

```powershell
Copy-Item .env.example .env
```

Optionally configure your OpenAI API key in `.env` to enable ReAct mode.

### 4. Start FastAPI

```powershell
uvicorn app.main:app --reload
```

### 5. Start Streamlit

Open a second terminal, activate the same virtual environment and run:

```powershell
streamlit run streamlit_app.py
```

Open the application:

- Streamlit: http://localhost:8501
- FastAPI documentation: http://127.0.0.1:8000/docs

The database is initialized during API startup.

## Demo Credentials

| User ID | Password | Role | Access |
|---|---|---|---|
| admin | Admin@123 | Admin | Both branches |
| hyd_user | Hyd@123 | Bank user | Hyderabad |
| mum_user | Mum@123 | Bank user | Mumbai |
| customer_1 | Cust@123 | Customer | CUST001 |
| customer_11 | Cust@123 | Customer | CUST011 |

These credentials are for local demonstration only.

## Example Questions

- Show monthly collections for December 2026.
- Compare collections for November and December 2026.
- How much does CUST001 still owe in November 2026?
- Show payment details of customer CUST001.
- Show loan details of customer CUST001.
- Delete payment PAY0001.

The assistant refuses database modification requests.

## Collection Calculation

Monthly collections are calculated as:

`SUM(paid_amount)` grouped by the month of `paid_date`.

This measures money actually received, rather than scheduled payment amounts.

Partial payments contribute only the amount received.

Outstanding balances are calculated separately using due amounts minus paid amounts for payment records whose due dates fall in the selected month. This is a monthly payment balance, not the total outstanding loan principal.

## Security

- Authenticated identity and role come from the server-side session.
- Customer users are restricted to their own customer records.
- Bank users are restricted to their assigned branch.
- Admin users can access both branches.
- SQL queries use parameters.
- Analytics connections use SQLite read-only mode.
- No arbitrary user-provided SQL is executed.
- Chat-based database mutations are refused.
- Login attempts are temporarily locked after the configured failure threshold.
- Passwords and bearer tokens are not written to application logs.

## Observability

The application includes rotating logs and in-process metrics for request and agent latency, execution modes, fallbacks and token usage when provider metadata is available.

For production deployments, distributed tracing, centralized monitoring, alerting and durable audit logging would be additional requirements.

## Run Tests

```powershell
pytest -q
```

**Current test result: 30 passed.**

## Production Considerations

This is a learning and portfolio demonstration, not production banking software.

A production deployment would require additional controls, including enterprise identity management, MFA, stronger deployment secrets management, TLS, database-level permissions, encryption, PII protection, durable audit logging, distributed rate limiting, monitoring, model evaluation and resilience controls.

## Author

Developed as an independent AI and backend engineering portfolio project.

## Acceptance Evaluation

Run the reproducible 10-question evaluation from the repository root:

```powershell
python evaluation/run_evaluation.py
```

The script independently calculates expected results from the synthetic seed data, runs the chatbot against a temporary database, and writes the actual responses and pass/fail score to `evaluation/results.md`. It does not alter the normal local database. See [the evaluation guide](evaluation/README.md) for methodology and scope.

**Evaluation scope:** the script deliberately tests deterministic fallback mode and does not claim to measure OpenAI / GPT-4o mini tool-calling performance. LLM-mode results must be run and recorded separately with a valid API key.
