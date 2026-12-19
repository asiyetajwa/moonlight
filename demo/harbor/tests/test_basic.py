from datetime import date

from harbor import cache, csvio, dates, invoice, money, paginate, ratelimit, retry, semver, text, units


def test_money_format():
    assert money.format_money(1250, "USD") == "12.50 USD"
    assert money.to_minor("10.00", "USD") == 1000


def test_split():
    assert sum(money.split_evenly(1000, 3)) == 1000


def test_invoice_simple():
    inv = invoice.Invoice("USD").add(invoice.Line("Seat", 1000, 2))
    assert inv.total() == 2000


def test_add_months_simple():
    assert dates.add_months(date(2026, 3, 15), 1) == date(2026, 4, 15)


def test_business_day():
    assert dates.is_business_day(date(2026, 12, 18))
    assert not dates.is_business_day(date(2026, 12, 19))


def test_slugify():
    assert text.slugify("Hello World") == "hello-world"


def test_truncate_short():
    assert text.truncate("short", 10) == "short"


def test_semver_compare():
    assert semver.compare("1.2.3", "1.2.4") == -1
    assert semver.bump("1.2.3", "patch") == "1.2.4"


def test_paginate():
    assert paginate.page_slice(list(range(10)), 1, 3) == [0, 1, 2]


def test_cache_basic():
    c = cache.LRUCache(2)
    c.set("a", 1)
    assert c.get("a") == 1


def test_bucket():
    t = [0.0]
    b = ratelimit.TokenBucket(1, 1, 2, lambda: t[0])
    assert b.allow()


def test_csv():
    rows = csvio.parse_rows("a,b\n1,2\n")
    assert rows == [{"a": "1", "b": "2"}]


def test_retry_ok():
    assert retry.retry(lambda: 5) == 5


def test_units():
    assert units.parse_duration("1h") == 3600
