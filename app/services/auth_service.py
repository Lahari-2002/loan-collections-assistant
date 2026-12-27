
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from app.db import connect
from app.config import (
    SESSION_TTL_MINUTES,
    LOGIN_MAX_ATTEMPTS,
    LOGIN_LOCKOUT_MINUTES
)


def hash_password(password):
    salt = secrets.token_hex(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        200000
    ).hex()

    return salt + "$" + digest


def verify_password(password, stored):
    try:
        salt, digest = stored.split("$", 1)

        candidate = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt.encode(),
            200000
        ).hex()

        return secrets.compare_digest(candidate, digest)

    except (ValueError, TypeError, AttributeError):
        return False


def _get_attempt_key(uid, client_ip):
    value = f"{uid.strip().lower()}|{client_ip}"

    return hashlib.sha256(
        value.encode()
    ).hexdigest()


def login(uid, pwd, client_ip="unknown"):
    conn = connect()

    try:
        # Serialize login-attempt updates.
        conn.execute("BEGIN IMMEDIATE")

        now = datetime.now(timezone.utc)
        attempt_key = _get_attempt_key(uid, client_ip)

        attempt = conn.execute(
            """
            SELECT failed_attempts, locked_until
            FROM login_attempts
            WHERE attempt_key = ?
            """,
            (attempt_key,)
        ).fetchone()

        failed_attempts = (
            attempt["failed_attempts"] if attempt else 0
        )

        # Check whether the account/IP combination is locked.
        if attempt and attempt["locked_until"]:
            lock_expiry = datetime.fromisoformat(
                attempt["locked_until"]
            )

            if lock_expiry > now:
                conn.rollback()
                return None

            # Lockout expired. Start a fresh attempt count.
            failed_attempts = 0

        user = conn.execute(
            """
            SELECT *
            FROM users
            WHERE user_id = ? AND active = 1
            """,
            (uid,)
        ).fetchone()

        # Invalid username or password.
        if not user or not verify_password(
            pwd,
            user["password_hash"]
        ):
            failed_attempts += 1

            locked_until = None

            if failed_attempts >= max(1, LOGIN_MAX_ATTEMPTS):
                locked_until = (
                    now + timedelta(
                        minutes=max(1, LOGIN_LOCKOUT_MINUTES)
                    )
                ).isoformat()

            conn.execute(
                """
                INSERT INTO login_attempts
                    (attempt_key, failed_attempts, locked_until, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(attempt_key)
                DO UPDATE SET
                    failed_attempts = excluded.failed_attempts,
                    locked_until = excluded.locked_until,
                    updated_at = excluded.updated_at
                """,
                (
                    attempt_key,
                    failed_attempts,
                    locked_until,
                    now.isoformat()
                )
            )

            conn.commit()
            return None

        # Successful login: clear failed attempts.
        conn.execute(
            "DELETE FROM login_attempts WHERE attempt_key = ?",
            (attempt_key,)
        )

        token = secrets.token_urlsafe(32)

        token_hash = hashlib.sha256(
            token.encode()
        ).hexdigest()

        expiry = now + timedelta(
            minutes=SESSION_TTL_MINUTES
        )

        conn.execute(
            "INSERT INTO sessions VALUES(?,?,?,?)",
            (
                token_hash,
                uid,
                expiry.isoformat(),
                now.isoformat()
            )
        )

        conn.commit()

        return {
            "access_token": token,
            "expires_at": expiry.isoformat(),
            "user": {
                "user_id": user["user_id"],
                "role": user["role"],
                "branch_id": user["branch_id"],
                "customer_id": user["customer_id"]
            }
        }

    finally:
        conn.close()


def authenticate(token):
    if not token:
        return None

    token_hash = hashlib.sha256(
        token.encode()
    ).hexdigest()

    conn = connect()

    try:
        row = conn.execute(
            """
            SELECT
                u.user_id,
                u.role,
                u.branch_id,
                u.customer_id,
                s.expires_at
            FROM sessions s
            JOIN users u ON u.user_id = s.user_id
            WHERE s.token_hash = ? AND u.active = 1
            """,
            (token_hash,)
        ).fetchone()

        if not row:
            return None

        now = datetime.now(timezone.utc)

        if datetime.fromisoformat(row["expires_at"]) <= now:
            conn.execute(
                "DELETE FROM sessions WHERE token_hash = ?",
                (token_hash,)
            )
            conn.commit()
            return None

        expiry = (
            now + timedelta(minutes=SESSION_TTL_MINUTES)
        ).isoformat()

        conn.execute(
            """
            UPDATE sessions
            SET expires_at = ?
            WHERE token_hash = ?
            """,
            (expiry, token_hash)
        )

        conn.commit()

        return dict(row)

    finally:
        conn.close()


def logout(token):
    if not token:
        return

    token_hash = hashlib.sha256(
        token.encode()
    ).hexdigest()

    conn = connect()

    try:
        conn.execute(
            "DELETE FROM sessions WHERE token_hash = ?",
            (token_hash,)
        )
        conn.commit()

    finally:
        conn.close()
