import { Hash, MessageSquare } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import ChatHeader from '../components/ChatHeader.jsx'
import LoadingSpinner from '../components/LoadingSpinner.jsx'
import MessageInput from '../components/MessageInput.jsx'
import MessageList from '../components/MessageList.jsx'
import RoomModal from '../components/RoomModal.jsx'
import Sidebar from '../components/Sidebar.jsx'
import useAuth from '../hooks/useAuth.js'
import useSocket from '../hooks/useSocket.js'
import api from '../services/api.js'
import { convertEmoji } from '../utils/emoji.js'

export default function Chat() {
  const { user, logout } = useAuth()
  const { socket, connected } = useSocket()
  const navigate = useNavigate()

  const [rooms, setRooms] = useState([])
  const [currentRoom, setCurrentRoom] = useState(null)
  const [messages, setMessages] = useState([])
  const [loadingMessages, setLoadingMessages] = useState(false)
  const [loadingRooms, setLoadingRooms] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)

  const currentRoomIdRef = useRef(null)
  useEffect(() => {
    currentRoomIdRef.current = currentRoom?.id ?? null
  }, [currentRoom])

  // Loads the user's rooms. It never opens a room by itself: it only
  // refreshes the open room's data (or closes it if you left that room).
  const loadRooms = useCallback(async () => {
    try {
      const res = await api.get('/api/rooms')
      const joined = res.data.rooms.filter((r) => r.joined)
      setRooms(joined)
      setCurrentRoom((prev) => {
        if (!prev) return null
        return joined.find((r) => r.id === prev.id) || null
      })
    } catch (e) {
      // ignore
    } finally {
      setLoadingRooms(false)
    }
  }, [])

  useEffect(() => {
    loadRooms()
  }, [loadRooms])

  // Join the Socket.IO group for the active room (and re-join on reconnect)
  useEffect(() => {
    if (!socket || !currentRoom) return
    const enter = () => socket.emit('enter_room', { room_id: currentRoom.id })
    if (socket.connected) enter()
    socket.on('connect', enter)
    return () => {
      socket.off('connect', enter)
    }
  }, [socket, currentRoom?.id])

  // Load message history when the active room changes
  useEffect(() => {
    if (!currentRoom) {
      setMessages([])
      return
    }
    let cancelled = false
    setLoadingMessages(true)
    api
      .get(`/api/messages/${currentRoom.id}`)
      .then((res) => {
        if (!cancelled) setMessages(res.data.messages)
      })
      .catch(() => {
        if (!cancelled) setMessages([])
      })
      .finally(() => {
        if (!cancelled) setLoadingMessages(false)
      })
    return () => {
      cancelled = true
    }
  }, [currentRoom?.id])

  // Listen for incoming messages
  useEffect(() => {
    if (!socket) return
    const onNewMessage = (msg) => {
      if (msg.room_id === currentRoomIdRef.current) {
        setMessages((prev) => [...prev, msg])
      }
      if (
        msg.user_id !== user.id &&
        typeof document !== 'undefined' &&
        document.visibilityState !== 'visible' &&
        typeof Notification !== 'undefined' &&
        Notification.permission === 'granted'
      ) {
        try {
          new Notification(`New message from ${msg.username}`, {
            body: msg.content,
            tag: `room-${msg.room_id}`,
          })
        } catch {
          // ignore
        }
      }
    }

    socket.on('new_message', onNewMessage)
    return () => socket.off('new_message', onNewMessage)
  }, [socket, user?.id])

  // Request notification permission on the first user interaction
  useEffect(() => {
    if (
      typeof Notification !== 'undefined' &&
      Notification.permission === 'default'
    ) {
      const handler = () => {
        Notification.requestPermission().catch(() => {})
        window.removeEventListener('click', handler)
      }
      window.addEventListener('click', handler, { once: true })
      return () => window.removeEventListener('click', handler)
    }
  }, [])

  const handleSend = (text) => {
    if (!socket || !currentRoom) return
    const content = convertEmoji(text)
    socket.emit('send_message', { room_id: currentRoom.id, content })
  }

  const handleRoomJoined = async (room) => {
    await loadRooms()
    setCurrentRoom(room)
  }

  const handleLogout = async () => {
    await logout()
    navigate('/login', { replace: true })
  }

  if (loadingRooms) return <LoadingSpinner fullScreen />

  return (
    <div className="h-screen flex bg-slate-950 text-slate-100">
      <div className="hidden md:flex">
        <Sidebar
          user={user}
          rooms={rooms}
          currentRoomId={currentRoom?.id}
          connected={connected}
          onSelectRoom={setCurrentRoom}
          onCreateRoom={() => setModalOpen(true)}
          onLogout={handleLogout}
        />
      </div>

      <main className="flex-1 flex flex-col min-w-0">
        {currentRoom ? (
          <>
            <ChatHeader room={currentRoom} connected={connected} />
            <MessageList
              messages={messages}
              loading={loadingMessages}
              currentUserId={user.id}
              roomName={currentRoom.name}
            />
            <MessageInput onSend={handleSend} disabled={!connected} />
          </>
        ) : (
          <EmptyState
            rooms={rooms}
            onSelectRoom={setCurrentRoom}
            onCreate={() => setModalOpen(true)}
          />
        )}
      </main>

      <RoomModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        onJoined={handleRoomJoined}
      />
    </div>
  )
}

function EmptyState({ rooms, onSelectRoom, onCreate }) {
  const hasRooms = rooms.length > 0

  return (
    <div className="flex-1 flex flex-col items-center justify-center text-center px-6">
      <div className="w-16 h-16 rounded-2xl bg-slate-800 flex items-center justify-center mb-5">
        <MessageSquare className="w-8 h-8 text-slate-500" />
      </div>
      <h2 className="text-xl font-semibold text-slate-100">
        {hasRooms ? 'Select a room to start chatting' : 'No rooms yet'}
      </h2>
      <p className="text-sm text-slate-500 mt-1 max-w-sm">
        {hasRooms
          ? 'Pick a room, or create or join a new one.'
          : 'Create a room or join an existing one to start chatting with others in real time.'}
      </p>

      {/* The sidebar is hidden on mobile, so list the rooms here instead */}
      {hasRooms && (
        <div className="md:hidden mt-5 w-full max-w-sm space-y-1.5">
          {rooms.map((room) => (
            <button
              key={room.id}
              onClick={() => onSelectRoom(room)}
              className="w-full flex items-center gap-2 px-3 py-2.5 rounded-lg bg-slate-800/70 hover:bg-slate-800 text-sm text-slate-200 transition"
            >
              <Hash className="w-4 h-4 text-slate-500 shrink-0" />
              <span className="truncate flex-1 text-left">{room.name}</span>
              <span className="text-[10px] text-slate-500 shrink-0">
                {room.member_count}
              </span>
            </button>
          ))}
        </div>
      )}

      <button
        onClick={onCreate}
        className="mt-5 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium transition"
      >
        Create or join a room
      </button>
    </div>
  )
}