"use strict";
const $ = id => document.getElementById(id);
const state = {
  jobs: [], matchContext: null, results: null, selected: null,
  selectionVersion: 0, questions: [], engine: "tfidf",
};
const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function notify(message, kind="info") {const box=$("notice");box.textContent=message;box.className="notice"+(kind==="info"?"":" "+kind);box.hidden=false;window.scrollTo({top:0,behavior:"smooth"});}
function clearNotice(){$("notice").hidden=true;}
function go(tab) {document.querySelectorAll(".nav-link").forEach(b=>b.classList.toggle("active", b.dataset.tab===tab));document.querySelectorAll(".page").forEach(p=>p.classList.toggle("active",p.id==="page-"+tab));clearNotice();window.scrollTo({top:0,behavior:"smooth"});}
async function api(path, options={}) {let r;try {r=await fetch(path,options);}catch {throw Error("Cannot reach API. Check whether the Docker container is running.");}let data;try{data=await r.json();}catch{throw Error("Server returned an unreadable response.");}if(!r.ok){throw Error(typeof data.detail==="string"?data.detail:JSON.stringify(data.detail??data));}return data;}
function currentJob() {
  return state.matchContext?.jobs.find(j => j.id === state.selected?.job_id);
}
function resetAnswer() {
  $("answer-text").value = "";
  $("feedback-content").replaceChildren();
}
function cap(s){return s?s[0].toUpperCase()+s.slice(1):"";}
function setBusy(btn,busy,label){if(busy){btn.dataset.old=btn.textContent;btn.disabled=true;btn.textContent=label||"Working…";}else{btn.disabled=false;btn.textContent=btn.dataset.old||btn.textContent;}}
function fmt(n){return Number(n).toFixed(1)+"%";}
function skillChips(skills,missing=false){return (skills?.length?skills.map(s=>`<span class="chip ${missing?'missing':''}">${esc(s)}</span>`).join(""):'<span class="muted">None detected</span>');}
function onSelected() {
  if (!state.selected) return;
  state.selectionVersion += 1;
  const m = state.selected;
  const evidence = Object.entries(m.evidence || {})
    .map(([skill, term]) => `<li>${esc(skill)} — “${esc(term)}”</li>`)
    .join("");
  $("match-details").innerHTML = `
    <p class="overline">${esc(m.company)} · ${esc(m.location)}</p>
    <h2>${esc(m.title)}</h2>
    <div class="details-score">${fmt(m.text_score)}</div>
    <p class="muted">Text similarity</p>
    <div class="detail-divider"></div>
    <div class="detail-meta">Job skill terms evidenced <strong>${m.matching_skills.length}/${m.jd_skills.length}</strong></div>
    <p class="details-h">✓ Evidenced in resume</p><div class="chip-wrap">${skillChips(m.matching_skills)}</div>
    ${evidence ? `<details><summary>Matched terms in the resume</summary><ul>${evidence}</ul></details>` : ""}
    <p class="details-h">○ Not evidenced in resume</p><div class="chip-wrap">${skillChips(m.unevidenced_skills,true)}</div>`;
  $("sim-job-title").textContent=m.title;$("sim-company").textContent=m.company;$("base-score").textContent=fmt(m.score);$("new-score").textContent=fmt(m.score);$("sim-progress").style.width=m.score+"%";$("sim-delta").textContent="Choose skills and recalculate.";
  const target=$("sim-skills");target.innerHTML="";m.unevidenced_skills.forEach(skill=>{const label=document.createElement("label");label.className="skill-option";const cb=document.createElement("input");cb.type="checkbox";cb.value=skill;label.append(cb,document.createTextNode(skill));target.append(label);});if(!m.unevidenced_skills.length)target.textContent="No missing terms in our small skill dictionary for this job.";
  $("coach-job-title").textContent=m.title;$("coach-company").textContent=m.company;
  $("no-simulator").hidden=true;$("sim-content").hidden=false;$("no-coach").hidden=true;$("coach-content").hidden=false;
  state.questions = [];
  $("question-list").replaceChildren();
  resetAnswer();
  $("suggestions-content").replaceChildren();
  $("question-select").innerHTML = '<option value="">Generate questions first</option>';
  document.querySelectorAll(".job-card").forEach(el=>el.classList.toggle("active",el.dataset.jobId===m.job_id));
}
function renderMatches(){const result=state.results;$("no-matches").hidden=true;$("match-content").hidden=false;$("total-jobs").textContent=result.total_jobs;$("detected-skills").textContent=result.resume_skills.length;$("engine-used").textContent=result.engine_used.toUpperCase();const list=$("job-results");list.innerHTML="";
 result.recommendations.forEach((m,i)=>{const b=document.createElement("button");b.type="button";b.className="job-card";b.dataset.jobId=m.job_id;b.innerHTML=`<div class="job-card-top"><div><h3>${i+1}. ${esc(m.title)}</h3><p>${esc(m.company)} · ${esc(m.location)}</p></div><span class="score-tag">${fmt(m.text_score)}</span></div><div class="progress-track"><div class="progress-fill" style="width:${m.text_score}%"></div></div><div class="muted">${m.matching_skills.length} skills mentioned · ${m.unevidenced_skills.length} skill terms not evidenced</div>`;b.addEventListener("click",()=>{state.selected=m;onSelected();});list.appendChild(b);});
 $("priority-gaps").innerHTML=result.priority_gaps.slice(0,7).map(x=>`<div class="gap-row"><span>${esc(x.skill)}</span><strong>${x.job_count}/${result.recommendations.length} jobs</strong></div>`).join("")||'<span class="muted">No gaps detected.</span>';
 state.selected=result.recommendations[0]||null;onSelected();
}
async function load() {
  try {
    const [health, jobs] = await Promise.all([api("/api/health"), api("/api/jobs")]);
    state.jobs = jobs.jobs;
    state.engine = health.matching_engine || "tfidf";
    $("run-match").disabled = false;
    $("add-custom").disabled = false;
    $("job-count").textContent = state.jobs.length;
    $("connection-status").textContent = "API connected";
    $("provider-status").textContent = health.llm.configured
      ? `✦ ${health.llm.provider}: ${health.llm.model}` : "AI model not configured";
    $("coach-model-status").textContent = health.llm.configured
      ? `Model: ${health.llm.model}` : "Configure a model provider to enable";
    if (state.engine === "sbert" && !health.methods.sbert_installed) {
      notify("Install optional SBERT dependencies or switch MATCHING_ENGINE to tfidf or lsi.", "error");
    }
  } catch (error) {
    $("connection-status").textContent = "API unavailable";
    notify(error.message, "error");
  }
}

