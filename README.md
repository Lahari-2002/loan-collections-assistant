# Loan Collections Assistant

A synthetic-data chatbot demo: 20 customers, 25 loans and 60 payments across Hyderabad and Mumbai. No TCS code, data or credentials.

## Features
- FastAPI backend and Streamlit chat UI.
- SQLite database seeded from JSON.
- LangGraph ReAct agent and fixed LangChain tools when OPENAI_API_KEY is configured; deterministic fallback without a key.
- Password hashing, server-side sessions with 30-minute sliding timeout.
- Roles: admin, bank_user, customer. Branch and customer filters are applied in repository SQL.
- Read-only analytics connections, parameterized SQL, no arbitrary text-to-SQL.
- Explicit mutation refusal; safe fallbacks; rotating logs and latency/token/fallback metrics.

## Run on Windows PowerShell
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Optional: add OPENAI_API_KEY to .env to enable ReAct mode
uvicorn app.main:app --reload
# Open a second terminal, activate the same venv, then run:
streamlit run streamlit_app.py
```
Open Streamlit at http://localhost:8501 and API docs at http://127.0.0.1:8000/docs. The database is created on first API startup.

## Demo logins
| User ID | Password | Role | Scope |
|---|---|---|---|
| admin | Admin@123 | admin | Both branches |
| hyd_user | Hyd@123 | bank_user | Hyderabad |
| mum_user | Mum@123 | bank_user | Mumbai |
| customer_1 | Cust@123 | customer | CUST001 |
| customer_11 | Cust@123 | customer | CUST011 |

Change demo credentials before deployment. Never commit .env, API keys, database files or logs.

## Test questions
- How much did we collect in December 2026?
- How is December 2026 different from November 2026?
- Show my loan details.
- Show recent payment records.
- Delete payment PAY0001.

## Collection definition
Monthly collection = SUM(payments.paid_amount) grouped by month of paid_date. It measures money actually received, not scheduled due_amount. Partial payments contribute only their paid amount. The sample records include late, partial, failed, pending and overdue payments, missing references and operational notes.

## Security and prompt rules
The user identity and role are derived from the server-side session, never from the prompt. Customer users are scoped to their customer ID; bank users to their branch; admins to both branches. Repository methods apply those filters. LLM tools are fixed and parameterized; there is no arbitrary SQL execution tool. Analytics opens SQLite in read-only mode. Mutations are refused and no data is changed. The model must use SQL-returned amounts only and say when the tools cannot answer.

## Observability
Rotating logs are written to logs/app.log. Responses include execution mode and in-process metric snapshots for request/agent latency, fallbacks and token usage when provider metadata is available. For production, add OpenTelemetry/Prometheus, trace IDs, alerts and a durable audit trail. Do not log passwords, bearer tokens or raw PII.

## Tests
```powershell
pytest -q
```

## GitHub
```powershell
git init
git add .
git commit -m "Build secure loan collections assistant"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/loan-collections-assistant.git
git push -u origin main
```

## Production limitations
This is a learning/demo project, not production banking software. Use OIDC/OAuth2 + MFA, Argon2id/bcrypt, secure secrets, durable sessions, rate limiting, TLS, DB-level SELECT-only permissions, PII masking, encryption, audit retention, prompt-injection and authorization tests, model evaluation, provider timeouts/retries/circuit breakers, and approved model hosting before production.
