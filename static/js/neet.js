const NeetUI = {
  activeAttempt: null,
  timerHandle: null,
  remainingSec: 0,
  currentSubject: "Physics",
  currentIndex: 0,
  securityBound: false,

  async render(container) {
    container.innerHTML = `<div class="card"><p class="muted">Loading NEET Exam Study Zone...</p></div>`;
    try {
      const [activeRes, histRes] = await Promise.all([
        API.get("/api/neet/active"),
        API.get("/api/neet/history"),
      ]);
      if (activeRes.auto_submitted_result) {
        toast("Previous exam timer expired and was auto-submitted.", "warning");
        this.renderResult(container, activeRes.auto_submitted_result);
        return;
      }
      if (activeRes.active) {
        this.activeAttempt = activeRes.active;
        this.remainingSec = activeRes.active.remaining_seconds;
        this.currentSubject = "Physics";
        this.currentIndex = 0;
        this.renderExamRoom(container);
        return;
      }
      this.renderLobby(container, histRes.attempts || []);
    } catch (err) {
      container.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  },

  renderLobby(container, history) {
    this.stopTimer();
    this.unbindExamSecurity();
    container.innerHTML = `
      <div class="alert alert-warning">
        <strong>Anti-Cheat Exam Security Active:</strong> Once you start the NEET Exam, a persistent <strong>3-hour timer</strong> begins.
        Minimizing the window, switching tabs, right-clicking, or trying to copy questions (Ctrl+C) will <strong>immediately log you out</strong> and submit your attempt.
      </div>

      <div class="two-col">
        <div class="card">
          <h3>Start New NEET Mock Exam</h3>
          <p class="muted small mt-8">Randomly assigned questions across <strong>Physics</strong>, <strong>Chemistry</strong>, and <strong>Math</strong>. Marking scheme: <strong>+4</strong> correct, <strong>-1</strong> wrong.</p>
          <div class="form-group mt-16">
            <label class="field-label">Questions per Subject</label>
      <select id="neet-per-subject" class="input">
        <option value="5">5 per subject (15 Total - Quick Mock)</option>
        <option value="60" selected>NEET 2027 Standard: P45 + C45 + B90 (180 Qs / 720 Marks)</option>
        <option value="160">Extended Practice: P160 + C160 + B360 (680 Qs)</option>
        <option value="10">Quick Test: P10 + C10 + B10 (30 Qs)</option>
        <option value="15">15 per subject (45 Total - Full Bank)</option>
        <option value="60" selected>60 per subject (180 Total)</option>
        <option value="100">100 per subject (300 Total)</option>
        <option value="160">160 per subject (480 Total)</option>
        <option value="360">360 per subject (1080 Total)</option>
        <option value="500">500 per subject (1500 Total)</option>
      </select>
          </div>
          <button class="btn btn-primary full-width" onclick="NeetUI.startExam()">Start 3-Hour NEET Exam</button>
        </div>

        <div class="card">
          <h3>Recent Exam Attempts &amp; Answer Sheets</h3>
          ${history.length === 0 ? `<p class="muted small mt-8">No attempts recorded yet.</p>` : `
            <div class="table-wrap mt-8">
              <table class="data-table">
                <thead><tr><th>#</th><th>Score</th><th>Status</th><th>Email</th><th>Action</th></tr></thead>
                <tbody>
                  ${history.map(a => `
                    <tr>
                      <td>#${a.id}</td>
                      <td><strong>${a.score}/${a.max_score}</strong></td>
                      <td><span class="badge ${a.status === 'terminated_security' ? 'badge-red' : 'badge-green'}">${esc(a.status)}</span></td>
                      <td>${a.email_sent ? '✓ Sent' : '—'}</td>
                      <td>${a.status !== 'in_progress' ? `<button class="btn btn-outline btn-sm" onclick="NeetUI.viewPastAttempt(${a.id})">Answer Sheet</button>` : 'In Progress'}</td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
            </div>
          `}
        </div>
      </div>
    `;
  },

  async startExam() {
    const perSubject = parseInt(document.getElementById("neet-per-subject").value || "60", 10);
    try {
      const data = await API.post("/api/neet/start", { per_subject: perSubject });
      this.activeAttempt = data;
      this.remainingSec = data.remaining_seconds;
      this.currentSubject = "Physics";
      this.currentIndex = 0;
      toast("NEET Exam started! Stay on this tab — anti-cheat security is active.", "info");
      this.renderExamRoom(document.getElementById("main-content"));
    } catch (err) {
      toast(err.message, "error");
    }
  },

  formatTimer(sec) {
    const s = Math.max(0, sec);
    const hh = String(Math.floor(s / 3600)).padStart(2, "0");
    const mm = String(Math.floor((s % 3600) / 60)).padStart(2, "0");
    const ss = String(s % 60).padStart(2, "0");
    return `${hh}:${mm}:${ss}`;
  },

  startTimer() {
    this.stopTimer();
    this.timerHandle = setInterval(() => {
      this.remainingSec -= 1;
      const el = document.getElementById("neet-timer-display");
      if (el) {
        el.textContent = this.formatTimer(this.remainingSec);
        if (this.remainingSec <= 300) el.classList.add("urgent");
      }
      if (this.remainingSec <= 0) {
        this.stopTimer();
        toast("3-hour timer ended! Auto-submitting your NEET exam...", "warning");
        this.submitExam(true);
      }
    }, 1000);
  },

  stopTimer() {
    if (this.timerHandle) {
      clearInterval(this.timerHandle);
      this.timerHandle = null;
    }
  },

  bindExamSecurity() {
    if (this.securityBound) return;
    this.securityBound = true;
    this._onCopy = (e) => {
      if (!this.activeAttempt) return;
      e.preventDefault();
      this.triggerViolation("copy_attempt");
    };
    this._onContext = (e) => {
      if (!this.activeAttempt) return;
      e.preventDefault();
      toast("Right-click is disabled during NEET exam.", "warning");
    };
    this._onKeyDown = (e) => {
      if (!this.activeAttempt) return;
      const key = e.key.toLowerCase();
      if (key === "printscreen" || e.keyCode === 44) {
          e.preventDefault();
          try { navigator.clipboard && navigator.clipboard.writeText && navigator.clipboard.writeText(""); } catch (_) {}
          this.triggerViolation("print_screen_attempt");
          return;
        }
        if ((e.ctrlKey || e.metaKey) && ["c", "x", "u", "a", "s", "p"].includes(key)) {
        e.preventDefault();
        this.triggerViolation("keyboard_copy_shortcut");
      }
    };
    document.addEventListener("copy", this._onCopy);
    document.addEventListener("cut", this._onCopy);
    document.addEventListener("contextmenu", this._onContext);
    document.addEventListener("keydown", this._onKeyDown);
  },

  unbindExamSecurity() {
    if (!this.securityBound) return;
    this.securityBound = false;
    document.removeEventListener("copy", this._onCopy);
    document.removeEventListener("cut", this._onCopy);
    document.removeEventListener("contextmenu", this._onContext);
    document.removeEventListener("keydown", this._onKeyDown);
  },

  async triggerViolation(violation) {
    if (!this.activeAttempt) return;
    const attemptId = this.activeAttempt.attempt_id;
    this.activeAttempt = null;
    this.stopTimer();
    this.unbindExamSecurity();
    try {
      await API.post("/api/neet/security-violation", { attempt_id: attemptId, violation });
    } catch (_) {}
    API.setToken("");
    App.forceLoginScreen(`Security Auto-Logout: NEET Exam terminated due to ${violation.replace(/_/g, " ")}.`);
  },

  getSubjectQuestions(subject) {
    return (this.activeAttempt?.questions || []).filter(q => q.subject === subject);
  },

  renderExamRoom(container) {
    this.bindExamSecurity();
    this.startTimer();

    const subjects = ["Physics", "Chemistry", "Biology"];
    const subjQs = this.getSubjectQuestions(this.currentSubject);
    if (this.currentIndex >= subjQs.length) this.currentIndex = 0;
    const q = subjQs[this.currentIndex];
    const answers = this.activeAttempt.answers || {};
    const totalAnswered = Object.keys(answers).length;
    const totalQs = this.activeAttempt.questions.length;

    container.innerHTML = `
      <div class="exam-shell">
        <div class="exam-topbar">
          <div>
            <strong>NEET Exam Mode — Distraction-Free Zone</strong>
            <div class="small" style="color:#cbd5e1;">Attempt #${this.activeAttempt.attempt_id} • Answered ${totalAnswered}/${totalQs}</div>
          </div>
          <div id="neet-timer-display" class="exam-timer ${this.remainingSec <= 300 ? 'urgent' : ''}">
            ${this.formatTimer(this.remainingSec)}
          </div>
          <button class="btn btn-success" onclick="NeetUI.confirmSubmit()">Submit Exam</button>
        </div>

        <div class="tabs-bar">
          ${subjects.map(s => {
            const list = this.getSubjectQuestions(s);
            const done = list.filter(item => answers[String(item.id)]).length;
            return `<button class="tab-btn ${s === this.currentSubject ? 'active' : ''}" onclick="NeetUI.switchSubject('${s}')">${s} (${done}/${list.length})</button>`;
          }).join("")}
        </div>

        <div class="exam-layout">
          <div class="card">
            ${q ? `
              <div class="section-header">
                <span class="badge badge-blue">${esc(q.subject)} • Question ${this.currentIndex + 1} of ${subjQs.length}</span>
                <span class="muted small">+4 Correct / -1 Wrong</span>
              </div>
              <p style="font-size:1.05rem;font-weight:600;margin:14px 0 18px;">${esc(q.question_text)}</p>
              ${["A", "B", "C", "D"].map(opt => {
                const txt = q["option_" + opt.toLowerCase()];
                const sel = answers[String(q.id)] === opt;
                return `
                  <div class="option-item ${sel ? 'selected' : ''}" onclick="NeetUI.selectOption(${q.id}, '${opt}')">
                    <span class="badge ${sel ? 'badge-blue' : 'badge-slate'}">${opt}</span>
                    <span>${esc(txt)}</span>
                  </div>
                `;
              }).join("")}
              <div class="section-header mt-16">
                <button class="btn btn-outline btn-sm" onclick="NeetUI.clearOption(${q.id})">Clear Choice</button>
                <div style="display:flex;gap:8px;">
                  <button class="btn btn-outline" ${this.currentIndex === 0 ? 'disabled' : ''} onclick="NeetUI.goQuestion(${this.currentIndex - 1})">← Previous</button>
                  <button class="btn btn-primary" ${this.currentIndex >= subjQs.length - 1 ? 'disabled' : ''} onclick="NeetUI.goQuestion(${this.currentIndex + 1})">Next →</button>
                </div>
              </div>
            ` : `<p class="muted">No questions in this subject.</p>`}
          </div>

          <div class="card">
            <h4>${esc(this.currentSubject)} Palette</h4>
            <p class="muted small">Green = Answered</p>
            <div class="palette-grid">
              ${subjQs.map((item, idx) => {
                const isAns = !!answers[String(item.id)];
                return `<button class="palette-btn ${isAns ? 'answered' : ''} ${idx === this.currentIndex ? 'current' : ''}" onclick="NeetUI.goQuestion(${idx})">${idx + 1}</button>`;
              }).join("")}
            </div>
            <div class="info-box mt-16">
              <strong>Security Reminder:</strong> Do not minimize window, switch tabs, or copy text — automatic logout is enforced.
            </div>
          </div>
        </div>
      </div>
    `;
  },

  switchSubject(subj) {
    this.currentSubject = subj;
    this.currentIndex = 0;
    this.renderExamRoom(document.getElementById("main-content"));
  },

  goQuestion(idx) {
    const subjQs = this.getSubjectQuestions(this.currentSubject);
    if (idx >= 0 && idx < subjQs.length) {
      this.currentIndex = idx;
      this.renderExamRoom(document.getElementById("main-content"));
    }
  },

  async selectOption(qId, opt) {
    if (!this.activeAttempt) return;
    this.activeAttempt.answers[String(qId)] = opt;
    this.renderExamRoom(document.getElementById("main-content"));
    try {
      await API.post("/api/neet/save-answer", {
        attempt_id: this.activeAttempt.attempt_id,
        question_id: qId,
        selected_option: opt,
      });
    } catch (_) {}
  },

  async clearOption(qId) {
    if (!this.activeAttempt) return;
    delete this.activeAttempt.answers[String(qId)];
    this.renderExamRoom(document.getElementById("main-content"));
    try {
      await API.post("/api/neet/save-answer", {
        attempt_id: this.activeAttempt.attempt_id,
        question_id: qId,
        selected_option: "",
      });
    } catch (_) {}
  },

  confirmSubmit() {
    if (confirm("Submit your NEET Exam now and generate your Answer Sheet (also emailed to you)?")) {
      this.submitExam(false);
    }
  },

  async submitExam(autoSubmitted = false) {
    if (!this.activeAttempt) return;
    const payload = {
      attempt_id: this.activeAttempt.attempt_id,
      answers: this.activeAttempt.answers || {},
      auto_submitted: autoSubmitted,
      email_answer_sheet: true,
    };
    this.stopTimer();
    this.unbindExamSecurity();
    this.activeAttempt = null;

    try {
      const res = await API.post("/api/neet/submit", payload);
      toast("Exam submitted! Answer sheet generated.", "success");
      this.renderResult(document.getElementById("main-content"), res);
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async viewPastAttempt(attemptId) {
    try {
      const res = await API.get(`/api/neet/attempt/${attemptId}`);
      this.renderResult(document.getElementById("main-content"), res);
    } catch (err) {
      toast(err.message, "error");
    }
  },

  renderResult(container, res) {
    const a = res.attempt;
    const sheet = res.answer_sheet || [];
    const emailMsg = res.email_delivery?.message || (a.email_sent ? "Answer sheet emailed / saved to outbox." : "");

    container.innerHTML = `
      <div class="section-header">
        <div>
          <h3>NEET Answer Sheet &amp; Performance Report (Attempt #${a.id})</h3>
          <p class="muted small">${esc(emailMsg)}</p>
        </div>
        <div style="display:flex;gap:8px;">
          <button class="btn btn-outline" onclick="window.print()">Print Answer Sheet</button>
          <button class="btn btn-primary" onclick="NeetUI.render(document.getElementById('main-content'))">Back to Exam Lobby</button>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card"><span class="stat-label">Total Score</span><span class="stat-value">${a.score} / ${a.max_score}</span></div>
        <div class="stat-card"><span class="stat-label">Correct (+4)</span><span class="stat-value" style="color:var(--success)">${a.correct_count}</span></div>
        <div class="stat-card"><span class="stat-label">Wrong (-1)</span><span class="stat-value" style="color:var(--danger)">${a.wrong_count}</span></div>
        <div class="stat-card"><span class="stat-label">Unanswered</span><span class="stat-value">${a.unanswered_count}</span></div>
      </div>

      <div class="card">
        <h4 class="mb-12">Detailed Answer Key &amp; Explanations</h4>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr><th>#</th><th>Subject</th><th>Question &amp; Explanation</th><th>Your Ans</th><th>Correct</th><th>Result</th></tr>
            </thead>
            <tbody>
              ${sheet.map((q, idx) => `
                <tr>
                  <td>${idx + 1}</td>
                  <td><span class="badge badge-blue">${esc(q.subject)}</span></td>
                  <td>
                    <div class="bold">${esc(q.question_text)}</div>
                    <div class="muted small mt-8"><em>Explanation:</em> ${esc(q.explanation || "—")}</div>
                  </td>
                  <td><strong>${esc(q.selected_option || "—")}</strong></td>
                  <td><strong style="color:var(--success)">${esc(q.correct_option)}</strong></td>
                  <td>
                    ${q.is_correct ? '<span class="badge badge-green">Correct (+4)</span>' : (!q.selected_option ? '<span class="badge badge-slate">Skipped (0)</span>' : '<span class="badge badge-red">Wrong (-1)</span>')}
                  </td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;
  },
};

// Seamless cross-subject Next -> (P45 -> C45 -> B90 = 180) and final question Submit prompt
if (typeof window !== "undefined" && window.NeetUI) {
  const SUBJECT_FLOW = ["Physics", "Chemistry", "Biology"];

  const origNext = window.NeetUI.nextQuestion ? window.NeetUI.nextQuestion.bind(window.NeetUI) : null;
  window.NeetUI.nextQuestion = function () {
    const ui = window.NeetUI;
    if (!ui || !Array.isArray(ui.questions)) {
      return origNext && origNext();
    }
    const subjQs = typeof ui.getSubjectQuestions === "function"
      ? ui.getSubjectQuestions(ui.currentSubject)
      : ui.questions;

    if (ui.currentIndex < subjQs.length - 1) {
      ui.currentIndex += 1;
      if (typeof ui.render === "function") ui.render();
      return;
    }

    const curSubjIdx = SUBJECT_FLOW.indexOf(ui.currentSubject);
    if (curSubjIdx !== -1 && curSubjIdx < SUBJECT_FLOW.length - 1) {
      const nextSubj = SUBJECT_FLOW[curSubjIdx + 1];
      if (typeof ui.switchSubject === "function") {
        ui.switchSubject(nextSubj);
        return;
      }
      ui.currentSubject = nextSubj;
      ui.currentIndex = 0;
      if (typeof ui.render === "function") ui.render();
      return;
    }

    // Reached final question of Biology (end of 180 questions)
    const banner = document.getElementById("neet-final-submit-bar");
    if (banner) {
      banner.style.display = "flex";
      banner.scrollIntoView({ behavior: "smooth", block: "nearest" });
    } else if (typeof ui.confirmSubmit === "function") {
      ui.confirmSubmit();
    } else if (typeof ui.submitExam === "function") {
      ui.submitExam();
    }
  };

  const origRender = window.NeetUI.render ? window.NeetUI.render.bind(window.NeetUI) : null;
  window.NeetUI.render = function () {
    if (origRender) origRender();
    const ui = window.NeetUI;
    if (!ui || !Array.isArray(ui.questions) || !ui.questions.length) return;

    const totalQs = ui.questions.length;
    const subjQs = typeof ui.getSubjectQuestions === "function"
      ? ui.getSubjectQuestions(ui.currentSubject)
      : ui.questions;
    const isLastOverall =
      ui.currentSubject === "Biology" && ui.currentIndex >= subjQs.length - 1;

    let bar = document.getElementById("neet-final-submit-bar");
    if (!bar) {
      bar = document.createElement("div");
      bar.id = "neet-final-submit-bar";
      bar.style.cssText =
        "margin-top:14px;padding:12px 16px;border-radius:10px;background:#ecfdf5;border:1px solid #10b981;display:none;align-items:center;justify-content:space-between;gap:12px;";
      bar.innerHTML = `
        <span style="font-weight:600;color:#065f46;">All ${totalQs} questions reached (P45 + C45 + B90). Ready to submit your 3-hour NEET exam?</span>
        <button type="button" onclick="NeetUI.submitExam ? NeetUI.submitExam() : document.querySelector('[onclick*=Submit]')?.click()" style="padding:8px 16px;border:none;border-radius:8px;background:#059669;color:#fff;font-weight:600;cursor:pointer;">Submit Final Exam</button>
      `;
      const container = document.querySelector(".question-card, #neet-question-area, main") || document.body;
      container.appendChild(bar);
    } else {
      bar.querySelector("span").textContent =
        `All ${totalQs} questions reached (P45 + C45 + B90). Ready to submit your 3-hour NEET exam?`;
    }
    bar.style.display = isLastOverall ? "flex" : "none";
  };
}
