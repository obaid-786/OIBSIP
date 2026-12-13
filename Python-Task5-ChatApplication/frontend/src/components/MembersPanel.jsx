import { Check, Crown, UserMinus, X } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'

import api from '../services/api'

export default function MembersPanel({
  open,
  room,
  currentUserId,
  refreshKey,
  onClose,
  onChanged,
}) {
  const [members, setMembers] = useState([])
  const [requests, setRequests] = useState([])
  const [online, setOnline] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState(null)

  const roomId = room?.id
  const isAdmin = !!room?.is_admin

  const load = useCallback(async () => {
    if (!roomId) return
    try {
      const m = await api.get(`/api/rooms/${roomId}/members`)
      setMembers(m.data.members)
      setOnline(m.data.online)
      if (isAdmin) {
        const r = await api.get(`/api/rooms/${roomId}/requests`)
        setRequests(r.data.requests)
      } else {
        setRequests([])
      }
      setError('')
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to load members')
    } finally {
      setLoading(false)
    }
  }, [roomId, isAdmin])

  useEffect(() => {
    if (open) load()
  }, [open, load, refreshKey])

  useEffect(() => {
    if (open) setLoading(true)
  }, [open, roomId])

  if (!open || !room) return null

  const act = async (userId, fn) => {
    setBusyId(userId)
    setError('')
    try {
      await fn()
      await load()
      onChanged?.()
    } catch (err) {
      setError(err.response?.data?.error || 'Action failed')
    } finally {
      setBusyId(null)
    }
  }

  const approve = (u) =>
    act(u.user_id, () =>
      api.post(`/api/rooms/${roomId}/requests/${u.user_id}/approve`),
    )
  const reject = (u) =>
    act(u.user_id, () =>
      api.post(`/api/rooms/${roomId}/requests/${u.user_id}/reject`),
    )
  const kick = (m) => {
    if (!window.confirm(`Remove ${m.username} from #${room.name}?`)) return
    act(m.user_id, () =>
      api.delete(`/api/rooms/${roomId}/members/${m.user_id}`),
    )
  }

  return (
    <div className="fixed inset-0 z-40 flex justify-end bg-black/50 backdrop-blur-sm">
      <div className="w-full max-w-sm h-full bg-slate-900 border-l border-slate-800 flex flex-col shadow-2xl">
        <div className="h-16 px-5 border-b border-slate-800 flex items-center justify-between shrink-0">
          <div>
            <h3 className="text-sm font-semibold text-slate-100">
              Members of #{room.name}
            </h3>
            <p className="text-[11px] text-slate-500">
              {members.length} member{members.length === 1 ? '' : 's'} ·{' '}
              {online} online in room
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-5">
          {error && <p className="text-xs text-rose-400">{error}</p>}

          {isAdmin && (
            <section>
              <p className="text-[11px] uppercase tracking-wider text-slate-500 font-semibold mb-2">
                Join requests ({requests.length})
              </p>
              {requests.length === 0 ? (
                <p className="text-xs text-slate-500">No pending requests.</p>
              ) : (
                <div className="space-y-2">
                  {requests.map((u) => (
                    <div
                      key={u.user_id}
                      className="flex items-center gap-2 p-2.5 rounded-lg bg-slate-800/50 border border-slate-800"
                    >
                      <Avatar name={u.username} />
                      <span className="flex-1 min-w-0 truncate text-sm text-slate-200">
                        {u.username}
                      </span>
                      <button
                        onClick={() => approve(u)}
                        disabled={busyId === u.user_id}
                        title="Approve"
                        className="p-1.5 rounded-md bg-emerald-600/20 text-emerald-300 hover:bg-emerald-600/30 disabled:opacity-60 transition"
                      >
                        <Check className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => reject(u)}
                        disabled={busyId === u.user_id}
                        title="Reject"
                        className="p-1.5 rounded-md bg-rose-600/20 text-rose-300 hover:bg-rose-600/30 disabled:opacity-60 transition"
                      >
                        <X className="w-4 h-4" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </section>
          )}

          <section>
            <p className="text-[11px] uppercase tracking-wider text-slate-500 font-semibold mb-2">
              Members
            </p>
            {loading && members.length === 0 ? (
              <p className="text-xs text-slate-500">Loading...</p>
            ) : (
              <div className="space-y-2">
                {members.map((m) => (
                  <div
                    key={m.user_id}
                    className="flex items-center gap-2 p-2.5 rounded-lg bg-slate-800/50 border border-slate-800"
                  >
                    <Avatar name={m.username} />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm text-slate-200 truncate flex items-center gap-1.5">
                        {m.username}
                        {m.user_id === currentUserId && (
                          <span className="text-[10px] text-slate-500">
                            (you)
                          </span>
                        )}
                        {m.role === 'admin' && (
                          <span className="inline-flex items-center gap-1 text-[10px] text-amber-300">
                            <Crown className="w-3 h-3" /> Admin
                          </span>
                        )}
                      </p>
                      <p className="text-[11px] flex items-center gap-1.5 text-slate-500">
                        <span
                          className={`w-1.5 h-1.5 rounded-full ${
                            m.online ? 'bg-emerald-400' : 'bg-slate-600'
                          }`}
                        />
                        {m.online ? 'In room' : 'Away'}
                      </p>
                    </div>
                    {isAdmin && m.role !== 'admin' && (
                      <button
                        onClick={() => kick(m)}
                        disabled={busyId === m.user_id}
                        title="Remove from room"
                        className="p-1.5 rounded-md text-rose-300 hover:bg-rose-600/20 disabled:opacity-60 transition"
                      >
                        <UserMinus className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  )
}

function Avatar({ name }) {
  return (
    <div className="w-8 h-8 shrink-0 rounded-full bg-indigo-600 flex items-center justify-center text-xs font-semibold text-white">
      {name?.[0]?.toUpperCase() || '?'}
    </div>
  )
}
