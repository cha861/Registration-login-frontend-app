# Registration & Login Frontend App

A responsive frontend sign-up and login interface built with **HTML, CSS, and vanilla JavaScript** — no backend, frameworks, or build step required.

## Features

- **Sign up (`index.html`)**: Username, Gmail (`@gmail.com` validation), Phone (with country code selector), Password (with strength meter & show/hide toggle), Confirm password, and a link to Log in if already registered.
- **Log in (`login.html` / `index.html#login`)**: Username and Password fields with inline validation, error banner, and a link back to Create an account.
- **Live Feedback**: Mint-green valid state checkmarks, coral-red error states with quick clear buttons, toast notifications, and client-side persistence via `localStorage`.
- **Responsive Design**: Split-card layout on desktop that stacks cleanly for tablet and mobile screens, paired with a local vector illustration (`assets/hero-illustration.svg`).

## Structure

### Frontend (HTML, CSS, vanilla JS)
- `index.html` — Sign up page (also supports `#login` and the signed-in welcome state)
- `login.html` — Standalone Log in page
- `styles.css` — Layout, theming, animations, and validation styles
- `app.js` — Validation, strength indicator, view switching, and backend API integration (falls back to `localStorage` if opened directly via `file://`)
- `assets/hero-illustration.svg` — Local SVG illustration

### Backend (Pure Python stdlib + SQLite)
Layered architecture with zero external dependencies:
- `backend/server.py` — HTTP server entry point wiring Controller → Service → Repository → Database, serving `/api/*` and safe static frontend assets
- `backend/controllers/auth_controller.py` — **Controller**: parses payloads, maps domain errors to HTTP status codes, and formats JSON responses
- `backend/services/auth_service.py` — **Service**: validation rules, duplicate checks, salted PBKDF2-HMAC-SHA256 password hashing, and session token lifecycle
- `backend/repositories/user_repository.py` — **Repository**: parameterized SQL queries against SQLite (`users` and `sessions` tables)
- `backend/database.py` — SQLite connection manager and schema initialization
- `backend/errors.py` — Typed application exceptions (`ValidationError`, `ConflictError`, `UnauthorizedError`)
- `backend/tests/test_auth.py` — Unit and HTTP integration tests using `unittest`

## API Endpoints

- `GET /api/health` — Server health check
- `POST /api/register` — Register a new user (`username`, `gmail`, `countryCode`, `phone`, `password`, `confirmPassword`)
- `POST /api/login` — Authenticate and receive a session token (`username`, `password`)
- `GET /api/me` — Fetch the authenticated user (`Authorization: Bearer <token>`)
- `POST /api/logout` — Revoke the current session token

## Usage

### With Python Backend (Recommended)
```bash
python backend/server.py
```
Then open `http://127.0.0.1:8000/` in your browser. The SQLite database is created automatically at `backend/data/users.db`.

### Run Tests
```bash
python -m unittest discover -s backend/tests -v
```

### Frontend Only
Open `index.html` (or `login.html`) directly in any modern browser to use it with browser `localStorage`.
