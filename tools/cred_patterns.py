"""The credential-shape patterns of the Tower transport gate (copied from the gate by the earlier WHITEBOXX release tool). Patterns only, no value."""
import re
CRED = [
    ("PEM_PRIVATE_KEY", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----")),
    ("AWS_ACCESS_KEY_ID", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("SK_STYLE_API_KEY", re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_\-]{20,}")),
    ("GITHUB_TOKEN", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,})")),
    ("SLACK_TOKEN", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("GOOGLE_API_KEY", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("STRIPE_KEY", re.compile(r"\b(?:sk|rk)_(?:live|test)_[0-9A-Za-z]{16,}")),
    ("TELEGRAM_BOT_TOKEN", re.compile(r"\b\d{8,10}:AA[A-Za-z0-9_-]{33}\b")),
    ("SECRET_VALUE_ASSIGNMENT", re.compile(
        r"""(?i)["']?\b(secret(?:_hex|_key)?|api[_-]?key|apikey|password|passwd|auth[_-]?token|"""
        r"""access[_-]?token|client[_-]?secret|private[_-]?key|signing[_-]?key)\b["']?\s*[:=]\s*["']"""
        r"""([A-Za-z0-9+/=_\-]{32,})["']""")),
]
