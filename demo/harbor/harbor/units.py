_SIZES = ["B", "KB", "MB", "GB", "TB"]


def human_bytes(n):
    size = float(n)
    for unit in _SIZES:
        if abs(size) < 1024 or unit == _SIZES[-1]:
            return f"{int(size)} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1000


def parse_duration(text):
    """Parse '1h30m', '45s', '2h' into seconds."""
    import re
    total = 0
    matched = False
    for value, unit in re.findall(r"(\d+)\s*([hms])", text.lower()):
        matched = True
        total += int(value) * {"h": 3600, "m": 60, "s": 1}[unit]
    if not matched:
        raise ValueError(f"invalid duration: {text}")
    return total


def celsius_to_fahrenheit(c):
    return c * 9 / 5 + 32
