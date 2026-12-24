"use strict";

// Only select among the runs produced by Python. No packing or answering in the browser.
const byId = id => document.getElementById(id);
const data = JSON.parse(byId("report-data").textContent);
const slider = byId("budget");
const scenarios = {Q1: "Exception", Q2: "Shared note", Q3: "Oversized group"};
const statusLabels = {match: "Matches expected", mismatch: "Different answer", missing: "Missing evidence"};
const icons = {
  plain: "M4 5h16M4 10h12M4 15h16M4 20h8",
  grouped: "M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5",
  match: "M5 12l4 4L19 6",
  mismatch: "M6 6l12 12M6 18L18 6",
  missing: "M5 12h14",
};
let selected = 0;

function icon(name) {
  return `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${icons[name]}"/></svg>`;
}

function escapeHTML(text) {
  return text.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
}

function words(n) {
  return n === 1 ? "1 word" : `${n} words`;
}

function paragraph(id, showRefs) {
  const p = data.paragraphs[id];
  const refs = showRefs ? p.refs.map(ref => `<sup>[${escapeHTML(ref)}]</sup>`).join("") : "";
  return `<div class="paragraph">
    <span class="pid">${escapeHTML(id)}</span>
    <p>${escapeHTML(p.text)}${refs}</p>
    <span class="count">${words(p.words)}</span>
  </div>`;
}

function note(ref, owners) {
  const n = data.notes[ref];
  const shared = owners.length > 1 ? `<small>Shared by ${owners.join(" + ")}</small>` : "";
  return `<div class="note">
    <div class="note-label"><b>[${escapeHTML(ref)}]</b>${shared}<span class="count">${words(n.words)}</span></div>
    <p>${escapeHTML(n.text)}</p>
  </div>`;
}

function context(accepted, grouped) {
  if (!accepted.length) return '<p class="empty">No paragraphs fit this budget.</p>';
  return accepted.map(step => {
    const notes = step.notes.map(ref => {
      const owners = accepted.filter(s => data.paragraphs[s.id].refs.includes(ref));
      return note(ref, owners.map(s => s.id));
    }).join("");
    return `<div class="evidence">${paragraph(step.id, grouped)}${notes}</div>`;
  }).join("");
}

function skips(steps) {
  return steps.filter(s => s.reason).map(s => {
    const group = [s.id, ...s.notes.map(ref => `[${escapeHTML(ref)}]`)].join(" + ");
    return `<li><span>Skipped <b>${group}</b></span><span>${escapeHTML(s.reason)}</span></li>`;
  }).join("");
}

function meter(accepted, budget) {
  const segment = (block, label, type) =>
    `<span class="${type}" style="width:${100 * block.words / budget}%" title="${label} · ${words(block.words)}"></span>`;
  return accepted.map(s =>
    segment(data.paragraphs[s.id], s.id, "body-segment") +
    s.notes.map(ref => segment(data.notes[ref], ref, "note-segment")).join("")
  ).join("");
}

function panel(question, mode, budget) {
  const runs = question[mode];
  const run = runs[Math.min(budget, runs.length - 1)];
  const accepted = run.steps.filter(step => !step.reason);
  const grouped = mode === "grouped";
  const title = grouped ? "With footnotes" : "Paragraphs only";
  const skipped = skips(run.steps);
  return `<section class="panel ${mode}" aria-label="${title}">
    <div class="panel-head">
      <h2>${icon(mode)}${title}</h2>
      <span class="usage"><strong>${run.used}</strong> / ${words(budget)}</span>
    </div>
    <div class="meter" aria-hidden="true">${meter(accepted, budget)}</div>
    <div class="answer">
      <div><span>Scripted answer</span><h3>${escapeHTML(run.answer)}</h3></div>
      <span class="grade ${run.status}">${icon(run.status)}${statusLabels[run.status]}</span>
    </div>
    <div class="context">
      <h4>Packed context</h4>
      ${context(accepted, grouped)}
    </div>
    ${skipped ? `<ul class="skips">${skipped}</ul>` : ""}
  </section>`;
}

function render() {
  const q = data.questions[selected];
  const budget = slider.valueAsNumber;
  Array.from(byId("scenarios").children).forEach((button, i) => {
    button.setAttribute("aria-pressed", String(i === selected));
  });
  byId("question").textContent = q.question;
  byId("expected").textContent = q.expected_answer;
  byId("ranking").innerHTML = q.ranking.map(id => `<b>${id}</b>`).join(" → ");
  byId("value").textContent = budget;
  byId("less").disabled = budget === 0;
  byId("more").disabled = budget === Number(slider.max);
  byId("restore").disabled = budget === data.default;
  slider.style.setProperty("--fill", `${100 * budget / Number(slider.max)}%`);
  slider.setAttribute("aria-valuetext", words(budget));
  byId("comparison").innerHTML = panel(q, "plain", budget) + panel(q, "grouped", budget);
}

data.questions.forEach((q, index) => {
  const button = document.createElement("button");
  button.innerHTML = `<span>0${index + 1}</span> ${scenarios[q.id]}`;
  button.onclick = () => { selected = index; render(); };
  byId("scenarios").append(button);
});

byId("source").innerHTML = Object.keys(data.paragraphs).map(id => paragraph(id, true)).join("") +
  "<h3>Footnotes</h3>" + Object.keys(data.notes).map(ref => note(ref, [])).join("");
byId("manual-button").onclick = () => byId("manual").showModal();
slider.max = Math.max(data.default, data.budget, ...data.questions.map(q => q.grouped.length - 1));
slider.value = data.budget;
slider.oninput = render;
byId("less").onclick = () => { slider.stepDown(); render(); };
byId("more").onclick = () => { slider.stepUp(); render(); };
byId("restore").onclick = () => { slider.value = data.default; render(); };
render();
