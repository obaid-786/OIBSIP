import { MessageSquare } from 'lucide-react'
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

  const loadRooms = useCallback(async (autoSelect = false) => {
    try {
      const res = await api.get('/api/rooms')
      const joined = res.data.rooms.filter((r) => r.joined)
      setRooms(joined)
      if (autoSelect) {
        setCurrentRoom((prev) => {
          if (prev && joined.some((r) => r.id === prev.id)) {
            const fresh = joined.find((r) => r.id === prev.id)
            return fresh
          }
          return joined[0] || null
        })
      }
    } catch (e) {
      // ignore
    } finally {
      setLoadingRooms(false)
    }
  }, [])

  useEffect(() => {
    loadRooms(true)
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
    await loadRooms(false)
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
          <EmptyState onCreate={() => setModalOpen(true)} />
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

function EmptyState({ onCreate }) {
  return (
    <div className="flex-1 flex flex-col items-center justify-center text-center px-6">
      <div className="w-16 h-16 rounded-2xl bg-slate-800 flex items-center justify-center mb-5">
        <MessageSquare className="w-8 h-8 text-slate-500" />
      </div>
      <h2 className="text-xl font-semibold text-slate-100">No rooms yet</h2>
      <p className="text-sm text-slate-500 mt-1 max-w-sm">
        Create a room or join an existing one to start chatting with others in
        real time.
      </p>
      <button
        onClick={onCreate}
        className="mt-5 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium transition"
      >
        Create or join a room
      </button>
    </div>
  )
}