const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

class TiMemoAPI {
  constructor() {
    this.token = localStorage.getItem("timemo_token") || null;
  }

  setToken(token) {
    this.token = token;
    if (token) {
      localStorage.setItem("timemo_token", token);
    } else {
      localStorage.removeItem("timemo_token");
    }
  }

  async request(path, options = {}) {
    const headers = { "Content-Type": "application/json", ...options.headers };
    if (this.token) {
      headers["Authorization"] = `Bearer ${this.token}`;
    }

    const res = await fetch(`${API_URL}${path}`, { ...options, headers });

    if (res.status === 401) {
      this.setToken(null);
      window.location.reload();
      throw new Error("Unauthorized");
    }

    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.detail || `Request failed: ${res.status}`);
    }

    return res.json();
  }

  // Auth
  signup(email, password) {
    return this.request("/api/auth/signup", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  }

  login(email, password) {
    return this.request("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  }

  logout() {
    this.setToken(null);
  }

  // Assessment
  getQuestions() {
    return this.request("/api/assessment");
  }

  submitAssessment(answers, coreGoals) {
    return this.request("/api/assessment", {
      method: "POST",
      body: JSON.stringify({ answers, core_goals: coreGoals }),
    });
  }

  // Profile
  getProfile() {
    return this.request("/api/profile");
  }

  // Messages
  getMessages() {
    return this.request("/api/messages");
  }

  // Chat
  sendMessage(message) {
    return this.request("/api/chat", {
      method: "POST",
      body: JSON.stringify({ message }),
    });
  }

  // Task
  updateTask(task) {
    return this.request("/api/task", {
      method: "POST",
      body: JSON.stringify({ task }),
    });
  }

  // Feedback
  submitFeedback(messageId, rating) {
    return this.request("/api/feedback", {
      method: "POST",
      body: JSON.stringify({ message_id: messageId, rating }),
    });
  }

  isAuthenticated() {
    return !!this.token;
  }
}

export const api = new TiMemoAPI();
