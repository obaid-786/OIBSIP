EMOJI_SHORTCODES: dict[str, str] = {
    ":smile:": "😄",
    ":heart:": "❤️",
    ":thumbsup:": "👍",
    ":fire:": "🔥",
    ":laugh:": "😂",
    ":rocket:": "🚀",
    ":wave:": "👋",
}


def convert_emoji(text: str) -> str:
    """Replace all known :shortcode: tokens with Unicode emoji."""
    if not text:
        return text
    for code, emoji in EMOJI_SHORTCODES.items():
        text = text.replace(code, emoji)
    return text