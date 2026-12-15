"""Registration, login, password hashing and input validation.

Passwords are hashed with scrypt (built into Python) using a random salt.
The plain password is never stored.
"""

import hashlib
import hmac
import re
import secrets

import config
import database

# scrypt cost settings (recommended by OWASP)
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2**15, 8, 3
SCRYPT_MAXMEM = 64 * 1024 * 1024

USERNAME_PATTERN = re.compile(r"[A-Za-z0-9_]{3,30}")
EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def _scrypt(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=n, r=r, p=p, maxmem=SCRYPT_MAXMEM
    )


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = _scrypt(password, salt, SCRYPT_N, SCRYPT_R, SCRYPT_P)
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, digest = stored.split("$")
        actual = _scrypt(password, bytes.fromhex(salt), int(n), int(r), int(p))
        return hmac.compare_digest(actual, bytes.fromhex(digest))
    except (ValueError, TypeError):
        return False


# Used when the username does not exist, so both cases take the same time.
_DUMMY_HASH = hash_password(secrets.token_hex(16))


def check_password_rules(password: str) -> str | None:
    """Return a message if the password is too weak, otherwise None."""
    if not 8 <= len(password) <= 128:
        return "Password must be 8 to 128 characters long."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Password must contain at least one letter and one number."
    return None


def register_user(
    username: str, email: str, password: str, confirm: str, signup_code: str = ""
) -> tuple[bool, str]:
    """Create an account. Returns (success, message)."""
    username, email = username.strip(), email.strip().lower()
    if config.SIGNUP_CODE and not hmac.compare_digest(
        signup_code.strip().encode(), config.SIGNUP_CODE.encode()
    ):
        return False, "The sign-up code is not correct."
    if not USERNAME_PATTERN.fullmatch(username):
        return False, "Username: 3-30 letters, numbers or underscores."
    if len(email) > 254 or not EMAIL_PATTERN.fullmatch(email):
        return False, "Please enter a valid email address."
    problem = check_password_rules(password)
    if problem:
        return False, problem
    if password != confirm:
        return False, "The two passwords do not match."
    try:
        database.create_user(username, email, hash_password(password))
    except database.DuplicateUserError:
        return False, "That username or email is already registered."
    return True, "Account created. You can log in now."


def login_user(identifier: str, password: str) -> tuple[dict | None, str]:
    """Check credentials. Returns (user, error_message)."""
    identifier = identifier.strip()
    if not identifier or not password or len(password) > 128:
        return None, "Enter your username (or email) and password."

    user = database.get_user_by_login(identifier)
    # Lock by account, so switching between username and email does not help.
    key = f"user:{user['user_id']}" if user else f"name:{identifier[:254]}"
    if database.count_failed_logins(key) >= config.MAX_FAILED_LOGINS:
        return None, f"Too many attempts. Wait {config.LOCKOUT_MINUTES} minutes."

    stored = user["password_hash"] if user else _DUMMY_HASH
    if not verify_password(password, stored) or user is None:
        database.record_failed_login(key)
        return None, "Wrong username/email or password."

    database.clear_failed_logins(key)
    return {"user_id": user["user_id"], "username": user["username"]}, ""


def change_password(
    user_id: int, current: str, new: str, confirm: str
) -> tuple[bool, str]:
    user = database.get_user(user_id)
    if not user or not verify_password(current, user["password_hash"]):
        return False, "Your current password is not correct."
    problem = check_password_rules(new)
    if problem:
        return False, problem
    if new != confirm:
        return False, "The two new passwords do not match."
    database.update_password(user_id, hash_password(new))
    return True, "Password updated."
