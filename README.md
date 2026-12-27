# Loan Collections Assistant

A Python chatbot for exploring loan collections using fictional banking data.

The sample database contains **20 customers, 25 loans and 60 payment records** across Hyderabad and Mumbai. No real customer or company data is used.

## Features

- Ask questions in plain English about collections, loans and payments.
- View monthly collections and compare two months.
- Check customer payment details and outstanding payment balances.
- Restrict bank users to their own branch and customers to their own records.
- Prevent changes or deletions through the chatbot.
- Clearly respond when a question is not supported.
- Login with Admin, Bank User or Customer access.
- FastAPI backend, Streamlit interface and SQLite database.

## Screenshots

### Login
![Login](screenshots/login.png)

### Collections
![Collections](screenshots/collection_analytics.png)

### Customer payment details
![Customer details](screenshots/customer_details.png)

### Branch access
![Branch access](screenshots/branch_limitations.png)

### Customer access
![Customer access](screenshots/customer_limitations.png)

### Validation
![Validation](screenshots/validations.png)

## Run on Windows

Open PowerShell in the project folder:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Start the backend:

```powershell
uvicorn app.main:app --reload
```

Open a second PowerShell window, activate the environment and start the frontend:

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run streamlit_app.py
```

Open http://localhost:8501 in your browser.

## Demo Login

| User | Password | Access |
|---|---|---|
| admin | Admin@123 | Hyderabad and Mumbai |
| hyd_user | Hyd@123 | Hyderabad only |
| mum_user | Mum@123 | Mumbai only |
| customer_1 | Cust@123 | CUST001 only |
| customer_11 | Cust@123 | CUST011 only |

These are sample credentials for local demonstration.

## Example Questions

- Show monthly collections for December 2026.
- Compare collections for November and December 2026.
- How much does CUST001 still owe in December 2026?
- Show payment details of customer CUST001.
- Show loan details of customer CUST001.
- Delete payment PAY0001.

The chatbot provides read-only information and refuses requests to change or delete records.

## How Collections Are Calculated

Monthly collections are the sum of amounts actually paid during the selected month, based on the payment date. Partial payments contribute only the amount received.

Outstanding payment balance is calculated from the due amount minus the paid amount for records due in the selected month. It is not the full remaining loan principal.

## Tests

Run the automated tests:

```powershell
pytest -q
```

Run the 10-question assignment evaluation:

```powershell
python evaluation/run_evaluation.py
```

The evaluation checks answers against expected results calculated from the sample data. It also checks branch restrictions, unsupported questions and rejected delete requests. Results are saved to `evaluation/results.md`.

## Note

This is a portfolio demonstration using fictional data. It is not intended for real banking data or production banking use.
