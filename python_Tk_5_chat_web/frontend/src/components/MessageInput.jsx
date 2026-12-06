import { Send, Smile } from 'lucide-react'
import { useRef, useState } from 'react'

import { EMOJI_MAP } from '../utils/emoji'

export default function MessageInput({ onSend, disabled }) {
  const [text, setText] = useState('')
  const [showEmoji, setShowEmoji] = useState(false)
  const inputRef = useRef(null)

  const submit = (e) => {
    e.preventDefault()
    const v = text.trim()
    if (!v || disabled) return
    onSend(v)
    setText('')
    setShowEmoji(false)
    inputRef.current?.focus()
  }

  const insertEmoji = (code) => {
    setText((prev) => (prev ? `${prev} ${code} ` : `${code} `))
    setShowEmoji(false)
    inputRef.current?.focus()
  }

  return (
    <form
      onSubmit={submit}
      className="p-3 border-t border-slate-800 bg-slate-900/80"
    >
      <div className="relative flex items-end gap-2">
        <div className="relative">
          <button
            type="button"
            onClick={() => setShowEmoji((s) => !s)}
            className="p-2.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-slate-200 transition"
            title="Emoji"
          >
            <Smile className="w-4 h-4" />
          </button>
          {showEmoji && (
            <div className="absolute bottom-12 left-0 bg-slate-800 border border-slate-700 rounded-xl p-2 grid grid-cols-4 gap-1 shadow-2xl z-20">
              {Object.entries(EMOJI_MAP).map(([code, emoji]) => (
                <button
                  key={code}
                  type="button"
                  onClick={() => insertEmoji(code)}
                  title={code}
                  className="w-9 h-9 rounded-lg hover:bg-slate-700 flex items-center justify-center text-lg"
                >
                  {emoji}
                </button>
              ))}
            </div>
          )}
        </div>

        <input
          ref={inputRef}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Type a message... (:smile: for emoji)"
          disabled={disabled}
          maxLength={2000}
          className="flex-1 bg-slate-800/70 border border-slate-700 rounded-xl px-4 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 disabled:opacity-60"
        />

        <button
          type="submit"
          disabled={disabled || !text.trim()}
          className="p-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 disabled:cursor-not-allowed text-white transition"
          title="Send"
        >
          <Send className="w-4 h-4" />
        </button>
      </div>
    </form>
  )
}