# Loan Collections Assistant

An AI-powered chatbot that answers loan collection questions using synthetic banking data.

**Dataset:** 20 customers, 25 loans, 60 payments across Hyderabad and Mumbai.

## Features

- Natural-language chatbot using Gemini and LangGraph.
- Monthly collection reports and comparisons.
- Customer loan and payment details.
- Outstanding payment calculations.
- Role-based and branch-level access control.
- Read-only database operations.
- Deterministic fallback when the LLM is unavailable.

## Tech Stack

Python, FastAPI, Streamlit, SQLite, LangGraph, LangChain, Google Gemini and Pytest.

## Architecture

Streamlit → FastAPI → LangGraph Agent → Python Tools → SQLite

The LLM understands questions and selects predefined tools. Python and SQL handle data retrieval and financial calculations.

## Run Locally

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Add your Gemini API key to `.env`:

```env
GOOGLE_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

Start the backend:

```powershell
uvicorn app.main:app --reload
```

In another terminal:

```powershell
streamlit run streamlit_app.py
```

Open: http://localhost:8501

## Testing

```powershell
python -m pytest -q
python evaluation/run_evaluation.py
```

Latest results:
- Automated tests: 31 passed.
- Evaluation: 10/10 passed.

## Security

- Admin, bank user and customer roles.
- Branch and customer-level data restrictions.
- Parameterized SQL queries.
- Read-only database access through chat.

