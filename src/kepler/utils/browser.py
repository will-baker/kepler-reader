"""Browser utilities."""

import webbrowser
from typing import Sequence


def open_in_browser(url: str) -> bool:
    """Open URL in default browser.

    Args:
        url: URL to open.

    Returns:
        True if successful, False otherwise.
    """
    try:
        webbrowser.open(url)
        return True
    except Exception:
        return False


def open_all_in_browser(urls: Sequence[str]) -> int:
    """Open multiple URLs in browser tabs.

    Args:
        urls: Sequence of URLs to open.

    Returns:
        Number of URLs successfully opened.
    """
    opened = 0
    for url in urls:
        if open_in_browser(url):
            opened += 1
    return opened
