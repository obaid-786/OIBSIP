import { Crown, Hash, Trash2, Users, Wifi, WifiOff } from 'lucide-react'

export default function ChatHeader({
  room,
  connected,
  onOpenMembers,
  onDeleteRoom,
}) {
  if (!room) return null
  return (
    <div className="h-16 px-5 border-b border-slate-800 flex items-center justify-between bg-slate-900/60 backdrop-blur">
      <div className="flex items-center gap-3 min-w-0">
        <div className="p-2 rounded-lg bg-slate-800 text-slate-300">
          <Hash className="w-4 h-4" />
        </div>
        <div className="min-w-0">
          <h2 className="text-sm font-semibold text-slate-100 truncate flex items-center gap-1.5">
            {room.name}
            {room.is_admin && (
              <span className="inline-flex items-center gap-1 text-[10px] font-medium text-amber-300">
                <Crown className="w-3 h-3" /> Admin
              </span>
            )}
          </h2>
          <p className="text-[11px] text-slate-500 flex items-center gap-1.5">
            <Users className="w-3 h-3" />
            {room.member_count} member{room.member_count === 1 ? '' : 's'}
          </p>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <button
          onClick={onOpenMembers}
          className="relative flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs text-slate-300 hover:text-slate-100 hover:bg-slate-800 transition"
        >
          <Users className="w-4 h-4" />
          Members
          {room.is_admin && room.pending_count > 0 && (
            <span className="min-w-[18px] h-[18px] px-1 rounded-full bg-rose-500 text-white text-[10px] font-semibold flex items-center justify-center">
              {room.pending_count}
            </span>
          )}
        </button>

        {room.is_admin && (
          <button
            onClick={onDeleteRoom}
            title="Delete room"
            className="p-2 rounded-lg text-slate-400 hover:text-rose-300 hover:bg-rose-600/10 transition"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        )}

        <div
          className={`hidden sm:flex items-center gap-1.5 text-[11px] font-medium ${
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
    </div>
  )
}
