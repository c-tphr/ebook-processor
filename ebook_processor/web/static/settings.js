/* The settings window, shared by every page of the app.

   It is loaded in the head of each page, before anything is drawn, so the colour theme is right from the first
   paint. It keeps one object of settings (window.AppSettings.values), stored by the app in its data folder, and
   tells the page when one changes, whether the change was made here, in another tab, or in the reader that the
   notebook shows beside itself.

     AppSettings.ready             a promise: the stored settings have arrived
     AppSettings.values            the settings, defaults filled in
     AppSettings.set(key, value)   change one; null puts the default back
     AppSettings.onChange(fn)      fn(key, value) after every change; key "practice" carries the schedule
     AppSettings.open(tab)         show the window on a tab: general, add, questions, reader, notebook, practice, notes
     AppSettings.isOpen            whether the window is open: it then has the keys
     AppSettings.processing(...)   the options of a run, as used by the Add a book form and by the Add a book tab
     AppSettings.runDefaults()     the defaults Settings holds for a run, by option, for processing()
     AppSettings.info()            the app's /info, asked once
*/
(function () {
"use strict";

// preferences.TABLE's defaults, which a page needs before the app answers, if it does not, and when one is put back
const DEFAULTS = {
  theme: "system",
  face: "serif", size: 19, leading: 1.6, measure: "medium", read_mode: "page", read_preview: false, hq_review: "later",
  read_checks: "all",
  nb_beside: true, nb_side: "left", nb_view: "scroll", nb_split: 0.5,
  steer_about: "", steer_style: "", steer_confirm: true,
  own_passage: "section",
  keep_awake: true,
};
const QUICK_CHECKS = [["none", "None", "Questions at the end of each section only, as before."],
  ["attention", "To sustain my attention", "I want quick checks to help me sustain my attention generally."],
  ["linked", "To build toward practice", "I want quick checks to build toward practice questions explicitly."]];
const FORMS = [["open", "Open", "You recall the answer and grade yourself"], ["choice", "Multiple choice", "One of four"],
  ["truefalse", "True or false", "A statement to judge"], ["cloze", "Fill in the blank", "You type the missing words"]];
const formList = (value) => { const given = Array.isArray(value) ? value : String(value || "").split(","); const kept = FORMS.map(([k]) => k).filter((k) => given.includes(k)); return kept.length ? kept : ["open"]; };
const TABS = [["general", "General"], ["add", "Add a book"], ["questions", "Your questions"], ["reader", "Reader"], ["notebook", "Notebook"], ["practice", "Practice"], ["notes", "Notes"]];
const values = { ...DEFAULTS };
const listeners = new Set();
const channel = "BroadcastChannel" in window ? new BroadcastChannel("ebook-processor-settings") : null;

const { h: el, api } = App;

function applyTheme() {
  const root = document.documentElement;
  if (values.theme === "light" || values.theme === "dark") root.dataset.theme = values.theme; else root.removeAttribute("data-theme");
  try { localStorage.setItem("ep-theme", values.theme); } catch (e) { /* private window: the theme arrives a moment later */ }
}
try { const t = localStorage.getItem("ep-theme"); if (t === "light" || t === "dark") document.documentElement.dataset.theme = t; } catch (e) { /* as above */ }

function take(key, value) {
  if (value == null) { if (key in DEFAULTS) values[key] = DEFAULTS[key]; else delete values[key]; } else values[key] = value;
  if (key === "theme") applyTheme();
  for (const fn of listeners) fn(key, values[key]);
}
const waiting = {};                    // by key: the saves not answered yet, the value the app last kept, whether one failed
function set(key, value) {
  if (value === undefined) value = null;
  const w = waiting[key] = waiting[key] || { n: 0, kept: key in values ? values[key] : null, failed: false };
  w.n += 1;
  take(key, value);
  if (channel) channel.postMessage({ key, value });
  // keepalive: the browser finishes the save after the page is gone, so a setting changed just before a tab is closed is kept
  return api("/settings", { method: "PUT", keepalive: true, json: { [key]: value } }).then(() => { w.kept = value; return true; }, (e) => {
    w.failed = true;
    App.notice("The setting was not saved: " + e.message, { bad: true });
    return false;
  }).finally(() => {
    w.n -= 1;
    if (w.n) return;
    delete waiting[key];
    if (!w.failed) return;
    // a change the app refuses, or does not receive, is taken back and said: it is not shown as saved. It goes back
    // once no save of the key is on its way, to what the app kept: the value before the failed change may be one
    // that an earlier change, failed too, never kept.
    take(key, w.kept);
    if (channel) channel.postMessage({ key, value: w.kept });
    // a text field is not drawn again: it keeps its words and the keyboard (`unsent` keeps the words for later)
    if (dialog && dialog.open && !tab.querySelector("textarea#st-" + key)) show(current);
  });
}
// The words of a text field of the window that the app has not kept, by key: the field shows them when it is drawn
// again (another tab of the window), and they are sent again when the field is left or the window is closed.
const unsent = {};
function sendText(key, text) {
  const value = text.trim() || null;
  if (value === (values[key] || null)) { if (!waiting[key]) delete unsent[key]; return Promise.resolve(); }   // as the app keeps it, and no save on its way: nothing waits
  unsent[key] = text;
  return set(key, value).then((ok) => { if (ok && unsent[key] === text) delete unsent[key]; });
}
function tellPractice(settings) {
  for (const fn of listeners) fn("practice", settings);
}
if (channel) channel.onmessage = (e) => {
  if (e.data.practice) tellPractice(e.data.practice); else { take(e.data.key, e.data.value); delete unsent[e.data.key]; }   // words saved elsewhere since are the newer ones
  // an open window shows another tab's change, but is not drawn again over a field being typed in
  const at = document.activeElement;
  if (dialog && dialog.open && !(tab.contains(at) && at.matches("textarea, input:not([type=checkbox]):not([type=radio])"))) show(current);
};
const ready = api("/settings").then((stored) => {
  Object.assign(values, stored); applyTheme();   // the app sends only values a page can show
  return values;
}).catch(() => values);
let infoPromise = null;
const info = () => (infoPromise = infoPromise || api("/info").catch((e) => { infoPromise = null; throw e; }));
const runDefaults = () => Object.fromEntries(Object.entries(values).filter(([k]) => k.startsWith("add_")).map(([k, v]) => [k.slice(4), v]));

const EFFORT = { low: "Low", medium: "Medium", high: "High", xhigh: "Extra high", max: "Maximum" };
let serial = 0;
// `initial` holds the starting values by key; what it leaves out comes from the tool's own defaults in `inf`.
// `onchange(key, value)` is called when the user changes one. The result has the two groups of fields, `read()`
// for all the values and `set(key, value)` to change one from outside.
function processing(inf, initial, onchange) {
  const d = inf.defaults || {}, dens = inf.densities || {}, models = inf.models || [];
  // what each field shows when Settings holds nothing for it: the tool's own default, or the choice that stands for it
  const unset = { density: "medium", max_questions: d.max_questions, kind: d.kind, content: d.content, rounds: d.rounds, jobs: d.jobs,
    model: "", checker_model: "", effort: "", epubcheck: false, preview: false, forms: "open", quick_checks: "none", quick_check_forms: "open" };
  const v = { ...unset };
  for (const [k, x] of Object.entries(initial || {})) if (x != null && k in v) v[k] = x;
  // without /info the tool's own defaults are not known: a field that stands for one is not sent until it is set
  // Such a field shows it too: a first choice says that the tool's own default applies, and is what it sends (nothing).
  const unknown = new Set(Object.keys(v).filter((k) => v[k] === undefined)), unknowable = new Set(unknown);
  const name = "st-density-" + (++serial);
  const fire = (key) => { if (unknowable.has(key) && c[key].value === "") unknown.add(key); else unknown.delete(key); onchange(key, read()[key]); };
  const select = (key, options, value) => {
    const s = el("select", { onchange: () => fire(key) },
      [...(value === undefined ? [["", "The tool's own default"]] : []), ...options].map(([val, t]) => el("option", { value: val }, t)));
    s.value = String(value); if (s.selectedIndex < 0) s.selectedIndex = 0;
    return s;
  };
  const field = (label, control, hint) => el("label", { class: "st-field" }, el("span", { class: "m" }, label), control, hint ? el("small", {}, hint) : null);
  const density = el("div", { class: "st-seg", role: "radiogroup", "aria-label": "Section length" },
    ["short", "medium", "long"].map((k) => el("label", {},
      el("input", { type: "radio", name, value: k, checked: k === v.density, onchange: () => fire("density") }), k,
      el("small", {}, dens[k] ? `${Number(dens[k][0]).toLocaleString("en")}–${Number(dens[k][1]).toLocaleString("en")} words` : ""))));
  // Models come from Claude Code (what this login may use) and, when it is installed and signed in, from Codex,
  // whose values start with "codex". Without a list, the two fields are free text.
  const ofClaude = models.filter((m) => (m.provider || "claude") === "claude"), ofCodex = models.filter((m) => m.provider === "codex");
  const defaultModel = ofClaude.find((m) => m.value === "default"), named = ofClaude.filter((m) => m.value !== "default");
  const claudeDefault = defaultModel ? `Claude Code's default (${defaultModel.description})` : "Claude Code's default";
  const modelHint = el("span", {}, models.length ? "" : "A model as Claude Code names it, or a Codex model with codex: before its name. ebook-processor models lists them.");
  // `lead` options stand before the groups; `first` ones open the Claude Code group. The Codex group ends with
  // a way to name a model that is not in Codex's list (a new one, or all of them when the list could not be read).
  const OTHER = "codex:?";
  const modelSelect = (key, lead, first, value) => {
    const option = ([val, t]) => el("option", { value: val }, t);
    const claude = [...first, ...named.map((m) => [m.value, m.name])].map(option), codex = ofCodex.map((m) => option([m.value, m.name]));
    const other = option([OTHER, "Another Codex model…"]);
    let last = "";
    const s = el("select", { onchange: () => {
      if (s.value === OTHER) {
        const name = (prompt("The model's name as Codex knows it:") || "").trim().replace(/^codex:/i, "");
        if (!name) { s.value = last; return; }
        s.have("codex:" + name); s.value = "codex:" + name;
      }
      last = s.value; sync(true); fire(key);
    } }, lead.map(option),
      codex.length ? [el("optgroup", { label: "Claude Code" }, claude), el("optgroup", { label: "Codex" }, codex, other)] : claude);
    // a Codex model that the list lacks (typed here, or kept) gets an option: a select shows and sends only its options
    s.have = (val) => {
      if (!codex.length || !/^codex:.+/.test(val) || val === OTHER || [...s.options].some((o) => o.value === val)) return;
      other.before(option([val, val.slice(6)]));
    };
    s.have(String(value));
    s.value = String(value); if (s.selectedIndex < 0) s.selectedIndex = 0;
    last = s.value;
    return s;
  };
  // A run needs at least one kind of question: the last box ticked in a row stays ticked.
  const ticks = (key, label) => {
    const boxes = FORMS.map(([k, t, what]) => [k, el("input", { type: "checkbox", value: k, ...(formList(v[key]).includes(k) ? { checked: true } : {}),
      onchange: (e) => { if (!boxes.some(([, b]) => b.checked)) e.target.checked = true; fire(key); } }), t, what]);
    const row = el("div", { class: "st-ticks", role: "group", "aria-label": label },
      boxes.map(([, box, t, what]) => el("label", { title: what }, box, el("span", {}, t))));
    return { boxes, row, read: () => boxes.filter(([, b]) => b.checked).map(([k]) => k),
      set(value) { const on = formList(value); for (const [k, box] of boxes) box.checked = on.includes(k); } };
  };
  const formTicks = ticks("forms", "Practice questions"), quickCheckTicks = ticks("quick_check_forms", "Kinds of quick checks");
  const forms = formTicks.row;
  const quickCheckSaid = el("small", {});
  const quickCheckKinds = el("div", { class: "st-kinds", id: "st-quick-check-forms" }, el("span", { class: "m" }, "Kinds of quick checks"), quickCheckTicks.row,
    el("small", {}, "The kinds of the brief questions asked inside a section. They can differ from the kinds of the practice questions. A kind the app grades is answered on the spot, and the answer is still not kept."));
  const sayQuickChecks = () => {
    const chosen = quick_checks.querySelector("input:checked").value;
    quickCheckSaid.textContent = QUICK_CHECKS.find(([k]) => k === chosen)[2]
      + " Either choice adds brief questions inside a section, close to the passage they are about and never graded, and opens each checkpoint with a question that asks for reasoning where the text rewards one."
      + (chosen === "none" ? "" : " They take the kinds you tick below.") + " You can ask for fewer, or none, while you read.";
    quickCheckKinds.hidden = chosen === "none";
  };
  const quick_checks = el("div", { class: "st-seg", role: "radiogroup", "aria-label": "Quick checks" },
    QUICK_CHECKS.map(([k, t]) => el("label", {}, el("input", { type: "radio", name: name + "-e", value: k, checked: k === v.quick_checks, onchange: () => { sayQuickChecks(); fire("quick_checks"); } }), t)));
  sayQuickChecks();
  const checkerHint = el("span", {}), effortHint = el("span", {});
  const text = (key, placeholder, value) => el("input", { type: "text", placeholder, value: value || "", onchange: () => fire(key) });
  const c = {
    max_questions: select("max_questions", Array.from({ length: inf.max_questions || 8 }, (_, n) => [n + 1, String(n + 1)]), v.max_questions),
    kind: select("kind", [["auto", "Decide section by section"], ["expository", "Exposition (essays, science, history)"],
      ["narrative", "Narrative (novels, stories, memoir)"], ["technical", "Technical (textbooks, manuals)"]], v.kind),
    content: select("content", [["text", "Read tables, code and formulas"], ["figures", "Also look at the pictures (slower)"], ["prose", "Prose only"]], v.content),
    rounds: select("rounds", [[5, "Up to 5 checks"], [4, "Up to 4 checks"], [3, "Check, revise, check again (up to 3 checks)"], [2, "Up to 2 checks"],
      [1, "One check, no revision"], [0, "No check (fastest)"]], v.rounds),
    model: models.length
      ? modelSelect("model", [], [["", claudeDefault]], v.model)
      : text("model", "Claude Code's default", v.model),
    checker_model: models.length
      ? modelSelect("checker_model", [["", "Same as the model above"]], [["claude", claudeDefault]], v.checker_model)
      : text("checker_model", "Same as above", v.checker_model),
    effort: select("effort", [["", "Each tool's default"], ...Object.entries(EFFORT)], v.effort),
    jobs: select("jobs", [1, 2, 3, 4, 5, 6, 7, 8].map((n) => [n, String(n)]), v.jobs),
    epubcheck: select("epubcheck", [["", "Skip"], ["1", "Run on both books (needs Java)"]], v.epubcheck ? "1" : ""),
    preview: select("preview", [["", "None"], ["1", "A page of questions before each section"]], v.preview ? "1" : ""),
  };
  function sync(byUser) {
    if (!models.length) return;
    const pick = (value) => (value && value !== "claude" ? models.find((m) => m.value === value) : defaultModel);
    const drafting = pick(c.model.value), checking = c.checker_model.value ? pick(c.checker_model.value) : drafting;
    const about = (m) => (m ? [m.description, m.resolved && m.resolved !== m.value ? m.resolved : ""].filter(Boolean).join(" / ") : "");
    const unlisted = "Not in Codex's list. The name is passed to Codex as it is.";
    modelHint.textContent = c.model.value ? (drafting ? about(drafting) : unlisted) : "Drafts and revises the questions.";
    checkerHint.textContent = c.checker_model.value ? (pick(c.checker_model.value) ? about(checking) : unlisted) : "Checks them, in a separate session.";
    // effort is one setting for the whole run, so offer only the levels both models take
    const levels = (drafting?.efforts || []).filter((e) => e in EFFORT && (checking?.efforts || []).includes(e));
    const was = c.effort.value, keep = levels.includes(was) ? was : "";
    c.effort.replaceChildren(el("option", { value: "" }, levels.length ? "Each tool's default" : "Not adjustable for this choice"),
      ...levels.map((e) => el("option", { value: e }, EFFORT[e])));
    c.effort.value = keep; c.effort.disabled = !levels.length;
    effortHint.textContent = levels.length ? "" : "At least one chosen model has no effort setting.";
    if (byUser && keep !== was) fire("effort");
  }
  sync(false);
  function read() {
    const all = { density: density.querySelector("input:checked").value, max_questions: +c.max_questions.value, kind: c.kind.value,
      content: c.content.value, rounds: +c.rounds.value, model: c.model.value.trim(), checker_model: c.checker_model.value.trim(),
      effort: c.effort.value, jobs: +c.jobs.value, epubcheck: c.epubcheck.value === "1", preview: c.preview.value === "1",
      forms: formTicks.read(), quick_checks: quick_checks.querySelector("input:checked").value, quick_check_forms: quickCheckTicks.read() };
    for (const k of unknown) delete all[k];
    return all;
  }
  function setOne(key, value) {
    if (value == null) value = unset[key];
    if (value === undefined) unknown.add(key); else unknown.delete(key);
    if (key === "density") { const box = density.querySelector(`input[value="${value}"]`); if (box) box.checked = true; return; }
    if (key === "quick_checks") { const box = quick_checks.querySelector(`input[value="${value}"]`); if (box) box.checked = true; sayQuickChecks(); return; }
    if (key === "forms") return formTicks.set(value);
    if (key === "quick_check_forms") return quickCheckTicks.set(value);
    if (!c[key]) return;
    if (c[key].have) c[key].have(String(value));
    c[key].value = key === "epubcheck" || key === "preview" ? (value ? "1" : "") : String(value);
    if (c[key].tagName === "SELECT" && c[key].selectedIndex < 0) c[key].selectedIndex = 0;
    if (key === "model" || key === "checker_model") sync(false);
  }
  const main = el("div", { class: "st-grid" },
    el("div", { class: "st-field wide" }, el("span", { class: "m" }, "Section length"), density,
      el("small", {}, "A checkpoint follows each section. Breaks fall at natural boundaries, so lengths vary.")),
    field("Maximum questions per checkpoint", c.max_questions, "The model chooses how many, up to this: more for a long or dense section, and for one that bears on what you want from the book."),
    field("Kind of book", c.kind),
    el("div", { class: "st-field wide" }, el("span", { class: "m" }, "Practice questions"), forms,
      el("small", {}, "For each idea the model picks the kind that suits it, among those you tick. The app grades the last three itself. Recalling an answer from nothing is the strongest practice; the others are quicker.")),
    el("div", { class: "st-field wide", id: "st-quick-checks" }, el("span", { class: "m" }, "Quick checks"), quick_checks, quickCheckSaid, quickCheckKinds),
    field("Tables, code, formulas, figures", c.content, "What the model may see and ask about beyond the running text."),
    field("Independent check", c.rounds, "A question that fails its last check is left out and listed in the report."));
  const advanced = el("div", { class: "st-grid" },
    field("Model", c.model, modelHint), field("Model for checking", c.checker_model, checkerHint), field("Reasoning effort", c.effort, effortHint),
    field("Calls at the same time", c.jobs), field("EPUBCheck", c.epubcheck),
    field("Question previews in the exported book", c.preview, "For the book with visible checkpoints. The reader in this app has its own setting, on the Reader tab of Settings."));
  return { main, advanced, read, set: setOne };
}

const CSS = `
.st-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 24px var(--gut, 24px); margin-top: 26px; }
.st-grid > .wide { grid-column: 1 / -1; }
.st-field { display: block; }
.st-field > .m, .st-kinds > .m { display: block; margin-bottom: 6px; font: 12px/1.5 var(--mono); letter-spacing: 0.04em; text-transform: uppercase; }
.st-field > small, .st-kinds > small { display: block; color: var(--mute); margin-top: 6px; font-size: 13px; line-height: 1.35; }
.st-field select, .st-field input[type=text], .st-field input[type=number] { font: 15px/1.2 var(--grot); color: var(--ink); background: var(--sheet);
  border: 1px solid var(--ink); border-radius: 0; padding: 10px 11px; width: 100%; }
.st-field input[type=number] { width: 11ch; font-family: var(--mono); }
.st-field textarea, .stg textarea { display: block; width: 100%; min-height: 108px; resize: vertical; font: 15px/1.45 var(--grot); color: var(--ink);
  background: var(--sheet); border: 1px solid var(--ink); border-radius: 0; padding: 10px 11px; }
.st-ticks { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); border: 1px solid var(--ink); }
.st-ticks label { display: flex; gap: 10px; align-items: center; padding: 12px 12px 11px; cursor: pointer; border-right: 1px solid var(--ink); }
.st-ticks label:last-child { border-right: 0; }
.st-ticks input { appearance: none; -webkit-appearance: none; flex: none; width: 15px; height: 15px; margin: 0; border: 1.5px solid var(--ink); background: transparent; cursor: pointer; }
.st-ticks input:checked { background: var(--blue); border-color: var(--blue); }
.st-ticks input:focus-visible { outline: 2px solid var(--blue); outline-offset: 2px; }
.st-ticks span { font: 12px/1.3 var(--mono); letter-spacing: 0.05em; text-transform: uppercase; }
.st-kinds { margin-top: 18px; } .st-kinds[hidden] { display: none; }
@media (max-width: 760px) { .st-ticks { grid-template-columns: repeat(2, minmax(0, 1fr)); } .st-ticks label:nth-child(2) { border-right: 0; } .st-ticks label:nth-child(-n+2) { border-bottom: 1px solid var(--ink); } }
.st-count { font: 11px/1.5 var(--mono); letter-spacing: 0.04em; color: var(--mute); float: right; }
.st-seg { display: grid; grid-template-columns: repeat(3, 1fr); border: 1px solid var(--ink); }
.st-seg label { text-align: center; padding: 11px 4px 10px; cursor: pointer; border-right: 1px solid var(--ink); font: 12px/1.3 var(--mono); letter-spacing: 0.05em; text-transform: uppercase; }
.st-seg label:last-child { border-right: 0; }
.st-seg input { position: absolute; opacity: 0; pointer-events: none; }
.st-seg small { display: block; font-size: 10.5px; letter-spacing: 0; color: var(--mute); font-variant-numeric: tabular-nums; }
.st-seg label:has(input:checked) { background: var(--ink); color: var(--paper); }
.st-seg label:has(input:checked) small { color: var(--paper); opacity: 0.75; }
.st-seg label:has(input:focus-visible) { outline: 2px solid var(--blue); outline-offset: 2px; }
@media (max-width: 760px) { .st-grid { grid-template-columns: minmax(0, 1fr); } }

.stg { padding: 0; border: 1px solid var(--ink); border-radius: 0; background: var(--paper); color: var(--ink); font: 15px/1.45 var(--grot);
  width: min(920px, calc(100vw - 24px)); height: min(700px, calc(100vh - 24px)); max-width: none; max-height: none; }
.stg[open] { display: grid; grid-template-rows: auto minmax(0, 1fr); }
.stg::backdrop { background: rgba(0, 0, 0, 0.32); }
.stg > header { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 12px 12px 12px 20px; border-bottom: 1px solid var(--ink); }
.stg > header b { font: 500 20px/1.2 var(--grot); letter-spacing: -0.03em; display: flex; align-items: baseline; gap: 10px; }
.stg > header b::before { content: ""; width: 10px; height: 10px; background: var(--ink); }
.stg button { font: 12px/1 var(--mono); letter-spacing: 0.06em; text-transform: uppercase; border: 1px solid var(--ink); border-radius: 0;
  background: transparent; color: var(--ink); padding: 10px 13px; cursor: pointer; }
.stg button:hover { background: var(--ink); color: var(--paper); }
.stg button[aria-pressed=true] { background: var(--ink); color: var(--paper); }
.stg button.quiet { border-color: transparent; text-decoration: underline; text-underline-offset: 3px; padding-left: 0; padding-right: 0; }
.stg button.quiet:hover { background: transparent; color: var(--blue); }
.stg .cols { display: grid; grid-template-columns: 200px minmax(0, 1fr); min-height: 0; }
.stg nav { display: flex; flex-direction: column; border-right: 1px solid var(--ink); padding: 10px 0; overflow: auto; }
.stg nav button { text-align: left; border: 0; padding: 13px 20px; font-size: 12px; line-height: 1.2; }
.stg nav button:hover { background: transparent; color: var(--blue); }
.stg nav button[aria-selected=true], .stg nav button[aria-selected=true]:hover { background: var(--ink); color: var(--paper); }
.stg .tab { overflow: auto; padding: 22px 24px 30px; }
.stg h3 { font: 500 26px/1.1 var(--grot); letter-spacing: -0.035em; margin: 0 0 8px; }
.stg h4 { font: 12px/1.5 var(--mono); letter-spacing: 0.04em; text-transform: uppercase; font-weight: 400; margin: 30px 0 0; padding-bottom: 8px; border-bottom: 1px solid var(--ink); }
.stg .lede { margin: 0 0 18px; max-width: 62ch; }
.stg .st-row { display: grid; grid-template-columns: 190px minmax(0, 1fr); gap: 6px 18px; align-items: center; padding: 14px 0; border-top: 1px solid var(--ghost); }
.stg .st-row > .m { font: 12px/1.5 var(--mono); letter-spacing: 0.04em; text-transform: uppercase; }
.stg .st-row > small { grid-column: 2; color: var(--mute); font-size: 13px; line-height: 1.35; }
.stg .st-choice { display: inline-flex; flex-wrap: wrap; align-items: center; }
.stg .st-choice button { margin-right: -1px; }
.stg .st-choice .n { font: 12px/1 var(--mono); letter-spacing: 0.04em; margin-left: 14px; }
.stg .st-kv { display: flex; align-items: baseline; font: 12px/1.9 var(--mono); letter-spacing: 0.04em; text-transform: uppercase; }
.stg .st-kv > i { flex: 1; min-width: 16px; border-bottom: 1px dotted var(--mute); margin: 0 8px; transform: translateY(-4px); }
.stg .st-kv > b { font-weight: 400; text-align: right; overflow-wrap: anywhere; text-transform: none; }
.stg .st-grid { margin-top: 18px; }
.stg .err { border: 1px solid var(--ink); border-left-width: 8px; padding: 10px 14px; }
.stg .st-said { margin: 12px 0 0; max-width: 62ch; }
.stg .st-said:empty { display: none; }
.stg .st-said textarea { margin-top: 10px; min-height: 220px; font: 12px/1.45 var(--mono); }
@media (max-width: 640px) {
  .stg .cols { grid-template-columns: minmax(0, 1fr); grid-template-rows: auto minmax(0, 1fr); }
  .stg nav { flex-direction: row; border-right: 0; border-bottom: 1px solid var(--ink); padding: 0; }
  .stg nav button { white-space: nowrap; padding: 13px 14px; }
  .stg .st-row { grid-template-columns: minmax(0, 1fr); } .stg .st-row > small { grid-column: 1; }
}
`;
document.head.append(el("style", {}, CSS));

let dialog = null, nav = null, tab = null, current = "general";
const row = (label, control, hint) => el("div", { class: "st-row" }, el("span", { class: "m" }, label), control, hint ? el("small", {}, hint) : null);
function choice(key, options) {
  const box = el("span", { class: "st-choice", role: "group" });
  const draw = () => box.replaceChildren(...options.map(([v, t]) => el("button", { type: "button", "aria-pressed": String(values[key] === v), onclick: () => { set(key, v); draw(); } }, t)));
  draw();
  return box;
}
const kv = (key, value) => el("div", { class: "st-kv" }, el("span", {}, key), el("i"), el("b", {}, value));

// The exact version: the tool's, and the commit of the checkout it is installed from, with its branch
const version = (i) => (i.version || "unknown") + (i.checkout ? `, commit ${i.checkout.commit} on ${i.checkout.branch || "no branch"}`
  + (i.checkout.changed ? ", with changed files" : "") : "");

// The log of the last ten minutes, on the clipboard. `ClipboardItem` is given the text still to come: Safari
// allows the clipboard only in the click itself, not after a request. Without a clipboard (another computer's name
// over plain http), the text is put in a box, selected, for the person to copy.
function logCopy() {
  const said = el("p", { class: "st-said", role: "status" });
  const press = async () => {
    said.replaceChildren("Copying ...");
    const text = api("/log").then((r) => r.text);
    text.catch(() => {});
    try {
      try {
        await navigator.clipboard.write([new ClipboardItem({ "text/plain": text.then((t) => new Blob([t], { type: "text/plain" })) })]);
      } catch (e) {
        if (e && e.status) throw e;
        await navigator.clipboard.writeText(await text);
      }
      said.replaceChildren("Copied: the log of the last 10 minutes is on the clipboard. Paste it into your message.");
    } catch (e) {
      if (e && e.status) { said.replaceChildren("The log could not be copied: " + e.message); return; }
      let got;
      try { got = await text; } catch (failed) { said.replaceChildren("The log could not be copied: " + failed.message); return; }
      const box = el("textarea", { readonly: true, rows: 10, "aria-label": "The log of the last 10 minutes", value: got });
      said.replaceChildren("This browser does not let the app use the clipboard here. The log is in the box below, selected: copy it with Ctrl+C (Cmd+C on a Mac).", box);
      box.focus();
      box.select();
    }
  };
  return [el("p", { class: "lede", style: "margin-top:14px" }, "The app keeps a small log of what it does: its version, each request of its pages with its answer and how long it took, the steps of each run and each call of a model with how long it took, and the errors. "
      + "It holds no text of your books, notes, highlights, questions or answers, nothing you wrote about yourself or what you want from a book, and nothing sent to a model or received from one. "
      + "When something goes wrong, copy it and paste it into your message to whoever helps you."),
    el("button", { type: "button", onclick: press }, "Copy the log of the last 10 minutes"), said];
}

const DRAW = {
  async general() {
    const about = el("div", {});
    info().then((i) => about.replaceChildren(kv("Version", version(i)), kv("Books are kept in", i.data || "unknown"),
      kv("Claude Code", i.claude && i.claude.ok ? i.claude.version.replace(/\s*\(.*/, "") + " / ready" : "not ready"),
      kv("Codex", !i.codex || !i.codex.installed ? "not installed" : !i.codex.ok ? "not signed in"
        : i.codex.version.replace(/^codex-cli\s*/, "") + " / ready" + (i.codex.models_note ? " / its models could not be listed" : ""))), () => {});
    return [el("h3", {}, "General"),
      row("Colours", choice("theme", [["system", "As the system"], ["light", "Light"], ["dark", "Dark"]]), "For every page of the app."),
      row("Keep the computer awake while books are processed", choice("keep_awake", [[true, "On"], [false, "Off"]]),
        "While a book is being processed the computer does not go to sleep, on battery too, so that a batch started in the evening is done by morning. The screen may still turn off."),
      el("h4", {}, "About"), about,
      el("h4", {}, "When something goes wrong"), ...logCopy()];
  },
  async add() {
    const inf = await info();
    const form = processing(inf, runDefaults(), (key, value) => set("add_" + key, Array.isArray(value) ? value.join(",") : value));
    return [el("h3", {}, "Add a book"),
      el("p", { class: "lede" }, "What the Add a book form starts with. Each can still be changed there for one book. Books already processed are not affected."),
      form.main, el("h4", {}, "Advanced"), form.advanced,
      el("p", { style: "margin:22px 0 0;max-width:62ch" }, "What the models are told about you and how you like questions is on its own tab: ",
        el("button", { type: "button", class: "quiet", onclick: () => show("questions") }, "Your questions"), "."),
      el("div", { style: "margin-top:26px" }, el("button", { type: "button", class: "quiet", onclick: () => {
        for (const k of Object.keys(form.read())) if (values["add_" + k] != null) set("add_" + k, null);
        show("add");
      } }, "Put back the tool's own defaults"))];
  },
  async questions() {
    const inf = await info().catch(() => ({}));
    const limit = (inf.limits || {}).text || 2000;
    const box = (key, label, placeholder, hint) => {
      const count = el("span", { class: "st-count" }), mark = el("span", { class: "st-count", style: "margin-left:12px" });
      const said = () => { mark.textContent = key in unsent ? "Not saved" : ""; };   // after the notice has gone too
      const area = el("textarea", { maxlength: limit, placeholder, "aria-label": label, id: "st-" + key });
      area.value = key in unsent ? unsent[key] : values[key] || "";
      const tell = () => { count.textContent = area.value.length ? `${area.value.length.toLocaleString("en")} / ${limit.toLocaleString("en")}` : ""; };
      area.addEventListener("input", tell);
      area.addEventListener("blur", () => sendText(key, area.value).then(said));   // not on change: words not kept are sent again unchanged
      tell(); said();
      return el("div", { class: "st-field", style: "margin-top:22px" }, el("span", { class: "m" }, label, mark, count), area, el("small", {}, hint));
    };
    return [el("h3", {}, "Your questions"),
      el("p", { class: "lede" }, "What the models should know about you when they write questions: for a book you add, and for a question you ask for on a highlight. Each book also has a box of its own, for why you read that book. Whatever you write, every answer still comes from the book."),
      box("steer_about", "About me and what I am working on",
        "I run a small software company and am working out how to price a new product. I care about decisions I can act on, less about history.",
        "Used to choose which ideas of a section are asked about, and which sections deserve more questions. It can be left out for one book on the Add a book page. It is sent to the model with each request that writes questions."),
      box("steer_style", "How I like questions",
        "Ask why and when to use something rather than what it is called. Keep answers to one or two sentences. I do want the names of people and the years.",
        "Applies to every book. It can shift the balance among the kinds of question you have ticked on the Add a book tab; it cannot add a kind."),
      el("h4", {}, "A question you add yourself"),
      row("Its passage", choice("own_passage", [["section", "The whole section"], ["pick", "I pick the paragraphs"], ["model_review", "The model picks, I confirm"], ["model", "The model picks"]]),
        "On a book's page you can write a question of your own for a section. Its passage is what is shown with the card under \u201cFrom the book\u201d. The whole section is always right but long. Picking is precise. The model can pick for you in one short call, with or without showing you its choice first. A question written on a highlight has the highlight as its passage."),
      el("h4", {}, "Before a run"),
      row("Show me how my wishes were read", choice("steer_confirm", [[true, "On"], [false, "Off"]]),
        "On: before a book or a trial chapter is processed, the model states in its own words what it will favour and how it will write, with a look at the book's chapters. You correct it, answer its questions if it has any, and confirm. One short call. Off: your words go to the question writers as they are.")];
  },
  async reader() {
    const n = el("span", { class: "n" });
    const size = (d) => { set("size", Math.max(14, Math.min(30, values.size + d))); n.textContent = values.size + " px"; };
    n.textContent = values.size + " px";
    return [el("h3", {}, "Reader"),
      el("p", { class: "lede" }, "How a book's text is set, in the reader and in the reader beside the notebook."),
      row("Typeface", choice("face", [["serif", "Serif"], ["sans", "Grotesk"]])),
      row("Size", el("span", { class: "st-choice" }, el("button", { type: "button", onclick: () => size(-1) }, "Smaller"), el("button", { type: "button", onclick: () => size(1) }, "Larger"), n)),
      row("Line spacing", choice("leading", [[1.4, "Tight"], [1.6, "Normal"], [1.8, "Open"]])),
      row("Column width", choice("measure", [["narrow", "Narrow"], ["medium", "Medium"], ["wide", "Wide"]])),
      row("A new book opens in", choice("read_mode", [["page", "Pages"], ["scroll", "Scroll"], ["rsvp", "RSVP"]]), "A book you have started opens in the view you left it in."),
      row("Preview questions", choice("read_preview", [[false, "Off"], [true, "On"]]), "A section begins with the questions of its checkpoint that you have not answered yet, to read with them in mind. RSVP pauses there to show them. Answers to previewed questions are marked as such in the notebook."),
      row("Quick checks", choice("read_checks", [["all", "All"], ["fewer", "Fewer"], ["off", "None"]]), "For a book prepared with quick checks: the brief questions asked inside a section. Fewer asks every second one. None leaves the questions at the end of each section only. You can also change this on any such question while you read."),
      row("After asking for a question on a highlight", choice("hq_review", [["later", "Review later"], ["wait", "Wait for it"], ["toast", "Tell me quietly"], ["auto", "Accept it"]]),
        "Review later: you read on, and the proposal waits in the notebook. Wait for it: a panel opens and shows the proposal when it is written. Tell me quietly: a small notice appears when it is ready; press it to review, or leave it for the notebook. Accept it: the question is checked and accepted without asking you, and asked at the end of the section; one that fails its check waits in the notebook."),
      el("h4", {}, "Keys"),
      el("p", { style: "margin:12px 0 0;max-width:62ch" }, "← → turn pages or step sentences. Space plays RSVP. 1 2 3 change the view. c opens the contents, / searches. With text selected, h highlights it, n adds a note, q asks for a question about it and i starts an idea note from it; with nothing selected, n notes the paragraph under the pointer."),
      el("p", { style: "margin:8px 0 0;max-width:62ch" }, "At a checkpoint: Ctrl + Enter reveals the answer; c or 2 grades it correct, x or 1 incorrect; Enter goes on. In Practice: 1 or x is Forgot, 2 or c is Remembered, u takes the last answer back.")];
  },
  async notebook() {
    return [el("h3", {}, "Notebook"),
      el("p", { class: "lede" }, "Open on a note, a highlight, a section or a checkpoint answer shows its place in the book. Looking a passage up beside the notebook does not move your place in the book."),
      row("Open a passage", choice("nb_beside", [[true, "Beside the notebook"], [false, "In the full reader"]]), "Beside needs a wide window. In a narrow one the full reader opens."),
      row("Reader on the", choice("nb_side", [["left", "Left"], ["right", "Right"]])),
      row("Reader shows", choice("nb_view", [["scroll", "Scroll"], ["page", "Pages"]]), "Typeface, size and spacing are those of the Reader tab.")];
  },
  async notes() {
    const state = await api("/vault/folder");
    const field = el("input", { type: "text", id: "st-notes-folder", "aria-label": "Notes folder", value: state.folder, spellcheck: "false", autocomplete: "off" });
    const error = el("p", { class: "err", hidden: true, role: "alert" });
    const use = async (value) => {     // saved before it is shown: a folder the app cannot use is refused, and why is said here
      error.hidden = true;
      try { await api("/settings", { method: "PUT", json: { notes_folder: value } }); }
      catch (e) { error.textContent = e.message; error.hidden = false; return; }
      take("notes_folder", value);
      if (channel) channel.postMessage({ key: "notes_folder", value });
      show("notes");
    };
    field.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); use(field.value.trim() || null); } });
    return [el("h3", {}, "Notes"),
      el("p", { class: "lede" }, "Your notes are Markdown files in one folder on this computer. The files are yours: the folder can be opened in Obsidian as a vault, synchronised or backed up like any other. The app reads a file again when another program changes it."),
      el("div", { class: "st-field" }, el("span", { class: "m" }, "The notes folder"), field,
        el("small", {}, state.exists ? "This folder is in use." : "This folder does not exist yet. It is made the first time you open Notes.",
          state.chosen ? "" : " It is the one the app chooses by itself: ebook-processor-notes, beside the folder that holds your books.")),
      error,
      el("div", { style: "margin-top:14px;display:flex;gap:12px;flex-wrap:wrap;align-items:center" },
        el("button", { type: "button", onclick: () => use(field.value.trim() || null) }, "Use this folder"),
        state.chosen ? el("button", { type: "button", class: "quiet", onclick: () => use(null) }, "Go back to " + state.default) : null),
      el("p", { style: "margin:18px 0 0;max-width:62ch" }, "Pointing the app at another folder does not move or copy anything. Notes stay where they are; the app shows what is in the folder you name, and writes each book's file there again. To move your notes, move the folder yourself while the app is closed, then name its new place here."),
      el("h4", {}, "Quick note"),
      el("p", { style: "margin:12px 0 0;max-width:62ch" }, "Ctrl + . (Cmd + . on a Mac) opens the Quick note box on every page, also while you are typing somewhere else. In the reader the note remembers its place in the book.")];
  },
  async practice() {
    let s = await api("/practice/settings");
    const store = async (key, value) => {
      try { s = await api("/practice/settings", { method: "PUT", json: { ...s, [key]: value } }); } catch (e) { App.notice(e.message, { bad: true }); return show("practice"); }
      tellPractice(s); if (channel) channel.postMessage({ practice: s });
    };
    const number = (key, label, hint, step) => el("label", { class: "st-field" }, el("span", { class: "m" }, label),
      el("input", { type: "number", step, value: s[key] ?? "", placeholder: "none", onchange: (e) => {
        const v = e.target.value.trim();
        store(key, v === "" ? null : key === "new_per_day" ? parseInt(v, 10) : parseFloat(v));
      } }), el("small", {}, hint));
    const toggle = (key, label, hint) => {
      const box = el("span", { class: "st-choice", role: "group" });
      const draw = () => box.replaceChildren(...[[true, "On"], [false, "Off"]].map(([v, t]) => el("button", { type: "button", "aria-pressed": String(s[key] === v), onclick: async () => { await store(key, v); draw(); } }, t)));
      draw();
      return el("div", { class: "st-field" }, el("span", { class: "m" }, label), box, el("small", {}, hint));
    };
    return [el("h3", {}, "Practice"),
      el("p", { class: "lede" }, "Each Remembered multiplies a card's interval; each Forgot shortens it and brings the card back later in the session. Forgetting it again there drops it to one day. A question becomes a card when you meet it at its checkpoint, and joins the schedule the first time you remember it."),
      el("div", { class: "st-grid" },
        number("remember_multiplier", "Remembered multiplies by", "Higher spaces cards out faster.", "0.1"),
        number("forget_multiplier", "Forgot multiplies by", "0.5 halves the interval; 0 starts the card over.", "0.05"),
        number("first_interval", "Starting interval, days", "What a card begins with when it joins the schedule.", "1"),
        number("max_interval", "Longest interval, days", "Empty for no longest interval.", "1"),
        number("new_per_day", "New cards per day", "Questions you missed or skipped at a checkpoint. Empty for no limit.", "1"),
        toggle("same_day_first_review", "First review the same day", "A card is due again on the day it is learned. Off: the day after."),
        toggle("fuzz", "Vary due dates slightly", "Keeps cards learned together from always coming back together."),
        toggle("notice", "Show what each answer did", "After each answer a notice says when the card comes back, with Undo."))];
  },
};

