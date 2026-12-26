(() => {
  "use strict";

  const USERS_KEY = "solace_users_v1";
  const SESSION_KEY = "solace_session_v1";
  const TOKEN_KEY = "solace_token_v1";
  const PREFILL_KEY = "solace_prefill_user";
  const USE_BACKEND =
    window.location.protocol === "http:" ||
    window.location.protocol === "https:";

  const CHECK_ICON = `
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <polyline points="20 6 9 17 4 12"/>
    </svg>`;

  const CLEAR_ICON = `
    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <line x1="18" y1="6" x2="6" y2="18"/>
      <line x1="6" y1="6" x2="18" y2="18"/>
    </svg>`;

  function readUsers() {
    try {
      return JSON.parse(localStorage.getItem(USERS_KEY) || "[]");
    } catch {
      return [];
    }
  }

  function saveUsers(users) {
    localStorage.setItem(USERS_KEY, JSON.stringify(users));
  }

  function getSession() {
    try {
      return JSON.parse(localStorage.getItem(SESSION_KEY) || "null");
    } catch {
      return null;
    }
  }

  function setSession(user, token = null) {
    if (user) {
      localStorage.setItem(SESSION_KEY, JSON.stringify(user));
      if (token) localStorage.setItem(TOKEN_KEY, token);
    } else {
      localStorage.removeItem(SESSION_KEY);
      localStorage.removeItem(TOKEN_KEY);
    }
  }

  function getToken() {
    return localStorage.getItem(TOKEN_KEY);
  }

  async function apiRequest(method, path, body = null) {
    const headers = {};
    const token = getToken();
    if (body !== null) headers["Content-Type"] = "application/json";
    if (token) headers["Authorization"] = `Bearer ${token}`;

    const response = await fetch(path, {
      method,
      headers,
      body: body !== null ? JSON.stringify(body) : undefined,
    });
    let data = {};
    try {
      data = await response.json();
    } catch {
      data = {};
    }
    return { ok: response.ok, status: response.status, data };
  }

  /* Toast Helper */
  const toastRegion = document.getElementById("toast-region");
  function showToast(message, type = "success") {
    if (!toastRegion) return;
    const toast = document.createElement("div");
    toast.className = `toast is-${type}`;
    toast.innerHTML = `<span class="toast-dot" aria-hidden="true"></span><span></span>`;
    toast.querySelector("span:last-child").textContent = message;
    toastRegion.appendChild(toast);

    setTimeout(() => {
      toast.classList.add("is-leaving");
      toast.addEventListener("animationend", () => toast.remove(), { once: true });
    }, 3200);
  }

  /* Field State Helper */
  function setFieldState(fieldId, state, message = "") {
    const field = document.querySelector(`[data-field="${fieldId}"]`);
    if (!field) return;
    const msgEl = document.getElementById(`${fieldId}-msg`);
    const badge = field.querySelector(".field-status");
    const input = field.querySelector("input");

    field.classList.remove("is-valid", "is-invalid", "is-hint");

    if (state === "valid") {
      field.classList.add("is-valid");
      if (input) input.setAttribute("aria-invalid", "false");
      if (badge) {
        badge.innerHTML = CHECK_ICON;
        badge.setAttribute("tabindex", "-1");
        badge.setAttribute("aria-hidden", "true");
        badge.removeAttribute("aria-label");
      }
      if (msgEl) msgEl.textContent = "";
    } else if (state === "invalid") {
      field.classList.add("is-invalid");
      if (input) input.setAttribute("aria-invalid", "true");
      if (badge) {
        badge.innerHTML = CLEAR_ICON;
        badge.setAttribute("tabindex", "0");
        badge.setAttribute("aria-hidden", "false");
        badge.setAttribute("aria-label", "Clear field");
      }
      if (msgEl) msgEl.textContent = message;
    } else {
      if (input) input.removeAttribute("aria-invalid");
      if (badge) {
        badge.innerHTML = "";
        badge.setAttribute("tabindex", "-1");
        badge.setAttribute("aria-hidden", "true");
      }
      if (msgEl) msgEl.textContent = "";
    }
  }

  function shakeForm(form) {
    form.classList.remove("is-shaking");
    void form.offsetWidth;
    form.classList.add("is-shaking");
  }

  /* Password Strength Calculation */
  function evaluateStrength(pw) {
    let score = 0;
    if (pw.length >= 8) score++;
    if (/[a-z]/.test(pw) && /[A-Z]/.test(pw)) score++;
    if (/\d/.test(pw)) score++;
    if (/[^A-Za-z0-9]/.test(pw)) score++;
    if (pw.length > 0 && score === 0) score = 1;
    const labels = ["", "Weak", "Fair", "Good", "Strong"];
    return { score, label: labels[score] };
  }

  /* Clear button click on invalid status badges */
  document.addEventListener("click", (e) => {
    const clearBtn = e.target.closest(".field.is-invalid .field-status");
    if (!clearBtn) return;
    const field = clearBtn.closest(".field");
    const input = field?.querySelector("input");
    if (!input) return;
    input.value = "";
    input.focus();
    delete field.dataset.serverInvalid;
    setFieldState(field.dataset.field, "neutral");
    if (input.id === "signup-password") updateStrengthUI("");
  });

  /* Password visibility toggles */
  document.querySelectorAll(".toggle-pw").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = document.getElementById(btn.dataset.target);
      if (!target) return;
      const isShown = target.type === "text";
      target.type = isShown ? "password" : "text";
      btn.setAttribute("aria-pressed", String(!isShown));
      btn.setAttribute(
        "aria-label",
        isShown ? "Show password" : "Hide password"
      );
      target.focus();
    });
  });

  /* Story copy updates */
  const storyTitle = document.getElementById("story-title");
  const storyCopy = document.getElementById("story-copy");
  function setStory(mode) {
    if (!storyTitle || !storyCopy) return;
    if (mode === "login") {
      storyTitle.innerHTML = "Step Back Into<br>Quiet Focus";
      storyCopy.textContent =
        "Pick up right where you left off with a calm, distraction-free workspace.";
    } else if (mode === "welcome") {
      storyTitle.innerHTML = "Your Calm Space<br>Is Ready";
      storyCopy.textContent = USE_BACKEND
        ? "Signed in securely via the Python backend and SQLite database."
        : "Everything is synced locally in your browser. Take things one calm step at a time.";
    } else {
      storyTitle.innerHTML = "Calm Space for<br>Everyday Clarity";
      storyCopy.textContent =
        "Simple routines, thoughtful focus, and a quiet corner built for your daily rhythm.";
    }
  }

  /* View Switching (works for single-page index.html and standalone login.html) */
  const viewSignup = document.getElementById("view-signup");
  const viewLogin = document.getElementById("view-login");
  const viewWelcome = document.getElementById("view-welcome");
  const isStandaloneLogin = document.body.dataset.page === "login";

  function showView(name) {
    [viewSignup, viewLogin, viewWelcome].forEach((v) => {
      if (v) v.hidden = true;
    });

    if (name === "welcome" && viewWelcome) {
      viewWelcome.hidden = false;
      setStory("welcome");
      const user = getSession();
      if (user) {
        document.getElementById("welcome-subtitle").textContent =
          `Welcome back, ${user.username}`;
        document.getElementById("summary-username").textContent = user.username;
        document.getElementById("summary-gmail").textContent = user.gmail;
        document.getElementById("summary-phone").textContent = user.phone;
      }
      return;
    }

    if (name === "login" && viewLogin) {
      viewLogin.hidden = false;
      setStory("login");
      const prefill = sessionStorage.getItem(PREFILL_KEY);
      if (prefill) {
        const loginUser = document.getElementById("login-username");
        if (loginUser && !loginUser.value) {
          loginUser.value = prefill;
          setFieldState("login-username", "valid");
        }
        sessionStorage.removeItem(PREFILL_KEY);
      }
      return;
    }

    if (viewSignup) {
      viewSignup.hidden = false;
      setStory("signup");
    }
  }

  /* Hash navigation inside index.html */
  if (!isStandaloneLogin) {
    document.querySelectorAll("[data-switch]").forEach((link) => {
      link.addEventListener("click", (e) => {
        const target = link.dataset.switch;
        if (target === "login" && !viewLogin) return; // allow href="login.html"
        if (target === "signup" && !viewSignup) return;
        e.preventDefault();
        window.location.hash = target;
        showView(target);
      });
    });

    window.addEventListener("hashchange", () => {
      const hash = window.location.hash.replace("#", "");
      if (hash === "login" && viewLogin) showView("login");
      else if (hash === "signup" && viewSignup) showView("signup");
    });
  }

  /* Logout button */
  const logoutBtn = document.getElementById("logout-btn");
  if (logoutBtn) {
    logoutBtn.addEventListener("click", async () => {
      if (USE_BACKEND && getToken()) {
        try {
          await apiRequest("POST", "/api/logout");
        } catch {
          // Clear local session state even if server is temporarily unreachable
        }
      }
      setSession(null);
      showToast("You have logged out.");
      if (viewLogin) {
        showView("login");
      } else {
        window.location.href = "login.html";
      }
    });
  }

  /* Strength Meter UI */
  const strengthBar = document.getElementById("strength-bar");
  const strengthLabel = document.getElementById("strength-label");
  function updateStrengthUI(val) {
    if (!strengthBar || !strengthLabel) return;
    if (!val) {
      strengthBar.classList.remove("is-visible");
      strengthBar.removeAttribute("data-level");
      strengthLabel.textContent = "";
      return;
    }
    const { score, label } = evaluateStrength(val);
    strengthBar.classList.add("is-visible");
    strengthBar.setAttribute("data-level", String(score));
    strengthLabel.textContent = label;
  }

  /* Validators */
  const validators = {
    signupUsername(raw) {
      const val = raw.trim();
      if (!val) return { ok: false, msg: "Please enter a username." };
      if (val.length < 3) return { ok: false, msg: "Username must be at least 3 characters." };
      if (val.length > 24) return { ok: false, msg: "Username must be 24 characters or fewer." };
      if (!/^[A-Za-z0-9._-]+$/.test(val)) {
        return { ok: false, msg: "Use letters, numbers, dots, hyphens, or underscores." };
      }
      if (!USE_BACKEND) {
        const exists = readUsers().some(
          (u) => u.username.toLowerCase() === val.toLowerCase()
        );
        if (exists) return { ok: false, msg: "That username is already taken." };
      }
      return { ok: true };
    },
    signupGmail(raw) {
      const val = raw.trim().toLowerCase();
      if (!val) return { ok: false, msg: "Please enter your Gmail address." };
      const gmailPattern = /^[a-z0-9]+([._+-][a-z0-9]+)*@gmail\.com$/;
      if (!gmailPattern.test(val)) {
        return { ok: false, msg: "Please enter a valid @gmail.com address." };
      }
      if (!USE_BACKEND) {
        const exists = readUsers().some((u) => u.gmail.toLowerCase() === val);
        if (exists) return { ok: false, msg: "This Gmail is already registered." };
      }
      return { ok: true };
    },
    signupPhone(raw) {
      const digits = raw.replace(/\D/g, "");
      if (!digits) return { ok: false, msg: "Please enter your phone number." };
      if (digits.length < 7 || digits.length > 15) {
        return { ok: false, msg: "Enter a valid phone number (7–15 digits)." };
      }
      return { ok: true };
    },
    signupPassword(val) {
      if (!val) return { ok: false, msg: "Please create a password." };
      if (val.length < 8) {
        return { ok: false, msg: "Password must be at least 8 characters." };
      }
      return { ok: true };
    },
    signupConfirm(val, password) {
      if (!val) return { ok: false, msg: "Please confirm your password." };
      if (val !== password) return { ok: false, msg: "Passwords do not match." };
      return { ok: true };
    },
    loginUsername(raw) {
      if (!raw.trim()) return { ok: false, msg: "Please enter your username." };
      return { ok: true };
    },
    loginPassword(val) {
      if (!val) return { ok: false, msg: "Please enter your password." };
      return { ok: true };
    },
  };

  /* Bind Signup Form */
  const signupForm = document.getElementById("signup-form");
  if (signupForm) {
    const uEl = document.getElementById("signup-username");
    const gEl = document.getElementById("signup-gmail");
    const cEl = document.getElementById("country-code");
    const pEl = document.getElementById("signup-phone");
    const pwEl = document.getElementById("signup-password");
    const cfEl = document.getElementById("signup-confirm");
    const submitBtn = document.getElementById("signup-submit");

    const bindLive = (el, fieldId, checkFn) => {
      el.addEventListener("blur", () => {
        if (!el.value.trim()) return;
        const field = document.querySelector(`[data-field="${fieldId}"]`);
        if (field && field.dataset.serverInvalid === "true") return;
        const res = checkFn();
        setFieldState(fieldId, res.ok ? "valid" : "invalid", res.msg);
      });
      el.addEventListener("input", () => {
        const field = document.querySelector(`[data-field="${fieldId}"]`);
        if (!field) return;
        delete field.dataset.serverInvalid;
        if (field.classList.contains("is-invalid") || field.classList.contains("is-valid")) {
          const res = checkFn();
          setFieldState(fieldId, res.ok ? "valid" : "invalid", res.msg);
        }
      });
    };

    bindLive(uEl, "signup-username", () => validators.signupUsername(uEl.value));
    bindLive(gEl, "signup-gmail", () => validators.signupGmail(gEl.value));
    bindLive(pEl, "signup-phone", () => validators.signupPhone(pEl.value));
    bindLive(pwEl, "signup-password", () => validators.signupPassword(pwEl.value));
    bindLive(cfEl, "signup-confirm", () => validators.signupConfirm(cfEl.value, pwEl.value));

    pwEl.addEventListener("input", () => {
      updateStrengthUI(pwEl.value);
      if (cfEl.value) {
        const res = validators.signupConfirm(cfEl.value, pwEl.value);
        setFieldState("signup-confirm", res.ok ? "valid" : "invalid", res.msg);
      }
    });

    pEl.addEventListener("input", () => {
      pEl.value = pEl.value.replace(/[^\d\s()-]/g, "");
    });

    signupForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const checks = [
        ["signup-username", validators.signupUsername(uEl.value), uEl],
        ["signup-gmail", validators.signupGmail(gEl.value), gEl],
        ["signup-phone", validators.signupPhone(pEl.value), pEl],
        ["signup-password", validators.signupPassword(pwEl.value), pwEl],
        ["signup-confirm", validators.signupConfirm(cfEl.value, pwEl.value), cfEl],
      ];

      let firstInvalid = null;
      checks.forEach(([id, res, input]) => {
        setFieldState(id, res.ok ? "valid" : "invalid", res.msg);
        if (!res.ok && !firstInvalid) firstInvalid = input;
      });

      if (firstInvalid) {
        shakeForm(signupForm);
        firstInvalid.focus();
        return;
      }

      submitBtn.classList.add("is-loading");
      submitBtn.disabled = true;

      const fieldMap = {
        username: ["signup-username", uEl],
        gmail: ["signup-gmail", gEl],
        phone: ["signup-phone", pEl],
        password: ["signup-password", pwEl],
        confirmPassword: ["signup-confirm", cfEl],
      };

      const finishSuccess = (username) => {
        sessionStorage.setItem(PREFILL_KEY, username);
        submitBtn.classList.remove("is-loading");
        submitBtn.disabled = false;
        signupForm.reset();
        updateStrengthUI("");
        checks.forEach(([id]) => setFieldState(id, "neutral"));

        showToast("Account created! Please log in.");
        setTimeout(() => {
          if (viewLogin && !isStandaloneLogin) {
            window.location.hash = "login";
            showView("login");
          } else {
            window.location.href = "login.html";
          }
        }, 420);
      };

      if (USE_BACKEND) {
        try {
          const { ok, data } = await apiRequest("POST", "/api/register", {
            username: uEl.value.trim(),
            gmail: gEl.value.trim().toLowerCase(),
            countryCode: cEl.value,
            phone: pEl.value.trim(),
            password: pwEl.value,
            confirmPassword: cfEl.value,
          });
          if (!ok) {
            submitBtn.classList.remove("is-loading");
            submitBtn.disabled = false;
            const mapped = data.field ? fieldMap[data.field] : null;
            if (mapped) {
              const targetField = document.querySelector(`[data-field="${mapped[0]}"]`);
              if (targetField) targetField.dataset.serverInvalid = "true";
              setFieldState(mapped[0], "invalid", data.error || "Invalid value.");
              mapped[1].focus();
            } else {
              showToast(data.error || "Registration failed.", "error");
            }
            shakeForm(signupForm);
            return;
          }
          finishSuccess(data.user.username);
        } catch {
          submitBtn.classList.remove("is-loading");
          submitBtn.disabled = false;
          showToast("Unable to reach the Python backend server.", "error");
        }
        return;
      }

      setTimeout(() => {
        const users = readUsers();
        const newUser = {
          username: uEl.value.trim(),
          gmail: gEl.value.trim().toLowerCase(),
          phone: `${cEl.value} ${pEl.value.trim()}`,
          password: pwEl.value,
          createdAt: new Date().toISOString(),
        };
        users.push(newUser);
        saveUsers(users);
        finishSuccess(newUser.username);
      }, 480);
    });
  }

  /* Bind Login Form */
  const loginForm = document.getElementById("login-form");
  if (loginForm) {
    const uEl = document.getElementById("login-username");
    const pwEl = document.getElementById("login-password");
    const banner = document.getElementById("login-error-banner");
    const submitBtn = document.getElementById("login-submit");

    const hideBanner = () => {
      if (banner) {
        banner.hidden = true;
        banner.textContent = "";
      }
    };

    uEl.addEventListener("input", () => {
      hideBanner();
      if (document.querySelector('[data-field="login-username"]')?.classList.contains("is-invalid")) {
        const res = validators.loginUsername(uEl.value);
        setFieldState("login-username", res.ok ? "valid" : "invalid", res.msg);
      }
    });

    pwEl.addEventListener("input", () => {
      hideBanner();
      if (document.querySelector('[data-field="login-password"]')?.classList.contains("is-invalid")) {
        const res = validators.loginPassword(pwEl.value);
        setFieldState("login-password", res.ok ? "valid" : "invalid", res.msg);
      }
    });

    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      hideBanner();

      const uRes = validators.loginUsername(uEl.value);
      const pwRes = validators.loginPassword(pwEl.value);
      setFieldState("login-username", uRes.ok ? "valid" : "invalid", uRes.msg);
      setFieldState("login-password", pwRes.ok ? "valid" : "invalid", pwRes.msg);

      if (!uRes.ok || !pwRes.ok) {
        shakeForm(loginForm);
        (!uRes.ok ? uEl : pwEl).focus();
        return;
      }

      submitBtn.classList.add("is-loading");
      submitBtn.disabled = true;

      const finishLogin = (user, token = null) => {
        setSession(user, token);
        loginForm.reset();
        setFieldState("login-username", "neutral");
        setFieldState("login-password", "neutral");
        showToast(`Welcome back, ${user.username}!`);
        showView("welcome");
      };

      if (USE_BACKEND) {
        try {
          const { ok, data } = await apiRequest("POST", "/api/login", {
            username: uEl.value.trim(),
            password: pwEl.value,
          });
          submitBtn.classList.remove("is-loading");
          submitBtn.disabled = false;

          if (!ok) {
            if (data.field === "username") {
              setFieldState("login-username", "invalid", data.error || "Account not found.");
              uEl.focus();
            } else if (data.field === "password") {
              setFieldState("login-password", "invalid", data.error || "Incorrect password.");
              pwEl.focus();
            }
            if (banner) {
              banner.textContent = data.error || "Login failed. Please try again.";
              banner.hidden = false;
            }
            shakeForm(loginForm);
            return;
          }
          finishLogin(data.user, data.token);
        } catch {
          submitBtn.classList.remove("is-loading");
          submitBtn.disabled = false;
          if (banner) {
            banner.textContent = "Unable to reach the Python backend server.";
            banner.hidden = false;
          }
          shakeForm(loginForm);
        }
        return;
      }

      setTimeout(() => {
        const users = readUsers();
        const match = users.find(
          (u) => u.username.toLowerCase() === uEl.value.trim().toLowerCase()
        );

        submitBtn.classList.remove("is-loading");
        submitBtn.disabled = false;

        if (!match) {
          setFieldState("login-username", "invalid", "Account not found.");
          if (banner) {
            banner.textContent = "No account matches that username. Create one first to log in.";
            banner.hidden = false;
          }
          shakeForm(loginForm);
          uEl.focus();
          return;
        }

        if (match.password !== pwEl.value) {
          setFieldState("login-password", "invalid", "Incorrect password.");
          if (banner) {
            banner.textContent = "That password doesn't match this account. Please try again.";
            banner.hidden = false;
          }
          shakeForm(loginForm);
          pwEl.focus();
          return;
        }

        finishLogin({
          username: match.username,
          gmail: match.gmail,
          phone: match.phone,
        });
      }, 420);
    });
  }

  /* Initial Route */
  async function initRoute() {
    if (USE_BACKEND && getToken()) {
      try {
        const { ok, data } = await apiRequest("GET", "/api/me");
        if (ok && data.user) {
          setSession(data.user, getToken());
          showView("welcome");
          return;
        }
        setSession(null);
      } catch {
        // Leave user on login/signup if server cannot validate token
      }
    }

    if (isStandaloneLogin) {
      showView(!USE_BACKEND && getSession() ? "welcome" : "login");
    } else {
      const initialHash = window.location.hash.replace("#", "");
      if (!USE_BACKEND && getSession()) showView("welcome");
      else if (initialHash === "login") showView("login");
      else showView("signup");
    }
  }

  initRoute();
})();
