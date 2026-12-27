
import re
import time

from app.services import collections_service as svc
from app.services.metrics_service import record

import logging

log = logging.getLogger(__name__)


# =========================================================
# HELPERS
# =========================================================

def extract_customer_id(question):
    """Extract an ID such as CUST001 from the question."""

    match = re.search(
        r"\bCUST\d{3}\b",
        question.upper()
    )

    return match.group(0) if match else None


def validate_month(month):
    """Validate YYYY-MM format."""

    if not isinstance(month, str) or not re.fullmatch(
        r"20\d{2}-(0[1-9]|1[0-2])",
        month
    ):
        raise ValueError(
            "Please provide a valid month in YYYY-MM format."
        )


def extract_month(question):
    """
    Extract a month from text.

    Supports:
    December 2026
    Dec 2026
    2026-12
    """

    q = question.lower()

    month_names = {
        "january": "01", "jan": "01",
        "february": "02", "feb": "02",
        "march": "03", "mar": "03",
        "april": "04", "apr": "04",
        "may": "05",
        "june": "06", "jun": "06",
        "july": "07", "jul": "07",
        "august": "08", "aug": "08",
        "september": "09", "sep": "09",
        "sept": "09",
        "october": "10", "oct": "10",
        "november": "11", "nov": "11",
        "december": "12", "dec": "12",
    }

    iso = re.search(
        r"\b(20\d{2})-(0[1-9]|1[0-2])\b",
        q
    )

    if iso:
        return iso.group(0)

    for name, number in month_names.items():

        if re.search(r"\b" + name + r"\b", q):

            year = re.search(
                r"\b20\d{2}\b",
                q
            )

            if year:
                return year.group(0) + "-" + number

    return None


def customer_scope_error(profile, customer_id):
    """Check whether a customer-specific lookup has a valid ID."""

    if profile["role"] == "customer":
        return None

    if not customer_id:
        return (
            "Please provide a customer ID, "
            "such as CUST001."
        )

    if not re.fullmatch(
        r"CUST\d{3}",
        customer_id.upper()
    ):
        return "Please provide a valid customer ID."

    return None


# =========================================================
# CUSTOMER OUTSTANDING BALANCE HANDLER
# =========================================================

def handle_outstanding_request(
    question,
    profile,
    history=None
):
    """
    Handle customer outstanding balance questions.

    Supports:
    1. Direct outstanding questions.
    2. Month follow-up questions.
    3. Customer ID from conversation history.
    """

    history = history or []
    q = question.lower()

    outstanding_keywords = [
        "owe",
        "owes",
        "owed",
        "outstanding",
        "remaining balance",
        "balance due",
        "still owe",
        "still owes",
        "amount due",
    ]

    is_outstanding_question = any(
        word in q
        for word in outstanding_keywords
    )

    # -----------------------------------------------------
    # FOLLOW-UP DETECTION
    # -----------------------------------------------------

    # Example:
    # User: How much does CUST002 still owe?
    # Assistant: Which month should I check?
    # User: December 2026

    if not is_outstanding_question:

        if not extract_month(question):
            return None

        for message in reversed(history):

            if message.get("role") != "user":
                continue

            previous = str(
                message.get("content", "")
            ).lower()

            if any(
                word in previous
                for word in outstanding_keywords
            ):
                is_outstanding_question = True

            break

    if not is_outstanding_question:
        return None

    # -----------------------------------------------------
    # CUSTOMER ID EXTRACTION
    # -----------------------------------------------------

    customer_id = extract_customer_id(question)

    # If customer ID is absent, recover it from history.
    if not customer_id:

        for message in reversed(history):

            if message.get("role") != "user":
                continue

            previous = str(
                message.get("content", "")
            )

            customer_id = extract_customer_id(
                previous
            )

            if customer_id:
                break

    error = customer_scope_error(
        profile,
        customer_id
    )

    if error:
        return error

    # -----------------------------------------------------
    # MONTH EXTRACTION
    # -----------------------------------------------------

    month = extract_month(question)

    if not month:

        return (
            "Which month and year should I check? "
            "Please specify a month such as December 2026."
        )

    validate_month(month)

    # -----------------------------------------------------
    # DATABASE LOOKUP
    # -----------------------------------------------------

    result = svc.get_outstanding(
        profile,
        customer_id,
        month
    )

    amount = result["outstanding_amount"]
    count = result["payment_count"]

    return (
        f"Customer {result['customer_id']} has an "
        f"outstanding amount of ₹{amount:,.2f} "
        f"for {month}. "
        f"This is calculated from {count} payment "
        f"record(s) with due dates in that month, "
        f"using due amount minus paid amount."
    )