// Closed with the mouse, the window can be left holding the keyboard on its own Close button, where no key
// reaches the page. (Opened from the keyboard, the browser hands the keyboard back to the button that opened it.)
function release() { if (dialog.contains(document.activeElement)) document.activeElement.blur(); }
function shut() { dialog.close(); release(); }
function build() {
  if (dialog) return;
  nav = el("nav", { role: "tablist", "aria-label": "Settings", "aria-orientation": "vertical" },
    TABS.map(([k, t]) => el("button", { type: "button", role: "tab", id: "stg-tab-" + k, onclick: () => show(k) }, t)));
  tab = el("div", { class: "tab", role: "tabpanel", tabindex: "-1" });
  dialog = el("dialog", { class: "stg", "aria-label": "Settings" },
    el("header", {}, el("b", {}, "Settings"), el("button", { type: "button", onclick: shut }, "Close")),
    el("div", { class: "cols" }, nav, tab));
  dialog.addEventListener("click", (e) => { if (e.target === dialog) shut(); });   // a click on the dimmed page
  dialog.addEventListener("close", release);   // closed with Escape
  dialog.addEventListener("close", () => { for (const key of Object.keys(unsent)) sendText(key, unsent[key]); });
  nav.addEventListener("keydown", (e) => {
    const step = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
    if (!step) return;
    e.preventDefault();
    const i = TABS.findIndex(([k]) => k === current);
    show(TABS[(i + step + TABS.length) % TABS.length][0], true);
  });
  document.body.append(dialog);
}
async function show(name, focus) {
  current = TABS.some(([k]) => k === name) ? name : "general";
  // the buttons stay: a tab chosen with Enter or Space keeps the keyboard
  for (const b of nav.children) { const on = b.id === "stg-tab-" + current; b.setAttribute("aria-selected", String(on)); b.tabIndex = on ? 0 : -1; }
  if (focus) nav.querySelector("[aria-selected=true]").focus();
  tab.setAttribute("aria-labelledby", "stg-tab-" + current);
  const mine = current;
  let body;
  try { body = await DRAW[current](); } catch (e) { body = [el("h3", {}, TABS.find(([k]) => k === mine)[1]), el("p", { class: "err" }, e.message)]; }
  if (mine !== current) return;         // another tab was chosen while this one loaded
  // the settings file could not be read: it was copied aside before anything was written over it
  const kept = (values.unreadable || []).map((k) => el("p", { class: "err stg-kept" },
    `The settings file could not be read. A copy of it is kept as ${k.copy} in the library's folder.`));
  tab.replaceChildren(...kept, ...body); tab.scrollTop = 0;
}
async function open(name) {
  await ready;
  build();
  if (!dialog.open) dialog.showModal();
  await show(name);
}

window.AppSettings = { values, ready, set, open, processing, runDefaults, info,
  onChange(fn) { listeners.add(fn); return () => listeners.delete(fn); },
  get isOpen() { return !!(dialog && dialog.open); } };
})();
