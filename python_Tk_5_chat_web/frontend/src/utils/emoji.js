export const EMOJI_MAP = {
  ':smile:': '😄',
  ':heart:': '❤️',
  ':thumbsup:': '👍',
  ':fire:': '🔥',
  ':laugh:': '😂',
  ':rocket:': '🚀',
  ':wave:': '👋',
}

export function convertEmoji(text) {
  if (!text) return text
  let out = text
  for (const [code, emoji] of Object.entries(EMOJI_MAP)) {
    out = out.split(code).join(emoji)
  }
  return out
}