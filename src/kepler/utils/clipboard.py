"""Clipboard utilities."""

from typing import Optional


def copy_to_clipboard(text: str) -> bool:
    """Copy text to system clipboard.

    Args:
        text: Text to copy.

    Returns:
        True if successful, False otherwise.
    """
    try:
        import pyperclip
        pyperclip.copy(text)
        return True
    except Exception:
        return False


def copy_markdown_link(title: str, url: str) -> bool:
    """Copy markdown link to clipboard.

    Args:
        title: Link title.
        url: Link URL.

    Returns:
        True if successful, False otherwise.
    """
    markdown = f"[{title}]({url})"
    return copy_to_clipboard(markdown)


def get_clipboard_text() -> Optional[str]:
    """Get text from clipboard.

    Returns:
        Clipboard text or None.
    """
    try:
        import pyperclip
        return pyperclip.paste()
    except Exception:
        return None
