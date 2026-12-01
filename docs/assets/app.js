// Shared browser application for the Singapore-locked job search site.
// This file contains only public Supabase configuration. API/JWKS/service secrets
// must remain in the backend deployment environment.
(function (global) {
  "use strict";

  const SUPABASE_URL = "https://ppfimahwbeonujaamkqb.supabase.co";
  const SUPABASE_ANON_KEY = "sb_publishable__TOlhrEVghi0bm3QCxHzdA_T97h2GV1";
  const API_BASE_URL = String(global.JOBSEARCH_API_URL || "http://localhost:8000").replace(/\/$/, "");
  const supabase = global.supabase.createClient(SUPABASE_URL, SUPABASE_ANON_KEY);
  const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  const USERNAME_RE = /^[a-zA-Z0-9_.-]{3,32}$/;
  const PASSWORD_RULES = [
    { key: "length", label: "At least 10 characters", test: (p) => p.length >= 10 },
    { key: "uppercase", label: "At least one uppercase letter (A-Z)", test: (p) => /[A-Z]/.test(p) },
    { key: "lowercase", label: "At least one lowercase letter (a-z)", test: (p) => /[a-z]/.test(p) },
  ];

  function escapeHtml(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }
  function normalizeUsername(value) { return String(value || "").trim().toLowerCase(); }
  function checkPasswordRules(password) {
    const value = String(password || "");
    return PASSWORD_RULES.map((rule) => ({ key: rule.key, label: rule.label, met: rule.test(value) }));
  }
  function validateNewPassword(password) {
    return checkPasswordRules(password).every((rule) => rule.met) ? null : "Password does not meet all the requirements listed below.";
  }
  async function getSession() {
    const { data, error } = await supabase.auth.getSession();
    if (error) throw error;
    return data.session;
  }
  async function getUser() {
    const session = await getSession();
    if (!session) return null;
    const meta = session.user.user_metadata || {};
    return { id: session.user.id, username: meta.username || (session.user.email || "").split("@")[0] || "User", email: session.user.email };
  }
  async function signUp(username, email, password) {
    const cleanName = normalizeUsername(username);
    if (!USERNAME_RE.test(cleanName)) throw new Error("Username must be 3-32 characters: letters, numbers, . _ or - only.");
    if (!EMAIL_RE.test(String(email || "").trim())) throw new Error("Enter a valid email address.");
    const passwordError = validateNewPassword(password);
    if (passwordError) throw new Error(passwordError);
    const { data, error } = await supabase.auth.signUp({ email: String(email).trim(), password, options: { data: { username: cleanName }, emailRedirectTo: location.origin + location.pathname.replace(/[^/]*$/, "index.html") } });
    if (error) throw new Error(error.message);
    if (data.user && Array.isArray(data.user.identities) && data.user.identities.length === 0) throw new Error("An account with that email already exists. Try signing in instead.");
    return { needsConfirmation: !data.session };
  }
  async function signIn(email, password) {
    if (!EMAIL_RE.test(String(email || "").trim())) throw new Error("Enter the email address you signed up with.");
    if (!password) throw new Error("Enter your password.");
    const { error } = await supabase.auth.signInWithPassword({ email: String(email).trim(), password });
    if (error) {
      if (/confirm/i.test(error.message)) throw new Error("Please confirm your email first — check the inbox you signed up with.");
      if (/invalid login credentials/i.test(error.message)) throw new Error("Incorrect email or password.");
      throw new Error(error.message);
    }
  }
  async function logout() { await supabase.auth.signOut(); location.reload(); }
  async function requestPasswordReset(email) {
    if (!EMAIL_RE.test(String(email || "").trim())) throw new Error("Enter a valid email address.");
    const { error } = await supabase.auth.resetPasswordForEmail(String(email).trim(), { redirectTo: location.origin + location.pathname.replace(/[^/]*$/, "reset-password.html") });
    if (error) throw new Error(error.message);
  }
  async function updatePassword(password) {
    const validation = validateNewPassword(password);
    if (validation) throw new Error(validation);
    const { error } = await supabase.auth.updateUser({ password });
    if (error) throw new Error(error.message);
  }
  async function getEmailStatus() {
    const { data, error } = await supabase.auth.getUser();
    if (error) throw error;
    return data.user ? { current: data.user.email || null, pending: data.user.new_email || null } : null;
  }
  async function updateContactEmail(email) {
    if (!EMAIL_RE.test(String(email || "").trim())) throw new Error("Enter a valid email address.");
    const { error } = await supabase.auth.updateUser({ email: String(email).trim() }, { emailRedirectTo: location.origin + location.pathname.replace(/[^/]*$/, "personal.html") });
    if (error) throw new Error(error.message);
  }
  async function apiRequest(path, body) {
    const session = await getSession();
    if (!session || !session.access_token) throw new Error("Please sign in to continue.");
    let response;
    try {
      response = await fetch(`${API_BASE_URL}${path}`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${session.access_token}` },
        body: JSON.stringify(body),
      });
    } catch (error) {
      throw new Error(`Could not reach the JobSearch API at ${API_BASE_URL}. Configure JOBSEARCH_API_URL for this deployment.`);
    }
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(payload.detail || payload.error || `Request failed (${response.status})`);
    return payload;
  }
  async function parseQuery(query) { return apiRequest("/api/parse-query", { query }); }
  async function runSearch(filters) { return apiRequest("/api/scrape/run", { filters, sites: filters.sites, results_wanted: 50 }); }

  async function getSavedJobs() {
    const { data, error } = await supabase.from("saved_jobs").select("id,user_id,job_reference,job_title,scraped_at,job_tags,saved_at").order("saved_at", { ascending: false });
    if (error) throw error;
    return data || [];
  }
  async function saveJobs(jobs) {
    const user = await getUser();
    if (!user) throw new Error("Please sign in to save jobs.");
    const rows = jobs.map((job) => ({
      user_id: user.id,
      job_reference: String(job.canonical_job_id || job.job_reference || job.job_url || job.job_title || job.title || "").slice(0, 1000),
      job_title: String(job.job_title || job.title || "Untitled").slice(0, 500),
      scraped_at: job.scraped_at || new Date().toISOString().slice(0, 10),
      job_tags: Array.isArray(job.job_tags) ? job.job_tags.map(String) : [],
      canonical_job_id: job.canonical_job_id || null,
    }));
    if (rows.some((row) => !row.job_reference)) throw new Error("A saved job is missing its reference.");
    const { error } = await supabase.from("saved_jobs").upsert(rows, { onConflict: "user_id,job_reference" });
    if (error) throw error;
  }
  async function removeSavedJob(id) {
    const { error } = await supabase.from("saved_jobs").delete().eq("id", id);
    if (error) throw error;
  }

  // PDF contract: the only per-job values written are title, scrape date, tags.
  function exportSavedJobsPdf(jobs) {
    const JsPDF = global.jspdf && global.jspdf.jsPDF;
    if (!JsPDF) throw new Error("PDF library failed to load.");
    const doc = new JsPDF({ orientation: "portrait", unit: "pt", format: "a4" });
    const pageHeight = doc.internal.pageSize.getHeight();
    const left = 42;
    let y = 48;
    doc.setFontSize(15);
    doc.text("Saved Singapore Jobs", left, y);
    y += 30;
    (jobs || []).forEach((job) => {
      if (y > pageHeight - 90) { doc.addPage(); y = 48; }
      const title = String(job.job_title || "Untitled");
      const date = String(job.scraped_at || "").slice(0, 10);
      const tags = Array.isArray(job.job_tags) ? job.job_tags.join(", ") : String(job.job_tags || "");
      doc.setFontSize(10);
      doc.text(doc.splitTextToSize(`Job title: ${title}`, 510), left, y); y += 18;
      doc.text(doc.splitTextToSize(`Date of scrape: ${date}`, 510), left, y); y += 18;
      doc.text(doc.splitTextToSize(`Job tags: ${tags}`, 510), left, y); y += 26;
    });
    doc.save("singapore-saved-jobs.pdf");
  }

  async function listSchedules() {
    const { data, error } = await supabase.from("scrape_schedules").select("id,user_id,country,filters,frequency,preferred_run_window,next_run_at,is_active,created_at").order("created_at", { ascending: false });
    if (error) throw error;
    return data || [];
  }
  async function createSchedule(filters, frequency, runWindow) {
    const user = await getUser();
    if (!user) throw new Error("Please sign in to create a schedule.");
    if (!["daily", "weekly"].includes(frequency)) throw new Error("Choose daily or weekly cadence.");
    const { data, error } = await supabase.from("scrape_schedules").insert({ user_id: user.id, country: "Singapore", filters: { ...filters, country: "Singapore" }, frequency, preferred_run_window: runWindow || "09:00" }).select().single();
    if (error) throw error;
    return data;
  }
  async function updateSchedule(id, values) {
    const { error } = await supabase.from("scrape_schedules").update(values).eq("id", id);
    if (error) throw error;
  }
  async function deleteSchedule(id) {
    const { error } = await supabase.from("scrape_schedules").delete().eq("id", id);
    if (error) throw error;
  }

  async function renderNav(activePage) {
    const nav = document.getElementById("topnav");
    if (!nav) return null;
    const user = await getUser();
    const account = user
      ? `Hello, <strong>${escapeHtml(user.username)}</strong> | <a href="#" id="navAuthBtn">Sign out</a>`
      : `<a href="login.html">Sign up / Log in</a>`;
    const link = (href, label, key) => `<a class="navlink${activePage === key ? " active" : ""}" href="${href}">${label}</a>`;
    nav.innerHTML = `<div class="inner"><div class="yt-top"><a class="yt-logo" href="index.html">Besttop<span class="yt-logo-box">Careers</span></a><span class="yt-tagline">Singapore Job Search</span><span class="yt-account">${account} | <a href="contact.html">Help</a></span></div><div class="yt-tabs">${link("index.html", "Search", "index")}${link("personal.html", "My Saved Jobs", "personal")}${link("scheduled.html", "Scheduled Searches", "scheduled")}</div></div>`;
    const authButton = document.getElementById("navAuthBtn");
    if (authButton) authButton.addEventListener("click", (event) => { event.preventDefault(); logout(); });
    return user;
  }
  function goToLogin(redirectTo) {
    const target = redirectTo || (location.pathname.split("/").pop() || "index.html") + location.search;
    location.href = "login.html?redirect=" + encodeURIComponent(target);
  }

  function normalizeResult(job) {
    return {
      ...job,
      id: job.canonical_job_id || job.id || job.job_url || `${job.job_title || job.title || "job"}-${job.site || ""}`,
      job_title: job.job_title || job.title || "Untitled",
      title: job.job_title || job.title || "Untitled",
      scraped_at: job.scraped_at || new Date().toISOString().slice(0, 10),
      job_tags: Array.isArray(job.job_tags) ? job.job_tags : [],
    };
  }
  function renderJobCards(container, jobs, onSave) {
    const list = (jobs || []).map(normalizeResult);
    if (!list.length) { container.innerHTML = '<div class="empty">No jobs found. Try adjusting the plain-English search.</div>'; return; }
    container.innerHTML = list.map((job, index) => `<article class="job"><div class="body"><h3>${escapeHtml(job.job_title)}</h3><div class="company">${escapeHtml(job.location || "Singapore")}${job.site ? ` · ${escapeHtml(job.site)}` : ""}</div><div class="tags">${job.job_tags.map((tag) => `<span class="tag">${escapeHtml(tag)}</span>`).join("")}</div>${job.job_url ? `<p class="hint"><a href="${escapeHtml(job.job_url)}" target="_blank" rel="noopener noreferrer">View listing</a></p>` : ""}</div><button type="button" class="saveJobBtn" data-index="${index}">Save job</button></article>`).join("");
    container.querySelectorAll(".saveJobBtn").forEach((button) => button.addEventListener("click", async () => {
      button.disabled = true;
      try { await onSave(list[Number(button.dataset.index)]); button.textContent = "Saved"; }
      catch (error) { alert(`Could not save job: ${error.message}`); button.disabled = false; }
    }));
  }
  function renderFilterPreview(container, filters, onRefine) {
    const f = filters || {};
    const suggestions = f.refinement_suggestions || [];
    const chips = ["Senior", "Permanent", "Contract", "Entry level"].map((label) => `<button type="button" class="refineChip" data-refinement="${escapeHtml(label)}">${escapeHtml(label)}</button>`).join("");
    container.innerHTML = `<h2>Interpreted search</h2><p><strong>Search term:</strong> ${escapeHtml(f.search_term || "jobs")}</p><p><strong>Location:</strong> Singapore (locked)</p><p><strong>Work mode:</strong> ${escapeHtml((f.work_mode || []).join(", ") || "Any")}</p><p><strong>Minimum salary:</strong> ${f.min_salary == null ? "Not specified" : `${escapeHtml(f.min_salary)} ${escapeHtml(f.salary_period || "monthly")} (undisclosed salary listings are retained)`}</p><p><strong>Exclude:</strong> ${escapeHtml((f.exclude_terms || []).join(", ") || "None inferred")}</p>${f.notice ? `<p class="hint" role="status">${escapeHtml(f.notice)}</p>` : ""}${f.keyword_derived_fallback ? `<p class="hint">Showing a keyword-derived preview because the translator was unavailable.</p>` : ""}${suggestions.length ? `<p class="hint">Optional refinements: ${suggestions.map(escapeHtml).join(" · ")}</p>` : ""}<div class="refinement-chips" aria-label="Quick refinements">${chips}</div>`;
    container.querySelectorAll(".refineChip").forEach((button) => button.addEventListener("click", () => onRefine(button.dataset.refinement)));
  }

  async function initSearchPage() {
    const user = await renderNav("index");
    const input = document.getElementById("searchInput");
    const preview = document.getElementById("filterPreview");
    const results = document.getElementById("results");
    const status = document.getElementById("searchStatus");
    const runButton = document.getElementById("runSearchBtn");
    const authHint = document.getElementById("authHint");
    const saveHint = document.getElementById("saveHint");
    let parsed = null;
    let timer;
    let jobs = [];
    if (!user) authHint.hidden = false;
    function setStatus(message) { status.textContent = message || ""; status.hidden = !message; }
    async function translate() {
      if (!user || !input.value.trim()) { preview.hidden = true; parsed = null; return; }
      try {
        parsed = await parseQuery(input.value.trim());
        renderFilterPreview(preview, parsed, (refinement) => {
          input.value = `${input.value.trim()} ${refinement}`.trim();
          translate();
        });
        preview.hidden = false;
      } catch (error) { setStatus(error.message); }
    }
    input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(translate, 400); });
    runButton.addEventListener("click", async () => {
      if (!user) { goToLogin(); return; }
      if (!input.value.trim()) { setStatus("Describe the role or skills you are looking for."); return; }
      runButton.disabled = true;
      setStatus("Searching Singapore job boards…");
      try {
        if (!parsed) parsed = await parseQuery(input.value.trim());
        parsed.country = "Singapore";
        const response = await runSearch(parsed);
        jobs = (response.jobs || []).map(normalizeResult);
        renderJobCards(results, jobs, (job) => saveJobs([job]));
        setStatus(`${jobs.length} listing(s) returned from Singapore sources.${response.status === "partial" ? " Some boards were unavailable." : ""}`);
        if (saveHint) saveHint.hidden = false;
      } catch (error) { setStatus(error.message); }
      finally { runButton.disabled = false; }
    });
    if (!user) { runButton.addEventListener("click", () => goToLogin()); }
  }

  async function initPersonalPage() {
    const user = await renderNav("personal");
    const results = document.getElementById("savedJobs");
    const count = document.getElementById("savedCount");
    const selectedExport = document.getElementById("exportSelectedBtn");
    const allExport = document.getElementById("exportAllBtn");
    const removeSelected = document.getElementById("removeSelectedBtn");
    const selectAll = document.getElementById("selectAll");
    const selectedCount = document.getElementById("selectedCount");
    const authHint = document.getElementById("authHint");
    const state = { jobs: [], selected: new Set() };
    if (!user) { authHint.hidden = false; return; }
    const emailStatus = document.getElementById("emailStatus");
    const emailInput = document.getElementById("contactEmailInput");
    const emailButton = document.getElementById("saveEmailBtn");
    if (emailButton) {
      try { const current = await getEmailStatus(); emailStatus.textContent = current && current.current ? `Confirmed email: ${current.current}` : ""; if (current && current.current) emailInput.value = current.current; } catch (_) { /* account settings are optional */ }
      emailButton.addEventListener("click", async () => { try { await updateContactEmail(emailInput.value.trim()); emailStatus.textContent = "Confirmation link sent. Check your inbox."; } catch (error) { emailStatus.textContent = error.message; } });
    }
    async function refresh() {
      state.jobs = await getSavedJobs();
      state.selected.clear();
      render();
    }
    function render() {
      count.textContent = state.jobs.length;
      if (!state.jobs.length) results.innerHTML = '<div class="empty">No saved jobs yet. Search for Singapore roles and save listings.</div>';
      else results.innerHTML = state.jobs.map((job) => `<article class="job"><input class="savedCheck" type="checkbox" data-id="${escapeHtml(job.id)}" ${state.selected.has(job.id) ? "checked" : ""} aria-label="Select ${escapeHtml(job.job_title)}"/><div class="body"><h3>${escapeHtml(job.job_title)}</h3><p class="company">Date of scrape: ${escapeHtml(String(job.scraped_at || "").slice(0, 10))}</p><div class="tags">${(job.job_tags || []).map((tag) => `<span class="tag">${escapeHtml(tag)}</span>`).join("")}</div></div><button type="button" class="danger removeSaved" data-id="${escapeHtml(job.id)}">Remove</button></article>`).join("");
      results.querySelectorAll(".savedCheck").forEach((checkbox) => checkbox.addEventListener("change", () => { if (checkbox.checked) state.selected.add(checkbox.dataset.id); else state.selected.delete(checkbox.dataset.id); updateActions(); }));
      results.querySelectorAll(".removeSaved").forEach((button) => button.addEventListener("click", async () => { await removeSavedJob(button.dataset.id); await refresh(); }));
      updateActions();
    }
    function updateActions() {
      const selected = state.jobs.filter((job) => state.selected.has(job.id));
      selectedCount.textContent = `${selected.length} selected`;
      selectedExport.disabled = selected.length === 0;
      allExport.disabled = state.jobs.length === 0;
      removeSelected.disabled = selected.length === 0;
      selectAll.checked = state.jobs.length > 0 && selected.length === state.jobs.length;
    }
    selectAll.addEventListener("change", () => { state.jobs.forEach((job) => selectAll.checked ? state.selected.add(job.id) : state.selected.delete(job.id)); render(); });
    selectedExport.addEventListener("click", () => exportSavedJobsPdf(state.jobs.filter((job) => state.selected.has(job.id))));
    allExport.addEventListener("click", () => exportSavedJobsPdf(state.jobs));
    removeSelected.addEventListener("click", async () => { const ids = [...state.selected]; for (const id of ids) await removeSavedJob(id); await refresh(); });
    try { await refresh(); } catch (error) { results.innerHTML = `<div class="empty">Could not load saved jobs: ${escapeHtml(error.message)}</div>`; }
  }

  async function initScheduledPage() {
    const user = await renderNav("scheduled");
    const authHint = document.getElementById("authHint");
    const createCard = document.getElementById("createCard");
    const scheduleList = document.getElementById("scheduleList");
    const input = document.getElementById("scheduleQuery");
    const preview = document.getElementById("schedulePreview");
    const message = document.getElementById("scheduleMessage");
    const frequency = document.getElementById("frequencyInput");
    const runWindow = document.getElementById("runWindowInput");
    let parsed = null;
    let timer;
    if (!user) { authHint.hidden = false; return; }
    createCard.hidden = false;
    async function refresh() {
      const schedules = await listSchedules();
      if (!schedules.length) { scheduleList.innerHTML = '<p class="hint">No schedules yet.</p>'; return; }
      scheduleList.innerHTML = schedules.map((schedule) => `<article class="job"><div class="body"><h3>${escapeHtml(schedule.filters.search_term || "Job search")} <span class="tag">${escapeHtml(schedule.frequency)}</span> <span class="tag">Singapore</span></h3><p class="company">Run window: ${escapeHtml(schedule.preferred_run_window || "09:00")} · ${schedule.is_active ? "Active" : "Paused"}</p></div><button class="toggleSchedule" type="button" data-id="${escapeHtml(schedule.id)}" data-active="${schedule.is_active}">${schedule.is_active ? "Pause" : "Resume"}</button><button class="danger deleteSchedule" type="button" data-id="${escapeHtml(schedule.id)}">Delete</button></article>`).join("");
      scheduleList.querySelectorAll(".toggleSchedule").forEach((button) => button.addEventListener("click", async () => { await updateSchedule(button.dataset.id, { is_active: button.dataset.active !== "true" }); await refresh(); }));
      scheduleList.querySelectorAll(".deleteSchedule").forEach((button) => button.addEventListener("click", async () => { if (confirm("Delete this schedule?")) { await deleteSchedule(button.dataset.id); await refresh(); } }));
    }
    input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(async () => { if (!input.value.trim()) { preview.hidden = true; return; } try { parsed = await parseQuery(input.value.trim()); renderFilterPreview(preview, parsed, (value) => { input.value += ` ${value}`; input.dispatchEvent(new Event("input")); }); preview.hidden = false; } catch (error) { message.textContent = error.message; } }, 400); });
    document.getElementById("createScheduleBtn").addEventListener("click", async () => {
      message.textContent = "";
      try {
        if (!input.value.trim()) throw new Error("Describe the role or skills for this schedule.");
        if (!parsed) parsed = await parseQuery(input.value.trim());
        parsed.country = "Singapore";
        await createSchedule(parsed, frequency.value, runWindow.value);
        message.textContent = "Singapore schedule created.";
        input.value = ""; preview.hidden = true; parsed = null;
        await refresh();
      } catch (error) { message.textContent = error.message; }
    });
    try { await refresh(); } catch (error) { scheduleList.innerHTML = `<p class="hint">Could not load schedules: ${escapeHtml(error.message)}</p>`; }
  }

  global.JobSpyApp = {
    supabase, getSession, getUser, signUp, signIn, logout, goToLogin,
    PASSWORD_RULES, checkPasswordRules, validateNewPassword,
    requestPasswordReset, updatePassword, getEmailStatus, updateContactEmail,
    parseQuery, runSearch, getSavedJobs, saveJobs, removeSavedJob, exportSavedJobsPdf,
    listSchedules, createSchedule, updateSchedule, deleteSchedule,
    renderNav, escapeHtml, normalizeResult, renderJobCards, renderFilterPreview,
    initSearchPage, initPersonalPage, initScheduledPage,
  };
})(window);
