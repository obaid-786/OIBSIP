import { formatTime } from '../utils/formatDate'

export default function MessageBubble({ message, isOwn }) {
  const initial = (message.username || '?')[0].toUpperCase()

  return (
    <div className={`flex gap-3 ${isOwn ? 'flex-row-reverse' : ''}`}>
      <div
        className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-semibold shrink-0 ${
          isOwn ? 'bg-indigo-600 text-white' : 'bg-slate-700 text-slate-200'
        }`}
      >
        {initial}
      </div>

      <div
        className={`max-w-[75%] flex flex-col ${
          isOwn ? 'items-end' : 'items-start'
        }`}
      >
        <div className="flex items-center gap-2 mb-1 px-1">
          <span className="text-xs font-medium text-slate-300">
            {message.username}
          </span>
          <span className="text-[10px] text-slate-500">
            {formatTime(message.timestamp)}
          </span>
        </div>
        <div
          className={`px-3.5 py-2 rounded-2xl text-sm break-words whitespace-pre-wrap ${
            isOwn
              ? 'bg-indigo-600 text-white rounded-tr-sm'
              : 'bg-slate-800 text-slate-100 rounded-tl-sm'
          }`}
        >
          {message.content}
        </div>
      </div>
    </div>
  )
}