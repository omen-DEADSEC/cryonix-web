"""Values shared by the account tests and the fixtures in conftest.py.

Passwords are made fresh for every test run, so no password is written in the repository
(the secret scan in the CI pipeline rejects password-like strings in code).
"""

import secrets


def new_test_password():
    """A random password that passes Django's password validators."""
    return f"{secrets.token_urlsafe(12)}-Aa1"


STAFF_PASSWORD = new_test_password()
