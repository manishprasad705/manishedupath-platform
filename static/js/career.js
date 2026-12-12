const CareerUI = {
  activeTab: "jobs", // jobs | resume | counseling | applications | employer
  resumeState: null,

  async render(container, initialTab = null) {
    if (initialTab) this.activeTab = initialTab;
    const isEmployer = App.user?.role === "employer" || App.user?.role === "admin";
    if (App.user?.role === "employer" && !initialTab && this.activeTab === "jobs") {
      this.activeTab = "employer";
    }

    container.innerHTML = `
      <div class="tabs-bar no-print">
        <button class="tab-btn ${this.activeTab === 'jobs' ? 'active' : ''}" onclick="CareerUI.switchTab('jobs')">💼 Job Board (Naukri Style)</button>
        <button class="tab-btn ${this.activeTab === 'resume' ? 'active' : ''}" onclick="CareerUI.switchTab('resume')">📄 Resume Builder</button>
        <button class="tab-btn ${this.activeTab === 'counseling' ? 'active' : ''}" onclick="CareerUI.switchTab('counseling')">🎯 AI Career Counselor</button>
        <button class="tab-btn ${this.activeTab === 'applications' ? 'active' : ''}" onclick="CareerUI.switchTab('applications')">📋 My Applications</button>
        ${isEmployer ? `<button class="tab-btn ${this.activeTab === 'employer' ? 'active' : ''}" onclick="CareerUI.switchTab('employer')">🏢 Employer Hiring Desk</button>` : ""}
      </div>
      <div id="career-subview"></div>
    `;

    const sub = document.getElementById("career-subview");
    if (this.activeTab === "jobs") await this.renderJobs(sub);
    else if (this.activeTab === "resume") await this.renderResume(sub);
    else if (this.activeTab === "counseling") this.renderCounseling(sub);
    else if (this.activeTab === "applications") await this.renderMyApplications(sub);
    else if (this.activeTab === "employer") await this.renderEmployerDesk(sub);
  },

  switchTab(tab) {
    this.activeTab = tab;
    this.render(document.getElementById("main-content"), tab);
  },

  async renderJobs(sub) {
    sub.innerHTML = `
      <div class="card mb-16">
        <div class="form-grid-3">
          <input type="text" id="job-q" class="input" placeholder="Skills, role, company (e.g. Python, NEET, Analyst)" />
          <input type="text" id="job-loc" class="input" placeholder="Location (e.g. Bengaluru, Remote)" />
          <div class="inline-form">
            <select id="job-type" class="input">
              <option value="All">All Types</option>
              <option value="Full-time">Full-time</option>
              <option value="Internship">Internship</option>
              <option value="Part-time">Part-time</option>
            </select>
            <button class="btn btn-primary" onclick="CareerUI.loadJobList()">Search</button>
          </div>
        </div>
      </div>
      <div id="jobs-grid" class="cards-grid"></div>
    `;
    await this.loadJobList();
  },

  async loadJobList() {
    const qs = new URLSearchParams();
    const q = document.getElementById("job-q")?.value.trim();
    const loc = document.getElementById("job-loc")?.value.trim();
    const jt = document.getElementById("job-type")?.value;
    if (q) qs.set("q", q);
    if (loc) qs.set("location", loc);
    if (jt && jt !== "All") qs.set("job_type", jt);

    const grid = document.getElementById("jobs-grid");
    grid.innerHTML = `<p class="muted">Loading jobs...</p>`;
    try {
      const data = await API.get(`/api/career/jobs?${qs.toString()}`);
      const jobs = data.jobs || [];
      if (!jobs.length) {
        grid.innerHTML = `<div class="card"><p class="muted">No matching vacancies found.</p></div>`;
        return;
      }
      grid.innerHTML = jobs.map(j => `
        <div class="job-card">
          <div class="section-header" style="margin-bottom:0;">
            <div>
              <h4 style="font-size:1.02rem;">${esc(j.title)}</h4>
              <div class="small bold" style="color:var(--primary);">${esc(j.company)}</div>
            </div>
            <span class="badge badge-blue">${esc(j.job_type)}</span>
          </div>
          <div class="job-meta">
            <span>📍 ${esc(j.location)}</span>
            <span>💼 ${esc(j.experience)}</span>
            <span>💰 ${esc(j.salary)}</span>
          </div>
          <p class="small muted">${esc(j.description)}</p>
          <div class="skill-tags">
            ${(j.skills_required || "").split(",").filter(Boolean).map(s => `<span class="skill-tag">${esc(s.trim())}</span>`).join("")}
          </div>
          <div class="section-header" style="margin-bottom:0;margin-top:auto;padding-top:8px;border-top:1px solid var(--border);">
            <span class="small muted">${j.applicant_count} applicant(s)</span>
            ${j.has_applied ? `
              <span class="badge badge-green">✓ Applied (${esc(j.application_status)})</span>
            ` : `
              <button class="btn btn-primary btn-sm" onclick="CareerUI.applyJob(${j.id}, '${esc(j.title).replace(/'/g, "\\'")}')">1-Click Apply</button>
            `}
          </div>
        </div>
      `).join("");
    } catch (err) {
      grid.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  },

  async applyJob(jobId, title) {
    const note = prompt(`Add an optional short cover note for "${title}" (your saved resume will be attached automatically):`, "I am excited to apply and bring strong dedication to this role.");
    if (note === null) return;
    try {
      const res = await API.post(`/api/career/jobs/${jobId}/apply`, { cover_note: note });
      toast(res.message, "success");
      this.loadJobList();
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async renderMyApplications(sub) {
    sub.innerHTML = `<div class="card"><p class="muted">Loading applications...</p></div>`;
    try {
      const data = await API.get("/api/career/applications/me");
      const apps = data.applications || [];
      sub.innerHTML = `
        <div class="card">
          <h3 class="mb-12">Direct Application Tracker</h3>
          ${apps.length === 0 ? `<p class="muted">You haven't applied to any jobs yet. Browse the Job Board to apply in 1 click!</p>` : `
            <div class="table-wrap">
              <table class="data-table">
                <thead><tr><th>Role</th><th>Company</th><th>Location</th><th>Salary</th><th>Status</th><th>Applied On</th></tr></thead>
                <tbody>
                  ${apps.map(a => `
                    <tr>
                      <td class="bold">${esc(a.title)}</td>
                      <td>${esc(a.company)}</td>
                      <td>${esc(a.location)}</td>
                      <td>${esc(a.salary)}</td>
                      <td><span class="badge ${a.status === 'Hired' || a.status === 'Shortlisted' ? 'badge-green' : a.status === 'Rejected' ? 'badge-red' : 'badge-blue'}">${esc(a.status)}</span></td>
                      <td class="small muted">${esc(a.applied_at)}</td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
            </div>
          `}
        </div>
      `;
    } catch (err) {
      sub.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  },

  async renderResume(sub) {
    sub.innerHTML = `<div class="card"><p class="muted">Loading Resume Builder...</p></div>`;
    try {
      const res = await API.get("/api/career/resume");
      this.resumeState = res;
      const d = res.data;
      const edu0 = (d.education && d.education[0]) || { degree: "", institution: "", year: "", score: "" };
      const exp0 = (d.experience && d.experience[0]) || { role: "", company: "", duration: "", highlights: "" };
      const proj0 = (d.projects && d.projects[0]) || { name: "", details: "" };

      sub.innerHTML = `
        <div class="two-col">
          <div class="card no-print">
            <div class="section-header">
              <h3>Resume Details &amp; Templates</h3>
              <button class="btn btn-outline btn-sm" onclick="window.print()">🖨 Print / Save PDF</button>
            </div>

            <label class="field-label">Select Template (Free &amp; Premium)</label>
            <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(145px,1fr));gap:8px;margin-bottom:16px;">
              ${res.templates.map(t => {
                const locked = t.tier === "premium" && !res.is_premium;
                const active = res.template_id === t.id;
                return `
                  <button type="button" class="btn ${active ? 'btn-primary' : 'btn-outline'} btn-sm" style="flex-direction:column;align-items:flex-start;padding:10px;"
                    onclick="CareerUI.pickTemplate('${t.id}', ${locked})">
                    <span>${locked ? '🔒 ' : ''}${esc(t.name)}</span>
                    <small style="opacity:0.8;font-weight:500;">${t.tier === 'free' ? 'Free' : 'Premium'}</small>
                  </button>
                `;
              }).join("")}
            </div>

            <div class="form-grid-2">
              <div class="form-group"><label class="field-label">Full Name</label><input id="res-name" class="input" value="${esc(d.full_name)}" oninput="CareerUI.syncPreview()" /></div>
              <div class="form-group"><label class="field-label">Headline / Target Role</label><input id="res-headline" class="input" value="${esc(d.headline)}" oninput="CareerUI.syncPreview()" /></div>
            </div>
            <div class="form-grid-3">
              <div class="form-group"><label class="field-label">Email</label><input id="res-email" class="input" value="${esc(d.email)}" oninput="CareerUI.syncPreview()" /></div>
              <div class="form-group"><label class="field-label">Phone</label><input id="res-phone" class="input" value="${esc(d.phone)}" oninput="CareerUI.syncPreview()" /></div>
              <div class="form-group"><label class="field-label">Location</label><input id="res-loc" class="input" value="${esc(d.location)}" oninput="CareerUI.syncPreview()" /></div>
            </div>
            <div class="form-group"><label class="field-label">Professional Summary</label><textarea id="res-summary" class="input" rows="2" oninput="CareerUI.syncPreview()">${esc(d.summary)}</textarea></div>
            <div class="form-group"><label class="field-label">Skills (comma separated)</label><input id="res-skills" class="input" value="${esc(d.skills)}" oninput="CareerUI.syncPreview()" /></div>

            <h4 class="mt-8 mb-12">Education</h4>
            <div class="form-grid-2">
              <div class="form-group"><label class="field-label">Degree / Class</label><input id="res-edu-deg" class="input" value="${esc(edu0.degree)}" oninput="CareerUI.syncPreview()" /></div>
              <div class="form-group"><label class="field-label">Institution</label><input id="res-edu-inst" class="input" value="${esc(edu0.institution)}" oninput="CareerUI.syncPreview()" /></div>
            </div>
            <div class="form-grid-2">
              <div class="form-group"><label class="field-label">Year</label><input id="res-edu-yr" class="input" value="${esc(edu0.year)}" oninput="CareerUI.syncPreview()" /></div>
              <div class="form-group"><label class="field-label">Score / CGPA</label><input id="res-edu-score" class="input" value="${esc(edu0.score)}" oninput="CareerUI.syncPreview()" /></div>
            </div>

            <h4 class="mt-8 mb-12">Experience / Internship</h4>
            <div class="form-grid-2">
              <div class="form-group"><label class="field-label">Role</label><input id="res-exp-role" class="input" value="${esc(exp0.role)}" oninput="CareerUI.syncPreview()" /></div>
              <div class="form-group"><label class="field-label">Organization</label><input id="res-exp-comp" class="input" value="${esc(exp0.company)}" oninput="CareerUI.syncPreview()" /></div>
            </div>
            <div class="form-grid-2">
              <div class="form-group"><label class="field-label">Duration</label><input id="res-exp-dur" class="input" value="${esc(exp0.duration)}" oninput="CareerUI.syncPreview()" /></div>
              <div class="form-group"><label class="field-label">Key Achievement</label><input id="res-exp-hl" class="input" value="${esc(exp0.highlights)}" oninput="CareerUI.syncPreview()" /></div>
            </div>

            <h4 class="mt-8 mb-12">Key Project &amp; Certifications</h4>
            <div class="form-grid-2">
              <div class="form-group"><label class="field-label">Project Name</label><input id="res-proj-name" class="input" value="${esc(proj0.name)}" oninput="CareerUI.syncPreview()" /></div>
              <div class="form-group"><label class="field-label">Project Details</label><input id="res-proj-det" class="input" value="${esc(proj0.details)}" oninput="CareerUI.syncPreview()" /></div>
            </div>
            <div class="form-group"><label class="field-label">Certifications</label><input id="res-certs" class="input" value="${esc(d.certifications)}" oninput="CareerUI.syncPreview()" /></div>

            <button class="btn btn-primary full-width" onclick="CareerUI.saveResume()">Save Resume to Profile</button>
          </div>

          <div>
            <div id="resume-preview-pane" class="resume-preview tpl-${esc(res.template_id)}"></div>
          </div>
        </div>
      `;
      this.syncPreview();
    } catch (err) {
      sub.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  },

  pickTemplate(tplId, locked) {
    if (locked) {
      toast("Premium template locked! Activate a trial code or subscribe to ₹100/month.", "warning");
      App.openPlanModal();
      return;
    }
    this.resumeState.template_id = tplId;
    this.renderResume(document.getElementById("career-subview"));
  },

  collectResumeForm() {
    const expRole = document.getElementById("res-exp-role")?.value.trim();
    const projName = document.getElementById("res-proj-name")?.value.trim();
    return {
      full_name: document.getElementById("res-name")?.value.trim() || "",
      headline: document.getElementById("res-headline")?.value.trim() || "",
      email: document.getElementById("res-email")?.value.trim() || "",
      phone: document.getElementById("res-phone")?.value.trim() || "",
      location: document.getElementById("res-loc")?.value.trim() || "",
      summary: document.getElementById("res-summary")?.value.trim() || "",
      skills: document.getElementById("res-skills")?.value.trim() || "",
      certifications: document.getElementById("res-certs")?.value.trim() || "",
      education: [{
        degree: document.getElementById("res-edu-deg")?.value.trim() || "",
        institution: document.getElementById("res-edu-inst")?.value.trim() || "",
        year: document.getElementById("res-edu-yr")?.value.trim() || "",
        score: document.getElementById("res-edu-score")?.value.trim() || "",
      }],
      experience: expRole ? [{
        role: expRole,
        company: document.getElementById("res-exp-comp")?.value.trim() || "",
        duration: document.getElementById("res-exp-dur")?.value.trim() || "",
        highlights: document.getElementById("res-exp-hl")?.value.trim() || "",
      }] : [],
      projects: projName ? [{
        name: projName,
        details: document.getElementById("res-proj-det")?.value.trim() || "",
      }] : [],
    };
  },

  syncPreview() {
    const pane = document.getElementById("resume-preview-pane");
    if (!pane || !this.resumeState) return;
    const d = this.collectResumeForm();
    const tpl = this.resumeState.template_id;
    pane.className = `resume-preview tpl-${tpl}`;

    const skillsHtml = (d.skills || "").split(",").filter(Boolean).map(s => `<span class="skill-tag">${esc(s.trim())}</span>`).join("");
    const eduHtml = d.education.filter(e => e.degree).map(e => `<div><strong>${esc(e.degree)}</strong> — ${esc(e.institution)} (${esc(e.year)}) • ${esc(e.score)}</div>`).join("");
    const expHtml = d.experience.map(e => `<div class="mb-12"><strong>${esc(e.role)}</strong> — ${esc(e.company)} <span class="muted small">(${esc(e.duration)})</span><div class="small">${esc(e.highlights)}</div></div>`).join("");
    const projHtml = d.projects.map(p => `<div><strong>${esc(p.name)}:</strong> ${esc(p.details)}</div>`).join("");

    pane.innerHTML = `
      <div class="res-header">
        <h2 style="margin-bottom:4px;">${esc(d.full_name || "Your Name")}</h2>
        <div style="opacity:0.9;font-weight:600;">${esc(d.headline)}</div>
        <div class="small" style="opacity:0.85;margin-top:4px;">${esc(d.email)} ${d.phone ? '• ' + esc(d.phone) : ''} ${d.location ? '• ' + esc(d.location) : ''}</div>
      </div>
      <div class="res-body">
        <div>
          <div class="res-section-title">Skills</div>
          <div class="skill-tags">${skillsHtml || '<span class="muted small">Add skills</span>'}</div>
          ${d.certifications ? `<div class="res-section-title">Certifications</div><p class="small">${esc(d.certifications)}</p>` : ""}
        </div>
        <div>
          ${d.summary ? `<div class="res-section-title">Profile Summary</div><p class="small">${esc(d.summary)}</p>` : ""}
          <div class="res-section-title">Education</div>
          ${eduHtml || '<p class="muted small">Add education</p>'}
          ${expHtml ? `<div class="res-section-title">Experience</div>${expHtml}` : ""}
          ${projHtml ? `<div class="res-section-title">Projects</div>${projHtml}` : ""}
        </div>
      </div>
    `;
  },

  async saveResume() {
    try {
      const data = this.collectResumeForm();
      const res = await API.put("/api/career/resume", {
        template_id: this.resumeState.template_id,
        data,
      });
      toast(res.message, "success");
    } catch (err) {
      toast(err.message, "error");
    }
  },

  renderCounseling(sub) {
    const userQual = App.user?.qualification || "10+2 (Science - PCB)";
    sub.innerHTML = `
      <div class="card mb-16">
        <h3>AI Career Counseling &amp; Course Advisor</h3>
        <p class="muted small mt-8">Analyze your qualifications (like 10+2 Science, Commerce, Arts, or Graduation) to receive tailored course recommendations, entrance exams, and prerequisites.</p>
        <div class="form-grid-3 mt-16">
          <div>
            <label class="field-label">Qualification</label>
            <select id="cc-qual" class="input">
              ${["10+2 (Science - PCB)", "10+2 (Science - PCM)", "10+2 (Commerce)", "10+2 (Arts / Humanities)", "10th Pass", "Graduate / Diploma"].map(q =>
                `<option ${q === userQual ? 'selected' : ''}>${q}</option>`
              ).join("")}
            </select>
          </div>
          <div>
            <label class="field-label">Interests / Strengths</label>
            <input id="cc-interests" class="input" placeholder="e.g. Medicine, Coding, Finance, Law" />
          </div>
          <div>
            <label class="field-label">Primary Career Goal</label>
            <div class="inline-form">
              <input id="cc-goal" class="input" value="High-growth career & top college" />
              <button class="btn btn-accent" onclick="CareerUI.runCounseling()">Analyze</button>
            </div>
          </div>
        </div>
      </div>
      <div id="cc-results"></div>
    `;
  },

  async runCounseling() {
    const out = document.getElementById("cc-results");
    out.innerHTML = `<div class="card"><p class="muted">Analyzing career pathways...</p></div>`;
    try {
      const res = await API.post("/api/career/counseling", {
        qualification: document.getElementById("cc-qual").value,
        interests: document.getElementById("cc-interests").value,
        goal: document.getElementById("cc-goal").value,
      });
      out.innerHTML = `
        <div class="card mb-16">
          <h4>AI Career Guidance Summary (${esc(res.qualification)})</h4>
          <p class="mt-8">${esc(res.ai_summary)}</p>
        </div>
        <div class="cards-grid mb-16">
          ${res.recommendations.map(r => `
            <div class="card">
              <span class="badge badge-purple">${esc(r.duration)}</span>
              <h4 class="mt-8">${esc(r.course)}</h4>
              <p class="small mt-8"><strong>Prerequisites:</strong> ${esc(r.prerequisites)}</p>
              <p class="small mt-8"><strong>Entrance Exams:</strong> ${r.entrance_exams.map(e => `<span class="badge badge-blue">${esc(e)}</span>`).join(" ")}</p>
              <p class="small mt-8"><strong>Career Roles:</strong> ${esc(r.career_outcomes)}</p>
              <p class="small mt-8"><strong>Typical Starting Package:</strong> <span class="bold" style="color:var(--success);">${esc(r.avg_starting_salary)}</span></p>
            </div>
          `).join("")}
        </div>
        <div class="card">
          <h4>Recommended Next Steps</h4>
          <ul class="plan-perks">${res.action_steps.map(s => `<li>✓ ${esc(s)}</li>`).join("")}</ul>
        </div>
      `;
    } catch (err) {
      out.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  },

  async renderEmployerDesk(sub) {
    sub.innerHTML = `
      <div class="two-col">
        <div class="card">
          <h3 class="mb-12">Post a New Job Vacancy</h3>
          <form onsubmit="CareerUI.postJob(event)">
            <div class="form-group"><label class="field-label">Job Title</label><input id="emp-title" class="input" required placeholder="e.g. Junior Software Engineer" /></div>
            <div class="form-grid-2">
              <div class="form-group"><label class="field-label">Company</label><input id="emp-company" class="input" required value="${esc(App.user?.company_name || '')}" /></div>
              <div class="form-group"><label class="field-label">Location</label><input id="emp-location" class="input" required placeholder="Bengaluru / Remote" /></div>
            </div>
            <div class="form-grid-3">
              <div class="form-group"><label class="field-label">Experience</label><input id="emp-exp" class="input" value="0-2 Years" /></div>
              <div class="form-group"><label class="field-label">Salary</label><input id="emp-sal" class="input" value="₹4 - 7 LPA" /></div>
              <div class="form-group"><label class="field-label">Type</label>
                <select id="emp-type" class="input"><option>Full-time</option><option>Internship</option><option>Part-time</option></select>
              </div>
            </div>
            <div class="form-group"><label class="field-label">Required Skills (comma separated)</label><input id="emp-skills" class="input" placeholder="Python, SQL, Communication" /></div>
            <div class="form-group"><label class="field-label">Job Description</label><textarea id="emp-desc" class="input" rows="3" required></textarea></div>
            <button type="submit" class="btn btn-primary full-width">Publish Vacancy</button>
          </form>
        </div>
        <div class="card">
          <h3 class="mb-12">Your Posted Vacancies &amp; Applicants</h3>
          <div id="emp-jobs-list"><p class="muted">Loading...</p></div>
        </div>
      </div>
      <div id="emp-applicants-panel" class="mt-16"></div>
    `;
    await this.loadEmployerJobs();
  },

  async loadEmployerJobs() {
    const box = document.getElementById("emp-jobs-list");
    try {
      const mineFlag = App.user?.role === "admin" ? "" : "?mine=1";
      const data = await API.get(`/api/career/jobs${mineFlag}`);
      const jobs = data.jobs || [];
      if (!jobs.length) {
        box.innerHTML = `<p class="muted small">No vacancies posted yet.</p>`;
        return;
      }
      box.innerHTML = jobs.map(j => `
        <div style="border-bottom:1px solid var(--border);padding:10px 0;display:flex;justify-content:space-between;align-items:center;gap:8px;">
          <div>
            <div class="bold">${esc(j.title)}</div>
            <div class="small muted">${esc(j.company)} • ${esc(j.location)} • ${j.applicant_count} applicant(s)</div>
          </div>
          <div style="display:flex;gap:6px;">
            <button class="btn btn-outline btn-sm" onclick="CareerUI.viewApplicants(${j.id})">Applicants</button>
            <button class="btn btn-danger-outline btn-sm" onclick="CareerUI.deleteJob(${j.id})">Delete</button>
          </div>
        </div>
      `).join("");
    } catch (err) {
      box.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
    }
  },

  async postJob(e) {
    e.preventDefault();
    try {
      await API.post("/api/career/jobs", {
        title: document.getElementById("emp-title").value,
        company: document.getElementById("emp-company").value,
        location: document.getElementById("emp-location").value,
        experience: document.getElementById("emp-exp").value,
        salary: document.getElementById("emp-sal").value,
        job_type: document.getElementById("emp-type").value,
        skills_required: document.getElementById("emp-skills").value,
        description: document.getElementById("emp-desc").value,
      });
      toast("Vacancy published!", "success");
      e.target.reset();
      this.loadEmployerJobs();
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async deleteJob(jobId) {
    if (!confirm("Remove this job posting?")) return;
    try {
      await API.del(`/api/career/jobs/${jobId}`);
      toast("Job removed.", "info");
      this.loadEmployerJobs();
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async viewApplicants(jobId) {
    const panel = document.getElementById("emp-applicants-panel");
    try {
      const data = await API.get(`/api/career/jobs/${jobId}/applicants`);
      const list = data.applicants || [];
      panel.innerHTML = `
        <div class="card">
          <h4 class="mb-12">Applicants for: ${esc(data.job.title)} (${list.length})</h4>
          ${list.length === 0 ? `<p class="muted small">No candidates have applied yet.</p>` : `
            <div class="table-wrap">
              <table class="data-table">
                <thead><tr><th>Candidate</th><th>Qualification &amp; Skills</th><th>Cover Note</th><th>Status</th></tr></thead>
                <tbody>
                  ${list.map(a => `
                    <tr>
                      <td><strong>${esc(a.full_name)}</strong><div class="small muted">${esc(a.email)}</div></td>
                      <td>${esc(a.qualification)}<div class="small muted">${esc(a.skills)}</div></td>
                      <td class="small">${esc(a.cover_note || "—")}</td>
                      <td>
                        <select class="input" onchange="CareerUI.updateAppStatus(${a.id}, this.value)">
                          ${["Applied", "Shortlisted", "Interview", "Hired", "Rejected"].map(st =>
                            `<option ${st === a.status ? 'selected' : ''}>${st}</option>`
                          ).join("")}
                        </select>
                      </td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
            </div>
          `}
        </div>
      `;
    } catch (err) {
      toast(err.message, "error");
    }
  },

  async updateAppStatus(appId, status) {
    try {
      await API.put(`/api/career/applications/${appId}/status`, { status });
      toast(`Status updated to ${status}`, "success");
    } catch (err) {
      toast(err.message, "error");
    }
  },
};
