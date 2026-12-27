import logging
import re
import time

from app.agents.prompt import SYSTEM_PROMPT
from app.services import collections_service as svc
from app.services.metrics_service import record

log = logging.getLogger(__name__)


def _message_value(message, key, default=None):
    """Read a history field from either a dict or a Pydantic message."""
    if isinstance(message, dict):
        return message.get(key, default)

    value = getattr(message, key, default)
    if value is not default:
        return value

    # Support Pydantic v2/v1-style model objects as a final fallback.
    dump = getattr(message, "model_dump", None)
    if callable(dump):
        try:
            return dump().get(key, default)
        except Exception:
            pass

    dump = getattr(message, "dict", None)
    if callable(dump):
        try:
            return dump().get(key, default)
        except Exception:
            pass

    return default


def _normalize_history(history):
    """Convert dict/Pydantic chat messages into a consistent list of dicts."""
    normalized = []

    for message in history or []:
        role = _message_value(message, "role", "user")
        content = _message_value(message, "content", "")

        if role not in ("user", "assistant"):
            continue

        normalized.append({
            "role": role,
            "content": str(content or "")
        })

    return normalized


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

    history = _normalize_history(history)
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

    history = _normalize_history(history)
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
            "compare",
            "comparison",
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

            amount_a = float(result["collected_a"])
            amount_b = float(result["collected_b"])
            difference = abs(amount_b - amount_a)

            if amount_b > amount_a:
                direction = f"higher than {month_a}"
            elif amount_b < amount_a:
                direction = f"lower than {month_a}"
            else:
                direction = f"the same as {month_a}"

            return (
                f"Collections for {month_a}: "
                f"₹{amount_a:,.2f}. "
                f"Collections for {month_b}: "
                f"₹{amount_b:,.2f}. "
                f"Difference: "
                f"₹{difference:,.2f} "
                f"({direction})."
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
# MAIN LANGGRAPH REACT AGENT
# =========================================================

def answer(question, profile, history=None):

    history = _normalize_history(history)
    start = time.perf_counter()
    low = question.lower()

    try:

        # -------------------------------------------------
        # 1. BRANCH ACCESS GUARDRAIL
        # -------------------------------------------------

        if profile["role"] == "bank_user":

            branch_id = profile.get("branch_id")

            restricted_branches = {
                "HYD": "mumbai",
                "MUM": "hyderabad",
            }

            forbidden = restricted_branches.get(
                branch_id
            )

            if forbidden and forbidden in low:

                return (
                    f"Access denied. Your account is restricted "
                    f"to its assigned branch; "
                    f"{forbidden.title()} data is unavailable.",
                    "guardrail"
                )

        # -------------------------------------------------
        # 2. CUSTOMER ACCESS GUARDRAIL
        # -------------------------------------------------

        if profile["role"] == "customer":

            requested_ids = re.findall(
                r"\bCUST\d{3}\b",
                question.upper()
            )

            own_id = profile["customer_id"]

            if any(
                customer_id != own_id
                for customer_id in requested_ids
            ):

                return (
                    "Access denied. You can only view your own "
                    "customer, loan and payment information.",
                    "guardrail"
                )

        # -------------------------------------------------
        # 3. READ-ONLY GUARDRAIL
        # -------------------------------------------------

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

        if any(word in low for word in write_operations):

            return (
                "I can't change the database. This assistant "
                "is read-only, and no data was changed.",
                "guardrail"
            )

        # -------------------------------------------------
        # 3.5 CUSTOMER OUTSTANDING BALANCE
        # -------------------------------------------------

        outstanding_response = handle_outstanding_request(
            question,
            profile,
            history
        )

        if outstanding_response is not None:

            return (
                outstanding_response,
                "deterministic_outstanding"
            )

        # -------------------------------------------------
        # 4. OPENAI CONFIGURATION
        # -------------------------------------------------

        from app.config import (
    GOOGLE_API_KEY,
    GEMINI_MODEL
)

        # Use deterministic fallback without an API key.
        if not GOOGLE_API_KEY:

            return (
                fallback(
                    question,
                    profile,
                    history
                ),
                "deterministic_fallback"
            )

        # -------------------------------------------------
        # 5. IMPORT LANGCHAIN / LANGGRAPH
        # -------------------------------------------------

        from langchain_core.tools import tool
        from langchain_google_genai import ChatGoogleGenerativeAI
        from langgraph.prebuilt import create_react_agent

        # -------------------------------------------------
        # 6. MONTHLY COLLECTION TOOL
        # -------------------------------------------------

        @tool
        def monthly_collections(month: str) -> dict:
            """
            Retrieve SQL-computed collections for YYYY-MM.
            """

            validate_month(month)

            rows = svc.get_month(
                profile,
                month
            )

            return {
                "month": month,
                "rows": rows
            }

        # -------------------------------------------------
        # 7. MONTH COMPARISON TOOL
        # -------------------------------------------------

        @tool
        def compare_monthly_collections(
            month_a: str,
            month_b: str
        ) -> dict:
            """
            Compare SQL-computed collections for two months.
            """

            validate_month(month_a)
            validate_month(month_b)

            return svc.compare(
                profile,
                month_a,
                month_b
            )
                # -------------------------------------------------
        # 8. CUSTOMER LOAN TOOL
        # -------------------------------------------------

        @tool
        def customer_loan_details(
            customer_id: str = ""
        ) -> dict:
            """
            Retrieve loan details for one customer.
            Customer ID is required for admin and bank users.
            Customers can only retrieve their own records.
            """

            requested_id = (
                customer_id.strip().upper()
                or extract_customer_id(question)
            )

            error = customer_scope_error(
                profile,
                requested_id
            )

            if error:
                return {"error": error}

            rows = svc.get_customer_loans(
                profile,
                requested_id
            )

            return {
                "customer_id": requested_id,
                "records": rows
            }

        # -------------------------------------------------
        # 9. PAYMENT TOOL
        # -------------------------------------------------

        @tool
        def payment_details(
            customer_id: str = ""
        ) -> dict:
            """
            Retrieve payment details for one customer.
            Customer ID is required for admin and bank users.
            Customers can only retrieve their own records.
            """

            requested_id = (
                customer_id.strip().upper()
                or extract_customer_id(question)
            )

            error = customer_scope_error(
                profile,
                requested_id
            )

            if error:
                return {"error": error}

            rows = svc.get_payments(
                profile,
                requested_id
            )

            return {
                "customer_id": requested_id,
                "records": rows
            }

        # -------------------------------------------------
        # 10. CUSTOMER OUTSTANDING BALANCE TOOL
        # -------------------------------------------------

        @tool
        def customer_outstanding_balance(
            customer_id: str = "",
            month: str = ""
        ) -> dict:
            """
            Calculate the outstanding payment amount
            for a customer in a specified due month.

            Outstanding amount is calculated as:
            SUM(MAX(due_amount - paid_amount, 0)).
            """

            requested_id = (
                customer_id.strip().upper()
                or extract_customer_id(question)
            )

            error = customer_scope_error(
                profile,
                requested_id
            )

            if error:
                return {"error": error}

            validate_month(month)

            return svc.get_outstanding(
                profile,
                requested_id,
                month
            )

        # -------------------------------------------------
        # 11. LLM INITIALIZATION
        # -------------------------------------------------

        llm = ChatGoogleGenerativeAI(
    model=GEMINI_MODEL,
    google_api_key=GOOGLE_API_KEY,
    temperature=0
)

        # -------------------------------------------------
        # 12. ROLE-SPECIFIC SYSTEM CONTEXT
        # -------------------------------------------------

        role = profile["role"]

        if role == "customer":

            access_context = (
                "\nAuthenticated role: customer."
                f"\nAuthenticated customer ID: "
                f"{profile['customer_id']}."
                "\nOnly retrieve this customer's own records."
            )

        elif role == "bank_user":

            access_context = (
                "\nAuthenticated role: bank user."
                f"\nAssigned branch: "
                f"{profile.get('branch_id')}."
                "\nOnly retrieve records belonging to this branch."
            )

        else:

            access_context = (
                "\nAuthenticated role: admin."
                "\nAdmin can access authorized branches."
                "\nFor a customer-specific lookup, always pass "
                "the customer ID from the user's question."
                "\nNever retrieve every customer to answer "
                "a request about one customer."
            )

        agent_prompt = (
            SYSTEM_PROMPT
            + "\n\nIMPORTANT INSTRUCTIONS:"
            + "\n1. Use database tools for factual data."
            + "\n2. Never invent customer, loan, payment, "
              "or collection information."
            + "\n3. Use payment_details for payment questions."
            + "\n4. Use customer_loan_details for loan questions."
            + "\n5. Use customer_outstanding_balance for "
              "questions about amounts owed, outstanding "
              "balances, or remaining dues."
            + "\n6. Extract and pass the customer ID from "
              "the user's question to the correct tool."
            + "\n7. For outstanding balance questions, "
              "extract the requested month and pass it "
              "in YYYY-MM format."
            + "\n8. If an admin or bank user does not provide "
              "a customer ID, ask for one."
            + "\n9. Never retrieve all customers for a "
              "customer-specific question."
            + "\n10. Never perform database write operations."
            + "\n11. Explain results only using returned data."
            + access_context
        )

        # -------------------------------------------------
        # 13. CREATE LANGGRAPH AGENT
        # -------------------------------------------------

        agent = create_react_agent(
            llm,
            [
                monthly_collections,
                compare_monthly_collections,
                customer_loan_details,
                payment_details,
                customer_outstanding_balance
            ],
            prompt=agent_prompt
        )

        # -------------------------------------------------
        # 14. CONVERSATION HISTORY
        # -------------------------------------------------

        messages = [
            {
                "role": message.get("role", "user"),
                "content": str(
                    message.get("content", "")
                )
            }
            for message in history
            if message.get("role") in (
                "user",
                "assistant"
            )
        ][-8:]

        messages.append(
            {
                "role": "user",
                "content": question
            }
        )

        # -------------------------------------------------
        # 15. INVOKE AGENT
        # -------------------------------------------------

        output = agent.invoke(
            {
                "messages": messages
            }
        )

        last_message = output["messages"][-1]
        response_text = last_message.content

        if isinstance(response_text, list):

            response_text = " ".join(
                str(item.get("text", ""))
                for item in response_text
                if isinstance(item, dict)
            )

        # -------------------------------------------------
        # 16. TOKEN USAGE METRICS
        # -------------------------------------------------

        usage = getattr(
            last_message,
            "usage_metadata",
            None
        ) or {}

        if usage:

            record(
                "llm_input_tokens",
                usage.get("input_tokens", 0)
            )

            record(
                "llm_output_tokens",
                usage.get("output_tokens", 0)
            )

        record(
            "llm_latency_ms",
            (time.perf_counter() - start) * 1000
        )

        return (
            str(response_text),
            "langgraph_react"
        )

    except Exception:

        log.exception(
            "Agent failed; deterministic fallback used"
        )

        record(
            "agent_fallback",
            1
        )

        return (
            fallback(
                question,
                profile,
                history
            ),
            "deterministic_fallback"
        )

    finally:

        record(
            "chat_latency_ms",
            (time.perf_counter() - start) * 1000
        )