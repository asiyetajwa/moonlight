from harbor import text


def test_zero_invoices_uses_plural():
    assert text.pluralize(0, "invoice") == "0 invoices"
