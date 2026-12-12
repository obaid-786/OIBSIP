import { MessageSquare } from 'lucide-react'
import { useEffect, useRef } from 'react'

import LoadingSpinner from './LoadingSpinner'
import MessageBubble from './MessageBubble'

export default function MessageList({
  messages,
  loading,
  currentUserId,
  roomName,
}) {
  const scrollRef = useRef(null)

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [messages])

  if (loading) return <LoadingSpinner />

  if (messages.length === 0) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center text-center px-6">
        <div className="w-14 h-14 rounded-2xl bg-slate-800 flex items-center justify-center mb-4">
          <MessageSquare className="w-7 h-7 text-slate-500" />
        </div>
        <h3 className="text-lg font-semibold text-slate-100">
          Welcome to #{roomName}
        </h3>
        <p className="text-sm text-slate-500 mt-1 max-w-sm">
          This is the beginning of your conversation. Send the first message to
          get started.
        </p>
      </div>
    )
  }

  return (
    <div
      ref={scrollRef}
      className="flex-1 overflow-y-auto px-4 py-4 space-y-3"
    >
      {messages.map((m) => (
        <MessageBubble key={m.id} message={m} isOwn={m.user_id === currentUserId} />
      ))}
    </div>
  )
}