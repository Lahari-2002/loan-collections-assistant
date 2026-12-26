
from datetime import datetime
import re

from app.repositories import collections_repository as repo


def month_ok(month):
    try:
        date = datetime.strptime(month, "%Y-%m")

        if date.strftime("%Y-%m") != month:
            raise ValueError()

        return month

    except Exception:
        raise ValueError(
            "Please specify a month in YYYY-MM format."
        )


def compare(profile, month_a, month_b):
    return repo.compare(
        profile,
        month_ok(month_a),
        month_ok(month_b),
    )


def get_month(profile, month):
    return repo.monthly(
        profile,
        month_ok(month),
    )


def validate_customer_id(profile, customer_id):
    """
    Enforce customer-level access before querying the repository.
    """

    if profile["role"] == "customer":
        return profile["customer_id"]

    if not customer_id:
        raise ValueError(
            "Please provide a customer ID, such as CUST001."
        )

    customer_id = customer_id.strip().upper()

    if not re.fullmatch(r"CUST\d{3}", customer_id):
        raise ValueError(
            "Invalid customer ID. Expected format: CUST001."
        )

    return customer_id


def get_customer_loans(profile, customer_id=None):
    customer_id = validate_customer_id(
        profile,
        customer_id,
    )

    return repo.customer_loans(
        profile,
        customer_id,
    )


def get_payments(profile, customer_id=None):
    customer_id = validate_customer_id(
        profile,
        customer_id,
    )

    return repo.payments(
        profile,
        customer_id,
    )


def get_outstanding(profile, customer_id=None, month=None):
    customer_id = validate_customer_id(
        profile,
        customer_id,
    )

    month = month_ok(month)

    return repo.outstanding(
        profile,
        customer_id,
        month,
    )

