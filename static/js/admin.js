const AdminUI = {
  activeTab: "overview", // overview | telegram | coupons | users | questions | security

  async render(container, initialTab = null) {
    if (initialTab) this.activeTab = initialTab;
    container.innerHTML = `
      <div class="tabs-bar">
        <button class="tab-btn ${this.activeTab === 'overview' ? 'active' : ''}" onclick="AdminUI.switchTab('overview')">📊 Analytics &amp; Storage</button>
        <button class="tab-btn ${this.activeTab === 'payments' ? 'active' : ''}" onclick="AdminUI.switchTab('payments')">💳 UPI Payments</button>
        <button class="tab-btn ${this.activeTab === 'telegram' ? 'active' : ''}" onclick="AdminUI.switchTab('telegram')">✈️ Telegram Link Manager</button>
        <button class="tab-btn ${this.activeTab === 'coupons' ? 'active' : ''}" onclick="AdminUI.switchTab('coupons')">🎟️ Trial &amp; Coupon Codes</button>
        <button class="tab-btn ${this.activeTab === 'users' ? 'active' : ''}" onclick="AdminUI.switchTab('users')">👥 Users &amp; Access</button>
        <button class="tab-btn ${this.activeTab === 'questions' ? 'active' : ''}" onclick="AdminUI.switchTab('questions')">📝 NEET Question Bank</button>
        <button class="tab-btn ${this.activeTab === 'security' ? 'active' : ''}" onclick="AdminUI.switchTab('security')">🔐 Admin Credentials &amp; Settings</button>
      </div>
      <div id="admin-subview"></div>
    `;
    const sub = document.getElementById("admin-subview");
    if (this.activeTab === "overview") await this.renderOverview(sub);
    else if (this.activeTab === "payments") await this.renderPayments(sub);
    else if (this.activeTab === "telegram") await this.renderTelegramManager(sub);
    else if (this.activeTab === "coupons") await this.renderCoupons(sub);
    else if (this.activeTab === "users") await this.renderUsers(sub);
    else if (this.activeTab === "questions") await this.renderQuestions(sub);
    else if (this.activeTab === "security") await this.renderSecurity(sub);
  },

  switchTab(tab) {
    this.activeTab = tab;
    this.render(document.getElementById("main-content"), tab);
  },

  async renderOverview(sub) {
    sub.innerHTML = `<div class="card"><p class="muted">Loading admin analytics...</p></div>`;
    try {
      const [data, modData] = await Promise.all([
        API.get("/api/admin/dashboard"),
        API.get("/api/admin/modules"),
      ]);
      const m = data.metrics;
      const st = data.storage;
      const barCls = st.hard_limit_reached ? "crit" : (st.warning_triggered ? "warn" : "");

      sub.innerHTML = `
        ${m.pending_payments > 0 ? `
          <div class="alert alert-warning" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
            <span><strong>💳 ${m.pending_payments} UPI Payment(s) Waiting for Verification!</strong> Review customer UTR numbers &amp; approve in 1 click to unlock their service.</span>
            <button class="btn btn-phonepe btn-sm" onclick="AdminUI.switchTab('payments')">Verify Payments Now →</button>
          </div>
        ` : ""}
        ${st.hard_limit_reached ? `<div class="alert alert-danger"><strong>🚨 HARD STORAGE LIMIT REACHED (${st.used_gb} GB / ${st.limit_gb} GB):</strong> New resource additions &amp; uploads are automatically blocked to prevent overage costs!</div>` : ""}
        ${!st.hard_limit_reached && st.warning_triggered ? `<div class="alert alert-warning"><strong>⚠️ ADMIN STORAGE ALERT (${st.used_gb} GB / ${st.limit_gb} GB):</strong> Usage crossed the ${st.warning_gb} GB warning threshold!</div>` : ""}

        <div class="stats-grid">
          <div class="stat-card"><span class="stat-label">Total Users</span><span class="stat-value">${m.total_users}</span><span class="small muted">Students: ${m.users_by_role.student||0} • Emp: ${m.users_by_role.employer||0}</span></div>
          <div class="stat-card"><span class="stat-label">Total Sales Revenue</span><span class="stat-value" style="color:var(--success)">₹${m.total_revenue}</span><span class="small muted">${m.total_sales} PhonePe txns</span></div>
          <div class="stat-card"><span class="stat-label">File Downloads</span><span class="stat-value">${m.total_downloads}</span><span class="small muted">Tracked Telegram links</span></div>
          <div class="stat-card"><span class="stat-label">Active Trials / Plans</span><span class="stat-value">${m.active_premium}</span><span class="small muted">NEET Exams: ${m.total_exams} • Jobs: ${m.total_jobs}</span></div>
        </div>

        <div class="card mb-16">
          <div class="section-header">
            <div>
              <h3>Storage Monitoring System (8 GB Alert / 10 GB Hard Limit)</h3>
              <p class="muted small">Tracks SQLite DB (${(st.db_bytes/1024/1024).toFixed(2)} MB) + Uploads + Tracked Resources (${(st.tracked_ebooks_bytes/1024/1024).toFixed(1)} MB) + Simulated Offset</p>
            </div>
            <span class="badge ${st.hard_limit_reached ? 'badge-red' : st.warning_triggered ? 'badge-amber' : 'badge-green'}">${st.used_gb} GB / ${st.limit_gb} GB (${st.percent_used}%)</span>
          </div>
          <div class="storage-bar-bg">
            <div class="storage-bar-fill ${barCls}" style="width:${st.percent_used}%;"></div>
            <div class="storage-marker-80" title="8 GB Admin Alert Threshold"></div>
          </div>
          <div class="section-header mt-8" style="margin-bottom:0;">
            <span class="small muted">Marker at 80% = <strong>8 GB Alert</strong> • 100% = <strong>10 GB Hard Block</strong></span>
            <div style="display:flex;gap:6px;flex-wrap:wrap;">
              <button class="btn btn-outline btn-sm" onclick="AdminUI.simulateStorage(0)">Reset Actual</button>
              <button class="btn btn-outline btn-sm" onclick="AdminUI.simulateStorage(8.4)">Test 8.4 GB Alert</button>
              <button class="btn btn-danger-outline btn-sm" onclick="AdminUI.simulateStorage(10.1)">Test 10.1 GB Hard Block</button>
            </div>
          </div>
        </div>

        <div class="two-col mb-16">
          <div class="card">
            <h4 class="mb-12">Recent Sales Transactions (PhonePe)</h4>
            <div class="table-wrap">
              <table class="data-table">
                <thead><tr><th>User</th><th>Type</th><th>Amount</th><th>Status</th></tr></thead>
                <tbody>
                  ${data.recent_transactions.length === 0 ? `<tr><td colspan="4" class="muted">No transactions yet.</td></tr>` : data.recent_transactions.map(t => `
                    <tr>
                      <td>${esc(t.username)}</td>
                      <td>${esc(t.item_type)}</td>
                      <td>₹${t.amount}</td>
                      <td><span class="badge ${t.status === 'SUCCESS' ? 'badge-green' : t.status === 'FAILED' ? 'badge-red' : 'badge-amber'}">${esc(t.status)}</span></td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
            </div>
          </div>

          <div class="card">
            <h4 class="mb-12">Recent Activity &amp; Security Audit Log</h4>
            <div class="table-wrap" style="max-height:280px;overflow-y:auto;">
              <table class="data-table">
                <thead><tr><th>User</th><th>Action</th><th>Details</th></tr></thead>
                <tbody>
                  ${data.recent_activity.map(a => `
                    <tr>
                      <td>${esc(a.username || "system")}</td>
                      <td><span class="badge ${a.action.includes('SECURITY') ? 'badge-red' : 'badge-slate'}">${esc(a.action)}</span></td>
                      <td class="small">${esc(a.details)}</td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div class="card">
          <h4 class="mb-12">Modular Architecture — Active Registered Plugins (${modData.modules.length})</h4>
          <div class="cards-grid">
            ${modData.modules.map(mod => `
              <div style="border:1px solid var(--border);border-radius:8px;padding:12px;">
                <div class="bold">${esc(mod.name)}</div>
                <div class="small muted">Prefix: <code>${esc(mod.prefix)}</code> • v${esc(mod.version)}</div>
              </div>
            `).join("")}
          </div>
        </div>
      `;
    } catch (err) {
      sub.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  },

  async renderPayments(sub) {
    sub.innerHTML = `<div class="card"><p class="muted">Loading UPI payment submissions...</p></div>`;
    try {
      const data = await API.get("/api/admin/payments");
      const list = data.payments || [];
      const pending = list.filter(p => p.status === "PENDING_VERIFICATION");
      sub.innerHTML = `
        <div class="card">
          <div class="section-header">
            <div>
              <h3>UPI QR Payment Verification &amp; Service Activation (${list.length} Total • ${pending.length} Pending)</h3>
              <p class="muted small">Match the customer's 12-digit UTR number in your PhonePe / ICICI Bank app, then click <strong>Approve &amp; Unlock</strong> to activate their service immediately.</p>
            </div>
            <button class="btn btn-outline btn-sm" onclick="AdminUI.renderPayments(document.getElementById('admin-subview'))">🔄 Refresh</button>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Customer</th><th>Service</th><th>Amount</th><th>UTR &amp; Payer</th><th>Proof</th><th>Status</th><th>Action</th></tr></thead>
              <tbody>
                ${list.length === 0 ? `<tr><td colspan="7" class="muted">No UPI payments recorded yet.</td></tr>` : list.map(p => `
                  <tr>
                    <td><strong>${esc(p.full_name)}</strong><div class="small muted">${esc(p.username)} • ${esc(p.email)}</div></td>
                    <td>${p.item_type === 'subscription' ? '<span class="badge badge-purple">₹100 Monthly Plan</span>' : `<span class="badge badge-blue">eBook: ${esc(p.ebook_title || '#' + p.item_id)}</span>`}</td>
                    <td class="bold">₹${p.amount}</td>
                    <td>
                      <code><strong>${esc(p.utr_number || '—')}</strong></code>
                      ${p.payer_upi ? `<div class="small muted">${esc(p.payer_upi)}</div>` : ''}
                      <div class="small muted">${esc(p.created_at)}</div>
                    </td>
                    <td>
                      ${p.payment_proof_url ? `<a href="${esc(p.payment_proof_url)}" target="_blank" class="btn btn-outline btn-sm" onclick="App.ignoreNextVisibilityLogout=true">View Screenshot</a>` : '<span class="small muted">No file</span>'}
                    </td>
                    <td>
                      <span class="badge ${p.status === 'SUCCESS' ? 'badge-green' : p.status === 'PENDING_VERIFICATION' ? 'badge-amber' : p.status === 'REJECTED' ? 'badge-red' : 'badge-slate'}">${esc(p.status)}</span>
                    </td>
                    <td>
                      ${p.status === 'PENDING_VERIFICATION' || p.status === 'PENDING' ? `
                        <div style="display:flex;gap:6px;flex-wrap:wrap;">
                          <button class="btn btn-success btn-sm" onclick="AdminUI.approvePayment(${p.id})">✅ Approve &amp; Unlock</button>
                          <button class="btn btn-danger-outline btn-sm" onclick="AdminUI.rejectPayment(${p.id})">Reject</button>
                        </div>
                      ` : `<span class="small muted">${esc(p.admin_note || 'Completed')}</span>`}
                    </td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      `;
    } catch (err) {
      sub.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  },

  async approvePayment(txnRowId) {
    if (!confirm("Confirm payment received in PhonePe/ICICI and unlock the user's service now?")) return;
    try {
      const res = await API.post(`/api/admin/payments/${txnRowId}/approve`, { admin_note: "Verified & approved by Admin" });
      toast(res.message, "success");
      this.renderPayments(document.getElementById("admin-subview"));
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async rejectPayment(txnRowId) {
    const reason = prompt("Reason for rejecting this payment:", "UTR number did not match PhonePe/bank receipt");
    if (reason === null) return;
    try {
      const res = await API.post(`/api/admin/payments/${txnRowId}/reject`, { admin_note: reason });
      toast(res.message, "warning");
      this.renderPayments(document.getElementById("admin-subview"));
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async uploadPaymentQr(e) {
    e.preventDefault();
    const inp = document.getElementById("payment-qr-file");
    if (!inp || !inp.files.length) return toast("Select a QR image first.", "warning");
    const fd = new FormData();
    fd.append("qr", inp.files[0]);
    try {
      const res = await API.upload("/api/admin/payment-qr", fd);
      App.settings.payment_qr_url = res.payment_qr_url;
      const prev = document.getElementById("admin-qr-preview");
      if (prev) prev.src = res.payment_qr_url;
      toast(res.message, "success");
      e.target.reset();
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async savePaymentSettings() {
    try {
      const payload = {
        payment_upi_id: document.getElementById("set-upi-id").value.trim(),
        payment_upi_alt: document.getElementById("set-upi-alt").value.trim(),
        payment_upi_number: document.getElementById("set-upi-num").value.trim(),
        payment_approval_mode: document.getElementById("set-pay-mode").value,
      };
      await API.put("/api/admin/settings", payload);
      Object.assign(App.settings, payload);
      toast("UPI QR Scanner & payment verification mode saved!", "success");
      this.loadCloudStorageInfo();
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async simulateStorage(gb) {
    try {
      const res = await API.post("/api/admin/storage/simulate", { simulated_gb: gb });
      toast(res.message, gb >= 10 ? "error" : gb >= 8 ? "warning" : "success");
      this.renderOverview(document.getElementById("admin-subview"));
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async renderTelegramManager(sub) {
    try {
      const data = await API.get("/api/admin/ebooks");
      const books = data.ebooks || [];
      sub.innerHTML = `
        <div class="two-col">
          <div class="card">
            <h3 class="mb-12">Telegram File Link Manager</h3>
            <div class="info-box">
              <strong>How to get a link:</strong> Upload your PDF/document to a Telegram channel, group, or Saved Messages, copy the message/file direct link (e.g. <code>https://t.me/your_channel/123</code>), and paste it below.
            </div>
            <form onsubmit="AdminUI.addTelegramResource(event)">
              <div class="form-group"><label class="field-label">eBook / Resource Title</label><input id="tg-title" class="input" required placeholder="NEET Biology Rapid Revision PDF" /></div>
              <div class="form-group"><label class="field-label">Direct Telegram Link</label><input id="tg-link" class="input" required placeholder="https://t.me/your_channel/125" /></div>
              <div class="form-grid-3">
                <div class="form-group"><label class="field-label">Category</label>
                  <select id="tg-cat" class="input"><option>NEET Prep</option><option>Physics</option><option>Chemistry</option><option>Math</option><option>Career Guide</option></select>
                </div>
                <div class="form-group"><label class="field-label">Price (₹, 0 = Free)</label><input id="tg-price" type="number" step="1" min="0" class="input" value="49" /></div>
                <div class="form-group"><label class="field-label">File Size (MB)</label><input id="tg-size" type="number" step="0.1" min="0.1" class="input" value="15" /></div>
              </div>
              <div class="form-group"><label class="field-label">Author / Source</label><input id="tg-author" class="input" value="EduPath Faculty" /></div>
              <div class="form-group"><label class="field-label">Description</label><textarea id="tg-desc" class="input" rows="2"></textarea></div>
              <button type="submit" class="btn btn-primary full-width">Attach Telegram Link &amp; Publish</button>
            </form>
          </div>
          <div class="card">
            <h3 class="mb-12">Managed eBooks &amp; Telegram Links (${books.length})</h3>
            <div class="table-wrap">
              <table class="data-table">
                <thead><tr><th>Title</th><th>Price</th><th>Downloads</th><th>Action</th></tr></thead>
                <tbody>
                  ${books.map(b => `
                    <tr>
                      <td>
                        <div class="bold">${esc(b.title)}</div>
                        <div class="small muted" style="word-break:break-all;">${esc(b.telegram_link)}</div>
                      </td>
                      <td>${Number(b.price) <= 0 ? 'FREE' : '₹' + b.price}</td>
                      <td>${b.download_count}</td>
                      <td><button class="btn btn-danger-outline btn-sm" onclick="AdminUI.deleteEbook(${b.id})">Delete</button></td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      `;
    } catch (err) {
      sub.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  },

  async addTelegramResource(e) {
    e.preventDefault();
    try {
      const res = await API.post("/api/admin/ebooks", {
        title: document.getElementById("tg-title").value,
        telegram_link: document.getElementById("tg-link").value,
        category: document.getElementById("tg-cat").value,
        price: parseFloat(document.getElementById("tg-price").value || "0"),
        file_size_mb: parseFloat(document.getElementById("tg-size").value || "5"),
        author: document.getElementById("tg-author").value,
        description: document.getElementById("tg-desc").value,
      });
      toast(res.message, "success");
      e.target.reset();
      this.renderTelegramManager(document.getElementById("admin-subview"));
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async deleteEbook(id) {
    if (!confirm("Delete this eBook resource?")) return;
    try {
      await API.del(`/api/admin/ebooks/${id}`);
      toast("Resource deleted.", "info");
      this.renderTelegramManager(document.getElementById("admin-subview"));
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async renderCoupons(sub) {
    try {
      const data = await API.get("/api/admin/coupons");
      const coupons = data.coupons || [];
      sub.innerHTML = `
        <div class="two-col">
          <div class="card">
            <h3 class="mb-12">Generate Custom Trial / Coupon Code</h3>
            <p class="muted small mb-12">Grant temporary free access (1 day, 7 days, 1 month, or custom) that automatically expires and steers users to the ₹100/month subscription plan.</p>
            <form onsubmit="AdminUI.createCoupon(event)">
              <div class="form-group"><label class="field-label">Custom Code (leave blank to auto-generate)</label><input id="cp-code" class="input" placeholder="e.g. NEET7DAYS" /></div>
              <div class="form-grid-2">
                <div class="form-group"><label class="field-label">Duration (Days)</label>
                  <select id="cp-days" class="input">
                    <option value="1">1 Day Trial</option>
                    <option value="7">7 Days Trial</option>
                    <option value="15">15 Days Trial</option>
                    <option value="30" selected>1 Month (30 Days)</option>
                  </select>
                </div>
                <div class="form-group"><label class="field-label">Max Redemptions</label><input id="cp-max" type="number" class="input" value="100" min="1" /></div>
              </div>
              <button type="submit" class="btn btn-primary full-width">Create Trial Code</button>
            </form>
          </div>
          <div class="card">
            <h3 class="mb-12">Active &amp; Past Trial Codes</h3>
            <div class="table-wrap">
              <table class="data-table">
                <thead><tr><th>Code</th><th>Duration</th><th>Uses</th><th>Status</th><th>Action</th></tr></thead>
                <tbody>
                  ${coupons.map(c => `
                    <tr>
                      <td><code><strong>${esc(c.code)}</strong></code></td>
                      <td>${c.duration_days} day(s)</td>
                      <td>${c.used_count} / ${c.max_uses}</td>
                      <td><span class="badge ${c.is_active ? 'badge-green' : 'badge-slate'}">${c.is_active ? 'Active' : 'Disabled'}</span></td>
                      <td>
                        <button class="btn btn-outline btn-sm" onclick="AdminUI.toggleCoupon(${c.id}, ${!c.is_active})">${c.is_active ? 'Disable' : 'Enable'}</button>
                        <button class="btn btn-danger-outline btn-sm" onclick="AdminUI.deleteCoupon(${c.id})">✕</button>
                      </td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      `;
    } catch (err) {
      sub.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  },

  async createCoupon(e) {
    e.preventDefault();
    try {
      const res = await API.post("/api/admin/coupons", {
        code: document.getElementById("cp-code").value,
        duration_days: parseInt(document.getElementById("cp-days").value, 10),
        max_uses: parseInt(document.getElementById("cp-max").value, 10),
      });
      toast(res.message, "success");
      e.target.reset();
      this.renderCoupons(document.getElementById("admin-subview"));
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async toggleCoupon(id, isActive) {
    await API.put(`/api/admin/coupons/${id}`, { is_active: isActive });
    this.renderCoupons(document.getElementById("admin-subview"));
  },

  async deleteCoupon(id) {
    await API.del(`/api/admin/coupons/${id}`);
    this.renderCoupons(document.getElementById("admin-subview"));
  },

  async renderUsers(sub) {
    try {
      const data = await API.get("/api/admin/users");
      const users = data.users || [];
      sub.innerHTML = `
        <div class="card">
          <h3 class="mb-12">User Role &amp; Access Management (${users.length})</h3>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>User</th><th>Role</th><th>Plan / Expiry</th><th>Status</th><th>Quick Controls</th></tr></thead>
              <tbody>
                ${users.map(u => `
                  <tr>
                    <td><strong>${esc(u.full_name)}</strong><div class="small muted">${esc(u.username)} • ${esc(u.email)}</div></td>
                    <td>
                      <select class="input" style="width:120px;padding:4px 8px;" onchange="AdminUI.updateUser(${u.id}, {role: this.value})">
                        ${["student", "employer", "admin"].map(r => `<option ${u.role === r ? 'selected' : ''}>${r}</option>`).join("")}
                      </select>
                    </td>
                    <td class="small">${esc(u.subscription_plan)}<div class="muted">${esc(u.subscription_expires_at || "No expiry")}</div></td>
                    <td><span class="badge ${u.is_active ? 'badge-green' : 'badge-red'}">${u.is_active ? 'Active' : 'Suspended'}</span></td>
                    <td style="display:flex;gap:6px;flex-wrap:wrap;">
                      <button class="btn btn-outline btn-sm" onclick="AdminUI.updateUser(${u.id}, {is_active: ${!u.is_active}})">${u.is_active ? 'Suspend' : 'Activate'}</button>
                      <button class="btn btn-outline btn-sm" onclick="AdminUI.updateUser(${u.id}, {grant_days: 30})">+30d Pro</button>
                    </td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      `;
    } catch (err) {
      sub.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  },

  async updateUser(id, payload) {
    try {
      await API.put(`/api/admin/users/${id}`, payload);
      toast("User updated.", "success");
      this.renderUsers(document.getElementById("admin-subview"));
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async renderQuestions(sub) {
    try {
      const data = await API.get("/api/admin/questions");
      const qs = data.questions || [];
      sub.innerHTML = `
        <div class="two-col">
          <div class="card">
            <h3 class="mb-12">Add NEET Question</h3>
            <form onsubmit="AdminUI.addQuestion(event)">
              <div class="form-grid-2">
                <div class="form-group"><label class="field-label">Subject</label>
                  <select id="q-subj" class="input"><option>Physics</option><option>Chemistry</option><option>Math</option></select>
                </div>
                <div class="form-group"><label class="field-label">Correct Option</label>
                  <select id="q-correct" class="input"><option>A</option><option>B</option><option>C</option><option>D</option></select>
                </div>
              </div>
              <div class="form-group"><label class="field-label">Question Text</label><textarea id="q-text" class="input" rows="2" required></textarea></div>
              <div class="form-grid-2">
                <div class="form-group"><label class="field-label">Option A</label><input id="q-a" class="input" required /></div>
                <div class="form-group"><label class="field-label">Option B</label><input id="q-b" class="input" required /></div>
                <div class="form-group"><label class="field-label">Option C</label><input id="q-c" class="input" required /></div>
                <div class="form-group"><label class="field-label">Option D</label><input id="q-d" class="input" required /></div>
              </div>
              <div class="form-group"><label class="field-label">Explanation</label><input id="q-exp" class="input" placeholder="Short explanation for Answer Sheet" /></div>
              <button type="submit" class="btn btn-primary full-width">Add Question</button>
            </form>
          </div>
          <div class="card">
            <h3 class="mb-12">Question Bank (${qs.length} Total)</h3>
            <div style="max-height:460px;overflow-y:auto;">
              ${qs.map(q => `
                <div style="border-bottom:1px solid var(--border);padding:10px 0;display:flex;justify-content:space-between;gap:10px;">
                  <div>
                    <span class="badge badge-blue">${esc(q.subject)}</span>
                    <span class="badge badge-green">Ans: ${esc(q.correct_option)}</span>
                    <div class="small mt-8">${esc(q.question_text)}</div>
                  </div>
                  <button class="btn btn-danger-outline btn-sm" onclick="AdminUI.deleteQuestion(${q.id})">✕</button>
                </div>
              `).join("")}
            </div>
          </div>
        </div>
      `;
    } catch (err) {
      sub.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  },

  async addQuestion(e) {
    e.preventDefault();
    try {
      await API.post("/api/admin/questions", {
        subject: document.getElementById("q-subj").value,
        correct_option: document.getElementById("q-correct").value,
        question_text: document.getElementById("q-text").value,
        option_a: document.getElementById("q-a").value,
        option_b: document.getElementById("q-b").value,
        option_c: document.getElementById("q-c").value,
        option_d: document.getElementById("q-d").value,
        explanation: document.getElementById("q-exp").value,
      });
      toast("Question added to NEET bank!", "success");
      e.target.reset();
      this.renderQuestions(document.getElementById("admin-subview"));
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async deleteQuestion(id) {
    await API.del(`/api/admin/questions/${id}`);
    this.renderQuestions(document.getElementById("admin-subview"));
  },

  async renderSecurity(sub) {
    const autoLogout = App.settings?.auto_logout_on_minimize !== false;
    const st = App.settings || {};
    sub.innerHTML = `
      <div class="card mb-16">
        <h3 class="mb-12">Website Branding, Owner Photo (Downside Footer) &amp; Copyright Years</h3>
        <div class="two-col">
          <div>
            <div class="owner-preview-row">
              <div class="owner-photo-ring">
                <img id="admin-owner-preview" class="owner-photo-img" src="${esc(st.owner_photo_url || '/static/img/owner-photo.jpg')}" alt="Owner Photo" />
                <span class="owner-verified-dot">✓</span>
              </div>
              <div>
                <div class="bold">${esc(st.owner_name || 'Manish Kumar Raman')}</div>
                <div class="small muted">${esc(st.owner_title || 'Founder & Owner')} • Shown at website bottom footer</div>
              </div>
            </div>
            <form onsubmit="AdminUI.uploadOwnerPhoto(event)">
              <div class="form-group">
                <label class="field-label">Upload Real Owner Photo (JPG / PNG / WEBP — Max 5 MB)</label>
                <input id="owner-photo-file" type="file" accept="image/png,image/jpeg,image/webp,image/gif" class="input" required />
              </div>
              <button type="submit" class="btn btn-accent full-width">Upload &amp; Show Owner Photo in Footer</button>
            </form>
          </div>

          <div>
            <div class="form-grid-2">
              <div class="form-group">
                <label class="field-label">Website Name</label>
                <input id="set-platform-name" class="input" value="${esc(st.platform_name || 'ManishEdupath_Platform')}" />
              </div>
              <div class="form-group">
                <label class="field-label">Rights Reserved Years</label>
                <input id="set-copyright-years" class="input" value="${esc(st.copyright_years || '2026-2031')}" />
              </div>
            </div>
            <div class="form-grid-2">
              <div class="form-group">
                <label class="field-label">Owner Name</label>
                <input id="set-owner-name" class="input" value="${esc(st.owner_name || 'Manish Kumar Raman')}" />
              </div>
              <div class="form-group">
                <label class="field-label">Owner Title / Designation</label>
                <input id="set-owner-title" class="input" value="${esc(st.owner_title || 'Founder & Owner')}" />
              </div>
            </div>
            <button class="btn btn-primary full-width" onclick="AdminUI.saveBranding()">Save Website Name &amp; Footer Rights</button>
          </div>
        </div>
      </div>

<div id="cloud-storage-init-hook" style="display:none;"></div><script>setTimeout(()=>AdminUI.loadCloudStorageInfo&&AdminUI.loadCloudStorageInfo(),50)</script><div class="card mb-16" id="cloud-storage-10gb-card">
        <div class="section-header">
          <div>
            <h3>☁️ Render Hosting + 10 GB Free Cloud Storage (Cloudflare R2 / Backblaze B2)</h3>
            <p class="muted small">Store up to <strong>10 GB free</strong> on Cloudflare R2 or Backblaze B2 while running your Flask app on Render free tier.</p>
          </div>
          <div style="display:flex;gap:8px;">
            <button type="button" class="btn btn-outline btn-sm" onclick="AdminUI.testCloudStorage()">⚡ Test R2 / B2 Connection</button>
            <button type="button" class="btn btn-primary btn-sm" onclick="AdminUI.saveCloudStorageConfig()">Save Storage Config</button>
          </div>
        </div>
        <div id="cloud-storage-status-banner" class="info-box">Checking cloud storage status...</div>
        <div class="form-grid-3">
          <div class="form-group">
            <label class="field-label">Storage Provider (10 GB Free)</label>
            <select id="cs-provider" class="input">
              <option value="local" ${(st.cloud_storage_provider || 'local') === 'local' ? 'selected' : ''}>Local Disk / Telegram Links</option>
              <option value="r2" ${st.cloud_storage_provider === 'r2' ? 'selected' : ''}>Cloudflare R2 (10 GB Free, $0 Egress)</option>
              <option value="b2" ${st.cloud_storage_provider === 'b2' ? 'selected' : ''}>Backblaze B2 (10 GB Free)</option>
            </select>
          </div>
          <div class="form-group">
            <label class="field-label">Bucket Name</label>
            <input id="cs-bucket" class="input" placeholder="e.g. manishedupath-10gb" value="${esc(st.cloud_storage_bucket || '')}" />
          </div>
          <div class="form-group">
            <label class="field-label">Region (use <code>auto</code> for R2, or e.g. <code>us-west-004</code> for B2)</label>
            <input id="cs-region" class="input" value="${esc(st.cloud_storage_region || 'auto')}" />
          </div>
        </div>
        <div class="form-grid-2">
          <div class="form-group">
            <label class="field-label">S3 Endpoint URL (Optional if Cloudflare Account ID or B2 Region set)</label>
            <input id="cs-endpoint" class="input" placeholder="https://<account_id>.r2.cloudflarestorage.com" value="${esc(st.cloud_storage_endpoint || '')}" />
          </div>
          <div class="form-group">
            <label class="field-label">Public CDN / Custom Domain URL (Optional)</label>
            <input id="cs-public-url" class="input" placeholder="https://pub-xxxx.r2.dev" value="${esc(st.cloud_storage_public_url || '')}" />
          </div>
        </div>
        <p class="small muted">Set <code>CLOUD_STORAGE_ACCESS_KEY</code> and <code>CLOUD_STORAGE_SECRET_KEY</code> inside your <strong>Render → Environment</strong> tab (or <code>.env</code> locally) to keep secret keys safe.</p>
      </div>

      <div class="card mb-16">
        <h3 class="mb-12">PhonePe / UPI QR Scanner &amp; Payment Verification Settings</h3>
        <div class="two-col">
          <div>
            <div class="owner-preview-row">
              <img id="admin-qr-preview" src="${esc(st.payment_qr_url || '/static/img/payment-qr.png')}" alt="Payment QR" style="width:84px;height:84px;border-radius:10px;border:2px solid #5f259f;background:#fff;padding:4px;object-fit:contain;" />
              <div>
                <div class="bold">Active PhonePe / UPI QR Scanner</div>
                <div class="small muted">Shown whenever any user purchases a ₹${st.monthly_plan_price || 100}/mo plan or paid eBook.</div>
              </div>
            </div>
            <form onsubmit="AdminUI.uploadPaymentQr(event)">
              <div class="form-group">
                <label class="field-label">Replace Payment QR Image (Optional — PNG/JPG/WEBP)</label>
                <input id="payment-qr-file" type="file" accept="image/png,image/jpeg,image/webp" class="input" required />
              </div>
              <button type="submit" class="btn btn-phonepe full-width">Upload New Payment QR Scanner</button>
            </form>
          </div>
          <div>
            <div class="form-grid-2">
              <div class="form-group">
                <label class="field-label">Primary UPI ID</label>
                <input id="set-upi-id" class="input" value="${esc(st.payment_upi_id || '9060196522-2@ibl')}" />
              </div>
              <div class="form-group">
                <label class="field-label">Alternate UPI ID</label>
                <input id="set-upi-alt" class="input" value="${esc(st.payment_upi_alt || '9060196522-2@ybl')}" />
              </div>
            </div>
            <div class="form-grid-2">
              <div class="form-group">
                <label class="field-label">UPI Number</label>
                <input id="set-upi-num" class="input" value="${esc(st.payment_upi_number || '9060196522')}" />
              </div>
              <div class="form-group">
                <label class="field-label">Service Activation Mode After QR Payment</label>
                <select id="set-pay-mode" class="input">
                  <option value="admin_approval" ${(st.payment_approval_mode || 'admin_approval') === 'admin_approval' ? 'selected' : ''}>Admin Approves UTR (Safe — Prevents Fake UTR)</option>
                  <option value="instant_utr" ${st.payment_approval_mode === 'instant_utr' ? 'selected' : ''}>Instant Auto-Unlock on 12-Digit UTR</option>
                </select>
              </div>
            </div>
            <button class="btn btn-primary full-width" onclick="AdminUI.savePaymentSettings()">Save UPI QR &amp; Payment Settings</button>
          </div>
        </div>
      </div>

      <div class="two-col">
        <div class="card">
          <h3 class="mb-12">Update Admin Credentials</h3>
          <p class="muted small mb-12">Default credentials are <code>admin</code> / <code>Manishprasad705</code>. Update them here anytime.</p>
          <form onsubmit="AdminUI.updateCredentials(event)">
            <div class="form-group"><label class="field-label">Current Password</label><input id="adm-cur-pw" type="password" class="input" required /></div>
            <div class="form-group"><label class="field-label">New Username (leave blank to keep current)</label><input id="adm-new-user" class="input" value="${esc(App.user?.username || 'admin')}" /></div>
            <div class="form-group"><label class="field-label">New Password (leave blank to keep current)</label><input id="adm-new-pw" type="password" class="input" placeholder="Min 6 characters" /></div>
            <button type="submit" class="btn btn-primary full-width">Update Admin Login</button>
          </form>
        </div>

        <div class="card">
          <h3 class="mb-12">Platform Security &amp; Plan Settings</h3>
          <div class="form-group">
            <label class="field-label">Platform-Wide Auto-Logout on Window Minimize</label>
            <select id="set-auto-logout" class="input">
              <option value="true" ${autoLogout ? 'selected' : ''}>ENABLED (Strict — logs out whenever browser window is minimized/hidden)</option>
              <option value="false" ${!autoLogout ? 'selected' : ''}>NEET Exam Only (Allows switching tabs outside exam)</option>
            </select>
            <p class="muted small mt-8">Note: Inside an active NEET Exam, minimize &amp; copy auto-logout is ALWAYS strictly enforced.</p>
          </div>
          <div class="form-group">
            <label class="field-label">Monthly Subscription Price (₹)</label>
            <input id="set-plan-price" type="number" class="input" value="${st.monthly_plan_price || 100}" />
          </div>
          <button class="btn btn-primary full-width" onclick="AdminUI.saveSettings()">Save Security Settings</button>
        </div>
      </div>
    `;
  },

  async uploadOwnerPhoto(e) {
    e.preventDefault();
    const inp = document.getElementById("owner-photo-file");
    if (!inp || !inp.files.length) return toast("Please choose an image file first.", "warning");
    const fd = new FormData();
    fd.append("photo", inp.files[0]);
    try {
      const res = await API.upload("/api/admin/owner-photo", fd);
      App.settings.owner_photo_url = res.owner_photo_url;
      App.applyBranding();
      const prev = document.getElementById("admin-owner-preview");
      if (prev) prev.src = res.owner_photo_url;
      toast(res.message, "success");
      e.target.reset();
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async saveBranding() {
    try {
      const payload = {
        platform_name: document.getElementById("set-platform-name").value.trim() || "ManishEdupath_Platform",
        copyright_years: document.getElementById("set-copyright-years").value.trim() || "2026-2031",
        owner_name: document.getElementById("set-owner-name").value.trim() || "Manish Kumar Raman",
        owner_title: document.getElementById("set-owner-title").value.trim() || "Founder & Owner",
      };
      await API.put("/api/admin/settings", payload);
      Object.assign(App.settings, payload);
      App.applyBranding();
      toast("Website name, owner info, and 2026-2031 footer updated!", "success");
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async loadCloudStorageInfo() {
    const banner = document.getElementById("cloud-storage-status-banner");
    if (!banner) return;
    try {
      const res = await API.get("/api/admin/cloud-storage");
      const cs = res.cloud_storage || {};
      banner.innerHTML =
        `<strong>Active Mode:</strong> ${esc(cs.provider_label || 'Local')} • ` +
        `<strong>Bucket:</strong> <code>${esc(cs.bucket || 'Not set')}</code> • ` +
        `<strong>Keys Present:</strong> ${cs.has_secret_keys ? '✓ Yes' : 'Not set yet'} • ` +
        `<strong>DB:</strong> <code>${esc(cs.database_mode || 'SQLite')}</code>`;
    } catch (_) {}
  },

  async saveCloudStorageConfig() {
    try {
      const payload = {
        cloud_storage_provider: document.getElementById("cs-provider").value,
        cloud_storage_bucket: document.getElementById("cs-bucket").value.trim(),
        cloud_storage_region: document.getElementById("cs-region").value.trim() || "auto",
        cloud_storage_endpoint: document.getElementById("cs-endpoint").value.trim(),
        cloud_storage_public_url: document.getElementById("cs-public-url").value.trim(),
      };
      await API.put("/api/admin/settings", payload);
      Object.assign(App.settings, payload);
      toast("10 GB Cloud Storage (R2/B2) settings saved!", "success");
      this.loadCloudStorageInfo();
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async testCloudStorage() {
    try {
      const res = await API.post("/api/admin/cloud-storage/test", {});
      toast(res.message, "success");
      this.loadCloudStorageInfo();
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async updateCredentials(e) {
    e.preventDefault();
    try {
      const res = await API.post("/api/admin/credentials", {
        current_password: document.getElementById("adm-cur-pw").value,
        new_username: document.getElementById("adm-new-user").value,
        new_password: document.getElementById("adm-new-pw").value,
      });
      toast(res.message, "success");
      e.target.reset();
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async saveSettings() {
    try {
      const autoLogout = document.getElementById("set-auto-logout").value === "true";
      const price = parseFloat(document.getElementById("set-plan-price").value || "100");
      await API.put("/api/admin/settings", {
        auto_logout_on_minimize: autoLogout,
        monthly_plan_price: price,
      });
      App.settings.auto_logout_on_minimize = autoLogout;
      App.settings.monthly_plan_price = price;
      App.refreshHeaderUI();
      toast("System settings saved.", "success");
    } catch (err) {
      toast(err.message, "error");
    }
  },
};
