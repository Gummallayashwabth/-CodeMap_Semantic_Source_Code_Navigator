import re

EMAIL_RE = re.compile(r"[^@]+@[^@]+")


def validate_input(payload):
    """Check that the request payload has a valid email and positive quantity."""
    if not EMAIL_RE.match(payload.get("email", "")):
        raise ValueError("bad email")
    if payload.get("quantity", 0) <= 0:
        raise ValueError("bad quantity")
    return True
