"""A small query language for the admin product search:
    lamp category:lighting price<5000 tag:sale -discontinued
Words match the name; `field:value` filters; `price<n`, `price>n`; a leading `-` excludes."""
import re

TOKEN = re.compile(r'-?"[^"]*"|\S+')


def parse_query(q):
    words, excluded, filters, price = [], [], {}, {}
    for raw in TOKEN.findall(q):
        neg = raw.startswith("-")
        tok = raw[1:] if neg else raw
        tok = tok.strip('"')
        m = re.fullmatch(r"price([<>])(\d+)", tok)
        if m:
            price["lt" if m.group(1) == "<" else "gt"] = int(m.group(2))
        elif ":" in tok:
            key, value = tok.split(":", 1)
            filters[key.lower()] = value.lower()
        elif neg:
            excluded.append(tok.lower())
        else:
            words.append(tok.lower())
    return {"words": words, "excluded": excluded, "filters": filters, "price": price}


def search(products, q):
    p = parse_query(q)
    out = []
    for prod in products:
        name = prod.name.lower()
        if any(w not in name for w in p["words"]):
            continue
        if any(x in name for x in p["excluded"]):
            continue
        f = p["filters"]
        if "category" in f and prod.category.lower() != f["category"]:
            continue
        if "tag" in f and f["tag"] not in {t.lower() for t in prod.tags}:
            continue
        if "lt" in p["price"] and not prod.price_minor < p["price"]["lt"]:
            continue
        if "gt" in p["price"] and not prod.price_minor > p["price"]["gt"]:
            continue
        out.append(prod)
    return sorted(out, key=lambda x: (x.name.lower(), x.sku))
