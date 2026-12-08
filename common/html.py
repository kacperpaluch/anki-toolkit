import html
import re

# Line and block boundaries separate words; inline tags (<b>c</b>at) do not.
_BREAKS = re.compile(
    r"<\s*(?:br|/?(?:div|p|li|ul|ol|tr|td|th|table|blockquote|h[1-6]))\b[^>]*>", re.IGNORECASE)
_SOUND = re.compile(r"\[sound:[^\]]*\]")


def clean_html(text: str) -> str:
    raw = _BREAKS.sub(" ", text or "")
    raw = re.sub(r"<[^<]+?>", "", raw)
    return html.unescape(raw).strip()


def clean_html_normalized(text: str) -> str:
    return re.sub(r"\s+", " ", clean_html(text)).strip()


_HTML_LINES = re.compile(r"<\s*(?:br|div|p|li)\b", re.IGNORECASE)


def text_to_html(text: str) -> str:
    """A model's answer as field HTML: **bold** → <b>, line breaks → <br>.

    Anki shows a bare newline as a space. An answer that already lays out its
    lines with HTML (e.g. "<br><br>" asked for by the prompt) keeps them as is,
    so a newline written after its <br> does not double the break.
    """
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text or "")
    if not _HTML_LINES.search(text):
        text = re.sub(r"\r?\n", "<br>", text)
    return text


def strip_sound_tags(text: str) -> str:
    """Anki audio references are not words to look up or read aloud."""
    return _SOUND.sub("", text or "")