// helper function for the display the new feedback 
function renderCoachFeedback(result) {

  const scores = result.scores || {};

  const scoreRows = Object.entries(scores)
      .map(([name, value]) => `
          <div class="gap-row">
              <span>
                  ${esc(name.replaceAll("_", " "))}
              </span>
              <strong>${esc(String(value))}/5</strong>
          </div>
          <p class="muted">
              ${esc(result.score_reasons?.[name] || "")}
          </p>
      `).join("");

  $("feedback-content").innerHTML = `
      <h2>Interview Feedback</h2>

      <h1>
          ${esc(String(result.overall_score ?? "N/A"))}/100
      </h1>

      <p>AI-generated coaching assessment</p>

      ${scoreRows}

      <h3>Strengths</h3>
      ${bullets(result.strengths || [])}

      <h3>Areas for Improvement</h3>
      ${bullets(result.improvements || [])}

      <h3>Suggested Answer Structure</h3>
      <p>${esc(result.suggested_structure || "")}</p>

      <h3>Improved Answer</h3>
      <p>${esc(result.improved_answer || "")}</p>

      <h3>Claims to Verify</h3>
      ${bullets(result.factual_cautions || [])}

      <h3>Follow-up Question</h3>
      <p>${esc(result.follow_up_question || "")}</p>
  `;
}

