import { createContext, useEffect, useState } from 'react'

import useAuth from '../hooks/useAuth'
import { disconnectSocket, getSocket } from '../services/socket'

export const SocketContext = createContext({ socket: null, connected: false })

export function SocketProvider({ children }) {
  const { user } = useAuth()
  const [socket, setSocket] = useState(null)
  const [connected, setConnected] = useState(false)

  useEffect(() => {
    if (!user) {
      disconnectSocket()
      setSocket(null)
      setConnected(false)
      return
    }

    const s = getSocket()
    setSocket(s)
    if (!s.connected) s.connect()
    if (s.connected) setConnected(true)

    const onConnect = () => setConnected(true)
    const onDisconnect = () => setConnected(false)

    s.on('connect', onConnect)
    s.on('disconnect', onDisconnect)

    return () => {
      s.off('connect', onConnect)
      s.off('disconnect', onDisconnect)
    }
  }, [user])

  return (
    <SocketContext.Provider value={{ socket, connected }}>
      {children}
    </SocketContext.Provider>
  )
}