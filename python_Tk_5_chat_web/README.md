# Real-Time Chat Application

A full-stack, real-time chat application built using **Flask** on the
backend and **React (Vite)** on the frontend. It allows users to
register, log in, create or join chat rooms, and send messages instantly
using WebSockets. The app is designed to be simple, fast, and easy to
run locally.

This project is perfect for learning how REST APIs, session-based
authentication, and real-time Socket.IO communication work together in a
single application.

------------------------------------------------------------------------

## Tech Stack

### Backend

-   **Python (Flask)** -- Lightweight web framework for building the
    API.
-   **Flask-SocketIO** -- Enables real-time, bidirectional communication
    between client and server.
-   **Flask-SQLAlchemy** -- ORM for managing the database models.
-   **Flask-CORS** -- Handles cross-origin requests between the frontend
    and backend.
-   **Werkzeug** -- Provides secure password hashing and checking.
-   **SQLite** -- Default database (automatically created on first run).
-   **python-dotenv** -- For managing environment variables.

### Frontend

-   **React (Vite)** -- Fast and modern frontend build tool.
-   **React Router DOM** -- Handles client-side routing and protected
    routes.
-   **Socket.IO Client** -- Connects to the backend for real-time
    messaging.
-   **React Context API** -- Manages authentication and socket state
    globally.
-   **Custom Hooks** -- `useAuth` and `useSocket` for clean logic
    separation.

------------------------------------------------------------------------

## Features

-   **User Registration & Login** -- Secure session-based authentication
    with password hashing.
-   **Protected Routes** -- Only logged-in users can access the chat
    interface.
-   **Room Management** -- Users can create new rooms or join existing
    ones.
-   **Real-Time Messaging** -- Messages are delivered instantly using
    WebSockets.
-   **Message History** -- Fetches the last 500 messages from a room
    when a user enters.
-   **Emoji Support** -- Converts text-based emojis into actual emojis.
-   **Online Presence** -- Tracks active users and shows when someone
    joins or leaves a room.
-   **Responsive UI** -- Clean sidebar, message bubbles, and input area
    for smooth chatting.

------------------------------------------------------------------------

## Project Structure

``` text
├── backend/
│   ├── app/
│   │   ├── models.py              # User, Room, RoomMember, Message models
│   │   ├── routes/
│   │   │   ├── auth.py            # Register, Login, Logout, Me
│   │   │   ├── rooms.py           # List, Create, Join rooms
│   │   │   └── messages.py        # Fetch message history
│   │   └── socket/
│   │       └── events.py          # Socket.IO event handlers
│   ├── run.py                     # Backend entry point
│   └── requirements.txt           # Python dependencies
│
└── frontend/
    ├── src/
    │   ├── components/            # LoadingSpinner, MessageBubble, etc.
    │   ├── context/               # AuthContext, SocketContext
    │   ├── hooks/                 # useAuth, useSocket
    │   ├── pages/                 # Chat, Login, Register
    │   ├── App.jsx                # Routing and layout
    │   └── main.jsx               # React entry point
    └── package.json
```

------------------------------------------------------------------------

## How to Run the Project Locally

### 1. Backend Setup (Flask)

Open a terminal in the project root, then navigate to the backend
folder:

``` bash
cd backend
```

Create a virtual environment:

``` bash
python -m venv venv
```

Activate the virtual environment:

**Windows (PowerShell or Command Prompt):**

``` bash
venv\Scripts\activate
```

**Mac/Linux:**

``` bash
source venv/bin/activate
```

Install the required packages:

``` bash
pip install -r requirements.txt
```

Run the backend server:

``` bash
python run.py
```

The backend will start at **http://127.0.0.1:5000**.

### 2. Frontend Setup (React + Vite)

Open a **new terminal**, navigate to the frontend folder, and install
dependencies:

``` bash
cd frontend
npm install
```

Start the frontend development server:

``` bash
npm run dev
```

The frontend will start at **http://localhost:5173**.

------------------------------------------------------------------------

## API and Socket Connections

-   **REST API:** Handles user registration, login, room retrieval, and
    message-history requests.
-   **Socket.IO:** Handles real-time events such as `enter_room`,
    `leave_room`, `send_message`, and `new_message`.

------------------------------------------------------------------------

## Notes

-   The database tables are created automatically when you run `run.py`
    for the first time.
-   Keep both the frontend and backend servers running simultaneously
    for the application to work properly.