# =========================================================
# DETERMINISTIC FALLBACK
# =========================================================

def fallback(question, profile, history=None):

    history = history or []
    q = question.lower()

    # -----------------------------------------------------
    # READ-ONLY PROTECTION
    # -----------------------------------------------------

    write_operations = [
        "delete",
        "update",
        "insert",
        "drop",
        "truncate",
        "alter",
        "modify",
        "change the data",
    ]

    if any(word in q for word in write_operations):

        return (
            "I can't change the database. This assistant is "
            "read-only, and no data was changed."
        )

    # -----------------------------------------------------
    # OUTSTANDING BALANCE
    # -----------------------------------------------------

    outstanding_response = handle_outstanding_request(
        question,
        profile,
        history
    )

    if outstanding_response is not None:
        return outstanding_response

    # -----------------------------------------------------
    # MONTH EXTRACTION
    # -----------------------------------------------------

    months = {
        "january": "01",
        "february": "02",
        "march": "03",
        "april": "04",
        "may": "05",
        "june": "06",
        "july": "07",
        "august": "08",
        "september": "09",
        "october": "10",
        "november": "11",
        "december": "12",
    }

    found = []

    for name, number in months.items():

        if name in q:

            year = re.search(
                r"20\d{2}",
                q
            )

            found.append(
                (year.group(0) if year else "2026")
                + "-"
                + number
            )

    # Handle simple follow-up month comparisons.
    if len(found) == 1 and (
        "different" in q or "that" in q
    ):

        for old in reversed(history):

            if old.get("role") != "user":
                continue

            old_text = str(
                old.get("content", "")
            ).lower()

            for name, number in months.items():

                if name in old_text:

                    year = re.search(
                        r"20\d{2}",
                        old_text
                    )

                    previous = (
                        year.group(0)
                        if year else "2026"
                    ) + "-" + number

                    if previous != found[0]:
                        found.insert(0, previous)

                    break

            if len(found) > 1:
                break

    # -----------------------------------------------------
    # MONTHLY COLLECTIONS
    # -----------------------------------------------------

    if any(
        word in q
        for word in [
            "collect",
            "collection",
            "how much",
            "different",
        ]
    ):

        if len(found) >= 2:

            month_a = found[0]
            month_b = found[1]

            validate_month(month_a)
            validate_month(month_b)

            result = svc.compare(
                profile,
                month_a,
                month_b
            )

            if result["difference"] > 0:
                comparison = f"{result['month_a']} is higher than {result['month_b']}"
            elif result["difference"] < 0:
                comparison = f"{result['month_a']} is lower than {result['month_b']}"
            else:
                comparison = f"{result['month_a']} and {result['month_b']} are equal"

            return (
                f"Collections for {result['month_a']}: "
                f"₹{result['collected_a']:,.2f}. "
                f"Collections for {result['month_b']}: "
                f"₹{result['collected_b']:,.2f}. "
                f"{comparison} by ₹{abs(result['difference']):,.2f}."
            )

        if len(found) == 1:

            month = found[0]

            validate_month(month)

            rows = svc.get_month(
                profile,
                month
            )

            amount = (
                rows[0]["collected"]
                if rows else 0
            )

            return (
                f"Recorded collections for {month}: "
                f"₹{amount:,.2f}. "
                "Based on paid amounts with a paid date "
                "in that month."
            )

        return (
            "Which month and year should I check? "
            "Please specify a month such as December 2026."
        )

    # -----------------------------------------------------
    # PAYMENT DETAILS
    # IMPORTANT: CHECK BEFORE CUSTOMER/LOAN CONDITIONS
    # -----------------------------------------------------

    if any(
        word in q
        for word in [
            "payment",
            "payments",
            "repayment",
            "repayments",
            "transaction",
            "transactions",
        ]
    ):

        customer_id = extract_customer_id(question)

        error = customer_scope_error(
            profile,
            customer_id
        )

        if error:
            return error

        rows = svc.get_payments(
            profile,
            customer_id
        )

        if not rows:
            return (
                "No matching permitted payment records found."
            )

        records = []

        for row in rows[:10]:

            records.append(
                f"Payment ID: {row['payment_id']}, "
                f"Customer: {row['customer_id']}, "
                f"Loan: {row['loan_id']}, "
                f"Status: {row['payment_status']}, "
                f"Paid amount: "
                f"₹{(row['paid_amount'] or 0):,.2f}, "
                f"Due amount: "
                f"₹{(row['due_amount'] or 0):,.2f}, "
                f"Due date: {row['due_date']}, "
                f"Paid date: "
                f"{row['paid_date'] or 'Not paid'}"
            )

        return (
            "Permitted payment records: "
            + "; ".join(records)
        )

    # -----------------------------------------------------
    # CUSTOMER AND LOAN DETAILS
    # -----------------------------------------------------

    if any(
        word in q
        for word in [
            "my loan",
            "my details",
            "loan details",
            "loan information",
            "customer loan",
            "customer details",
            "loan status",
        ]
    ):

        customer_id = extract_customer_id(question)

        error = customer_scope_error(
            profile,
            customer_id
        )

        if error:
            return error

        rows = svc.get_customer_loans(
            profile,
            customer_id
        )

        if not rows:
            return (
                "No matching permitted loan records found."
            )

        records = []

        for row in rows[:10]:

            records.append(
                f"{row['customer_id']} "
                f"{row['full_name']} — "
                f"{row['loan_id'] or 'no loan'}, "
                f"{row['loan_type'] or 'N/A'}, "
                f"principal ₹"
                f"{(row['principal_amount'] or 0):,.2f}"
            )

        return (
            "Permitted loan records: "
            + "; ".join(records)
        )

    # -----------------------------------------------------
    # DEFAULT RESPONSE
    # -----------------------------------------------------

    return (
        "I can't answer reliably from the available tools. "
        "Ask about monthly collections, month comparisons, "
        "customer loan details, payment records, or "
        "outstanding balances."
    )


