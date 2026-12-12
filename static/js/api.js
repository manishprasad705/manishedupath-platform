const API = {
  getToken() {
    return localStorage.getItem("edupath_token") || "";
  },
  setToken(token) {
    if (token) localStorage.setItem("edupath_token", token);
    else localStorage.removeItem("edupath_token");
  },
  async request(path, options = {}) {
    const isFormData = options.body instanceof FormData;
    const headers = Object.assign(
      isFormData ? {} : { "Content-Type": "application/json" },
      options.headers || {}
    );
    const token = this.getToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;

    const resp = await fetch(path, { ...options, headers });
    let data = {};
    try { data = await resp.json(); } catch (_) {}

    if (resp.status === 401 && !path.includes("/auth/login")) {
      this.setToken("");
      if (window.App) App.forceLoginScreen("Your session expired or was logged out for security.");
      throw new Error(data.error || "Session expired");
    }
    if (!resp.ok) {
      throw new Error(data.error || `Request failed (${resp.status})`);
    }
    return data;
  },
  get(path) { return this.request(path, { method: "GET" }); },
  post(path, body) { return this.request(path, { method: "POST", body: JSON.stringify(body || {}) }); },
  put(path, body) { return this.request(path, { method: "PUT", body: JSON.stringify(body || {}) }); },
  del(path) { return this.request(path, { method: "DELETE" }); },
  upload(path, formData) { return this.request(path, { method: "POST", body: formData }); },
};

function toast(msg, type = "info") {
  const box = document.getElementById("toast-container");
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = msg;
  box.appendChild(el);
  setTimeout(() => el.remove(), 4200);
}

function esc(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
