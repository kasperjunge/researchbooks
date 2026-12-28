import hashlib


def require(condition, message):
    if not condition:
        raise ValueError(message)


def filled(value):
    return isinstance(value, str) and bool(value.strip())


def digest(raw):
    return hashlib.sha256(raw).hexdigest()
