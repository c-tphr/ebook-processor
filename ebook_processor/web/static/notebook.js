/* The notebook of one book: its highlights, notes and checkpoint answers, and the questions made from highlights.

   A part of the library page (index.html), in a file of its own. It is an ordinary script that shares the page's
   names: h, api, put, $ and the rest are defined in index.html, and the page calls showNotebook(id). The reader
   beside the notebook (sideOpen and the rest) stays in index.html: route() and the settings listener use it. */
/* global $, h, api, put, fmt, kv, day, band, lost, found, later, failed, info, timer, nbReload:writable, nbShow:writable, nbTidy:writable, sideTell, sideFits, sideOpen, titled */
"use strict";
function mdInline(text) {
  const out = [], re = /(`[^`]+`)|(\*\*[^*]+\*\*)|(\*[^*\s][^*]*\*)|(\b_[^_\s][^_]*_\b)|(\[[^\]]+\]\((https?:\/\/[^)\s]+)\))/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(text.slice(last, m.index));
    const t = m[0];
    if (m[1]) out.push(h("code", {}, t.slice(1, -1)));
    else if (m[2]) out.push(h("strong", {}, mdInline(t.slice(2, -2))));
    else if (m[3] || m[4]) out.push(h("em", {}, mdInline(t.slice(1, -1))));
    else out.push(h("a", { href: m[6], target: "_blank", rel: "noopener noreferrer" }, t.slice(1, t.indexOf("](") )));
    last = m.index + t.length;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}
function md(text) {                     // a small, safe Markdown: paragraphs, lists, quotes, code, emphasis, links
  const root = h("div", { class: "md" }), lines = text.split("\n"), item = /^\s*([-*+]|\d+[.)])\s+/, special = /^(#{1,4}\s|>|```|\s*([-*+]|\d+[.)])\s)/;
  for (let i = 0; i < lines.length;) {
    const line = lines[i];
    if (!line.trim()) { i++; continue; }
    if (line.startsWith("```")) { const buf = []; i++; while (i < lines.length && !lines[i].startsWith("```")) buf.push(lines[i++]); i++; root.append(h("pre", {}, buf.join("\n"))); continue; }
    const head = line.match(/^(#{1,4})\s+(.*)$/);
    if (head) { root.append(h("h" + Math.min(6, head[1].length + 3), {}, mdInline(head[2]))); i++; continue; }
    if (line.startsWith(">")) { const buf = []; while (i < lines.length && lines[i].startsWith(">")) buf.push(lines[i++].replace(/^>\s?/, "")); root.append(h("blockquote", {}, md(buf.join("\n")))); continue; }
    if (item.test(line)) { const list = h(/^\s*\d/.test(line) ? "ol" : "ul"); while (i < lines.length && item.test(lines[i])) list.append(h("li", {}, mdInline(lines[i++].replace(item, "")))); root.append(list); continue; }
    const para = h("p");
    for (let n = 0; i < lines.length && lines[i].trim() && (n === 0 || !special.test(lines[i])); n++, i++) { if (n) para.append(h("br")); para.append(...mdInline(lines[i])); }
    root.append(para);
  }
  return root;
}
async function showNotebook(id) {
  const app = $("app"), body = h("div", { class: "nb" });
  put(app, h("a", { class: "back m", href: "#/run/" + id }, "← Book page"), body);
  let data, wanted = null;
  let asks = { pending: [], failed: {}, batch: null };   // questions being written from highlights
  // A request gives the app's sentence when it failed and null when it worked; the notebook loads again only after
  // a success, so a refused or failed save leaves its form as it is.
  const send = async (path, options) => { try { await api(path, options); return null; } catch (e) { return e.message; } };
  const call = async (path, options) => { const failed = await send(`/jobs/${id}/notes${path}`, options); if (failed) return failed; await load(); sideTell({ ep: "notes" }); return null; };
  // a change to the questions made from highlights: asked for, accepted, reworded, discarded
  const ask = async (path, options) => { const failed = await send(`/jobs/${id}/questions${path}`, options); if (failed) return failed; await load(); return null; };
  // A press with no form to keep. Its button waits for the answer, so that a second press is not sent (the app would
  // refuse it, in a notice); a page drawn anew after the answer replaces it.
  const once = async (pressed, request) => { pressed.disabled = true; const failed = await request(); if (failed) { pressed.disabled = false; Notes.toast(failed); } };
  async function load() {
    const y = window.scrollY;
    clearTimeout(timer);
    // One request for the entries and for what is being written. Two could disagree: a question finished between
    // them was in neither, and the page stopped looking for it.
    try { data = await api(`/jobs/${id}/notebook`); asks = data.asking; }
    catch (e) {
      if (!body.isConnected) return;
      if (!data) return put(body, h("p", { class: "msg err" }, e.message));   // nothing drawn yet
      if (lost(e, body)) later(load, 5000);   // what is drawn stays, and its open forms with it
      else Notes.toast(e.message);
      return;
    }
    if (!body.isConnected) return;      // the notebook was left while it loaded
    found();
    keepForms(draw); window.scrollTo(0, y);
    if (wanted) show(wanted);
    watch();
  }
  // A form that is open (a note, a question, a wish) is kept over a draw: the drawn box of the same key is replaced
  // by the open one, and the field being typed in keeps the focus and the caret. A form whose save worked is
  // drawn anew from what the app now holds.
  function keepForms(drawIt) {
    const open = new Map([...body.querySelectorAll("[data-open]:not([data-sending])")].map((el) => [el.dataset.key, el]));
    const had = body.contains(document.activeElement) ? document.activeElement : null;
    const caret = had && typeof had.selectionStart === "number" ? [had.selectionStart, had.selectionEnd] : null;
    drawIt();
    for (const [key, el] of open) { const fresh = body.querySelector(`[data-key="${CSS.escape(key)}"]`); if (fresh) fresh.replaceWith(el); }
    if (had && had.isConnected && document.activeElement !== had) { had.focus(); if (caret) had.setSelectionRange(caret[0], caret[1]); }
    else if (had && !had.isConnected && had.getAttribute("aria-label")) body.querySelector(`[aria-label="${CSS.escape(had.getAttribute("aria-label"))}"]`)?.focus();   // "Edit question" after the editor
  }
  // Save from an open form: the buttons wait while the request runs; a refusal is shown under the form, and the
  // field gets the focus back with what was typed.
  async function submit(box, request, line, field) {
    const buttons = [...box.querySelectorAll("button")];
    for (const b of buttons) b.disabled = true;
    box.dataset.sending = "1";
    const failed = await request();
    delete box.dataset.sending;
    if (!failed || !box.isConnected) return;
    for (const b of buttons) b.disabled = false;
    line.textContent = failed; line.hidden = false;
    if (field) field.focus();
  }
  const errLine = () => h("p", { class: "msg err", role: "alert", hidden: true });
  function watch() {                    // while questions are being written, look again; open forms are kept over the draw
    if (asks.pending.length || (asks.batch && asks.batch.running)) later(load, 1500); else clearTimeout(timer);
  }
  function show(itemId) {               // the reader beside asks for an entry: bring it into view and light it
    const entry = document.getElementById("nb-" + itemId);
    wanted = entry ? null : itemId;     // not drawn yet: a highlight just made, shown after the next load
    if (!entry) return;
    entry.scrollIntoView({ block: "center", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    for (const lit of body.querySelectorAll(".flash")) lit.classList.remove("flash");
    void entry.offsetWidth; entry.classList.add("flash");
  }
  nbReload = load; nbShow = show; nbTidy = () => { if (data) tidy(); };
  // "Open" shows the place beside the notebook when there is room and the setting asks for it; otherwise, and
  // with a modifier key, the link opens the full reader.
  const openAt = (chapter, word) => ({ href: `/read/${id}?go=${chapter}:${word}`, onclick: (e) => {
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || !sideFits()) return;
    e.preventDefault(); sideOpen(id, chapter, word, e.currentTarget);
  } });
  // One note: shown formatted, edited in place. `save(text)` writes it; an emptied note is removed.
  function slot(key, text, save, addLabel, extra) {
    const box = h("div", { class: "slot", "data-key": key });
    const show = () => { delete box.dataset.open; put(box, text ? md(text) : null, h("div", { class: "row" }, h("button", { class: "text", onclick: edit }, text ? "Edit" : addLabel), extra ? extra() : null)); };
    function edit() {
      const area = h("textarea", { "aria-label": addLabel }), line = errLine();
      area.value = text || "";
      const keep = (v) => submit(box, () => save(v), line, area);
      area.addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); keep(area.value); } if (e.key === "Escape") show(); });
      box.dataset.open = "1";
      put(box, area, line, h("div", { class: "row" }, h("button", { class: "primary", onclick: () => keep(area.value) }, "Save"), h("button", { class: "text", onclick: show }, "Cancel"),
        text ? h("button", { class: "text", onclick: () => { if (confirm("Delete this note?")) keep(""); } }, "Delete") : null));
      area.focus();
    }
    show();
    return box;
  }
  const target = (t, text, label) => slot("target-" + [t.on, t.section, t.chapter].filter((x) => x != null).join("-"), text, (v) => call("/target", { method: "PUT", json: { target: t, text: v } }), label);
  // A question made from a highlight, set like a checkpoint answer. A proposal can be accepted, reworded,
  // discarded or followed by another; an accepted one says how its first asking went.
  function asked(q, hid) {
    const typed = q.attempts.filter((t) => t.text).map((t) => t.text);
    const [cls, label] = q.status === "proposed" ? ["lab", "Proposed"] : q.status === "held" ? ["lab", "Held back"]
      : q.first === "correct" ? ["lab blue", "Recalled"] : q.first ? ["lab inv", "Missed"] : ["lab", "Not asked yet"];
    const box = h("div", { class: "ans", id: "nb-" + q.id, "data-status": q.status, "data-key": "ans-" + q.id });
    const show = () => { delete box.dataset.open; put(box,
      h("p", { class: "asked" }, h("span", { class: "hang" }, h("span", { class: cls }, label)), QForms.plain(q).question,
        QForms.label(q) ? h("span", { class: "m mute", style: "margin-left:10px" }, QForms.label(q)) : null),
      QForms.form(q) === "choice" ? QForms.choices(q) : null,
      typed.map((t) => h("p", {}, h("span", { class: "hang m mute" }, "Answered"), t)), h("p", {}, h("span", { class: "hang m mute" }, "Reference"), QForms.plain(q).answer),
      q.status === "held" ? h("p", { class: "note" }, "It was to be accepted without asking you, but did not pass its check: " + q.problem) : null,
      h("div", { class: "row" },
        q.status !== "accepted" ? h("button", { class: "text", onclick: (e) => once(e.currentTarget, () => ask("/" + q.id, { method: "PUT", json: { accept: true } })) }, "Accept") : null,
        h("button", { class: "text", onclick: edit }, "Reword"),
        hid && q.status !== "accepted" ? h("button", { class: "text", disabled: asks.pending.includes(hid), onclick: () => another(hid) }, "Another") : null,
        h("button", { class: "text", onclick: (e) => { if (q.status !== "accepted" || confirm("Remove this question, and its place in practice?")) once(e.currentTarget, () => ask("/" + q.id, { method: "DELETE" })); } }, q.status === "accepted" ? "Remove" : "Discard"),
        q.status === "accepted" ? h("span", { class: "m mute" }, q.ask === "checkpoint" && !q.first ? "Asked at the end of its section" : "In practice") : null)); };
    function edit() { box.dataset.open = "1"; put(box, wording(q, (changed) => ask("/" + q.id, { method: "PUT", json: changed }), show)); }
    show();
    return box;
  }
  // Asking for another question: with a word on what should be different, if you like.
  // It is written in the highlight's own place under its questions, which is kept over a draw while it is open.
  function another(hid) {
    document.getElementById("nb-wish")?.remove();
    const under = body.querySelector(`[data-key="own-${CSS.escape(hid)}"]`);
    if (!under) return;
    const close = () => { delete under.dataset.open; put(under); };
    const form = QForms.wish({ rowId: "nb-wish", limit: (info.limits || {}).instruction || 300,
      placeholder: "What should be different? For example: ask about the cause instead. (You can leave this empty.)",
      css: { rowStyle: "margin:8px 0 4px", fieldStyle: "flex:1;min-width:240px;font:15px/1.3 var(--grot);color:var(--ink);background:var(--sheet);border:1px solid var(--ink);padding:9px 11px" },
      onCancel: close, onSend: async (instruction) => {
        under.dataset.sending = "1";
        const failed = await ask("/propose", { method: "POST", json: { highlight: hid, instruction } });
        delete under.dataset.sending;
        return failed;
      } });
    under.dataset.open = "1"; put(under, form.el); form.focus();
  }
  function wording(q, save, cancel) {   // a question to reword, of any form, or to write your own (QForms.ownForm)
    const made = QForms.ownForm({ question: q, css: { box: "slot short" }, onCancel: cancel, onSave: async (read) => {
      const holder = made.el.parentElement || made.el;
      holder.dataset.sending = "1";     // a form whose save works is drawn anew from what the app holds, not kept
      const failed = await save(read);
      delete holder.dataset.sending;
      return failed;
    } });
    return made.el;
  }
  function removeHighlight(pressed, i) {   // its accepted questions may stay without it: asked each time
    const questions = QForms.confirmRemoveHighlight(i.note, i.questions.filter((q) => q.status === "accepted").length);
    if (questions) once(pressed, () => call(`/item/${i.id}?questions=${questions}`, { method: "DELETE" }));
  }
  function item(i) {
    if (i.type === "question") return h("div", { id: "nb-kept-" + i.id }, h("div", { class: "quote" }, h("a", { ...openAt(i.chapter, i.word), title: "Open in the reader" }, i.text)), asked(i, null));
    if (i.type === "note") return h("div", { id: "nb-" + i.id }, h("div", { class: "row", style: "margin-top:14px" }, h("span", { class: "m mute" }, "On a paragraph"), h("a", { class: "m", ...openAt(i.chapter, i.word) }, "Open")),
      slot("item-" + i.id, i.text, (v) => call(`/item/${i.id}`, { method: "PUT", json: { text: v } }), "Add a note"));
    const writing = asks.pending.includes(i.id), own = h("div", { "data-key": "own-" + i.id });
    const close = () => { delete own.dataset.open; put(own); };
    return h("div", { id: "nb-" + i.id }, h("div", { class: "quote" }, h("a", { ...openAt(i.chapter, i.word), title: "Open in the reader" }, i.text)),
      slot("item-" + i.id, i.note, (v) => call(`/item/${i.id}`, { method: "PUT", json: { text: v } }), "Add a note", () => [
        h("button", { class: "text", disabled: writing, onclick: (e) => (i.questions.length ? another(i.id) : once(e.currentTarget, () => ask("/propose", { method: "POST", json: { highlight: i.id } }))) }, i.questions.length ? "Another question" : "Make a question"),
        h("button", { class: "text", onclick: () => { own.dataset.open = "1"; put(own, wording(null, (written) => ask("", { method: "POST", json: { highlight: i.id, ...written } }), close)); } }, "Write my own"),
        h("button", { class: "text", title: "Start a note of your own from this highlight", onclick: () => { location.hash = "#/notes/new?" + new URLSearchParams({ job: id, block: i.id }); } }, "Idea note"),
        h("button", { class: "text", onclick: (e) => removeHighlight(e.currentTarget, i) }, "Remove highlight")]),
      i.questions.map((q) => asked(q, i.id)), own,
      writing ? h("p", { class: "m mute", style: "margin:10px 0 0" }, "Writing a question") : null,
      asks.failed[i.id] ? h("p", { class: "note" }, "A question could not be written: " + asks.failed[i.id]) : null);
  }
  function answer(a) {
    const typed = a.attempts.filter((t) => t.text).map((t) => t.text);
    // an answer whose typed text is no longer kept (only three are): its day and its result
    const trimmed = a.attempts.filter((t) => t.trimmed).map((t) => h("p", { class: "m mute trimmed" },
      h("span", { class: "hang" }, "Answered"), `${day(t.at)}: ${t.grade === "correct" ? "recalled" : t.grade === "skipped" ? "skipped" : "missed"} (what you typed is no longer kept)`));
    return h("div", { class: "ans" },
      h("p", { class: "asked" }, h("span", { class: "hang" }, h("span", { class: a.first === "correct" ? "lab blue" : a.first ? "lab inv" : "lab" }, a.first === "correct" ? "Recalled" : a.first ? "Missed" : "Not graded")), QForms.plain(a).question),
      trimmed, typed.map((t) => h("p", {}, h("span", { class: "hang m mute" }, "Answered"), t)), h("p", {}, h("span", { class: "hang m mute" }, "Reference"), QForms.plain(a).answer),
      h("div", { class: "row" }, h("a", { class: "m", ...openAt(a.go.chapter, a.go.word) }, "Open the passage"),
        data.editable ? h("button", { class: "text", "aria-label": "Edit question " + a.id, onclick: () => QForms.openEditor({ job: id, id: a.id, onChange: () => load() }) }, "Edit question") : null,
        a.previewed ? h("span", { class: "m mute", title: "The question was shown at the start of its section, before you read it" }, "Previewed before reading") : null,
        a.helped ? h("span", { class: "m mute", title: "You asked for Help me recall before you answered it" }, "Answered with a recall prompt") : null));
  }
  function section(c, s) {
    const empty = !s.note && !s.items.length && !s.answers.length;
    return h("section", { class: "section" + (empty ? " bare" : "") },
      h("header", {}, h("b", {}, s.label), h("span", { class: "row" }, h("span", { class: "m mute raw" }, `${s.id} / ${fmt(s.end - s.start)} words`), h("a", { class: "m", ...openAt(c.index, s.start) }, "Open"))),
      target({ on: "section", section: s.id }, s.note && s.note.text, "Add a note on this section"), s.items.map(item), s.answers.map(answer));
  }
  function draw() {
    const n = data.counts, batch = asks.batch;
    // highlights that have no question yet: what "propose" covers, for the book and for each chapter
    const bare = (c) => [...c.loose, ...c.sections.flatMap((s) => s.items)].filter((i) => i.type === "highlight" && !i.questions.length && !asks.pending.includes(i.id)).length;
    const all = data.chapters.reduce((sum, c) => sum + bare(c), 0), running = batch && batch.running;
    const propose = (count, json, label) => count && !running ? h("button", { class: "text", onclick: (e) => once(e.currentTarget, () => ask("/propose", { method: "POST", json })) }, label) : null;
    titled(data.title);
    put(body,
      h("div", { class: "title" }, h("h1", {}, data.title),
        h("div", {}, kv("Highlights", fmt(n.highlights)), kv("Notes", fmt(n.notes)), kv("Checkpoint answers", fmt(n.answers)),
          n.questions ? kv("Questions from highlights", fmt(n.questions)) : null, n.proposals ? kv("Proposals waiting for you", fmt(n.proposals)) : null,
          h("div", { class: "row", style: "margin-top:14px" },
            h("a", { class: "btn primary", href: `/api/jobs/${id}/notebook.md`, download: "" }, "Export Markdown"),
            h("a", { class: "btn", href: `/api/jobs/${id}/notebook.md?answers=0`, download: "" }, "Without checkpoint answers"),
            h("a", { class: "btn", href: "/read/" + id }, "Read")))),
      running ? h("div", { class: "msg", id: "nb-batch" }, `Writing questions for your highlights: ${batch.done} of ${batch.total}. `,
        h("button", { class: "text", onclick: (e) => once(e.currentTarget, () => ask("/stop", { method: "POST" })) }, "Stop")) : null,
      batch && batch.error ? h("div", { class: "msg" }, "The questions were not all written: " + batch.error) : null,
      band("The book", target({ on: "book" }, data.note && data.note.text, "Add a note on the book"),
        propose(all, { book: true }, `Propose a question for each of the ${all} highlight${all === 1 ? "" : "s"} that has none`)),
      data.chapters.filter((c) => c.sections.length || c.note || c.loose.length).map((c) => band(c.title,
        c.sections.length !== 1 || c.note ? target({ on: "chapter", chapter: c.index }, c.note && c.note.text, "Add a note on this chapter") : null,
        bare(c) !== all ? propose(bare(c), { chapter: c.index }, `Propose questions for this chapter's ${bare(c)} highlight${bare(c) === 1 ? "" : "s"} without one`) : null,
        c.loose.map(item), c.sections.map((s) => section(c, s)))));
    tidy();
  }
  function tidy() {                     // a label must not run into a chapter title that reaches down beside it: there it stays in the text
    for (const part of body.querySelectorAll(".band")) {
      const title = part.querySelector("h2").getBoundingClientRect().bottom;
      for (const a of part.querySelectorAll(".ans")) a.classList.toggle("tight", a.getBoundingClientRect().top < title + 8);
    }
  }
  load();
}
