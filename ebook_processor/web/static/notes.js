/* Notes: what the app's pages share for the notes folder.

   Loaded by the main page and by the reader, after settings.js.

     Notes.install({ where, button }) Ctrl/Cmd + . and a button open the Quick note box on this page; `where` is
                                     the place in a book the note remembers, or a function giving it
     Notes.mount(element, options)   one note: its title, properties, text (the editor), sources and back-links
     Notes.open                      set by the page: how it opens a note, given its id
     Notes.onChange(fn)              fn is called after a note is made, saved or removed
     Notes.cite(job, block)          the link that cites a highlight or a note of a book: [[Book#^id]]
     Notes.toast(text, label, act)   a quiet notice at the edge of the window
     Notes.KINDS                     the names of the kinds of note
     Notes.isSource(kind)            whether a kind is a book's or an article's file

   A note is saved a moment after the last key, when the note is left, and with Ctrl/Cmd + S. Every save carries
   the stamp the note was loaded with; when the file was changed in another program meanwhile, the app does not
   write over it, and asks which version to keep. Text that a save could not write stays in the browser, and the
   note offers it when it is opened again.
*/
(function () {
"use strict";

const KINDS = { idea: "Idea note", index: "Index note", quick: "Quick note", "project-note": "Project note", project: "Project", book: "Book", article: "Article" };
// A book's or an article's file: what was read, kept by the app. Everything else is a note of the reader's.
const isSource = (kind) => kind === "book" || kind === "article";
// A plain click on a link that the page follows itself; with a modifier key, or the middle button, the browser
// follows its address (a new tab).
const plain = (e) => { if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button > 0) return false; e.preventDefault(); return true; };
const HIDDEN = ["id", "kind", "created", "tags", "sources"];   // properties that have a place of their own on the page
const KEPT = "ep-unsaved-note:";   // + a note's id, or "new": { body, title, props: { set, gone } } that a save could not write
const hiddenFor = (kind) => [...HIDDEN, ...(kind === "project" ? ["status"] : kind === "project-note" ? ["project"] : [])];   // so have a project's state and a project note's project

// A project is a note whose text has a section "Gathered" (links to what was collected for it) and a section
// "Outline" (a nested list of notes, passages and lines of the person's own). Both are found by their headings
// in the text of the editor, and a change made on the page rewrites that text, so it is saved like typing.
function sectionOf(lines, heading) {
  let fence = "";
  const head = (line) => { const m = /^ {0,3}(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$/.exec(line); return m ? { level: m[1].length, text: m[2].trim().toLowerCase() } : null; };
  const real = lines.map((line) => { const f = /^ {0,3}(```|~~~)/.exec(line); if (fence) { if (f && f[1] === fence) fence = ""; return false; } if (f) { fence = f[1]; return false; } return true; });
  for (let n = 0; n < lines.length; n++) {
    const h = real[n] ? head(lines[n]) : null;
    if (!h || h.text !== heading.toLowerCase()) continue;
    let end = lines.length;
    for (let m = n + 1; m < lines.length; m++) { const other = real[m] ? head(lines[m]) : null; if (other && other.level <= h.level) { end = m; break; } }
    return { start: n + 1, end };
  }
  return null;
}
function outlineOf(text) {              // the entries of the outline, in order: { depth, text }
  const lines = text.split("\n"), part = sectionOf(lines, "Outline"), items = [], stack = [];
  if (!part) return items;
  for (const line of lines.slice(part.start, part.end)) {
    if (!line.trim()) continue;
    const m = /^([ \t]*)(?:[-*+]|\d+[.)])[ \t]+(.*)$/.exec(line);
    if (!m) { if (items.length) items[items.length - 1].text += " " + line.trim(); else items.push({ depth: 0, text: line.trim() }); continue; }
    const indent = m[1].replace(/\t/g, "    ").length;
    while (stack.length && indent < stack[stack.length - 1]) stack.pop();
    if (!stack.length || indent > stack[stack.length - 1]) stack.push(indent);
    items.push({ depth: stack.length - 1, text: m[2].trim() });
  }
  return items;
}
function withOutline(text, items) {
  let depth = 0;
  const made = items.map((i) => { depth = Math.max(0, Math.min(i.depth, depth + 1)); const line = "  ".repeat(depth) + "- " + i.text; return line; });
  const lines = text.split("\n"), part = sectionOf(lines, "Outline");
  if (!part) return text.replace(/\n*$/, "") + (text.trim() ? "\n\n" : "") + "## Outline\n\n" + made.join("\n") + "\n";
  lines.splice(part.start, part.end - part.start, "", ...made, ...(part.end < lines.length ? [""] : []));
  return lines.join("\n").replace(/\n*$/, "\n");
}
// A [[link]] as LINK_RE of notetext.py reads it: the note, then #heading or #^block, then |the words shown.
const LINK = /!?\[\[([^\[\]|#\n]*)(#[^\[\]|\n]*)?(?:\|([^\[\]\n]*))?\]\]/g;
const linkWords = (to, part, shown) => (shown || to).trim() + (part && !shown && part.startsWith("#^") ? " ¶" : "");
function gatheredOf(text) {             // the links under "Gathered", as written, and what each leads to
  const lines = text.split("\n"), part = sectionOf(lines, "Gathered");
  return part ? [...lines.slice(part.start, part.end).join("\n").matchAll(LINK)].map((m) => ({ raw: m[0].replace(/^!/, ""),
    shown: linkWords(m[1], m[2], m[3]), target: m[1], anchor: (m[2] || "").slice(1) })) : [];
}
const blockEnd = (items, n) => { let m = n + 1; while (m < items.length && items[m].depth > items[n].depth) m++; return m; };
const asWords = (text) => text.replace(LINK, (_m, to, part, shown) => linkWords(to, part, shown));

const { h: el, api: call } = App;
const query = (values) => new URLSearchParams(Object.entries(values).filter(([, v]) => v != null && v !== "")).toString();
const day = (iso) => (iso ? new Date(iso).toLocaleDateString("en", { year: "numeric", month: "short", day: "numeric" }) : "");

const CSS = `
dialog.nt-capture { width: min(560px, calc(100vw - 24px)); padding: 0; border: 1px solid var(--ink); border-radius: 0; background: var(--paper); color: var(--ink); }
dialog.nt-capture::backdrop, dialog.nt-near::backdrop { background: color-mix(in srgb, var(--ink) 45%, transparent); }
.nt-capture header { display: flex; justify-content: space-between; align-items: center; padding: 10px 10px 10px 16px; border-bottom: 1px solid var(--ink); }
.nt-capture header b, .nt-near header b { font: 500 18px/1.2 var(--grot); letter-spacing: -0.02em; }
.nt-capture .in { padding: 14px 16px 16px; }
.nt-capture textarea { display: block; width: 100%; min-height: 130px; font: 17px/1.5 Georgia, "Iowan Old Style", serif; color: var(--ink); background: var(--sheet); border: 1px solid var(--ink); border-radius: 0; padding: 10px 12px; resize: vertical; }
.nt-capture .acts { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; margin-top: 12px; }
.nt-capture small, .nt small { color: var(--mute); font-size: 13px; line-height: 1.35; }
.nt-capture button, .nt button, .nt-near header button { font: 12px/1 var(--mono); letter-spacing: 0.06em; text-transform: uppercase; border: 1px solid var(--ink); border-radius: 0; background: transparent; color: var(--ink); padding: 10px 13px; cursor: pointer; }
.nt-capture button:hover, .nt button:hover { background: var(--ink); color: var(--paper); }
.nt-capture button.primary, .nt button.primary { background: var(--ink); color: var(--paper); }
.nt-capture button.primary:hover, .nt button.primary:hover { background: var(--blue); border-color: var(--blue); color: var(--on-blue); }
.nt button.quiet { border-color: transparent; text-decoration: underline; text-underline-offset: 3px; padding-left: 0; padding-right: 0; }
.nt button.quiet:hover { background: transparent; color: var(--blue); }
.nt button:disabled, .nt-capture button:disabled { opacity: 0.45; cursor: not-allowed; }
.nt kbd { font: 11px/1 var(--mono); border: 1px solid currentColor; padding: 2px 4px; margin-left: 6px; opacity: 0.7; }
dialog.nt-near { width: min(1000px, calc(100vw - 24px)); padding: 0; border: 1px solid var(--ink); border-radius: 0; background: var(--paper); color: var(--ink); }
.nt-near header { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 10px 10px 10px 16px; border-bottom: 1px solid var(--ink); }
.nt-near svg { display: block; width: 100%; height: auto; max-height: calc(100vh - 190px); }
.nt-near line { stroke: var(--ghost); stroke-width: 1; } .nt-near line.near { stroke: var(--mute); }
.nt-near .pt circle, .nt-near .pt rect { fill: var(--ink); } .nt-near .pt.s0 circle, .nt-near .pt.s0 rect { fill: var(--blue); }
.nt-near .pt.k-book rect { fill: var(--paper); stroke: var(--ink); stroke-width: 1.5; } .nt-near .pt.k-index circle { fill: var(--paper); stroke: var(--ink); stroke-width: 2; }
.nt-near .pt text { font: 13px/1 var(--grot); fill: var(--ink); } .nt-near .pt.s2 text { fill: var(--mute); font-size: 12px; } .nt-near .pt.s0 text { font-weight: 600; font-size: 14px; }
.nt-near .pt { cursor: pointer; text-decoration: none; } .nt-near .pt:hover text, .nt-near .pt:focus text { fill: var(--blue); }
.nt-near p { margin: 0; padding: 10px 16px 14px; color: var(--mute); font-size: 14px; border-top: 1px solid var(--ghost); }
.nt-err { border: 1px solid var(--ink); border-left-width: 8px; padding: 9px 13px; margin: 12px 0 0; font-size: 15px; }
.nt .nt-head { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; padding: 14px 0 10px; }
.nt .nt-head .row { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.nt .nt-status { font: 12px/1.5 var(--mono); letter-spacing: 0.04em; text-transform: uppercase; color: var(--mute); }
.nt input.nt-title { display: block; width: 100%; font: 500 clamp(26px, 3.6vw, 40px)/1.15 var(--grot); letter-spacing: -0.035em; color: var(--ink); background: transparent; border: 0; border-bottom: 1px solid var(--ghost); border-radius: 0; padding: 4px 0 8px; }
.nt input.nt-title:focus { outline: 0; border-bottom-color: var(--ink); }
.nt.compact input.nt-title { font-size: 24px; letter-spacing: -0.025em; }   /* a narrow column: the whole title in view */
.nt input.nt-title::placeholder { color: var(--mute); }
.nt .nt-meta { display: flex; align-items: center; gap: 8px 14px; flex-wrap: wrap; margin: 12px 0 0; font: 12px/1.5 var(--mono); letter-spacing: 0.04em; text-transform: uppercase; }
.nt .nt-meta .lab { display: inline-block; font: 11px/1 var(--mono); letter-spacing: 0.05em; padding: 4px 6px; border: 1px solid var(--ink); white-space: nowrap; }
.nt .nt-meta .lab.blue { background: var(--blue); border-color: var(--blue); color: var(--on-blue); }
.nt .nt-meta a.tag { color: var(--blue); text-decoration: none; text-transform: none; cursor: pointer; }
.nt .nt-meta a.tag:hover { text-decoration: underline; }
.nt .nt-note { border: 1px solid var(--ink); border-left-width: 8px; padding: 10px 14px; margin: 14px 0 0; display: flex; gap: 10px 16px; align-items: center; flex-wrap: wrap; font-size: 15px; }
.nt .nt-note > span { flex: 1 1 260px; }
.nt .nt-props { margin: 14px 0 0; border: 1px solid var(--ghost); background: var(--sheet); padding: 6px 14px 12px; }
.nt .nt-props .pr-row { display: grid; grid-template-columns: 150px minmax(0, 1fr) auto; gap: 8px 12px; align-items: center; padding: 8px 0; border-bottom: 1px solid var(--ghost); }
.nt .nt-props .pr-row > .k { font: 12px/1.5 var(--mono); letter-spacing: 0.04em; text-transform: uppercase; overflow-wrap: anywhere; }
.nt .nt-props input[type=text], .nt .nt-props select { width: 100%; font: 15px/1.2 var(--grot); color: var(--ink); background: var(--paper); border: 1px solid var(--ink); border-radius: 0; padding: 7px 9px; }
.nt .nt-props code { font: 12px/1.5 var(--mono); white-space: pre-wrap; overflow-wrap: anywhere; }
.nt .nt-props .add { display: grid; grid-template-columns: 150px minmax(0, 1fr) auto; gap: 8px 12px; align-items: center; padding-top: 10px; }
.nt .nt-cols { display: grid; grid-template-columns: minmax(0, 1fr) minmax(240px, 320px); gap: 28px var(--gut, 28px); margin-top: 22px; align-items: start; }
.nt.compact .nt-cols, .nt.book .nt-cols { grid-template-columns: minmax(0, 1fr); }
.nt .nt-aside .out { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 0 8px; align-items: baseline; padding: 6px 0 6px calc(var(--d) * 18px); border-bottom: 1px solid var(--ghost); cursor: grab; }
.nt .nt-aside .out.over { box-shadow: inset 0 2px 0 var(--blue); } .nt .nt-aside .out.head > span:first-child { font-weight: 600; }
.nt .nt-aside .out > span:first-child { font: 15px/1.35 var(--grot); overflow-wrap: anywhere; }
.nt .nt-aside .out .acts { display: inline-flex; gap: 2px; } .nt .nt-aside .out .acts button { padding: 4px 6px; border-color: transparent; font-size: 12px; }
.nt .nt-aside .out .acts button:hover { border-color: var(--ink); }
.nt .nt-aside .addline { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 8px; margin-top: 10px; }
.nt .nt-aside .addline input { font: 15px/1.2 var(--grot); color: var(--ink); background: var(--sheet); border: 1px solid var(--ink); border-radius: 0; padding: 7px 9px; min-width: 0; }
.nt .nt-aside .rowline { display: flex; gap: 8px 14px; flex-wrap: wrap; align-items: center; margin: 0 0 4px; }
.nt .nt-pick { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }
.nt .nt-pick select { font: 15px/1.2 var(--grot); color: var(--ink); background: var(--paper); border: 1px solid var(--ink); border-radius: 0; padding: 8px 9px; max-width: min(100%, 40ch); }
.nt .nt-aside .conn .why { color: var(--ink); font-size: 14px; } .nt .nt-aside .conn .back span + span { font: 14px/1.45 Georgia, "Iowan Old Style", serif; }
.nt .nt-aside .nq { padding: 10px 0; border-bottom: 1px solid var(--ghost); } .nt .nt-aside .nq b { display: block; font: 600 15px/1.35 var(--grot); }
.nt .nt-aside .nq > span { display: block; font-size: 14px; line-height: 1.45; margin-top: 3px; } .nt .nt-aside .nq > small { display: block; margin-top: 4px; }
.nt .nt-aside .nq small.stale { color: var(--ink); } .nt .nt-aside .nq .rowline { margin: 2px 0 0; } .nt .nt-aside .nq .rowline button { padding: 6px 0; }
.nt .nt-aside .nq-form textarea, .nt .nt-aside .nq-form input[type=text] { width: 100%; font: 15px/1.4 var(--grot); color: var(--ink); background: var(--sheet); border: 1px solid var(--ink); border-radius: 0; padding: 7px 9px; }
.nt .nt-more:not(:empty) { margin-top: 26px; } .nt.compact .nt-top:not(:empty) { margin-bottom: 4px; }
.nt .nt-aside .rel { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 0 12px; align-items: start; border-bottom: 1px solid var(--ghost); }
.nt .nt-aside .rel .back { border-bottom: 0; } .nt .nt-aside .rel button { padding: 10px 0; }
.nt .nt-aside .rel.passage { padding: 10px 0; } .nt .nt-aside .rel.passage blockquote { font-size: 15px; border-left-color: var(--ghost); }
.nt .nt-aside .rel.passage .by { grid-column: 1 / -1; display: flex; gap: 6px 12px; flex-wrap: wrap; align-items: baseline; margin-top: 6px; font-size: 13px; color: var(--mute); } .nt .nt-aside .rel.passage .by button { padding: 0; }
.nt .nt-editor { min-width: 0; --editor-min: 16em; }
.nt.compact .nt-editor { --editor-min: 9em; }
.nt .nt-aside h3 { font: 12px/1.5 var(--mono); letter-spacing: 0.04em; text-transform: uppercase; font-weight: 400; margin: 0 0 8px; padding-bottom: 6px; border-bottom: 1px solid var(--ink); }
.nt .nt-aside section + section { margin-top: 26px; }
.nt .nt-aside blockquote { margin: 0; padding: 2px 0 2px 12px; border-left: 6px solid color-mix(in srgb, var(--blue) 40%, transparent); font: 16px/1.5 Georgia, "Iowan Old Style", serif; white-space: pre-wrap; }
.nt .nt-aside .src { margin: 0 0 16px; }
.nt .nt-aside .src .by { display: flex; gap: 6px 12px; flex-wrap: wrap; align-items: baseline; margin-top: 6px; font-size: 13px; color: var(--mute); }
.nt .nt-aside .back { display: block; margin: 0; padding: 9px 0; border-bottom: 1px solid var(--ghost); text-decoration: none; color: inherit; cursor: pointer; }
.nt .nt-aside .back:hover b { color: var(--blue); }
.nt .nt-aside .back b { display: block; font: 500 16px/1.3 var(--grot); letter-spacing: -0.01em; }
.nt .nt-aside .back span { display: block; font-size: 13px; line-height: 1.4; color: var(--mute); margin-top: 2px; }
.nt .nt-aside p.none { margin: 0; color: var(--mute); font-size: 14px; }
@media (max-width: 860px) { .nt .nt-cols { grid-template-columns: minmax(0, 1fr); } .nt .nt-props .pr-row, .nt .nt-props .add { grid-template-columns: minmax(0, 1fr); } }
`;
document.head.append(el("style", {}, CSS));

let editorLoading = null;
function loadEditor() {
  if (window.NoteEditor) return Promise.resolve();
  editorLoading = editorLoading || new Promise((resolve, reject) => {
    const script = el("script", { src: "/static/editor.js" });
    script.onload = resolve;
    script.onerror = () => { editorLoading = null; script.remove(); reject(new Error("The editor could not be loaded. Is the app still running?")); };
    document.head.append(script);
  });
  return editorLoading;
}
function toast(text, label, action) { App.notice(text, { at: "notes", label, action, ms: label ? 9000 : 4000 }); }
const listeners = new Set();           // told when a note was made, saved, renamed or removed: fn(what, note)
const tell = (what, note) => { for (const fn of listeners) fn(what, note); };
const cite = (job, block) => call("/vault/cite", { method: "POST", json: { job, block } });

// A diagram of one note, what it is joined to (the inner ring) and what those are joined to (the outer ring).
// It is drawn as SVG, so every point is a link that the keyboard reaches. `open(id)` is called for a point.
const sv = (tag, attrs, ...kids) => {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs || {})) if (v != null && v !== false) { if (k.startsWith("on")) node.addEventListener(k.slice(2), v); else node.setAttribute(k, v); }
  for (const kid of kids.flat()) if (kid != null && kid !== false) node.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
  return node;
};
async function neighbourhood(id, open) {
  let data;
  try { data = await call(`/vault/notes/${encodeURIComponent(id)}/neighbourhood`); } catch (e) { return toast(e.message); }
  const W = 960, H = 640, cx = W / 2, cy = H / 2, at = new Map(), joined = new Map(data.nodes.map((n) => [n.id, []]));
  for (const [a, b] of data.edges) { joined.get(a).push(b); joined.get(b).push(a); }
  const centre = data.nodes.find((n) => n.step === 0), inner = data.nodes.filter((n) => n.step === 1).sort((a, b) => a.title.localeCompare(b.title)), outer = data.nodes.filter((n) => n.step === 2);
  at.set(centre.id, { x: cx, y: cy, a: 0 });
  inner.forEach((n, i) => { const a = -Math.PI / 2 + 2 * Math.PI * i / inner.length; at.set(n.id, { x: cx + 150 * Math.cos(a), y: cy + 125 * Math.sin(a), a }); });
  // a point of the outer ring stands near the inner points it is joined to
  const lean = (n) => { const near = joined.get(n.id).map((o) => at.get(o)).filter((p) => p && p.a !== undefined && p.x !== cx); return near.length ? Math.atan2(near.reduce((t, p) => t + Math.sin(p.a), 0), near.reduce((t, p) => t + Math.cos(p.a), 0)) : 0; };
  const leaning = outer.map((n) => ({ n, a: lean(n) })).sort((p, q) => p.a - q.a || p.n.title.localeCompare(q.n.title));
  const turn = leaning.length ? leaning.reduce((t, p, i) => t + p.a - 2 * Math.PI * i / leaning.length, 0) / leaning.length : 0;
  leaning.forEach((p, i) => { const a = turn + 2 * Math.PI * i / leaning.length; at.set(p.n.id, { x: cx + 330 * Math.cos(a), y: cy + 255 * Math.sin(a), a }); });
  const name = (n) => { const t = n.untitled ? "A note without a title" : n.title; return t.length > 30 ? t.slice(0, 29) + "…" : t; };
  const box = el("dialog", { class: "nt-near", "aria-label": "Neighbourhood" });
  const go = (n) => { box.close(); if (n.id !== centre.id) open(n.id); };
  const point = (n) => {
    const p = at.get(n.id), right = p.x >= cx, r = n.step === 0 ? 9 : n.step === 1 ? 6 : 4.5;
    return sv("a", { class: `pt k-${n.kind} s${n.step}`, href: "#/notes/" + encodeURIComponent(n.id), "aria-label": name(n), onclick: (e) => { e.preventDefault(); go(n); } },
      isSource(n.kind) ? sv("rect", { x: p.x - r, y: p.y - r, width: 2 * r, height: 2 * r }) : sv("circle", { cx: p.x, cy: p.y, r }),
      sv("text", n.step === 0 ? { x: p.x, y: p.y + 28, "text-anchor": "middle" } : { x: p.x + (right ? 11 : -11), y: p.y + 4, "text-anchor": right ? "start" : "end" }, name(n)), sv("title", {}, n.title));
  };
  box.append(el("header", {}, el("b", {}, "Neighbourhood of " + name(centre)), el("button", { type: "button", onclick: () => box.close() }, "Close")),
    sv("svg", { viewBox: `0 0 ${W} ${H}`, role: "group", "aria-label": `${name(centre)} and the ${data.nodes.length - 1} notes and books within two links of it` },
      data.edges.map(([a, b]) => sv("line", { x1: at.get(a).x, y1: at.get(a).y, x2: at.get(b).x, y2: at.get(b).y, class: a === centre.id || b === centre.id ? "near" : "" })),
      data.nodes.map(point)),
    el("p", {}, data.nodes.length === 1 ? "Nothing is joined to this note yet. Type [[ in its text to link it to another."
      : "Two links out. A square is a book: it is shown, and not passed through, since it would bring in every note that cites it." + (data.more ? " There is more beyond what is shown." : "")));
  box.addEventListener("click", (e) => { if (e.target === box) box.close(); });
  box.addEventListener("close", () => box.remove());
  document.body.append(box);
  box.showModal();
}

let captureBox = null;
function capture(where) {
  if (captureBox && captureBox.open) return captureBox.querySelector("textarea").focus();
  const place = typeof where === "function" ? where() : where;
  const area = el("textarea", { "aria-label": "Quick note", placeholder: "A thought, before it goes." });
  try { area.value = sessionStorage.getItem("ep-quick-note") || ""; } catch (e) { /* no storage */ }
  const error = el("p", { class: "nt-err", hidden: true });
  const button = el("button", { type: "button", class: "primary", onclick: () => save() }, "Save to the inbox", el("kbd", {}, "ctrl ↵"));
  const box = captureBox = el("dialog", { class: "nt-capture", "aria-label": "Quick note" },
    el("header", {}, el("b", {}, "Quick note"), el("button", { type: "button", onclick: () => box.close() }, "Close")),
    el("div", { class: "in" }, area, error,
      el("div", { class: "acts" }, button, el("small", {}, place ? "It waits in the inbox of Notes, with its place in this book." : "It waits in the inbox of Notes."))));
  async function save() {
    const text = area.value.trim();
    if (!text) return box.close();
    if (button.disabled) return;        // Ctrl + Enter again while the note is on its way would make it twice
    button.disabled = true;
    try {
      const made = await call("/vault/notes", { method: "POST", json: { kind: "quick", body: text + "\n", where: place || undefined } });
      area.value = "";
      try { sessionStorage.removeItem("ep-quick-note"); } catch (e) { /* no storage */ }
      box.close();
      tell("made", made);
      toast("Quick note saved to the inbox.", "Open", () => Notes.open(made.id));
    } catch (e) { error.hidden = false; error.textContent = e.message; button.disabled = false; }
  }
  area.addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); e.stopPropagation(); save(); } });
  box.addEventListener("click", (e) => { if (e.target === box) box.close(); });
  // what is typed is kept for the next time, also on another page of this tab, as it is typed: the close event comes
  // a moment after close(), and a page left at once would not see it
  area.addEventListener("input", () => { try { sessionStorage.setItem("ep-quick-note", area.value); } catch (e) { /* no storage: not kept */ } });
  box.addEventListener("close", () => { box.remove(); captureBox = null; });
  document.body.append(box);
  box.showModal();
  area.focus(); area.setSelectionRange(area.value.length, area.value.length);
}
function install({ where, button } = {}) {
  addEventListener("keydown", (e) => {
    if (e.key !== "." || !(e.ctrlKey || e.metaKey) || e.altKey || e.shiftKey) return;
    e.preventDefault(); e.stopPropagation();
    capture(where);
  }, true);
  if (button) button.addEventListener("click", () => capture(where));
}

// options: id, or draft { kind, body, sources: [link], cited: [source] } for a note that is made on its first save;
// compact (a narrow column: one column, sources above the text); close() adds a Close button;
// onOpen(id) another note is asked for; onPlace(source, event) a place in a book; onTag(tag); onGone(); onState(note).
function mount(root, options) {
  const opts = options || {};
  let note = null, props = [], editor = null, timer = null, saving = null, again = null, watching = null, asked = false, titled = false;
  let closed = false, dead = false;   // closed: the pane left the page, a last save may still be on its way; dead: nothing more happens
  const dirty = { body: false, props: false };
  const draft = opts.id ? null : (opts.draft || { kind: "idea", body: "" });
  const readOnly = () => !!note && isSource(note.kind);

  const status = el("span", { class: "nt-status", role: "status" });
  const title = el("input", { type: "text", class: "nt-title", "aria-label": "Title", maxlength: "120", autocomplete: "off", spellcheck: "true" });
  const meta = el("div", { class: "nt-meta" }), notice = el("div", {}), propsBox = el("div", { class: "nt-props", hidden: true });
  // Beside the text: what the note cites, then what links to it and what is related. In a narrow column the
  // sources stand above the text and the rest below it.
  const edBox = el("div", { class: "nt-editor" });
  const top = el("div", { class: "nt-top" + (opts.compact ? " nt-aside" : "") }), more = el("div", { class: "nt-more" + (opts.compact ? " nt-aside" : "") });
  let related = null, relatedTurn = 0, outlineTimer = null;
  let found = null, finding = "", told = null;                // connections a model found; "ask" while what is sent is shown, "busy" during the call
  let quest = null, writing = false;                          // the note's questions; a call under way
  let wording = null;                                         // the open form: { which: the question's id, or "new" for one's own, form }
  let keeping = false, offered = null;                        // each change also goes to the browser's storage; kept { body, title, props } not yet put back or discarded
  let keptAt = null;                                          // the key of the kept text this view wrote or offered
  let refused = null;                                         // a title the app refused (a 4xx other than 404 and 409): said, not kept
  let picking = null;                                         // the project picker of "Add to a project", while it is shown
  const buttons = el("span", { class: "row" });
  const shell = el("div", { class: "nt" + (opts.compact ? " compact" : "") },
    el("div", { class: "nt-head" }, status, buttons), title, meta, notice, propsBox,
    el("div", { class: "nt-cols" }, opts.compact ? [top, edBox, more] : [edBox, el("div", { class: "nt-aside" }, top, more)]));
  root.replaceChildren(shell);

  const say = (text) => { status.textContent = text; };
  const fail = (message) => { notice.replaceChildren(el("p", { class: "nt-err", role: "alert" }, message)); say("Not saved"); };
  const inbox = () => (note ? note.inbox : true);
  const kindNow = () => (prop("kind") || (note ? note.kind : draft.kind) || "idea");
  const prop = (key) => { const p = props.find((x) => x.key === key); return p && "value" in p ? p.value : undefined; };
  function setProp(key, value) {
    const p = props.find((x) => x.key === key);
    if (p) p.value = value; else props.push({ key, value });
    dirty.props = true; say("Not saved yet"); schedule();
  }

  function drawHead() {
    const book = readOnly(), kind = kindNow();
    shell.classList.toggle("book", book);
    title.readOnly = book || offered !== null;
    title.placeholder = inbox() ? "Give it a title" : "Title";
    buttons.replaceChildren(...[
      book ? null : el("button", { type: "button", class: "quiet", "aria-expanded": String(!propsBox.hidden), onclick: () => { propsBox.hidden = !propsBox.hidden; drawHead(); } }, "Properties"),
      book && note.job ? el("a", { class: "btn", href: "/read/" + note.job }, "Read") : null,
      book && note.job ? el("a", { class: "btn", href: "/#/notebook/" + note.job }, "Notebook") : null,
      note ? el("button", { type: "button", class: "quiet", title: "This note, what it is joined to, and what those are joined to", onclick: () => neighbourhood(note.id, go) }, "Neighbourhood") : null,
      note && !note.inbox && ["idea", "index", "quick", "project-note"].includes(kind) ? el("button", { type: "button", class: "quiet", onclick: pickProject }, "Add to a project") : null,
      note && (!book || !note.in_library) ? el("button", { type: "button", class: "quiet", onclick: remove }, "Delete") : null,
      opts.close ? el("button", { type: "button", onclick: () => opts.close() }, "Close") : null].filter(Boolean));
    const tags = note ? note.tags : [];
    meta.replaceChildren(...[
      el("span", { class: "lab" + (kind === "quick" ? " blue" : "") }, KINDS[kind] || kind),
      kind === "project" ? el("span", { class: "lab" + (prop("status") === "finished" ? "" : " blue") }, prop("status") === "finished" ? "Finished" : "Active") : null,
      note && note.of ? noteLink(note.of.id, { class: "tag" }, "Project: " + note.of.title) : null,
      ...(note && note.gathered_for ? note.gathered_for.filter((g) => !note.of || g.id !== note.of.id).map((g) => noteLink(g.id, { class: "tag", title: "This note was gathered for the project" }, "In " + g.title)) : []),
      note && note.inbox ? el("span", { class: "mute" }, "In the inbox") : null,
      ...tags.map((t) => el("a", { class: "tag", href: "/#/notes?" + new URLSearchParams({ tag: t }), onclick: (e) => { if (plain(e)) leave().then(() => opts.onTag(t)); } }, "#" + t)),
      note && note.created ? el("span", { class: "mute" }, "Made " + day(note.created)) : null,
      book && !note.in_library ? el("span", { class: "mute" }, "No longer in your library") : null].filter(Boolean));
  }
  function drawNotice() {
    if (asked) return;
    if (picking) { if (notice.firstChild !== picking) notice.replaceChildren(picking); return; }   // drawn again, its list would lose the keyboard
    if (offered !== null) {
      // the text cannot be typed in until the offer is answered: Put it back would replace what was typed under it
      const answer = (back) => {
        const named = back && offered.title;
        if (back) { editor.setText(offered.body); dirty.body = true; if (named) title.value = named; }
        if (back && offered.props) { props = applied(offered.props); dirty.props = true; }
        offered = null; editor.lock(false); drawHead(); drawNotice(); drawProps();
        if (back) save(named && note ? { title: named } : undefined); else dropText();
        editor.focus();
      };
      return notice.replaceChildren(el("div", { class: "nt-note" }, el("span", {}, (note ? "What you typed here was not saved." : "What you typed in a new note was not saved.") + " Choose one to go on writing."),
        el("button", { type: "button", class: "primary", onclick: () => answer(true) }, "Put it back"),
        el("button", { type: "button", onclick: () => answer(false) }, "Discard")));
    }
    if (note && note.kind === "quick" && kindNow() === "quick") {
      return notice.replaceChildren(el("div", { class: "nt-note" },
        el("span", {}, "A quick note waits in the inbox. To keep it as an idea of your own, rewrite it, give it a title, and make it an idea note."),
        el("button", { type: "button", class: "primary", onclick: promote }, "Make this an idea note")));
    }
    notice.replaceChildren();
  }
  function drawProps() {
    const rows = [];
    const row = (label, control, extra) => el("div", { class: "pr-row" }, el("span", { class: "k" }, label), control, extra || el("span"));
    const kind = kindNow(), kinds = [["idea", KINDS.idea], ["index", KINDS.index], ["quick", KINDS.quick]];
    if (!kinds.some(([k]) => k === kind)) kinds.push([kind, KINDS[kind] || kind]);
    const select = el("select", { "aria-label": "Kind", onchange: () => { setProp("kind", select.value); drawHead(); drawNotice(); } }, kinds.map(([k, t]) => el("option", { value: k }, t)));
    select.value = kind;
    rows.push(row("Kind", select));
    const own = prop("tags");
    const tags = el("input", { type: "text", "aria-label": "Tags", placeholder: "pricing, markets", value: Array.isArray(own) ? own.join(", ") : typeof own === "string" ? own : "" });
    tags.addEventListener("change", () => setProp("tags", tags.value.split(/[,\s]+/).map((t) => t.replace(/^#/, "").trim()).filter(Boolean)));
    rows.push(row("Tags", tags, el("small", {}, "A #tag in the text counts too")));
    for (const p of props) {
      if (!p.key || hiddenFor(kind).includes(p.key)) continue;
      // by its key: a row can be older than the list, which a save replaces while the box has the keyboard
      const drop = el("button", { type: "button", class: "quiet", "aria-label": `Remove ${p.key}`, onclick: () => { props = props.filter((x) => x.key !== p.key); dirty.props = true; schedule(); drawProps(); } }, "Remove");
      if (!("value" in p)) { rows.push(row(p.key, el("code", {}, p.raw), el("small", {}, "kept as written"))); continue; }
      const list = Array.isArray(p.value);
      const field = el("input", { type: "text", "aria-label": p.key, value: list ? p.value.join(", ") : p.value == null ? "" : String(p.value) });
      field.addEventListener("change", () => {
        const v = field.value.trim();
        setProp(p.key, list ? v.split(",").map((x) => x.trim()).filter(Boolean) : v === "" ? null : v === "true" ? true : v === "false" ? false
          : /^-?\d+(\.\d+)?$/.test(v) && String(Number(v)) === v ? Number(v) : v);
      });
      rows.push(row(p.key, field, drop));
    }
    const name = el("input", { type: "text", "aria-label": "Name of a new property", placeholder: "name" });
    const value = el("input", { type: "text", "aria-label": "Value of the new property", placeholder: "value" });
    const add = () => {
      const k = name.value.trim();
      if (!k) return name.focus();
      if (!/^[\p{L}\p{N}_][^:#\n]*$/u.test(k) || hiddenFor(kind).includes(k) || props.some((p) => p.key === k)) { name.select(); return toast(`“${k}” cannot be used as the name of a new property.`); }
      setProp(k, value.value.trim()); drawProps();
    };
    value.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); add(); } });
    propsBox.replaceChildren(...rows, el("div", { class: "add" }, name, value, el("button", { type: "button", onclick: add }, "Add a property")));
    if (offered !== null) for (const c of propsBox.querySelectorAll("input, select, button")) c.disabled = true;   // locked with the text under the offer
  }
  function drawAside() {
    const parts = [];
    // the field being typed in keeps the focus and the caret across the draw (the note's own save draws this again)
    const had = more.contains(document.activeElement) ? document.activeElement : null;
    const caret = had && typeof had.selectionStart === "number" ? [had.selectionStart, had.selectionEnd] : null;
    const sources = note ? note.sources : (draft && draft.cited) || [];
    if (sources.length) {
      parts.push(el("section", { class: "nt-sources" }, el("h3", {}, sources.length === 1 ? "Source" : "Sources"), sources.map((s) => el("div", { class: "src" },
        s.found === false ? el("p", { class: "none" }, "This passage is no longer in the book's file.") : el("blockquote", {}, s.text),
        el("div", { class: "by" }, el("span", {}, s.title),
          s.job && s.go ? el("a", { href: `/read/${s.job}?go=${s.go.chapter}:${s.go.word}`, onclick: (e) => opts.onPlace(s, e) }, "Open in the book")
            : s.in_library === false ? el("span", {}, "No longer in your library") : null)))));
    }
    if (note && note.written) {
      const w = note.written;
      parts.push(el("section", { class: "nt-written" }, el("h3", {}, "Written while reading"), el("div", { class: "src" }, el("div", { class: "by", style: "margin-top:0" }, el("span", {}, w.title),
        w.job && w.go ? el("a", { href: `/read/${w.job}?go=${w.go.chapter}:${w.go.word}`, onclick: (e) => opts.onPlace(w, e) }, "Open the place")
          : w.in_library === false ? el("span", {}, "No longer in your library") : null))));
    }
    if (note && note.kind === "project" && editor) parts.unshift(...projectParts());
    top.replaceChildren(...parts);
    parts.length = 0;
    if (note && (note.backlinks.length || !opts.compact)) {
      parts.push(el("section", { class: "nt-back" }, el("h3", {}, isSource(note.kind) ? `Notes that cite this ${note.kind}` : "Linked from"),
        note.backlinks.length ? note.backlinks.map((b) => noteLink(b.id, { class: "back" },
          el("b", {}, b.untitled ? "A note without a title" : b.title), el("span", {}, b.context)))
          : el("p", { class: "none" }, isSource(note.kind) ? `No note cites this ${note.kind} yet.` : "No other note links here yet.")));
    }
    if (related && related.notes.length + related.passages.length && !readOnly()) {
      const shares = (r) => (r.shares.length ? "shares: " + r.shares.join(", ") : "shares a tag");
      parts.push(el("section", { class: "nt-related" }, el("h3", { title: "Found on this computer, by the uncommon words and the tags they share with this note. Nothing is sent anywhere." }, "Related"),
        related.notes.map((r) => el("div", { class: "rel" },
          noteLink(r.id, { class: "back" }, el("b", {}, r.untitled ? r.excerpt.split(/\s+/).slice(0, 10).join(" ") : r.title), el("span", {}, shares(r))),
          el("button", { type: "button", class: "quiet", title: "Put a link to this note where the cursor is", onclick: () => editor && editor.insert(`[[${r.link}]]`) }, "Link"))),
        related.passages.map((r) => el("div", { class: "rel passage" }, el("blockquote", {}, r.text),
          el("div", { class: "by" }, el("span", {}, r.book + (r.heading ? " / " + r.heading : "")),
            el("button", { type: "button", class: "quiet", title: "Cite this passage where the cursor is", onclick: () => editor && editor.insert(`[[${r.book}#^${r.block}]]`) }, "Cite"),
            r.job && r.go ? el("a", { href: `/read/${r.job}?go=${r.go.chapter}:${r.go.word}`, onclick: (e) => opts.onPlace(r, e) }, "Open in the book") : null)))));
    }
    if (note && !readOnly() && note.kind !== "project") parts.push(connectionsPart(), questionsPart());
    more.replaceChildren(...parts);
    if (had && had.isConnected && document.activeElement !== had) { had.focus(); if (caret) had.setSelectionRange(caret[0], caret[1]); }
  }
  // "Find connections": a model reads this note beside the others and says which belong together, and why. What
  // is sent is told first. A proposal is a link to make in your own words: nothing is written into the note.
  function connectionsPart() {
    const row = (c) => el("div", { class: "rel conn" },
      c.kind !== "note" && c.job && c.go
        ? el("a", { class: "back", href: `/read/${c.job}?go=${c.go.chapter}:${c.go.word}`, onclick: (e) => { if (plain(e)) opts.onPlace(c, null); } },
          el("b", {}, c.title + " ¶"), el("span", { class: "why" }, c.reason), c.mine ? el("span", {}, "Here: “" + c.mine + "”") : null, c.theirs ? el("span", {}, "The passage: “" + c.theirs + "”") : null)
        : noteLink(c.id, { class: "back" },
        el("b", {}, c.kind === "note" ? (c.untitled ? "A note without a title" : c.title) : c.title + " ¶"), el("span", { class: "why" }, c.reason),
        c.mine ? el("span", {}, "Here: “" + c.mine + "”") : null, c.theirs ? el("span", {}, (c.kind === "note" ? "There: “" : "The passage: “") + c.theirs + "”") : null),
      el("button", { type: "button", class: "quiet", title: "Put the link where the cursor is, to write the connection in your own words", onclick: () => editor && editor.insert(`[[${c.link}]]`) }, c.kind === "note" ? "Link" : "Cite"));
    const start = async () => {
      await leave();
      if (!note) return toast("Write something first.");
      try { told = await call("/assist/connections?" + query({ note: note.id })); finding = "ask"; } catch (e) { toast(e.message); }
      drawAside();
    };
    const send = async () => {
      finding = "busy"; drawAside();
      try { found = await call("/assist/connections", { method: "POST", json: { note: note.id } }); } catch (e) { toast(e.message); }
      finding = ""; if (!closed) drawAside();
    };
    const t = told && told.sent;
    return el("section", { class: "nt-connections" }, el("h3", {}, "Connections"),
      finding === "busy" ? el("p", { class: "none", role: "status" }, "The model is reading your notes")
        : finding === "ask" ? el("div", {}, el("p", { class: "none" }, t.listed + t.passages === 0 ? "There is no other note or passage to compare this one with yet."
          : `To ${told.model} go: this note, the title and first line of ${t.listed} other note${t.listed === 1 ? "" : "s"}${t.total > t.listed ? ` (the newest of ${t.total})` : ""}, the full text of the ${t.full} likeliest, and ${t.passages} highlighted passage${t.passages === 1 ? "" : "s"}.`),
          el("div", { class: "rowline", style: "margin-top:8px" }, t.listed + t.passages ? el("button", { type: "button", class: "primary", onclick: send }, "Send and find") : null,
            el("button", { type: "button", onclick: () => { finding = ""; drawAside(); } }, "Cancel")))
        : [found ? (found.connections.length ? found.connections.map(row) : el("p", { class: "none" }, "The model found no connection it would stand by.")) : null,
          el("div", { style: "margin-top:10px" }, el("button", { type: "button", onclick: start }, found ? "Ask again" : "Find connections"),
            found ? null : el("small", { style: "display:block;margin-top:6px" }, "A model looks for notes that belong together, also where they share no words. You are told first what is sent."))]);
  }
  // Questions made from this note, for Practice: proposed by a model and checked against the note, or your own.
  async function loadQuestions() {
    if (closed || !note || readOnly() || note.kind === "project") return;
    try { quest = await call("/assist/questions?" + query({ note: note.id })); } catch (e) { return; }
    if (!closed) drawAside();
  }
  function questionsPart() {
    const rows = quest ? quest.questions : [];
    const run = async (work) => { try { quest = await work(); } catch (e) { toast(e.message); } writing = false; if (!closed) drawAside(); };
    const change = (q, json) => run(() => call("/assist/questions/" + q.id, { method: "PUT", json }));
    // The form (QForms.ownForm) is made when it opens and kept until it closes: a draw of the page puts the same form
    // back, with what is typed in it and a refusal under it.
    const close = () => { wording = null; drawAside(); };
    const open = (which, q) => {
      wording = { which, form: QForms.ownForm({ question: q, onCancel: close,
        css: { box: "nq-form", row: "rowline", rowStyle: "margin-top:8px", save: "primary", cancel: "quiet", error: "nt-err" },
        onSave: async (read) => {
          try { quest = await call(which === "new" ? "/assist/questions" : "/assist/questions/" + which, { method: which === "new" ? "POST" : "PUT", json: which === "new" ? { note: note.id, ...read } : read }); }
          catch (e) { return e.message; }
          close();
          return null;
        } }) };
      drawAside(); wording.form.focus();
    };
    const form = wording ? wording.form.el : null;
    const act = (label, fn, title) => el("button", { type: "button", class: "quiet", title, onclick: fn }, label);
    const row = (q) => {
      if (wording && wording.which === q.id) return el("div", { class: "nq" }, form);
      const shown = QForms.plain(q);
      const state = q.status === "accepted" ? "In Practice" + (q.card && q.card.times ? `, answered ${q.card.times} time${q.card.times === 1 ? "" : "s"}` : "")
        : q.status === "held" ? "Held back by its check: " + q.problem : "Proposed by the model, and checked";
      return el("div", { class: "nq", id: "nq-" + q.id }, el("b", {}, shown.question), el("span", {}, shown.answer), el("small", {}, state),
        q.stale ? el("small", { class: "stale" }, "Made before this note was changed.") : null,
        el("div", { class: "rowline" }, q.status !== "accepted" ? act("Accept", () => change(q, { accept: true }), "Practise this question") : null,
          q.stale ? act("Check it again", () => { writing = true; drawAside(); change(q, { check: true }); }, "One short call: is the question still right for the note as it now is?") : null,
          act("Reword", () => open(q.id, q)), act(q.status === "accepted" ? "Remove" : "Discard", () => run(() => call("/assist/questions/" + q.id, { method: "DELETE" })))));
    };
    const make = async () => {
      await leave();
      if (!note) return toast("Write the note first.");
      writing = true; drawAside();
      run(() => call("/assist/questions", { method: "POST", json: { note: note.id } }));
    };
    return el("section", { class: "nt-questions" }, el("h3", {}, "Questions" + (rows.length ? " " + rows.length : "")), rows.map(row),
      wording && wording.which === "new" ? form : null,
      writing ? el("p", { class: "none", role: "status" }, "The model is at work")
        : wording ? null : el("div", { class: "rowline", style: "margin-top:10px" }, el("button", { type: "button", onclick: make, title: "A model writes a question about this note's idea, and it is checked against the note" }, "Make a question"),
          el("button", { type: "button", class: "quiet", onclick: () => open("new", null) }, "Write my own")),
      rows.length || writing || wording ? null : el("small", { style: "display:block;margin-top:6px" }, "To remember the idea: a question from this note joins your cards in Practice."),
      writing || wording ? null : el("small", { class: "nt-sends", style: "display:block;margin-top:6px" },
        "Make a question sends the model this note's title and text (up to 8,000 characters) and the questions it already has."));
  }
  // What else in the folder is about the same thing: asked when the note opens and after each save.
  async function findRelated() {
    if (closed || !editor || readOnly() || (note && note.kind === "project")) return;
    const mine = ++relatedTurn, sources = note ? note.sources : (draft && draft.cited) || [];
    const text = [title.value, editor.getText(), ...sources.map((x) => x.text || "")].join("\n");
    try {
      const got = await call("/vault/related", { method: "POST", json: { text, tags: note ? note.tags : [],
        but: [note ? note.id : "", ...sources.map((x) => `${x.id}#${x.block}`)].filter(Boolean) } });
      if (mine === relatedTurn && !closed) { related = got; drawAside(); }
    } catch (e) { /* the list is a help, not a need */ }
  }
  // A project's page: its state, what it gathered, its outline to arrange, and the notes written for it.
  function projectParts() {
    const text = editor.getText(), items = outlineOf(text), gathered = gatheredOf(text), finished = prop("status") === "finished";
    const put = (next) => { editor.rewrite(withOutline(editor.getText(), next)); drawAside(); };
    const inOutline = new Set(items.map((i) => i.text.toLowerCase()));
    const move = (n, to) => {           // an entry with what is under it, to stand before entry `to`
      const end = blockEnd(items, n), block = items.slice(n, end), shift = (to < items.length ? items[to].depth : 0) - items[n].depth;
      if (to >= n && to <= end) return;
      const rest = [...items.slice(0, n), ...items.slice(end)], at = to > n ? to - block.length : to;
      rest.splice(at, 0, ...block.map((b) => ({ ...b, depth: Math.max(0, b.depth + shift) })));
      put(rest);
    };
    const up = (n) => { let m = n - 1; while (m >= 0 && items[m].depth > items[n].depth) m--; if (m >= 0 && items[m].depth === items[n].depth) move(n, m); };
    const down = (n) => { const end = blockEnd(items, n); if (end < items.length && items[end].depth === items[n].depth) { const after = blockEnd(items, end); const block = items.slice(n, end); put([...items.slice(0, n), ...items.slice(end, after), ...block, ...items.slice(after)]); } };
    const shift = (n, by) => { if (by > 0 && (n === 0 || items[n - 1].depth < items[n].depth)) return; const end = blockEnd(items, n); put(items.map((i, k) => (k >= n && k < end ? { ...i, depth: Math.max(0, i.depth + by) } : i))); };
    const drop = (n) => { const end = blockEnd(items, n); put(items.map((i, k) => (k > n && k < end ? { ...i, depth: i.depth - 1 } : i)).filter((_, k) => k !== n)); };   // what was under it moves out a level
    const act = (label, title, fn) => el("button", { type: "button", title, "aria-label": title, onclick: fn }, label);
    let dragged = null;
    const rows = items.map((i, n) => {
      const parent = n + 1 < items.length && items[n + 1].depth > i.depth;
      const row = el("div", { class: "out" + (parent ? " head" : ""), style: `--d:${i.depth}`, draggable: "true" }, el("span", {}, asWords(i.text)),
        el("span", { class: "acts" }, act("↑", "Move up", () => up(n)), act("↓", "Move down", () => down(n)), act("←", "Move out a level", () => shift(n, -1)),
          act("→", "Move in, under the entry above", () => shift(n, 1)), act("×", "Take out of the outline", () => drop(n))));
      row.addEventListener("dragstart", (e) => { dragged = n; e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", i.text); });
      row.addEventListener("dragover", (e) => { if (dragged !== null) { e.preventDefault(); row.classList.add("over"); } });
      row.addEventListener("dragleave", () => row.classList.remove("over"));
      row.addEventListener("drop", (e) => { e.preventDefault(); row.classList.remove("over"); const from = dragged; dragged = null; if (from !== null) move(from, n); });
      return row;
    });
    const line = el("input", { type: "text", "aria-label": "A heading or a line of your own for the outline", placeholder: "A heading, or a line of your own" });
    const add = () => { const words = line.value.trim(); if (!words) return line.focus(); put([...items, { depth: 0, text: words }]); };
    line.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); add(); } });
    return [
      el("section", { class: "nt-project" }, el("h3", {}, "Project"),
        el("div", { class: "rowline" },
          el("button", { type: "button", onclick: () => { setProp("status", finished ? "active" : "finished"); drawHead(); drawAside(); } }, finished ? "Reopen the project" : "Mark as finished"),
          el("button", { type: "button", title: "The outline as one Markdown file, with the text of the notes it names", onclick: async () => { await leave(); location.href = `/api/vault/notes/${encodeURIComponent(note.id)}/export.md`; } }, "Export the outline")),
        finished ? el("p", { class: "none" }, "A finished project is put away: it is not offered when a note is added to a project.") : null),
      el("section", { class: "nt-gathered" }, el("h3", {}, `Gathered${gathered.length ? " " + gathered.length : ""}`),
        gathered.length ? gathered.map((g) => el("div", { class: "rel" }, el("a", { class: "back", href: "/#/notes?" + new URLSearchParams({ q: g.target }), onclick: (e) => { if (plain(e)) follow({ target: g.target, anchor: g.anchor }); } }, el("b", {}, g.shown)),
          inOutline.has(g.raw.toLowerCase()) ? el("small", { style: "padding:10px 0" }, "in the outline") : el("button", { type: "button", class: "quiet", onclick: () => put([...items, { depth: 0, text: g.raw }]) }, "To the outline")))
          : el("p", { class: "none" }, "Nothing yet. “Add to a project” on a note’s page gathers it here; a passage of a book is gathered by writing its link under Gathered.")),
      el("section", { class: "nt-outline" }, el("h3", {}, "Outline"), rows.length ? rows : el("p", { class: "none" }, "Put what you gathered in order, under headings of your own."),
        el("div", { class: "addline" }, line, el("button", { type: "button", onclick: add }, "Add"))),
      el("section", { class: "nt-pnotes" }, el("h3", {}, "Notes of this project"),
        note.project && note.project.notes.length ? note.project.notes.map((n) => noteLink(n.id, { class: "back" }, el("b", {}, n.title), el("span", {}, n.excerpt.slice(0, 120))))
          : el("p", { class: "none" }, "Drafts, lists and minutes that belong to this project only."),
        el("div", { style: "margin-top:10px" }, el("button", { type: "button", onclick: async () => {
          await leave(); location.href = "/#/notes/new?" + new URLSearchParams({ kind: "project-note", project: note.id }); } }, "New project note")))];
  }
  // "Add to a project": the note is gathered by a link in the project's file; the note itself is not changed.
  async function pickProject() {
    let rows;
    try { rows = (await call("/vault/projects")).projects.filter((p) => p.status === "active"); } catch (e) { return toast(e.message); }
    if (!rows.length) return toast("You have no active project. Make one on the Notes page, under Projects.");
    const select = el("select", { "aria-label": "Project" }, rows.map((p) => el("option", { value: p.id }, p.title)));
    const done = () => { picking = null; drawNotice(); };
    picking = el("div", { class: "nt-note nt-pick" }, el("span", {}, "Gather this note for which project?"), select,
      el("button", { type: "button", class: "primary", onclick: async () => {
        await save();
        try {
          const got = await call(`/vault/projects/${encodeURIComponent(select.value)}/gather`, { method: "POST", json: { note: note.id } });
          toast(got.added ? `Gathered for “${got.title}”.` : `“${got.title}” already has this note.`, "Open the project", () => go(got.id));
          take(await call("/vault/notes/" + encodeURIComponent(note.id)));
        } catch (e) { toast(e.message); }
        done();
      } }, "Add"), el("button", { type: "button", onclick: done }, "Cancel"));
    drawNotice();
  }
  // a field of the properties being typed in is not drawn again, which would drop its words and the keyboard
  function drawAll() { drawHead(); drawNotice(); if (!propsBox.contains(document.activeElement)) drawProps(); drawAside(); }

  function take(got, text) {
    const renamed = note && note.title !== got.title;
    note = got;
    if (!dirty.props) props = got.props.map((p) => ({ ...p }));
    if (document.activeElement !== title && !titled) title.value = got.untitled ? "" : got.title;
    if (text !== undefined && editor && editor.getText() !== text) editor.setText(text);
    if (renamed && editor) editor.forgetLinks();
    drawAll();
    if (opts.onState && !closed) opts.onState(note);
  }
  async function load() {
    say("Loading");
    try {
      if (opts.id) take(await call("/vault/notes/" + encodeURIComponent(opts.id)));
      else { props = [{ key: "kind", value: draft.kind || "idea" }]; drawAll(); }
      await loadEditor();
    } catch (e) {
      if (dead) return;
      shell.replaceChildren(...[el("p", { class: "nt-err", role: "alert" }, e.message), opts.close ? el("p", {}, el("button", { type: "button", onclick: () => opts.close() }, "Close")) : null].filter(Boolean));
      return;
    }
    if (dead) return;
    editor = window.NoteEditor.create(edBox, {
      doc: note ? note.body : draft.body || "", label: "Note text", readOnly: readOnly(),
      placeholder: kindNow() === "index" ? "Gather the notes on a subject: type [[ to link one, and say why it belongs."
        : kindNow() === "project-note" ? "A draft, a list, minutes: what belongs to this project only." : "One idea, in your own words. Type [[ to link to another note.",
      onChange: () => { dirty.body = true; if (keeping) keepText(); say("Not saved yet"); schedule(); if (note && note.kind === "project") { clearTimeout(outlineTimer); outlineTimer = setTimeout(() => { if (!closed) drawAside(); }, 400); } },
      onSave: () => save(),
      onOpen: follow,
      onTag: (tag) => leave().then(() => opts.onTag(tag)),
      complete: ({ q }) => call("/vault/complete?" + query({ q })).then((r) => r.notes),
      anchors: ({ target }) => call("/vault/anchors?" + query({ target })),
      peek: ({ target, anchor }) => call("/vault/peek?" + query({ target, anchor, from: note ? note.id : "" })),
      embed: ({ target, anchor }) => call("/vault/peek?" + query({ target, anchor, from: note ? note.id : "", full: "1" })),
      kinds: KINDS,
    });
    if (note && note.kind === "project") drawAside();
    if (!readOnly()) {
      try { offered = JSON.parse(localStorage.getItem(keyOf())); } catch (e) { /* no storage, or not a kept text */ }
      if (offered && !note && offered.begun !== begun()) offered = null;   // kept in a new note of another kind, project or source
      keptAt = offered ? keyOf() : null;
      if (!offered || (note && offered.body === note.body && (!offered.title || offered.title === note.title) && !offered.props)) { offered = null; dropText(); }
      else { editor.lock(true); drawHead(); drawNotice(); drawProps(); }
    }
    say(note ? "Saved" : "");
    findRelated(); loadQuestions();
    watching = setInterval(look, 4000);
    addEventListener("focus", look);
    addEventListener("storage", settled);
    if (!readOnly() && offered === null) editor.focus(draft ? "start" : undefined);
  }

  function schedule() { clearTimeout(timer); timer = setTimeout(() => save(), 1200); }
  function payload(extra) {
    const sent = extra.kind ? [...props.filter((p) => p.key !== "kind"), { key: "kind", value: extra.kind }] : props;
    return { body: editor.getText(), props: dirty.props || extra.kind ? sent : undefined, title: extra.title, force: extra.force };
  }
  function save(extra) {
    extra = extra || {};
    if (!editor || readOnly()) return Promise.resolve(note);
    if (saving) { again = { ...(again || {}), ...extra }; return saving; }
    clearTimeout(timer);
    if (!note && !extra.title && !title.value.trim() && !editor.getText().trim().replace(/^Source: \[\[[^\]]*\]\]$/, "")) return Promise.resolve(null);   // nothing written yet: no file is made
    const sent = payload(extra), wasProps = JSON.stringify(props), fresh = !note;
    say("Saving");
    saving = (async () => {
      try {
        let got;
        if (!note) {
          got = await call("/vault/notes", { method: "POST", keepalive: !!extra.leaving, json: { title: extra.title || title.value.trim(), body: sent.body, kind: extra.kind || kindNow(),
            sources: draft.sources, tags: prop("tags"), project: draft.project } });
          tell("made", got);
        } else {
          got = await call("/vault/notes/" + encodeURIComponent(note.id), { method: "PUT", keepalive: !!extra.leaving,
            json: { body: dirty.body || extra.force ? sent.body : undefined, props: sent.props, title: sent.title, token: note.token, force: extra.force } });
          tell("saved", got);
        }
        if (dead) return got;
        if (editor.getText() === sent.body) dirty.body = false;
        if (!dirty.body) dropText();
        // a new note's first save names only its kind and tags: its other properties go with the next one
        if (JSON.stringify(props) === wasProps && !(fresh && props.some((p) => p.key && !["kind", "tags"].includes(p.key)))) dirty.props = false;
        asked = false;
        take(got, editor.getText() === sent.body ? got.body : undefined);
        say(dirty.body || dirty.props ? "Not saved yet" : "Saved");
        if (dirty.body || dirty.props) schedule(); else { findRelated(); loadQuestions(); }
        return got;
      } catch (e) {
        if (dead) return null;
        // 409: asked which version; 404: gone; a 5xx (507: the disk is full) says nothing about the title, as no answer
        if (extra.title && e.status >= 400 && e.status < 500 && e.status !== 409 && e.status !== 404) refused = extra.title;
        // the file's properties cannot be changed here: the rows go back to the file's, so the text goes alone next
        const twice = e.data && e.data.code === "key_twice";
        if (twice) { props = note.props.map((p) => ({ ...p })); dirty.props = false; }
        keepText();
        if (closed) return null;
        if (e.status === 409 && e.data && e.data.current) ask(e.data.current);
        else { if (twice) drawProps(); fail(e.message); }
        return null;
      } finally {
        saving = null;
        if (again && !dead) { const next = again; again = null; save(next); }
      }
    })();
    return saving;
  }
  const unsaved = () => dirty.body || dirty.props;
  // What a save could not write, the text, a new title and the properties changed (`changes`), is kept in this browser
  // from the first failed or refused save (or while the page asks which version stays) until a save of this view
  // works or the offer is answered; a view removes only what it kept or offered itself. Not kept: a title or
  // properties the app refused with a 4xx (said at once, they would be refused again), and what the last save as the
  // tab closes fails to write when no save had failed before, since its answer comes after the page is gone.
  const keyOf = () => KEPT + (note ? note.id : "new");
  // Where a new note was begun: its kept text is offered only in a new note of that kind, project and sources. Put
  // back elsewhere, an idea would be saved as a note of a project, or in place of the source of a highlight.
  const begun = () => JSON.stringify([draft.kind || "idea", draft.project || null, draft.sources || []]);
  function keepText() {
    const named = title.value.trim(), renamed = named && named !== refused && (!note || named !== note.title) ? named : undefined;
    if (!editor || readOnly() || (!dirty.body && !renamed && !dirty.props) || offered !== null) return;   // a text still offered is not written over
    keeping = true;
    try {
      if (keptAt && keptAt !== keyOf()) localStorage.removeItem(keptAt);   // a new note's text, now that the note has an id
      keptAt = keyOf();
      localStorage.setItem(keptAt, JSON.stringify({ body: editor.getText(), title: renamed, props: dirty.props ? changes() : undefined, begun: note ? undefined : begun() }));
    } catch (e) { /* no storage: the text lives in the page only */ }
  }
  // an offer that another view answered (it removed the key) is not offered here any more, nor does it lock the note
  function settled(e) {
    if (offered !== null && e.key === keptAt && e.newValue === null) { offered = null; keptAt = null; editor.lock(false); drawHead(); drawNotice(); drawProps(); }
  }
  // The properties the person changed, against the note's file: rows set or added, and keys removed. Put back, they
  // go over the properties as they are then, so that a property changed elsewhere meanwhile is not undone.
  const changes = () => {
    const was = note ? note.props : [], same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
    return { set: props.filter((p) => p.key && !was.some((w) => same(w, p))), gone: was.filter((w) => w.key && !props.some((p) => p.key === w.key)).map((w) => w.key) };
  };
  const applied = (ch) => [...props.filter((p) => !ch.gone.includes(p.key) && !ch.set.some((c) => c.key === p.key)), ...ch.set];
  function dropText() {
    keeping = false;
    // another view of the note (a tab, the reader's pane) may have kept text of its own under the same key
    if (offered === null && keptAt) try { localStorage.removeItem(keptAt); keptAt = null; } catch (e) { /* no storage */ }
  }
  async function leave() { if (unsaved() && !asked) await save(); }

  async function look() {
    if (dead || closed || !note || saving || asked || document.hidden) return;
    let now;
    try { now = (await call(`/vault/notes/${encodeURIComponent(note.id)}/token`)).token; }
    catch (e) { if (e.status === 404 && !dead) { clearInterval(watching); fail("This note is no longer in the notes folder. It may have been renamed or removed in another program."); } return; }
    if (dead || saving || now === note.token) return;
    let current;
    try { current = await call("/vault/notes/" + encodeURIComponent(note.id)); } catch (e) { return; }
    if (dead || saving) return;
    if (unsaved()) ask(current); else { take(current, current.body); say("Saved"); }
  }
  function ask(current) {              // both changed: the person says which stays
    asked = true; clearTimeout(timer); keepText();
    say("Not saved");
    notice.replaceChildren(el("div", { class: "nt-note", role: "alert" },
      el("span", {}, "This note was changed outside the app while you were writing here. Which version do you want to keep?"),
      el("button", { type: "button", class: "primary", onclick: () => { asked = false; note.token = current.token; dirty.body = true; save({ force: true }); } }, "Keep what I have here"),
      el("button", { type: "button", onclick: () => { asked = false; dirty.body = dirty.props = false; dropText(); notice.replaceChildren(); take(current, current.body); say("Saved"); } }, "Take the other version")));
  }

  title.addEventListener("input", () => { titled = true; });
  async function rename(meant) {       // meant: Enter was pressed; leaving the field counts only when the title was typed in
    const wanted = title.value.trim().replace(/\s+/g, " ");
    if (!editor || readOnly() || !wanted || !(titled || meant) || (note && wanted === note.title && !note.inbox)) return;
    if (note && note.kind === "quick" && kindNow() === "quick") return;   // a quick note gets its title when it is made an idea note
    titled = false;
    const got = await save({ title: wanted });
    if (got && got.relinked) toast(`Renamed. ${got.relinked} note${got.relinked === 1 ? "" : "s"} that link${got.relinked === 1 ? "s" : ""} here ${got.relinked === 1 ? "was" : "were"} updated.`);
  }
  title.addEventListener("keydown", (e) => {
    if (e.key !== "Enter") return;
    e.preventDefault();
    if (note && note.kind === "quick" && kindNow() === "quick") return promote();
    rename(true);                      // first: the blur that follows then finds nothing more to send
    if (editor) editor.focus();        // at once: what is typed next belongs to the text
  });
  title.addEventListener("blur", () => { rename(); });
  async function promote() {
    const wanted = title.value.trim();
    if (!wanted) { title.focus(); return toast("Give the note a title first: it becomes the name of its file."); }
    const got = await save({ title: wanted, kind: "idea" });
    if (got) { props = got.props.map((p) => ({ ...p })); drawAll(); toast("It is an idea note now, out of the inbox."); }
  }
  async function remove() {
    if (!note || !confirm(isSource(note.kind) ? `Move this ${note.kind}'s file to the trash?` : "Move this note to the trash? It can be put back from there.")) return;
    clearTimeout(timer); dirty.body = dirty.props = false;
    try { const gone = await call("/vault/notes/" + encodeURIComponent(note.id), { method: "DELETE" }); tell("removed", gone); }
    catch (e) { return fail(e.message); }
    opts.onGone(note);
  }

  async function go(id) { await leave(); opts.onOpen(id); }
  // A link the keyboard reaches: it has the note's address, and a plain click opens the note here (after a save).
  function noteLink(id, attrs, ...kids) { return el("a", { ...attrs, href: "/#/notes/" + encodeURIComponent(id), onclick: (e) => { if (plain(e)) go(id); } }, ...kids); }
  async function follow(link) {
    let to;
    try { to = await call("/vault/peek?" + query({ target: link.target, anchor: link.anchor, from: note ? note.id : "" })); } catch (e) { return toast(e.message); }
    if (to.id && isSource(to.kind) && to.job && to.go) {
      await leave();
      return opts.onPlace(to, null);
    }
    if (to.id) return note && to.id === note.id ? null : go(to.id);
    if (!link.target) return null;
    if (!confirm(`There is no note called “${link.target}” yet. Make it?`)) return null;
    await leave();
    try { const made = await call("/vault/notes", { method: "POST", json: { title: link.target, body: "" } }); tell("made", made); if (editor) editor.forgetLinks(); go(made.id); }
    catch (e) { toast(e.message); }
    return null;
  }

  load();
  return {
    get note() { return note; },
    unsaved,
    save, leave,
    focus() { if (editor) editor.focus(); },
    reload: look,
    destroy(leaving) {                 // what was typed is still sent, after a save that is on its way; then nothing more happens
      closed = true; clearTimeout(timer); clearInterval(watching); removeEventListener("focus", look); removeEventListener("storage", settled);
      const last = () => (unsaved() && !asked && editor ? save({ leaving: !!leaving }) : null);
      Promise.resolve(saving).then(last, last).then(() => { dead = true; if (editor) editor.destroy(); editor = null; });
    },
  };
}

const Notes = window.Notes = { KINDS, isSource, install, mount, toast, cite, open: null,
  onChange(fn) { listeners.add(fn); return () => listeners.delete(fn); } };
})();
