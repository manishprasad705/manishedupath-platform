const App = {
  user: null,
  settings: {
    auto_logout_on_minimize: true,
    monthly_plan_price: 100,
    platform_name: "ManishEdupath_Platform",
    owner_name: "Manish Kumar Raman",
    owner_title: "Founder & Owner",
    owner_photo_url: "/static/img/owner-photo.jpg",
    copyright_years: "2026-2031",
    payment_qr_url: "/static/img/payment-qr.png",
    payment_upi_id: "9060196522-2@ibl",
    payment_upi_alt: "9060196522-2@ybl",
    payment_upi_number: "9060196522",
    payment_approval_mode: "admin_approval",
  },
  currentPage: "dashboard",
  phonepeContext: null,
  ignoreNextVisibilityLogout: false,

  async init() {
    this.startClock();
    this.bindGlobalMinimizeSecurity();
    ProductivityUI.initBackgroundMonitors();

    // Load public branding & owner footer settings immediately (even before login)
    try {
      const pub = await API.get("/api/auth/settings");
      this.settings = Object.assign({}, this.settings, pub);
    } catch (_) {}
    this.applyBranding();
    this.initCookieBanner();

    const token = API.getToken();
    if (token) {
      try {
        const res = await API.get("/api/auth/me");
        this.user = res.user;
        this.settings = Object.assign({}, this.settings, res.settings || {});
        this.applyBranding();
        this.enterApp();
        return;
      } catch (_) {
        API.setToken("");
      }
    }
    this.showAuth();
  },

  applyBranding() {
    const s = this.settings;
    const brand = s.platform_name || "ManishEdupath_Platform";
    const years = s.copyright_years || "2026-2031";
    const owner = s.owner_name || "Manish Kumar Raman";
    const title = s.owner_title || "Founder & Owner";
    const photo = s.owner_photo_url || "/static/img/owner-photo.jpg";

    document.title = `${brand} — NEET Exam, eBooks, Career Portal & Productivity Suite`;
    document.querySelectorAll("[data-brand-name]").forEach(el => { el.textContent = brand; });
    document.querySelectorAll("[data-copyright-years]").forEach(el => { el.textContent = years; });

    const footerHTML = `
      <div class="footer-top-row">
        <div class="footer-owner-box">
          <div class="owner-photo-ring">
            <img class="owner-photo-img" src="${esc(photo)}" alt="${esc(owner)} - Owner Photo" onerror="this.src='/static/img/owner-avatar.svg'" />
            <span class="owner-verified-dot" title="Verified Platform Owner">✓</span>
          </div>
          <div>
            <div class="footer-site-name">${esc(brand)}</div>
            <div class="footer-owner-meta">${esc(title)}: <strong>${esc(owner)}</strong></div>
            <div class="footer-rights-pill">© ${esc(years)} ${esc(brand)} • All Rights Reserved</div>
          </div>
        </div>

        <div class="footer-policy-links">
          <button type="button" class="footer-link-btn" onclick="App.openLegalModal('terms')">Global Terms &amp; Conditions</button>
          <button type="button" class="footer-link-btn" onclick="App.openLegalModal('copyright')">Copyright &amp; Anti-Piracy Policy</button>
          <button type="button" class="footer-link-btn" onclick="App.openLegalModal('privacy')">Privacy Policy (GDPR / DPDP / CCPA)</button>
          <button type="button" class="footer-link-btn" onclick="App.openLegalModal('refund')">Subscription &amp; Refund Policy</button>
        </div>
      </div>

      <div class="footer-small-print">
        <strong>© ${esc(years)} ${esc(brand)}. All Rights Reserved Worldwide.</strong>
        All content, software source code, NEET question banks, eBooks, UI designs, trademarks, and digital assets on this website are the exclusive intellectual property of <strong>${esc(owner)} / ${esc(brand)}</strong> and are protected under international copyright frameworks including the <strong>Berne Convention for the Protection of Literary and Artistic Works</strong> and the <strong>WIPO Copyright Treaty</strong>.
        <strong>STRICT NOTICE — COPYING NOT PERMITTED:</strong> Unauthorized copying, reproduction, screen-capture, scraping, redistribution, resale, modification, reverse engineering, or commercial exploitation of any material on this platform is strictly prohibited without prior written authorization from the owner and may result in immediate account termination and civil/criminal legal action.
        By accessing or using ${esc(brand)}, you agree to our Global System Terms &amp; Conditions, Anti-Cheat Exam Integrity Rules, Global Privacy Policy (GDPR / India DPDP / CCPA aligned), and Digital Refund Policy.
      </div>
    `;

    const authFooter = document.getElementById("auth-global-footer");
    const appFooter = document.getElementById("app-global-footer");
    if (authFooter) authFooter.innerHTML = footerHTML;
    if (appFooter) appFooter.innerHTML = footerHTML;
  },

  initCookieBanner() {
    if (!localStorage.getItem("manishedupath_cookie_consent")) {
      document.getElementById("cookie-banner")?.classList.remove("hidden");
    }
  },

  setCookieConsent(choice) {
    localStorage.setItem("manishedupath_cookie_consent", choice);
    document.getElementById("cookie-banner")?.classList.add("hidden");
    toast(choice === "all" ? "Global privacy preferences saved." : "Essential cookies only enabled.", "info");
  },

  openLegalModal(tab = "terms") {
    document.getElementById("legal-modal").classList.remove("hidden");
    this.switchLegalTab(tab);
  },

  closeLegalModal() {
    document.getElementById("legal-modal").classList.add("hidden");
  },

  switchLegalTab(tab) {
    document.querySelectorAll(".legal-tab-btn").forEach(btn => {
      btn.classList.toggle("active", btn.dataset.legalTab === tab);
    });
    const brand = esc(this.settings.platform_name || "ManishEdupath_Platform");
    const owner = esc(this.settings.owner_name || "Manish Kumar Raman");
    const years = esc(this.settings.copyright_years || "2026-2031");
    const price = this.settings.monthly_plan_price || 100;

    const docs = {
      terms: `
        <h4>1. Acceptance of Global System Terms (${years})</h4>
        <p>By registering, signing in, or browsing <strong>${brand}</strong> (owned and operated by <strong>${owner}</strong>), you enter into a legally binding agreement governed by these Global System Terms &amp; Conditions.</p>
        <h4>2. Strictly Prohibited Conduct (Copying Not Permitted)</h4>
        <ul>
          <li><strong>No Copying or Piracy:</strong> Copying, screenshotting, scraping, redistributing, sharing paid Telegram eBook links, or cloning exam questions, resumes, or source code is strictly not permitted.</li>
          <li><strong>Anti-Cheat Exam Integrity:</strong> During NEET mock exams, minimizing the window, switching tabs, right-clicking, or invoking copy shortcuts triggers immediate automatic session logout and exam termination.</li>
          <li><strong>No Misuse or Abuse:</strong> Automated bots, credential sharing, reverse engineering, or bypassing payment/storage controls will result in permanent suspension without refund.</li>
        </ul>
        <h4>3. Roles, Job Board &amp; Educational Disclaimers</h4>
        <p><strong>${brand}</strong> provides study materials, AI career counseling, and a job portal on an "as-is" educational basis. Employers are solely responsible for the accuracy of job listings, and candidates should independently verify job offers and college admission prerequisites.</p>
        <h4>4. Limitation of Liability &amp; Dispute Resolution</h4>
        <p>To the maximum extent permitted by applicable international law, ${brand} and its owner (${owner}) shall not be liable for indirect, incidental, or consequential damages arising from service interruptions or third-party links (including Telegram or PhonePe gateways). Any dispute shall first be addressed through good-faith written notice.</p>
      `,
      copyright: `
        <h4>1. Ownership &amp; Reservation of Rights (${years})</h4>
        <p><strong>© ${years} ${brand}. All Rights Reserved.</strong> All software architecture, HTML/CSS/JS interfaces, database schemas, NEET question sets, study handbooks, branding, logos, and original materials are the proprietary intellectual property of <strong>${owner}</strong>.</p>
        <h4>2. International Treaty Protection (World Policy)</h4>
        <p>Protected globally in accordance with the <strong>Berne Convention for the Protection of Literary and Artistic Works</strong> and the <strong>WIPO Copyright Treaty</strong> (covering computer programs and databases). Enforcement applies under applicable national copyright statutes worldwide.</p>
        <h4>3. Unauthorized Use Strictly Not Permitted</h4>
        <ul>
          <li>No part of this website, its exam question bank, or its paid/free eBook catalog may be copied, reproduced, republished, uploaded, posted, transmitted, translated, or distributed in any form without prior written permission from <strong>${owner}</strong>.</li>
          <li>Paid eBooks and Telegram download links are licensed strictly for single-user personal educational study only. Commercial resale or public re-uploading is illegal.</li>
        </ul>
        <h4>4. Copyright Takedown / DMCA Notice</h4>
        <p>If you believe any user-submitted content infringes your intellectual property rights, submit a written notice identifying the specific material to the platform administrator for prompt review and removal.</p>
      `,
      privacy: `
        <h4>1. Global Data Protection Commitment</h4>
        <p><strong>${brand}</strong> respects user privacy worldwide and aligns its data practices with core principles of the <strong>EU GDPR</strong>, <strong>India Digital Personal Data Protection (DPDP) Act</strong>, and <strong>California CCPA/CPRA</strong>.</p>
        <h4>2. Information We Collect &amp; Purpose</h4>
        <ul>
          <li><strong>Account &amp; Profile Data:</strong> Name, username, email, phone, qualification, skills, and role to deliver personalized learning, resume building, and job applications.</li>
          <li><strong>Activity &amp; Security Logs:</strong> Login timestamps, exam attempt scores, download counts, and security auto-logout events to prevent fraud and protect exam integrity.</li>
          <li><strong>Payment Records:</strong> Transaction IDs and payment statuses via PhonePe (we never store your UPI PIN, card CVV, or banking passwords).</li>
        </ul>
        <h4>3. No Sale of Personal Data &amp; User Rights</h4>
        <p>We <strong>do not sell or rent</strong> your personal information to third-party data brokers. Private Diary notes and Alarms are visible strictly to your authenticated account. You may update your profile anytime or request account/data deletion from the platform administrator.</p>
      `,
      refund: `
        <h4>1. Monthly Subscription Plan (₹${price} / Month)</h4>
        <p>The ₹${price}/month All-Access Plan unlocks all eBooks and Premium Resume Templates for 30 days from payment confirmation via PhonePe.</p>
        <h4>2. Free Trial &amp; Coupon Codes</h4>
        <p>Admin-issued trial codes (e.g. 1-day or 30-day trials) grant temporary full access at zero cost and expire automatically at the end of the trial period without any surprise auto-debit.</p>
        <h4>3. Digital Goods &amp; Refund Policy</h4>
        <ul>
          <li>Because eBooks and subscription benefits are delivered digitally and unlocked immediately upon successful payment, completed transactions are generally non-refundable once downloaded or activated.</li>
          <li>If a duplicate payment occurs or a PhonePe payment is debited without unlocking your item, contact the Administrator with your Transaction ID within 7 days for verification and prompt resolution or refund.</li>
        </ul>
      `,
    };
    document.getElementById("legal-modal-body").innerHTML = docs[tab] || docs.terms;
  },

  startClock() {
    const tick = () => {
      const el = document.getElementById("live-clock");
      if (el) el.textContent = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
    };
    tick();
    setInterval(tick, 1000);
  },

  bindGlobalMinimizeSecurity() {
    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState !== "hidden") return;
      if (!API.getToken() || !this.user) return;

      if (NeetUI.activeAttempt) {
        NeetUI.triggerViolation("window_minimized_or_tab_switched");
        return;
      }

      if (this.ignoreNextVisibilityLogout) {
        this.ignoreNextVisibilityLogout = false;
        return;
      }

      if (this.settings?.auto_logout_on_minimize) {
        this.logout("window_minimized", "Security Auto-Logout: You were automatically logged out because the browser window was minimized or hidden.");
      }
    });
  },

  showAuth(securityMsg = "") {
    document.getElementById("auth-screen").classList.remove("hidden");
    document.getElementById("app-shell").classList.add("hidden");
    const banner = document.getElementById("security-logout-banner");
    if (securityMsg) {
      banner.textContent = securityMsg;
      banner.classList.remove("hidden");
    } else {
      banner.classList.add("hidden");
    }
  },

  forceLoginScreen(reasonMsg) {
    this.user = null;
    NeetUI.stopTimer();
    NeetUI.unbindExamSecurity();
    NeetUI.activeAttempt = null;
    this.showAuth(reasonMsg);
  },

  switchAuthTab(tab) {
    document.getElementById("tab-login").classList.toggle("active", tab === "login");
    document.getElementById("tab-register").classList.toggle("active", tab === "register");
    document.getElementById("login-form").classList.toggle("hidden", tab !== "login");
    document.getElementById("register-form").classList.toggle("hidden", tab !== "register");
  },

  toggleRegRoleFields() {
    const role = document.getElementById("reg-role").value;
    document.getElementById("reg-student-fields").classList.toggle("hidden", role !== "student");
    document.getElementById("reg-employer-fields").classList.toggle("hidden", role !== "employer");
  },

  fillDemo(u, p) {
    this.switchAuthTab("login");
    document.getElementById("login-identifier").value = u;
    document.getElementById("login-password").value = p;
  },

  async handleLogin(e) {
    e.preventDefault();
    try {
      const res = await API.post("/api/auth/login", {
        username: document.getElementById("login-identifier").value,
        password: document.getElementById("login-password").value,
      });
      API.setToken(res.token);
      this.user = res.user;
      this.settings = Object.assign({}, this.settings, res.settings || {});
      this.applyBranding();
      toast(`Welcome back, ${res.user.full_name}!`, "success");
      this.enterApp();
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async handleRegister(e) {
    e.preventDefault();
    try {
      const res = await API.post("/api/auth/register", {
        full_name: document.getElementById("reg-name").value,
        role: document.getElementById("reg-role").value,
        username: document.getElementById("reg-username").value,
        email: document.getElementById("reg-email").value,
        password: document.getElementById("reg-password").value,
        phone: document.getElementById("reg-phone").value,
        qualification: document.getElementById("reg-qual").value,
        company_name: document.getElementById("reg-company").value,
      });
      API.setToken(res.token);
      this.user = res.user;
      this.settings = Object.assign({}, this.settings, res.settings || {});
      this.applyBranding();
      toast("Account created successfully!", "success");
      this.enterApp();
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async logout(reason = "manual_logout", bannerMsg = "") {
    try {
      if (API.getToken()) {
        await API.post("/api/auth/logout", { reason });
      }
    } catch (_) {}
    API.setToken("");
    this.forceLoginScreen(bannerMsg);
    if (!bannerMsg) toast("Signed out safely.", "info");
  },

  enterApp() {
    document.getElementById("auth-screen").classList.add("hidden");
    document.getElementById("app-shell").classList.remove("hidden");
    this.buildSidebarNav();
    this.refreshHeaderUI();
    ProductivityUI.syncForMonitor();

    if (this.user.role === "admin") this.navigate("admin");
    else if (this.user.role === "employer") this.navigate("career");
    else this.navigate("dashboard");
  },

  buildSidebarNav() {
    const role = this.user.role;
    const items = [];
    if (role === "admin") {
      items.push({ id: "admin", icon: "🛡️", label: "Admin Dashboard" });
    }
    items.push({ id: "dashboard", icon: "🏠", label: "Home Overview" });
    items.push({ id: "neet", icon: "🧪", label: "NEET Exam Zone" });
    items.push({ id: "ebooks", icon: "📚", label: "eBook Library" });
    items.push({ id: "career", icon: "💼", label: role === "employer" ? "Employer & Job Hub" : "Career, Jobs & Resume" });
    items.push({ id: "productivity", icon: "⏱️", label: "Productivity & AI Chat" });
    items.push({ id: "profile", icon: "👤", label: "My Profile & Plan" });

    document.getElementById("sidebar-nav").innerHTML = items.map(it => `
      <button class="nav-item" id="nav-${it.id}" onclick="App.navigate('${it.id}')">
        <span>${it.icon}</span> <span>${it.label}</span>
      </button>
    `).join("");
  },

  refreshHeaderUI() {
    if (!this.user) return;
    document.getElementById("topbar-username").textContent = this.user.full_name;
    document.getElementById("topbar-avatar").textContent = (this.user.full_name || "U")[0].toUpperCase();
    document.getElementById("sidebar-role-label").textContent =
      this.user.role === "admin" ? "Admin Console" : this.user.role === "employer" ? "Employer Portal" : "Student Study Zone";
    document.getElementById("minimize-status-txt").textContent = this.settings?.auto_logout_on_minimize ? "ON" : "EXAM ONLY";

    const planCard = document.getElementById("sidebar-plan-card");
    if (this.user.is_premium) {
      planCard.innerHTML = `<div style="color:#4ade80;font-weight:700;">★ Premium Active</div><div style="color:#cbd5e1;font-size:0.75rem;">${this.user.role === 'admin' ? 'Admin Unlimited' : 'Expires: ' + esc(this.user.subscription_expires_at || '')}</div>`;
    } else {
      planCard.innerHTML = `<div style="color:#fbbf24;font-weight:700;">Free Plan</div><div style="color:#cbd5e1;font-size:0.75rem;">Redeem trial or upgrade ₹${this.settings?.monthly_plan_price || 100}/mo</div>`;
    }
  },

  toggleSidebar() {
    document.getElementById("sidebar").classList.toggle("open");
  },

  navigate(page) {
    if (NeetUI.activeAttempt && page !== "neet") {
      toast("Finish or submit your active NEET Exam before leaving!", "warning");
      return;
    }
    this.currentPage = page;
    document.getElementById("sidebar").classList.remove("open");
    document.querySelectorAll(".nav-item").forEach(el => el.classList.remove("active"));
    document.getElementById(`nav-${page}`)?.classList.add("active");

    const titles = {
      dashboard: ["Unified Dashboard", `Welcome, ${this.user.full_name} — quick 1-click access to all modules`],
      neet: ["NEET Exam Study Zone", "Physics, Chemistry & Biology • 3-Hour Persistent Timer • Anti-Cheat Enabled"],
      ebooks: ["eBook Library", "Admin-curated Telegram PDFs & study material with PhonePe checkout"],
      career: ["Career Portal & Resume Builder", "Naukri-style Job Board, Free/Premium Resume Templates & AI Career Counselor"],
      productivity: ["Productivity Suite", "Private Diary & Reminders, Alarm Clock, Scientific Calculator & Embedded AI Chatbot"],
      admin: ["Admin Tracking & Control Center", "Analytics, Storage Monitor (8GB/10GB), Telegram Link Manager, Owner Branding & Coupons"],
      profile: ["My Profile & Subscription", "Manage your personal info, trial codes, and ₹100/month plan"],
    };
    const [t, s] = titles[page] || [this.settings.platform_name || "ManishEdupath_Platform", ""];
    document.getElementById("page-title").textContent = t;
    document.getElementById("page-subtitle").textContent = s;

    const main = document.getElementById("main-content");
    if (page === "dashboard") this.renderDashboard(main);
    else if (page === "neet") NeetUI.render(main);
    else if (page === "ebooks") EbooksUI.render(main);
    else if (page === "career") CareerUI.render(main);
    else if (page === "productivity") ProductivityUI.render(main);
    else if (page === "admin") AdminUI.render(main);
    else if (page === "profile") this.renderProfile(main);
  },

  renderDashboard(main) {
    const isPremium = this.user.is_premium;
    main.innerHTML = `
      ${!isPremium ? `
        <div class="card mb-16" style="background:linear-gradient(135deg,#1e3a8a,#5b21b6);color:#fff;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:14px;">
          <div>
            <h3>Unlock Full Access with a Trial Code or ₹${this.settings?.monthly_plan_price || 100}/month Plan</h3>
            <p class="small" style="color:#dbeafe;margin-top:4px;">Try coupon <code>FREE1DAY</code> or <code>WELCOME30</code> to experience all paid eBooks &amp; Premium Resume Templates.</p>
          </div>
          <button class="btn btn-outline" style="color:#1e3a8a;font-weight:700;" onclick="App.openPlanModal()">Activate Trial / Subscribe</button>
        </div>
      ` : ""}

      <div class="cards-grid">
        <div class="card">
          <span class="badge badge-blue">Exam Engine</span>
          <h3 class="mt-8">NEET Mock Exam</h3>
          <p class="small muted mt-8">Distraction-free Physics, Chemistry &amp; Math test with 3-hour timer, instant Answer Sheet &amp; email delivery.</p>
          <button class="btn btn-primary mt-16 full-width" onclick="App.navigate('neet')">Launch NEET Exam →</button>
        </div>
        <div class="card">
          <span class="badge badge-purple">Telegram + PhonePe</span>
          <h3 class="mt-8">eBook Library</h3>
          <p class="small muted mt-8">Browse dynamic study PDFs linked via Telegram and purchase paid guides seamlessly with PhonePe.</p>
          <button class="btn btn-primary mt-16 full-width" onclick="App.navigate('ebooks')">Open eBook Library →</button>
        </div>
        <div class="card">
          <span class="badge badge-green">Naukri-Style Portal</span>
          <h3 class="mt-8">Jobs, Resume &amp; AI Career</h3>
          <p class="small muted mt-8">Build ATS resumes, get 10+2 AI career counseling, and apply to job cards in 1 click.</p>
          <button class="btn btn-primary mt-16 full-width" onclick="App.navigate('career')">Open Career Hub →</button>
        </div>
        <div class="card">
          <span class="badge badge-amber">All-in-One Tools</span>
          <h3 class="mt-8">Productivity Suite</h3>
          <p class="small muted mt-8">Private diary with reminders, working alarm clock, scientific calculator, and embedded AI chatbot.</p>
          <button class="btn btn-primary mt-16 full-width" onclick="App.navigate('productivity')">Open Productivity Suite →</button>
        </div>
      </div>
    `;
  },

  renderProfile(main) {
    const u = this.user;
    main.innerHTML = `
      <div class="two-col">
        <div class="card">
          <h3 class="mb-12">Edit User Profile</h3>
          <form onsubmit="App.saveProfile(event)">
            <div class="form-group"><label class="field-label">Full Name</label><input id="prof-name" class="input" value="${esc(u.full_name)}" required /></div>
            <div class="form-grid-2">
              <div class="form-group"><label class="field-label">Phone</label><input id="prof-phone" class="input" value="${esc(u.phone)}" /></div>
              <div class="form-group"><label class="field-label">Qualification</label>
                <select id="prof-qual" class="input">
                  ${["10+2 (Science - PCB)", "10+2 (Science - PCM)", "10+2 (Commerce)", "10+2 (Arts / Humanities)", "10th Pass", "Graduate / Diploma"].map(q =>
                    `<option ${q === u.qualification ? 'selected' : ''}>${q}</option>`
                  ).join("")}
                </select>
              </div>
            </div>
            <div class="form-group"><label class="field-label">Skills</label><input id="prof-skills" class="input" value="${esc(u.skills)}" /></div>
            <div class="form-group"><label class="field-label">Company Name (if Employer)</label><input id="prof-comp" class="input" value="${esc(u.company_name)}" /></div>
            <div class="form-group"><label class="field-label">Bio</label><textarea id="prof-bio" class="input" rows="3">${esc(u.bio)}</textarea></div>
            <button type="submit" class="btn btn-primary full-width">Update Profile</button>
          </form>
        </div>

        <div class="card">
          <h3 class="mb-12">Subscription &amp; Trial Access</h3>
          <p class="small"><strong>Account Role:</strong> <span class="badge badge-blue">${esc(u.role)}</span></p>
          <p class="small mt-8"><strong>Current Plan:</strong> <span class="badge ${u.is_premium ? 'badge-green' : 'badge-amber'}">${u.is_premium ? 'Active Premium (' + esc(u.subscription_plan) + ')' : 'Free Plan'}</span></p>
          <p class="small mt-8"><strong>Valid Until:</strong> ${esc(u.subscription_expires_at || "N/A")}</p>
          <button class="btn btn-accent mt-16 full-width" onclick="App.openPlanModal()">Redeem Trial Code or Scan QR to Subscribe (₹${this.settings?.monthly_plan_price || 100}/mo)</button>
          <div class="mt-16" id="my-payments-box"><p class="muted small">Loading your payment history...</p></div>
        </div>
      </div>
    `;
    this.loadMyPayments();
  },

  async loadMyPayments() {
    const box = document.getElementById("my-payments-box");
    if (!box) return;
    try {
      const data = await API.get("/api/auth/my-payments");
      const list = data.payments || [];
      if (!list.length) {
        box.innerHTML = `<p class="muted small">No UPI / PhonePe payments submitted yet.</p>`;
        return;
      }
      box.innerHTML = `
        <h4 class="mb-12">My Payment &amp; Activation Status</h4>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Service</th><th>Amount</th><th>UTR</th><th>Status</th></tr></thead>
            <tbody>
              ${list.map(p => `
                <tr>
                  <td class="small">${p.item_type === 'subscription' ? 'Monthly All-Access Plan' : esc(p.ebook_title || 'eBook #' + p.item_id)}</td>
                  <td>₹${p.amount}</td>
                  <td><code class="small">${esc(p.utr_number || '—')}</code></td>
                  <td>
                    <span class="badge ${p.status === 'SUCCESS' ? 'badge-green' : p.status === 'PENDING_VERIFICATION' ? 'badge-amber' : p.status === 'REJECTED' ? 'badge-red' : 'badge-slate'}">${esc(p.status)}</span>
                    ${p.admin_note ? `<div class="small muted">${esc(p.admin_note)}</div>` : ''}
                  </td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      `;
    } catch (_) {
      box.innerHTML = "";
    }
  },

  async saveProfile(e) {
    e.preventDefault();
    try {
      const res = await API.put("/api/auth/profile", {
        full_name: document.getElementById("prof-name").value,
        phone: document.getElementById("prof-phone").value,
        qualification: document.getElementById("prof-qual").value,
        skills: document.getElementById("prof-skills").value,
        company_name: document.getElementById("prof-comp").value,
        bio: document.getElementById("prof-bio").value,
      });
      this.user = res.user;
      this.refreshHeaderUI();
      toast(res.message, "success");
    } catch (err) {
      toast(err.message, "error");
    }
  },

  openPlanModal() {
    document.getElementById("plan-modal").classList.remove("hidden");
  },
  closePlanModal() {
    document.getElementById("plan-modal").classList.add("hidden");
  },

  async redeemCoupon() {
    const code = document.getElementById("coupon-code-input").value.trim();
    if (!code) return toast("Enter a coupon code first.", "warning");
    try {
      const res = await API.post("/api/auth/redeem-coupon", { code });
      this.user = res.user;
      this.refreshHeaderUI();
      this.closePlanModal();
      toast(res.message, "success");
      this.navigate(this.currentPage);
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async startMonthlySubscription() {
    try {
      const res = await API.post("/api/auth/subscribe/initiate", {});
      this.closePlanModal();
      this.openPhonePeModal({
        type: "subscription",
        txnId: res.transaction_id,
        amount: res.amount,
        description: `${this.settings.platform_name || "ManishEdupath_Platform"} — Monthly All-Access Subscription (30 Days)`,
        phonepe: res.phonepe,
        onSuccess: () => this.navigate(this.currentPage),
      });
    } catch (err) {
      toast(err.message, "error");
    }
  },

  openPhonePeModal(ctx) {
    this.phonepeContext = ctx;
    const pg = ctx.phonepe || {};
    document.getElementById("phonepe-item-desc").textContent = ctx.description;
    document.getElementById("phonepe-amount").textContent = ctx.amount;
    document.getElementById("phonepe-txn-ref").textContent = `Order ID: ${ctx.txnId}`;

    const isLive = pg.mode === "LIVE_PHONEPE" && pg.payment_url;
    document.getElementById("phonepe-qr-controls").classList.toggle("hidden", isLive);
    document.getElementById("phonepe-live-controls").classList.toggle("hidden", !isLive);

    if (isLive) {
      document.getElementById("phonepe-redirect-link").href = pg.payment_url;
      this.ignoreNextVisibilityLogout = true;
    } else {
      const qrImg = document.getElementById("phonepe-qr-img");
      if (qrImg) qrImg.src = pg.qr_url || this.settings.payment_qr_url || "/static/img/payment-qr.png";
      document.getElementById("qr-upi-primary").textContent = pg.upi_id || this.settings.payment_upi_id || "9060196522-2@ibl";
      document.getElementById("qr-upi-alt").textContent = pg.upi_alt || this.settings.payment_upi_alt || "9060196522-2@ybl";
      document.getElementById("qr-upi-number").textContent = pg.upi_number || this.settings.payment_upi_number || "9060196522";
      const upiBtn = document.getElementById("qr-mobile-upi-link");
      if (upiBtn && pg.upi_deep_link) upiBtn.href = pg.upi_deep_link;

      const mode = pg.approval_mode || this.settings.payment_approval_mode || "admin_approval";
      document.getElementById("phonepe-approval-hint").textContent =
        mode === "instant_utr"
          ? "After paying via QR, enter your 12-digit UTR number below to unlock your service immediately."
          : "After paying via QR, enter your 12-digit UTR number below (and optional screenshot). Admin will verify & unlock your service right away.";

      document.getElementById("phonepe-utr-form")?.reset();
    }
    document.getElementById("phonepe-modal").classList.remove("hidden");
  },

  copyUpiField(elId) {
    const val = document.getElementById(elId)?.textContent?.trim();
    if (!val) return;
    if (navigator.clipboard) {
      navigator.clipboard.writeText(val).then(() => toast(`Copied: ${val}`, "success"));
    } else {
      prompt("Copy UPI details:", val);
    }
  },

  closePhonePeModal() {
    document.getElementById("phonepe-modal").classList.add("hidden");
    this.phonepeContext = null;
  },

  async completePhonePeCancel() {
    if (!this.phonepeContext) return this.closePhonePeModal();
    const ctx = this.phonepeContext;
    const endpoint = ctx.type === "subscription" ? "/api/auth/subscribe/verify" : "/api/ebooks/purchase/verify";
    try {
      await API.post(endpoint, { transaction_id: ctx.txnId, outcome: "FAILED" });
    } catch (_) {}
    this.closePhonePeModal();
    toast("Payment cancelled.", "info");
  },

  async submitUpiPayment(e) {
    e.preventDefault();
    if (!this.phonepeContext) return;
    const ctx = this.phonepeContext;
    const utr = (document.getElementById("phonepe-utr-input")?.value || "").trim();
    const payerUpi = (document.getElementById("phonepe-upi-input")?.value || "").trim();
    const proofInput = document.getElementById("phonepe-proof-input");

    const fd = new FormData();
    fd.append("transaction_id", ctx.txnId);
    fd.append("outcome", "SUBMIT_UPI");
    fd.append("utr_number", utr);
    fd.append("payer_upi", payerUpi);
    if (proofInput && proofInput.files && proofInput.files.length > 0) {
      fd.append("proof", proofInput.files[0]);
    }

    const endpoint = ctx.type === "subscription" ? "/api/auth/subscribe/verify" : "/api/ebooks/purchase/verify";
    try {
      const res = await API.upload(endpoint, fd);
      if (res.user) {
        this.user = res.user;
        this.refreshHeaderUI();
      }
      this.closePhonePeModal();
      toast(res.message || "Payment submitted!", res.status === "SUCCESS" ? "success" : "warning");
      if (ctx.onSuccess) ctx.onSuccess();
    } catch (err) {
      toast(err.message, "error");
    }
  },
};

const _origDownloadBook = EbooksUI.downloadBook.bind(EbooksUI);
EbooksUI.downloadBook = async function(ebookId) {
  App.ignoreNextVisibilityLogout = true;
  return _origDownloadBook(ebookId);
};

window.addEventListener("DOMContentLoaded", () => App.init());
