import re
import unicodedata


def slugify(text, max_length=60):
    normalized = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", normalized).strip("-").lower()
    if len(slug) > max_length:
        slug = slug[:max_length].rstrip("-")
    return slug


def truncate(text, limit, ellipsis="..."):
    """Shorten text to at most `limit` characters including the ellipsis, breaking on a word."""
    if len(text) <= limit:
        return text
    cut = text[: limit - len(ellipsis)]
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip() + ellipsis


def initials(name):
    parts = [p for p in re.split(r"[\s-]+", name.strip()) if p]
    return "".join(p[0].upper() for p in parts[:3])


def mask_email(email):
    local, _, domain = email.partition("@")
    if not domain:
        raise ValueError("not an email address")
    if len(local) <= 2:
        return local[0] + "*" * (len(local) - 1) + "@" + domain
    return local[0] + "*" * (len(local) - 2) + local[-1] + "@" + domain


def pluralize(count, singular, plural=None):
    word = singular if count == 1 else (plural or singular + "s")
    return f"{count} {word}"
