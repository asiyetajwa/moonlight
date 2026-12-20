from harbor import text


def test_pluralize_zero_uses_plural():
    assert text.pluralize(0, "invoice") == "0 invoices"


def test_pluralize_one_uses_singular():
    assert text.pluralize(1, "invoice") == "1 invoice"


def test_pluralize_many_uses_plural():
    assert text.pluralize(2, "invoice") == "2 invoices"
