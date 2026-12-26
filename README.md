# Registration & Login Frontend App

A responsive frontend sign-up and login interface built with **HTML, CSS, and vanilla JavaScript** — no backend, frameworks, or build step required.

## Features

- **Sign up (`index.html`)**: Username, Gmail (`@gmail.com` validation), Phone (with country code selector), Password (with strength meter & show/hide toggle), Confirm password, and a link to Log in if already registered.
- **Log in (`login.html` / `index.html#login`)**: Username and Password fields with inline validation, error banner, and a link back to Create an account.
- **Live Feedback**: Mint-green valid state checkmarks, coral-red error states with quick clear buttons, toast notifications, and client-side persistence via `localStorage`.
- **Responsive Design**: Split-card layout on desktop that stacks cleanly for tablet and mobile screens, paired with a local vector illustration (`assets/hero-illustration.svg`).

## Structure

- `index.html` — Sign up page (also supports `#login` and the signed-in welcome state)
- `login.html` — Standalone Log in page
- `styles.css` — Layout, theming, animations, and validation styles
- `app.js` — Validation, strength indicator, view switching, and `localStorage` auth state
- `assets/hero-illustration.svg` — Local SVG illustration

## Usage

Open `index.html` (or `login.html`) directly in any modern browser.
