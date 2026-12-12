const EbooksUI = {
  category: "All",
  search: "",

  async render(container) {
    container.innerHTML = `<div class="card"><p class="muted">Loading eBook Library...</p></div>`;
    try {
      const qs = new URLSearchParams();
      if (this.category !== "All") qs.set("category", this.category);
      if (this.search) qs.set("q", this.search);
      const data = await API.get(`/api/ebooks?${qs.toString()}`);
      const books = data.ebooks || [];

      container.innerHTML = `
        <div class="section-header">
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            ${["All", "Physics", "Chemistry", "Math", "NEET Prep", "Career Guide"].map(cat => `
              <button class="tab-btn ${this.category === cat ? 'active' : ''}" onclick="EbooksUI.setCategory('${cat}')">${cat}</button>
            `).join("")}
          </div>
          <div class="inline-form">
            <input type="text" id="ebook-search" class="input" placeholder="Search eBooks..." value="${esc(this.search)}" />
            <button class="btn btn-primary" onclick="EbooksUI.doSearch()">Search</button>
          </div>
        </div>

        ${!App.user?.is_premium ? `
          <div class="info-box" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
            <span><strong>Tip:</strong> Purchase individual eBooks via PhonePe OR unlock <strong>ALL eBooks + Premium Resume Templates</strong> with a Trial Code or the ₹100/month Plan.</span>
            <button class="btn btn-accent btn-sm" onclick="App.openPlanModal()">Redeem Trial / ₹100 Plan</button>
          </div>
        ` : ""}

        <div class="cards-grid">
          ${books.length === 0 ? `<div class="card"><p class="muted">No eBooks match your filter.</p></div>` : books.map(b => `
            <div class="card" style="display:flex;flex-direction:column;">
              <div class="ebook-cover" style="background:${esc(b.cover_color || '#1d4ed8')};">
                <span class="badge" style="background:rgba(255,255,255,0.2);color:#fff;width:fit-content;">${esc(b.category)}</span>
                <div style="font-weight:800;font-size:1.05rem;">${esc(b.title)}</div>
              </div>
              <p class="small muted mb-12">By ${esc(b.author)} • ${b.file_size_mb} MB • ${b.download_count} downloads</p>
              <p class="small mb-16" style="flex:1;">${esc(b.description)}</p>
              <div class="section-header" style="margin-bottom:0;">
                <strong>${Number(b.price) <= 0 ? '<span class="badge badge-green">FREE</span>' : `₹${b.price}`}</strong>
                ${b.is_unlocked ? `
                  <button class="btn btn-success btn-sm" onclick="EbooksUI.downloadBook(${b.id})">⬇ Download (Telegram)</button>
                ` : b.is_pending_verification ? `
                  <span class="badge badge-amber">⏳ Payment Verifying</span>
                ` : `
                  <button class="btn btn-phonepe btn-sm" onclick="EbooksUI.buyBook(${b.id})">Scan QR &amp; Buy (₹${b.price})</button>
                `}
              </div>
            </div>
          `).join("")}
        </div>
      `;
    } catch (err) {
      container.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  },

  setCategory(cat) {
    this.category = cat;
    this.render(document.getElementById("main-content"));
  },

  doSearch() {
    this.search = (document.getElementById("ebook-search")?.value || "").trim();
    this.render(document.getElementById("main-content"));
  },

  async buyBook(ebookId) {
    try {
      const res = await API.post(`/api/ebooks/${ebookId}/purchase/initiate`, {});
      App.openPhonePeModal({
        type: "ebook",
        txnId: res.transaction_id,
        amount: res.ebook.price,
        description: `Purchase eBook: ${res.ebook.title}`,
        phonepe: res.phonepe,
        onSuccess: () => this.render(document.getElementById("main-content")),
      });
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async downloadBook(ebookId) {
    try {
      const res = await API.post(`/api/ebooks/${ebookId}/download`, {});
      toast(`Download unlocked: ${res.title}`, "success");
      window.open(res.download_url, "_blank", "noopener");
      this.render(document.getElementById("main-content"));
    } catch (err) {
      toast(err.message, "error");
    }
  },
};
