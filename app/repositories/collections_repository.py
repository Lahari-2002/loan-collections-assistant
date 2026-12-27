
from app.db import connect
import re


# ---------------------------------------------------------
# Access control
# ---------------------------------------------------------


def scope(profile):
    role = profile["role"]

    if role == "admin":
        return "", []

    if role == "bank_user":
        branch_id = profile["branch_id"]

        return """
            AND p.branch_id = ?
            AND EXISTS (
                SELECT 1
                FROM customers c
                WHERE c.customer_id = p.customer_id
                  AND c.branch_id = ?
            )
            AND EXISTS (
                SELECT 1
                FROM loans l
                WHERE l.loan_id = p.loan_id
                  AND l.customer_id = p.customer_id
                  AND l.branch_id = ?
            )
        """, [branch_id, branch_id, branch_id]

    if role == "customer":
        return " AND p.customer_id = ?", [profile["customer_id"]]

    raise PermissionError("Unknown user role.")



def validate_customer_id(profile, customer_id):
    """
    Resolve and validate the customer ID for database lookups.
    """

    if profile["role"] == "customer":
        return profile["customer_id"]

    if not customer_id:
        raise PermissionError(
            "Customer ID is required for this lookup."
        )

    customer_id = customer_id.strip().upper()

    if not re.fullmatch(r"CUST\d{3}", customer_id):
        raise ValueError("Invalid customer ID.")

    return customer_id


# ---------------------------------------------------------
# Monthly collections
# ---------------------------------------------------------

def monthly(profile, month):

    where, args = scope(profile)

    conn = connect(True)

    try:
        query = """
            SELECT
                substr(paid_date, 1, 7) AS month,
                ROUND(SUM(paid_amount), 2) AS collected,
                COUNT(*) AS payment_count
            FROM payments p
            WHERE paid_date IS NOT NULL
              AND substr(paid_date, 1, 7) = ?
        """ + where + """
            GROUP BY substr(paid_date, 1, 7)
        """

        rows = conn.execute(
            query,
            [month] + args
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()


# ---------------------------------------------------------
# Compare monthly collections
# ---------------------------------------------------------

def compare(profile, month_a, month_b):

    rows_a = monthly(profile, month_a)
    rows_b = monthly(profile, month_b)

    collected_a = (
        rows_a[0]["collected"]
        if rows_a else 0.0
    )

    collected_b = (
        rows_b[0]["collected"]
        if rows_b else 0.0
    )

    difference = round(
        collected_a - collected_b,
        2
    )

    return {
        "month_a": month_a,
        "collected_a": collected_a,
        "month_b": month_b,
        "collected_b": collected_b,
        "difference": difference,
        "direction": (
            "higher" if difference > 0
            else "lower" if difference < 0
            else "unchanged"
        )
    }


# ---------------------------------------------------------
# Customer loan details
# ---------------------------------------------------------


def customer_loans(profile, customer_id=None):

    customer_id = validate_customer_id(
        profile,
        customer_id
    )

    # Validate role and obtain authorization scope.
    where, args = scope(profile)

    query = """
        SELECT
            c.customer_id,
            c.full_name,
            c.branch_id,
            l.loan_id,
            l.loan_type,
            l.principal_amount,
            l.loan_status
        FROM customers c
        LEFT JOIN loans l
            ON l.customer_id = c.customer_id
        WHERE c.customer_id = ?
    """

    query_args = [customer_id]

    if profile["role"] == "bank_user":
        query += " AND c.branch_id = ?"
        query_args.append(profile["branch_id"])

    conn = connect(True)

    try:
        rows = conn.execute(
            query,
            query_args
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()

def payments(profile, customer_id=None):

    customer_id = validate_customer_id(
        profile,
        customer_id
    )

    where, args = scope(profile)

    query = """
        SELECT
            p.payment_id,
            p.customer_id,
            p.loan_id,
            p.due_date,
            p.paid_date,
            p.due_amount,
            p.paid_amount,
            p.payment_status
        FROM payments p
        WHERE 1=1
    """ + where

    # Additional customer filter for admin and bank users.
    if profile["role"] != "customer":
        query += " AND p.customer_id = ?"
        args.append(customer_id)

    query += """
        ORDER BY COALESCE(p.paid_date, p.due_date) DESC
        LIMIT 25
    """

    conn = connect(True)

    try:
        rows = conn.execute(
            query,
            args
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()


# ---------------------------------------------------------
# Customer outstanding balance
# ---------------------------------------------------------

def outstanding(profile, customer_id=None, month=None):

    customer_id = validate_customer_id(
        profile,
        customer_id
    )

    if not month or not re.fullmatch(r"20\d{2}-(0[1-9]|1[0-2])", month):
        raise ValueError("Please specify a valid month in YYYY-MM format.")

    where, args = scope(profile)

    query = """
        SELECT
            p.customer_id,
            COUNT(*) AS payment_count,
            ROUND(
                SUM(
                    MAX(
                        COALESCE(p.due_amount, 0) -
                        COALESCE(p.paid_amount, 0),
                        0
                    )
                ),
                2
            ) AS outstanding_amount
        FROM payments p
        WHERE p.customer_id = ?
          AND p.due_date IS NOT NULL
          AND substr(p.due_date, 1, 7) = ?
    """ + where + """
        GROUP BY p.customer_id
    """

    query_args = [customer_id, month] + args

    conn = connect(True)

    try:
        row = conn.execute(
            query,
            query_args
        ).fetchone()

        if row:
            return dict(row)

        return {
            "customer_id": customer_id,
            "payment_count": 0,
            "outstanding_amount": 0.0
        }

    finally:
        conn.close()
