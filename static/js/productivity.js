const ProductivityUI = {
  activeTab: "diary", // diary | alarms | calculator | chatbot
  alarms: [],
  diaryEntries: [],
  triggeredKeys: new Set(),
  ringingAudioCtx: null,
  ringingInterval: null,
  activeAlarmLabel: "",
  calcExpr: "",
  calcDeg: true,
  chatHistory: [
    { role: "bot", text: "Hi! I'm your embedded ManishEdupath_Platform AI Assistant. Ask me NEET Physics/Chemistry/Math doubts, formulas, 10+2 career advice, or resume tips!" }
  ],

  initBackgroundMonitors() {
    if (this._monitorStarted) return;
    this._monitorStarted = true;
    setInterval(() => this.checkAlarmsAndReminders(), 10000);
  },

  async syncForMonitor() {
    if (!API.getToken()) return;
    try {
      const [aRes, dRes] = await Promise.all([
        API.get("/api/productivity/alarms"),
        API.get("/api/productivity/diary"),
      ]);
      this.alarms = aRes.alarms || [];
      this.diaryEntries = dRes.entries || [];
    } catch (_) {}
  },

  checkAlarmsAndReminders() {
    if (!API.getToken()) return;
    const now = new Date();
    const hhmm = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
    const todayKey = `${now.getFullYear()}-${now.getMonth()+1}-${now.getDate()}-${hhmm}`;

    for (const a of this.alarms) {
      if (a.enabled && a.alarm_time === hhmm) {
        const key = `alarm_${a.id}_${todayKey}`;
        if (!this.triggeredKeys.has(key)) {
          this.triggeredKeys.add(key);
          this.ringAlarm(a.label, a.alarm_time);
        }
      }
    }

    for (const d of this.diaryEntries) {
      if (d.reminder_at && !d.reminder_done) {
        const remTime = new Date(d.reminder_at);
        if (!isNaN(remTime.getTime()) && remTime <= now) {
          const key = `rem_${d.id}`;
          if (!this.triggeredKeys.has(key)) {
            this.triggeredKeys.add(key);
            toast(`Diary Reminder: ${d.title}`, "warning");
            this.ringAlarm(`Diary Reminder: ${d.title}`, d.reminder_at.replace("T", " "));
            API.put(`/api/productivity/diary/${d.id}`, { reminder_done: 1 }).catch(() => {});
          }
        }
      }
    }
  },

  playBeep() {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!this.ringingAudioCtx) this.ringingAudioCtx = new AudioCtx();
      const osc = this.ringingAudioCtx.createOscillator();
      const gain = this.ringingAudioCtx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(880, this.ringingAudioCtx.currentTime);
      gain.gain.setValueAtTime(0.18, this.ringingAudioCtx.currentTime);
      osc.connect(gain);
      gain.connect(this.ringingAudioCtx.destination);
      osc.start();
      setTimeout(() => osc.stop(), 350);
    } catch (_) {}
  },

  ringAlarm(label, timeStr) {
    this.activeAlarmLabel = label;
    document.getElementById("alarm-modal-title").textContent = label;
    document.getElementById("alarm-modal-time").textContent = `Scheduled for ${timeStr}`;
    document.getElementById("alarm-modal").classList.remove("hidden");
    this.playBeep();
    if (this.ringingInterval) clearInterval(this.ringingInterval);
    this.ringingInterval = setInterval(() => this.playBeep(), 1200);
  },

  dismissAlarm() {
    if (this.ringingInterval) clearInterval(this.ringingInterval);
    this.ringingInterval = null;
    document.getElementById("alarm-modal").classList.add("hidden");
  },

  snoozeAlarm() {
    this.dismissAlarm();
    const label = this.activeAlarmLabel || "Snoozed Alarm";
    toast(`Alarm snoozed for 5 minutes (${label})`, "info");
    setTimeout(() => this.ringAlarm(`${label} (Snoozed)`, "Now"), 5 * 60 * 1000);
  },

  async render(container, initialTab = null) {
    if (initialTab) this.activeTab = initialTab;
    container.innerHTML = `
      <div class="tabs-bar">
        <button class="tab-btn ${this.activeTab === 'diary' ? 'active' : ''}" onclick="ProductivityUI.switchTab('diary')">📓 Private Diary &amp; Reminders</button>
        <button class="tab-btn ${this.activeTab === 'alarms' ? 'active' : ''}" onclick="ProductivityUI.switchTab('alarms')">⏰ Alarm System</button>
        <button class="tab-btn ${this.activeTab === 'calculator' ? 'active' : ''}" onclick="ProductivityUI.switchTab('calculator')">🧮 Scientific Calculator</button>
        <button class="tab-btn ${this.activeTab === 'chatbot' ? 'active' : ''}" onclick="ProductivityUI.switchTab('chatbot')">🤖 Embedded AI Chatbot</button>
      </div>
      <div id="prod-subview"></div>
    `;
    const sub = document.getElementById("prod-subview");
    if (this.activeTab === "diary") await this.renderDiary(sub);
    else if (this.activeTab === "alarms") await this.renderAlarms(sub);
    else if (this.activeTab === "calculator") this.renderCalculator(sub);
    else if (this.activeTab === "chatbot") this.renderChatbot(sub);
  },

  switchTab(tab) {
    this.activeTab = tab;
    this.render(document.getElementById("main-content"), tab);
  },

  async renderDiary(sub) {
    try {
      const data = await API.get("/api/productivity/diary");
      this.diaryEntries = data.entries || [];
      sub.innerHTML = `
        <div class="two-col">
          <div class="card">
            <h3 class="mb-12">New Private Diary Note</h3>
            <form onsubmit="ProductivityUI.saveDiary(event)">
              <div class="form-group"><label class="field-label">Title</label><input id="diary-title" class="input" required placeholder="Today's Physics Revision Notes" /></div>
              <div class="form-grid-2">
                <div class="form-group"><label class="field-label">Mood / Tag</label>
                  <select id="diary-mood" class="input"><option>Focused</option><option>Motivated</option><option>Exam Prep</option><option>Personal</option></select>
                </div>
                <div class="form-group"><label class="field-label">Reminder Date &amp; Time (Optional)</label><input id="diary-rem" type="datetime-local" class="input" /></div>
              </div>
              <div class="form-group"><label class="field-label">Private Note Content</label><textarea id="diary-content" class="input" rows="5" required placeholder="Write personal study logs, goals, or reflections..."></textarea></div>
              <button type="submit" class="btn btn-primary full-width">Save Private Note</button>
            </form>
          </div>
          <div class="card">
            <h3 class="mb-12">Your Private Entries (${this.diaryEntries.length})</h3>
            ${this.diaryEntries.length === 0 ? `<p class="muted small">No diary notes yet. Your entries are private to your account.</p>` : this.diaryEntries.map(e => `
              <div style="border-bottom:1px solid var(--border);padding:12px 0;">
                <div class="section-header" style="margin-bottom:4px;">
                  <div>
                    <strong>${esc(e.title)}</strong>
                    <span class="badge badge-purple" style="margin-left:6px;">${esc(e.mood)}</span>
                  </div>
                  <button class="btn btn-danger-outline btn-sm" onclick="ProductivityUI.deleteDiary(${e.id})">Delete</button>
                </div>
                <p class="small" style="white-space:pre-wrap;">${esc(e.content)}</p>
                <div class="small muted mt-8">
                  Created: ${esc(e.created_at)}
                  ${e.reminder_at ? ` • ⏰ Reminder: <strong>${esc(e.reminder_at.replace("T", " "))}</strong> ${e.reminder_done ? '(Done)' : '(Active)'}` : ''}
                </div>
              </div>
            `).join("")}
          </div>
        </div>
      `;
    } catch (err) {
      sub.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  },

  async saveDiary(e) {
    e.preventDefault();
    try {
      await API.post("/api/productivity/diary", {
        title: document.getElementById("diary-title").value,
        mood: document.getElementById("diary-mood").value,
        reminder_at: document.getElementById("diary-rem").value,
        content: document.getElementById("diary-content").value,
      });
      toast("Private diary entry saved!", "success");
      this.renderDiary(document.getElementById("prod-subview"));
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async deleteDiary(id) {
    try {
      await API.del(`/api/productivity/diary/${id}`);
      toast("Entry deleted.", "info");
      this.renderDiary(document.getElementById("prod-subview"));
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async renderAlarms(sub) {
    try {
      const data = await API.get("/api/productivity/alarms");
      this.alarms = data.alarms || [];
      sub.innerHTML = `
        <div class="two-col">
          <div class="card">
            <h3 class="mb-12">Set New Study Alarm</h3>
            <form onsubmit="ProductivityUI.createAlarm(event)">
              <div class="form-group"><label class="field-label">Alarm Label</label><input id="alarm-label" class="input" value="NEET Mock Practice" required /></div>
              <div class="form-group"><label class="field-label">Time (24-Hour HH:MM)</label><input id="alarm-time" type="time" class="input" required /></div>
              <div style="display:flex;gap:8px;">
                <button type="submit" class="btn btn-primary" style="flex:1;">Add Alarm</button>
                <button type="button" class="btn btn-outline" onclick="ProductivityUI.ringAlarm('Test Alarm Sound', 'Now')">Test Ringtone</button>
              </div>
            </form>
          </div>
          <div class="card">
            <h3 class="mb-12">Active Alarms (${this.alarms.length})</h3>
            ${this.alarms.length === 0 ? `<p class="muted small">No alarms set yet.</p>` : this.alarms.map(a => `
              <div style="border-bottom:1px solid var(--border);padding:12px 0;display:flex;justify-content:space-between;align-items:center;">
                <div>
                  <div style="font-size:1.3rem;font-weight:800;">${esc(a.alarm_time)}</div>
                  <div class="small muted">${esc(a.label)}</div>
                </div>
                <div style="display:flex;gap:8px;align-items:center;">
                  <button class="btn btn-sm ${a.enabled ? 'btn-success' : 'btn-outline'}" onclick="ProductivityUI.toggleAlarm(${a.id}, ${!a.enabled})">${a.enabled ? 'ON' : 'OFF'}</button>
                  <button class="btn btn-danger-outline btn-sm" onclick="ProductivityUI.deleteAlarm(${a.id})">✕</button>
                </div>
              </div>
            `).join("")}
          </div>
        </div>
      `;
    } catch (err) {
      sub.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  },

  async createAlarm(e) {
    e.preventDefault();
    try {
      await API.post("/api/productivity/alarms", {
        label: document.getElementById("alarm-label").value,
        alarm_time: document.getElementById("alarm-time").value,
      });
      toast("Alarm saved!", "success");
      this.renderAlarms(document.getElementById("prod-subview"));
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async toggleAlarm(id, enabled) {
    try {
      await API.put(`/api/productivity/alarms/${id}`, { enabled });
      this.renderAlarms(document.getElementById("prod-subview"));
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async deleteAlarm(id) {
    try {
      await API.del(`/api/productivity/alarms/${id}`);
      this.renderAlarms(document.getElementById("prod-subview"));
    } catch (err) {
      toast(err.message, "error");
    }
  },

  renderCalculator(sub) {
    const keys = [
      ["sin(", "op"], ["cos(", "op"], ["tan(", "op"], ["log(", "op"], ["ln(", "op"],
      ["sqrt(", "op"], ["(", "op"], [")", "op"], ["^", "op"], ["C", "op"],
      ["7", ""], ["8", ""], ["9", ""], ["/", "op"], ["⌫", "op"],
      ["4", ""], ["5", ""], ["6", ""], ["*", "op"], ["pi", "op"],
      ["1", ""], ["2", ""], ["3", ""], ["-", "op"], ["e", "op"],
      ["0", ""], [".", ""], ["!", "op"], ["+", "op"], ["=", "eq"],
    ];
    sub.innerHTML = `
      <div class="card" style="max-width:480px;">
        <div class="section-header">
          <h3>Scientific Calculator</h3>
          <button class="btn btn-outline btn-sm" onclick="ProductivityUI.toggleDegRad()">Mode: ${this.calcDeg ? 'DEG' : 'RAD'}</button>
        </div>
        <div id="calc-display" class="calc-display">${esc(this.calcExpr || "0")}</div>
        <div class="calc-grid">
          ${keys.map(([k, cls]) => `<button class="calc-btn ${cls}" onclick="ProductivityUI.calcPress('${k}')">${k}</button>`).join("")}
        </div>
      </div>
    `;
  },

  toggleDegRad() {
    this.calcDeg = !this.calcDeg;
    this.renderCalculator(document.getElementById("prod-subview"));
  },

  calcPress(k) {
    if (k === "C") {
      this.calcExpr = "";
    } else if (k === "⌫") {
      this.calcExpr = this.calcExpr.slice(0, -1);
    } else if (k === "=") {
      this.calcExpr = this.evaluateScientific(this.calcExpr);
    } else {
      this.calcExpr += k;
    }
    const disp = document.getElementById("calc-display");
    if (disp) disp.textContent = this.calcExpr || "0";
  },

  evaluateScientific(expr) {
    try {
      const fact = (n) => {
        n = Math.floor(n);
        if (n < 0 || n > 170) return NaN;
        let r = 1;
        for (let i = 2; i <= n; i++) r *= i;
        return r;
      };
      const toRad = (x) => (this.calcDeg ? (x * Math.PI) / 180 : x);
      let s = expr
        .replace(/(\d+)!/g, (_, n) => `fact(${n})`)
        .replace(/\bpi\b/g, "Math.PI")
        .replace(/\be\b/g, "Math.E")
        .replace(/\bsin\(/g, "sSin(")
        .replace(/\bcos\(/g, "sCos(")
        .replace(/\btan\(/g, "sTan(")
        .replace(/\blog\(/g, "Math.log10(")
        .replace(/\bln\(/g, "Math.log(")
        .replace(/\bsqrt\(/g, "Math.sqrt(")
        .replace(/\^/g, "**");
      const fn = new Function("sSin", "sCos", "sTan", "fact", `return (${s});`);
      const val = fn(x => Math.sin(toRad(x)), x => Math.cos(toRad(x)), x => Math.tan(toRad(x)), fact);
      if (typeof val !== "number" || !isFinite(val)) return "Error";
      return String(Math.round(val * 1e10) / 1e10);
    } catch (_) {
      return "Error";
    }
  },

  renderChatbot(sub) {
    sub.innerHTML = `
      <div class="card" style="max-width:780px;">
        <div class="section-header">
          <div>
            <h3>Embedded AI Study &amp; Career Chatbot</h3>
            <p class="muted small">Ask questions directly inside the app — works offline locally and supports live OpenAI API in production.</p>
          </div>
          <span class="badge badge-green">Online</span>
        </div>
        <div id="chat-messages" class="chat-box">
          ${this.chatHistory.map(m => `<div class="chat-msg ${m.role}">${esc(m.text)}</div>`).join("")}
        </div>
        <form class="inline-form" onsubmit="ProductivityUI.sendChat(event)">
          <input id="chat-input" class="input" placeholder="Ask about NEET formulas, 10+2 career options, resume tips..." required />
          <button type="submit" class="btn btn-primary">Send</button>
        </form>
      </div>
    `;
    const box = document.getElementById("chat-messages");
    if (box) box.scrollTop = box.scrollHeight;
  },

  async sendChat(e) {
    e.preventDefault();
    const inp = document.getElementById("chat-input");
    const msg = inp.value.trim();
    if (!msg) return;
    inp.value = "";
    this.chatHistory.push({ role: "user", text: msg });
    this.renderChatbot(document.getElementById("prod-subview"));
    try {
      const res = await API.post("/api/productivity/chatbot", { message: msg });
      this.chatHistory.push({ role: "bot", text: res.reply });
    } catch (err) {
      this.chatHistory.push({ role: "bot", text: `Error: ${err.message}` });
    }
    this.renderChatbot(document.getElementById("prod-subview"));
  },
};
