/* Persist source listing URLs and provide the requested fourth PDF field.
 * Load after app.js. The visible hyperlink text in the PDF is generic; the
 * scraped destination is carried as the PDF link annotation. */
(function (global) {
  "use strict";
  const App = global.JobSpyApp;
  if (!App) return;

  const originalSaveJobs = App.saveJobs.bind(App);
  App.saveJobs = async function (jobs) {
    const user = await App.getUser();
    if (!user) throw new Error("Please sign in to save jobs.");
    const rows = (jobs || []).map((job) => ({
      user_id: user.id,
      job_reference: String(job.canonical_job_id || job.job_reference || job.job_url || job.job_title || job.title || "").slice(0, 1000),
      job_title: String(job.job_title || job.title || "Untitled").slice(0, 500),
      scraped_at: job.scraped_at || new Date().toISOString().slice(0, 10),
      job_tags: Array.isArray(job.job_tags) ? job.job_tags.map(String) : [],
      canonical_job_id: job.canonical_job_id || null,
      job_url: safeHttpUrl(job.job_url),
    }));
    if (rows.some((row) => !row.job_reference)) throw new Error("A saved job is missing its reference.");
    const { error } = await App.supabase.from("saved_jobs").upsert(rows, { onConflict: "user_id,job_reference" });
    if (error) throw error;
  };

  function safeHttpUrl(value) {
    try {
      const url = new URL(String(value || ""));
      return ["http:", "https:"].includes(url.protocol) ? url.href : null;
    } catch (_) { return null; }
  }

  async function exportJobsWithLinks(jobIds) {
    const JsPDF = global.jspdf && global.jspdf.jsPDF;
    if (!JsPDF) throw new Error("PDF library failed to load.");
    let query = App.supabase.from("saved_jobs").select("job_title,scraped_at,job_tags,job_url").order("saved_at", { ascending: false });
    if (jobIds) query = query.in("id", jobIds);
    const { data, error } = await query;
    if (error) throw error;

    const jobs = data || [];
    const doc = new JsPDF({ orientation: "portrait", unit: "pt", format: "a4" });
    const pageHeight = doc.internal.pageSize.getHeight();
    const left = 42;
    let y = 48;
    doc.setFontSize(15);
    doc.text("Saved Singapore Jobs", left, y);
    y += 30;
    for (const job of jobs) {
      if (y > pageHeight - 100) { doc.addPage(); y = 48; }
      doc.setFontSize(10);
      doc.text(doc.splitTextToSize(`Job title: ${String(job.job_title || "Untitled")}`, 510), left, y); y += 18;
      doc.text(`Date of scrape: ${String(job.scraped_at || "").slice(0, 10)}`, left, y); y += 18;
      const tags = Array.isArray(job.job_tags) ? job.job_tags.join(", ") : String(job.job_tags || "");
      doc.text(doc.splitTextToSize(`Job tags: ${tags}`, 510), left, y); y += 18;
      const link = safeHttpUrl(job.job_url);
      doc.setTextColor(37, 99, 235);
      if (link) doc.textWithLink("Job link", left, y, { url: link });
      else doc.setTextColor(120, 120, 120);
      if (!link) doc.text("Job link: unavailable", left, y);
      doc.setTextColor(0, 0, 0);
      y += 28;
    }
    doc.save("singapore-saved-jobs.pdf");
  }

  // Capture handlers before the existing three-field-only export listeners.
  document.addEventListener("click", async (event) => {
    const button = event.target.closest("#exportSelectedBtn, #exportAllBtn");
    if (!button) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    try {
      let ids = null;
      if (button.id === "exportSelectedBtn") {
        ids = Array.from(document.querySelectorAll(".savedCheck:checked"), (box) => box.dataset.id);
        if (!ids.length) return;
      }
      await exportJobsWithLinks(ids);
    } catch (error) {
      global.alert(`Could not export saved jobs: ${error.message}`);
    }
  }, true);

  App.exportSavedJobsPdfWithLinks = exportJobsWithLinks;
})(window);
