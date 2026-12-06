import { io } from 'socket.io-client'
import { API_BASE } from './api'

let socketInstance = null

export function getSocket() {
  if (!socketInstance) {
    socketInstance = io(API_BASE, {
      withCredentials: true,
      autoConnect: false,
      transports: ['websocket', 'polling'],
      reconnection: true,
      reconnectionAttempts: Infinity,
      reconnectionDelay: 1000,
      reconnectionDelayMax: 5000,
    })
  }
  return socketInstance
}

export function disconnectSocket() {
  if (socketInstance) {
    socketInstance.disconnect()
    socketInstance = null
  }
}