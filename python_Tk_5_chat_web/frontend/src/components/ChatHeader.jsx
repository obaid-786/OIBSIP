import { Hash, Users, Wifi, WifiOff } from 'lucide-react'

export default function ChatHeader({ room, connected }) {
  if (!room) return null
  return (
    <div className="h-16 px-5 border-b border-slate-800 flex items-center justify-between bg-slate-900/60 backdrop-blur">
      <div className="flex items-center gap-3 min-w-0">
        <div className="p-2 rounded-lg bg-slate-800 text-slate-300">
          <Hash className="w-4 h-4" />
        </div>
        <div className="min-w-0">
          <h2 className="text-sm font-semibold text-slate-100 truncate">
            {room.name}
          </h2>
          <p className="text-[11px] text-slate-500 flex items-center gap-1.5">
            <Users className="w-3 h-3" />
            {room.member_count} member{room.member_count === 1 ? '' : 's'}
          </p>
        </div>
      </div>

      <div
        className={`flex items-center gap-1.5 text-[11px] font-medium ${
          connected ? 'text-emerald-400' : 'text-amber-400'
        }`}
      >
        {connected ? (
          <Wifi className="w-3.5 h-3.5" />
        ) : (
          <WifiOff className="w-3.5 h-3.5" />
        )}
        {connected ? 'Connected' : 'Reconnecting...'}
      </div>
    </div>
  )
}