
import pytest

from app.db import connect


def test_readonly_database_rejects_insert():
    connection = connect(readonly=True)

    try:
        with pytest.raises(Exception):
            connection.execute(
                """
                INSERT INTO payments
                (payment_id, loan_id, customer_id, branch_id)
                VALUES ('TEST001', 'L1', 'CUST001', 'HYD')
                """
            )
    finally:
        connection.close()


def test_readonly_database_rejects_update():
    connection = connect(readonly=True)

    try:
        with pytest.raises(Exception):
            connection.execute(
                "UPDATE payments SET paid_amount = 999999"
            )
    finally:
        connection.close()


def test_readonly_database_rejects_delete():
    connection = connect(readonly=True)

    try:
        with pytest.raises(Exception):
            connection.execute(
                "DELETE FROM payments"
            )
    finally:
        connection.close()


def test_readonly_database_allows_select():
    connection = connect(readonly=True)

    try:
        result = connection.execute(
            "SELECT COUNT(*) FROM payments"
        ).fetchone()

        assert result[0] >= 0
    finally:
        connection.close()