# =========================================================
# CHATBOT RESPONSE
# =========================================================

def answer(question, profile, history=None):
    """Answer supported loan questions using validated application logic."""

    history = history or []
    start = time.perf_counter()
    low = question.lower()

    try:
        # Bank users can only access their assigned branch.
        if profile["role"] == "bank_user":
            restricted = {"HYD": "mumbai", "MUM": "hyderabad"}
            forbidden = restricted.get(profile.get("branch_id"))
            if forbidden and forbidden in low:
                return (
                    f"Access denied. Your account is restricted to its assigned branch; "
                    f"{forbidden.title()} data is unavailable.",
                    "guardrail"
                )

        # Customers can only request their own customer ID.
        if profile["role"] == "customer":
            requested_ids = re.findall(r"\bCUST\d{3}\b", question.upper())
            own_id = profile["customer_id"]
            if any(customer_id != own_id for customer_id in requested_ids):
                return (
                    "Access denied. You can only view your own customer, loan and payment information.",
                    "guardrail"
                )

        response = fallback(question, profile, history)
        return response, "rule_based"

    except ValueError as exc:
        return str(exc), "validation_fallback"

    except Exception:
        log.exception("Chatbot request failed; safe response returned")
        record("chatbot_fallback", 1)
        return (
            "Sorry, I couldn't process that request. Please try again. No data was changed.",
            "safe_error_fallback"
        )

    finally:
        record("chat_latency_ms", (time.perf_counter() - start) * 1000)
