# Real-Time Chat Application

A full-stack, real-time chat application built using **Flask** on the
backend and **React (Vite)** on the frontend. It allows users to
register, log in, create or join chat rooms, and send messages instantly
using WebSockets. The app is designed to be simple, fast, and easy to
run locally or deploy to the cloud.

This project is perfect for learning how REST APIs, session-based
authentication, and real-time Socket.IO communication work together in a
single application.

------------------------------------------------------------------------

## Live Demo

| Service  | URL                                  |
|----------|--------------------------------------|
| Frontend | https://oibsip-pearl.vercel.app/     |
| Backend  | https://oibsip-g0q5.onrender.com     |

> **Note:** The backend runs on Render's free tier, so it goes to sleep
> after a period of inactivity. The first request after a long gap may
> take up to a minute to respond while the server wakes up.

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
-   **SQLite** -- Default database for local development
    (automatically created on first run).
-   **PostgreSQL (Supabase)** -- Persistent database used in
    production.
-   **psycopg2** -- PostgreSQL driver for SQLAlchemy.
-   **Gunicorn + gevent / gevent-websocket** -- Production server with
    WebSocket support.
-   **python-dotenv** -- For managing environment variables.

### Frontend

-   **React (Vite)** -- Fast and modern frontend build tool.
-   **React Router DOM** -- Handles client-side routing and protected
    routes.
-   **Axios** -- HTTP client for calling the REST API (with cookies).
-   **Socket.IO Client** -- Connects to the backend for real-time
    messaging.
-   **React Context API** -- Manages authentication and socket state
    globally.
-   **Custom Hooks** -- `useAuth` and `useSocket` for clean logic
    separation.

### Hosting

-   **Vercel** -- Frontend hosting.
-   **Render** -- Backend hosting (Flask + Socket.IO).
-   **Supabase** -- Managed PostgreSQL database.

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
│   │   ├── __init__.py            # App factory (CORS, DB, Socket.IO setup)
│   │   ├── config.py              # Configuration (env vars, DB, cookies)
│   │   ├── models.py              # User, Room, RoomMember, Message models
│   │   ├── routes/
│   │   │   ├── auth.py            # Register, Login, Logout, Me
│   │   │   ├── rooms.py           # List, Create, Join rooms
│   │   │   └── messages.py        # Fetch message history
│   │   ├── sockets/
│   │   │   └── events.py          # Socket.IO event handlers
│   │   └── utils/
│   │       └── emoji.py           # Text-to-emoji conversion
│   ├── instance/                  # Local SQLite database (development only)
│   ├── run.py                     # Backend entry point
│   └── requirements.txt           # Python dependencies
│
└── frontend/
    ├── src/
    │   ├── components/            # LoadingSpinner, MessageBubble, etc.
    │   ├── context/               # AuthContext, SocketContext
    │   ├── hooks/                 # useAuth, useSocket
    │   ├── pages/                 # Chat, Login, Register
    │   ├── services/              # api.js (Axios), socket.js (Socket.IO)
    │   ├── utils/                 # emoji.js, formatDate.js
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

By default, no environment variables are needed locally. The app uses a
SQLite database stored at `backend/instance/chat.db`.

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

## Environment Variables

### Backend

| Variable       | Description                                              | Default (local)                   |
|----------------|----------------------------------------------------------|-----------------------------------|
| `DATABASE_URL` | PostgreSQL connection string (production)                | `sqlite:///chat.db`               |
| `SECRET_KEY`   | Long random string used to sign session cookies          | `dev-secret-key-change-me-...`    |
| `FRONTEND_URL` | Exact frontend URL, used for CORS (no trailing slash)    | `http://localhost:5173`           |

### Frontend

| Variable        | Description                                            | Default (local)          |
|-----------------|--------------------------------------------------------|--------------------------|
| `VITE_API_URL`  | Backend URL (no trailing slash). Set before building.  | `http://localhost:5000`  |

------------------------------------------------------------------------

## Deployment

The app is deployed with the frontend on **Vercel**, the backend on
**Render**, and the database on **Supabase (PostgreSQL)**.

### 1. Database (Supabase)

1.  Create a Supabase project and set a database password (letters and
    numbers only, so it does not need URL-encoding).
2.  Open **Connect** and copy the **Session pooler** connection string.
3.  Replace the password placeholder with your real password and remove
    the square brackets:

``` text
postgresql://postgres.<project-id>:<your-password>@<region>.pooler.supabase.com:5432/postgres
```

Tables are created automatically on startup (`db.create_all()`).

### 2. Backend (Render)

-   **Root Directory:** `backend`
-   **Build Command:** `pip install -r requirements.txt`
-   **Start Command:**

``` bash
gunicorn -k geventwebsocket.gunicorn.workers.GeventWebSocketWorker -w 1 run:app
```

Environment variables to set on Render:

| Key              | Value                                          |
|------------------|------------------------------------------------|
| `PYTHON_VERSION` | `3.12.8`                                       |
| `DATABASE_URL`   | Your Supabase Session pooler connection string |
| `SECRET_KEY`     | A long random string                           |
| `FRONTEND_URL`   | `https://oibsip-pearl.vercel.app`              |

### 3. Frontend (Vercel)

-   Import the repository and set the **Root Directory** to `frontend`.
-   Add the environment variable below, then deploy (or redeploy):

| Key            | Value                              |
|----------------|------------------------------------|
| `VITE_API_URL` | `https://oibsip-g0q5.onrender.com` |

Vite reads environment variables at **build time**, so the frontend must
be redeployed after changing `VITE_API_URL`.

------------------------------------------------------------------------

## API and Socket Connections

-   **REST API:** Handles user registration, login, room retrieval, and
    message-history requests.
-   **Socket.IO:** Handles real-time events such as `enter_room`,
    `leave_room`, `send_message`, and `new_message`.

Authentication uses a Flask session cookie. Because the frontend
(Vercel) and backend (Render) are on different domains, the cookie is
configured with `SameSite=None` and `Secure`, and both Axios and
Socket.IO are set to send credentials.

------------------------------------------------------------------------

## Notes

-   Locally, the database tables are created automatically when you run
    `run.py` for the first time.
-   In production, data is stored in Supabase PostgreSQL, so it
    persists across Render restarts and redeploys. (Render's free web
    services cannot keep files written to local disk, which is why
    SQLite is only used for local development.)
-   Keep both the frontend and backend servers running simultaneously
    for the application to work properly.
-   Some browsers (Safari, Brave, Firefox strict mode, Chrome
    Incognito) block cross-site cookies, which can prevent login from
    working on the deployed site. Use a normal Chrome or Edge window,
    or host the frontend and backend under the same custom domain.
-   Users registered locally are not carried over to the deployed
    version. Register a new account on the live site.