window.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".nav-link").forEach(b =>
    b.addEventListener("click", () => go(b.dataset.tab))
  );
  document.querySelectorAll("[data-goto]").forEach(b =>
    b.addEventListener("click", () => go(b.dataset.goto))
  );

  $("resume-text").addEventListener("input", () => {
    $("resume-count").textContent = $("resume-text").value.length + " characters";
  });

  $("resume-file").addEventListener("change", async ev => {
    const file = ev.target.files[0];
    if (!file) return;
    const data = new FormData();
    data.append("file", file);
    try {
      notify("Reading uploaded file…");
      const result = await api("/api/parse-resume", { method: "POST", body: data });
      $("resume-text").value = result.resume_text;
      $("resume-count").textContent = result.characters + " characters";
      notify(
        "Resume text extracted from " + file.name +
        (result.truncated ? " (truncated to 50,000 characters)" : ""),
        "success"
      );
    } catch (e) {
      notify(e.message, "error");
    }
  });

  $("load-demo").addEventListener("click", async () => {
    try {
      const res = await api("/api/example-resume");
      $("resume-text").value = res.resume_text;
      $("resume-count").textContent = res.resume_text.length + " characters";
      notify("Loaded synthetic example resume. This is not a real candidate.", "success");
    } catch (e) {
      notify(e.message, "error");
    }
  });

  $("add-custom").addEventListener("click", () => {
    const title = $("custom-title").value.trim();
    const company = $("custom-company").value.trim() || "Your company";
    const jd = $("custom-jd").value.trim();
    if (!title || jd.length < 20) {
      notify("Add a job title and at least 20 characters of job description.", "error");
      return;
    }
    if (state.jobs.length >= 100) {
      notify("Job list limit is 100.", "error");
      return;
    }
    state.jobs.push({
      id: "U" + Date.now(),
      title,
      company,
      location: "Custom JD",
      description: jd,
    });
    $("job-count").textContent = state.jobs.length;
    $("custom-jd").value = "";
    $("custom-title").value = "";
    $("custom-company").value = "";
    notify("Custom job added. It will be included in matching.", "success");
  });

  $("run-match").addEventListener("click", async () => {
    const btn = $("run-match");
    const resume = $("resume-text").value.trim();
    if (resume.length < 30) {
      notify("Paste or upload a resume with at least 30 characters.", "error");
      return;
    }
    const context = {resume_text: resume, jobs: [...state.jobs], engine: state.engine};
    setBusy(btn, true, "Matching jobs…");
    try {
      const results = await api("/api/match", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...context, rank_by: "text" }),
      });
      state.matchContext = context;
      state.results = results;
      renderMatches();
      go("matches");
    } catch (e) {
      notify(e.message, "error");
    } finally {
      setBusy(btn, false);
    }
  });

  $("run-sim").addEventListener("click", async () => {
    if (!state.selected || !state.matchContext) return;
    const selection = state.selectionVersion;
    const skills = [...$("sim-skills").querySelectorAll("input:checked")].map(x => x.value);
    const btn = $("run-sim");
    setBusy(btn, true, "Recalculating…");
    try {
      const result = await api("/api/simulate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...state.matchContext,
          job_id: state.selected.job_id,
          added_skills: skills,
        }),
      });
      if (selection !== state.selectionVersion) return;
      $("base-score").textContent = fmt(result.baseline.score);
      $("new-score").textContent = fmt(result.simulated.score);
      $("sim-progress").style.width = result.simulated.score + "%";
      $("sim-delta").textContent =
        (result.delta >= 0 ? "+" : "") + result.delta.toFixed(1) + " points (hypothetical)";
    } catch (e) {
      if (selection === state.selectionVersion) notify(e.message, "error");
    } finally {
      setBusy(btn, false);
    }
  });

  $("generate-questions").addEventListener("click", async () => {
    const btn = $("generate-questions");
    const job = currentJob();
    if (!job) return;
    const selection = state.selectionVersion;
    setBusy(btn, true, "Generating questions…");
    try {
      const result = await api("/api/ai/interview/questions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({resume_text: state.matchContext.resume_text, job}),
      });
      if (selection !== state.selectionVersion) return;
      state.questions = result.questions;
      resetAnswer();
      $("question-list").innerHTML = result.questions.map((question, i) => `
        <div class="question-card">
          <strong>Q${i + 1}. ${esc(question.question)}</strong>
          <small>${esc([question.category, question.difficulty, question.focus].filter(Boolean).join(" · "))}</small>
          <details>
            <summary>Why this question and what to cover</summary>
            <p>${esc(question.grounding)}</p>
            ${bullets(question.expected_points)}
          </details>
        </div>`
      ).join("");
      $("question-select").innerHTML = result.questions.map((x, i) =>
        `<option value="${i}">Q${i + 1}: ${esc(x.question.slice(0, 70))}</option>`
      ).join("");
    } catch (e) {
      if (selection === state.selectionVersion) notify(e.message, "error");
    } finally {
      setBusy(btn, false);
    }
  });

  $("question-select").addEventListener("change", resetAnswer);
  $("generate-feedback").addEventListener("click", async () => {
    const btn = $("generate-feedback");
    const i = Number($("question-select").value);
    const q = state.questions[i];
    const job = currentJob();
    const ans = $("answer-text").value.trim();
    if (!job || !q || ans.length < 15) {
      notify("Generate questions and write an answer (at least 15 characters) first.", "error");
      return;
    }
    const selection = state.selectionVersion;
    const stillCurrent = () => selection === state.selectionVersion
      && $("question-select").value === String(i)
      && state.questions[i] === q && $("answer-text").value.trim() === ans;
    setBusy(btn, true, "Evaluating…");
    try {
      const result = await api("/api/ai/interview/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          resume_text: state.matchContext.resume_text,
          job,
          question: q.question,
          answer: ans,
        }),
      });
      if (stillCurrent()) renderCoachFeedback(result);
    } catch (e) {
      if (stillCurrent()) notify(e.message, "error");
    } finally {
      setBusy(btn, false);
    }
  });

  $("generate-suggestions").addEventListener("click", async () => {
    const btn = $("generate-suggestions");
    const job = currentJob();
    if (!job) return;
    const selection = state.selectionVersion;
    setBusy(btn, true, "Generating suggestions…");
    try {
      const result = await api("/api/ai/resume-suggestions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({resume_text: state.matchContext.resume_text, job}),
      });
      if (selection !== state.selectionVersion) return;
      $("suggestions-content").innerHTML =
        result.suggestions.map((s, i) =>
          `<div class="ai-suggestion">` +
          `<h3>${i + 1}. ${esc(s.suggestion)}</h3>` +
          `<p><b>Resume evidence:</b> ${esc(s.existing_evidence)}</p>` +
          `<p><b>Why it helps:</b> ${esc(s.why)}</p>` +
          `</div>`
        ).join("") +
        (result.skills_not_evidenced.length
          ? `<h3>Not evidenced in the resume</h3>${bullets(result.skills_not_evidenced)}`
          : "");
    } catch (e) {
      if (selection === state.selectionVersion) notify(e.message, "error");
    } finally {
      setBusy(btn, false);
    }
  });

  load();
});
function bullets(items){return '<ul>'+(items||[]).map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>';}
