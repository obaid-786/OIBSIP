import { Crown, Hash, LogOut, MessageSquare, Plus, Search } from 'lucide-react'
import { useState } from 'react'

export default function Sidebar({
  user,
  rooms,
  currentRoomId,
  connected,
  onSelectRoom,
  onCreateRoom,
  onLogout,
}) {
  const [query, setQuery] = useState('')
  const filtered = rooms.filter((r) =>
    r.name.toLowerCase().includes(query.toLowerCase()),
  )

  return (
    <aside className="w-72 shrink-0 bg-slate-900/80 border-r border-slate-800 flex flex-col">
      {/* Brand */}
      <div className="h-16 px-4 border-b border-slate-800 flex items-center gap-2.5">
        <div className="p-1.5 rounded-lg bg-indigo-600">
          <MessageSquare className="w-4 h-4 text-white" />
        </div>
        <div>
          <h1 className="text-sm font-semibold text-slate-100">NexusChat</h1>
          <p className="text-[11px] text-slate-500">Real-time messaging</p>
        </div>
      </div>

      {/* User card */}
      <div className="p-3 border-b border-slate-800 flex items-center gap-3">
        <div className="w-9 h-9 rounded-full bg-indigo-600 flex items-center justify-center text-sm font-semibold text-white">
          {user?.username?.[0]?.toUpperCase() || '?'}
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-slate-100 truncate">
            {user?.username}
          </p>
          <p className="text-[11px] flex items-center gap-1.5 text-slate-500">
            <span
              className={`w-1.5 h-1.5 rounded-full ${
                connected ? 'bg-emerald-400' : 'bg-amber-400'
              }`}
            />
            {connected ? 'Online' : 'Connecting...'}
          </p>
        </div>
        <button
          onClick={onLogout}
          title="Log out"
          className="p-2 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800 transition"
        >
          <LogOut className="w-4 h-4" />
        </button>
      </div>

      {/* Search */}
      <div className="px-3 pt-3">
        <div className="relative">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search rooms"
            className="w-full bg-slate-800/60 border border-slate-700 rounded-lg pl-9 pr-3 py-2 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20"
          />
        </div>
      </div>

      {/* Create / Join */}
      <div className="px-3 py-3">
        <button
          onClick={onCreateRoom}
          className="w-full flex items-center justify-center gap-2 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium transition"
        >
          <Plus className="w-4 h-4" />
          Create or Join Room
        </button>
      </div>

      {/* Room list */}
      <div className="flex-1 overflow-y-auto px-2 pb-4">
        <p className="px-2 py-2 text-[11px] uppercase tracking-wider text-slate-500 font-semibold">
          Your Rooms ({rooms.length})
        </p>

        {filtered.length === 0 && (
          <p className="px-2 py-3 text-xs text-slate-500">
            {rooms.length === 0
              ? 'You have not joined any rooms yet.'
              : 'No rooms match your search.'}
          </p>
        )}

        {filtered.map((room) => (
          <button
            key={room.id}
            onClick={() => onSelectRoom(room)}
            className={`w-full flex items-center gap-2 px-2 py-2 rounded-lg text-sm transition mb-0.5 ${
              currentRoomId === room.id
                ? 'bg-indigo-600/20 text-indigo-200 border border-indigo-500/30'
                : 'text-slate-300 hover:bg-slate-800/70 border border-transparent'
            }`}
          >
            <Hash className="w-4 h-4 text-slate-500 shrink-0" />
            <span className="truncate flex-1 text-left">{room.name}</span>
            {room.is_admin && (
              <Crown
                className="w-3.5 h-3.5 text-amber-300 shrink-0"
                title="You are the admin"
              />
            )}
            {room.is_admin && room.pending_count > 0 && (
              <span
                title="Pending join requests"
                className="min-w-[18px] h-[18px] px-1 rounded-full bg-rose-500 text-white text-[10px] font-semibold flex items-center justify-center shrink-0"
              >
                {room.pending_count}
              </span>
            )}
            <span className="text-[10px] text-slate-500 shrink-0">
              {room.member_count}
            </span>
          </button>
        ))}
      </div>
    </aside>
  )
}
