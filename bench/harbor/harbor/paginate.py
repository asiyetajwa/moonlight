import math


def page_count(total, per_page):
    if per_page <= 0:
        raise ValueError("per_page must be positive")
    return max(1, math.ceil(total / per_page))


def page_slice(items, page, per_page):
    """Return items for a 1-based page number."""
    if page < 1:
        raise ValueError("page starts at 1")
    start = (page - 1) * per_page
    return items[start:start + per_page]


def page_window(current, total_pages, width=5):
    """Page numbers to show in a pager, centred on the current page."""
    width = min(width, total_pages)
    start = max(1, current - width // 2)
    end = start + width - 1
    if end > total_pages:
        end = total_pages
        start = end - width + 1
    return list(range(start, end + 1))
