import csv
import io


def parse_rows(text, required=()):
    """Parse CSV text with a header row into dicts, stripping whitespace around values."""
    reader = csv.DictReader(io.StringIO(text))
    rows = []
    for row in reader:
        clean = {k.strip(): (v or "").strip() for k, v in row.items() if k is not None}
        missing = [c for c in required if not clean.get(c)]
        if missing:
            raise ValueError(f"row {reader.line_num}: missing {', '.join(missing)}")
        rows.append(clean)
    return rows


def to_csv(rows, columns):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=columns, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return out.getvalue()
