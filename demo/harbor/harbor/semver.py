import re

_PATTERN = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?$")


def parse(version):
    m = _PATTERN.match(version.strip())
    if not m:
        raise ValueError(f"invalid version: {version}")
    major, minor, patch, pre = m.groups()
    return int(major), int(minor), int(patch), pre


def _pre_key(pre):
    # A release without a pre-release tag sorts after any pre-release of the same version.
    if pre is None:
        return (1,)
    parts = []
    for item in pre.split("."):
        parts.append((0, int(item), "") if item.isdigit() else (1, 0, item))
    return (0, tuple(parts))


def compare(a, b):
    pa, pb = parse(a), parse(b)
    ka = (pa[:3], _pre_key(pa[3]))
    kb = (pb[:3], _pre_key(pb[3]))
    return (ka > kb) - (ka < kb)


def bump(version, part):
    major, minor, patch, _ = parse(version)
    if part == "major":
        return f"{major + 1}.0.0"
    if part == "minor":
        return f"{major}.{minor + 1}.0"
    if part == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise ValueError(f"unknown part: {part}")


def satisfies(version, spec):
    """Support '^1.2.3' (same major), '~1.2.3' (same minor) and '>=1.2.3'."""
    if spec.startswith(">="):
        return compare(version, spec[2:]) >= 0
    op, base = spec[0], spec[1:]
    bmaj, bmin, _, _ = parse(base)
    vmaj, vmin, _, _ = parse(version)
    if compare(version, base) < 0:
        return False
    if op == "^":
        return vmaj == bmaj
    if op == "~":
        return vmaj == bmaj and vmin == bmin
    raise ValueError(f"unknown spec: {spec}")
