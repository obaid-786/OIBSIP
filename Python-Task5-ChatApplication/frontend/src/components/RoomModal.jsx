import { Check, Clock, Hash, Plus, X } from 'lucide-react'
import { useEffect, useState } from 'react'

import api from '../services/api'

export default function RoomModal({ open, onClose, onJoined, onRequested }) {
  const [tab, setTab] = useState('create')
  const [rooms, setRooms] = useState([])
  const [name, setName] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const load = async () => {
    try {
      const res = await api.get('/api/rooms')
      setRooms(res.data.rooms)
    } catch {
      // ignore
    }
  }

  useEffect(() => {
    if (open) {
      setError('')
      load()
    }
  }, [open])

  if (!open) return null

  const create = async (e) => {
    e.preventDefault()
    setError('')
    const n = name.trim()
    if (!n) {
      setError('Room name is required')
      return
    }
    if (!/^[a-zA-Z0-9_-]+$/.test(n)) {
      setError('Use only letters, numbers, "_" and "-"')
      return
    }
    setBusy(true)
    try {
      const res = await api.post('/api/rooms', { name: n })
      onJoined(res.data.room)
      setName('')
      onClose()
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to create room')
    } finally {
      setBusy(false)
    }
  }

  // Joining now sends a request that the room admin must approve.
  const requestJoin = async (room) => {
    setError('')
    setBusy(true)
    try {
      const res = await api.post(`/api/rooms/${room.id}/join`)
      const updated = res.data.room
      if (updated.my_status === 'approved') {
        onJoined(updated)
        onClose()
      } else {
        await load()
        onRequested?.(updated)
      }
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to send join request')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-2xl shadow-2xl overflow-hidden">
        <div className="flex items-center justify-between p-5 border-b border-slate-800">
          <h3 className="text-base font-semibold text-slate-100">Rooms</h3>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex border-b border-slate-800">
          <button
            onClick={() => setTab('create')}
            className={`flex-1 py-2.5 text-sm font-medium transition ${
              tab === 'create'
                ? 'text-indigo-300 border-b-2 border-indigo-500'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <span className="inline-flex items-center gap-1.5">
              <Plus className="w-3.5 h-3.5" /> Create
            </span>
          </button>
          <button
            onClick={() => setTab('browse')}
            className={`flex-1 py-2.5 text-sm font-medium transition ${
              tab === 'browse'
                ? 'text-indigo-300 border-b-2 border-indigo-500'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Browse
          </button>
        </div>

        <div className="p-5">
          {tab === 'create' ? (
            <form onSubmit={create} className="space-y-3">
              <label className="block text-xs text-slate-400">Room name</label>
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. general"
                maxLength={64}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20"
              />
              <p className="text-[11px] text-slate-500">
                You will be the admin of this room and approve who can join.
              </p>
              {error && <p className="text-xs text-rose-400">{error}</p>}
              <button
                type="submit"
                disabled={busy}
                className="w-full py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium transition disabled:opacity-60"
              >
                {busy ? 'Creating...' : 'Create room'}
              </button>
            </form>
          ) : (
            <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
              {rooms.length === 0 && (
                <p className="text-sm text-slate-500 text-center py-6">
                  No rooms yet. Create one!
                </p>
              )}
              {rooms.map((r) => (
                <div
                  key={r.id}
                  className="flex items-center justify-between p-2.5 rounded-lg bg-slate-800/50 border border-slate-800"
                >
                  <div className="flex items-center gap-2 min-w-0">
                    <Hash className="w-4 h-4 text-slate-500 shrink-0" />
                    <span className="text-sm text-slate-200 truncate">
                      {r.name}
                    </span>
                    <span className="text-[10px] text-slate-500 shrink-0">
                      {r.member_count}
                    </span>
                  </div>
                  {r.joined ? (
                    <span className="text-xs text-emerald-400 flex items-center gap-1 shrink-0">
                      <Check className="w-3.5 h-3.5" /> Joined
                    </span>
                  ) : r.my_status === 'pending' ? (
                    <span className="text-xs text-amber-300 flex items-center gap-1 shrink-0">
                      <Clock className="w-3.5 h-3.5" /> Requested
                    </span>
                  ) : (
                    <button
                      onClick={() => requestJoin(r)}
                      disabled={busy}
                      className="text-xs px-2.5 py-1 rounded-md bg-indigo-600 hover:bg-indigo-500 text-white disabled:opacity-60 transition shrink-0"
                    >
                      Request to join
                    </button>
                  )}
                </div>
              ))}
              {error && <p className="text-xs text-rose-400">{error}</p>}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
