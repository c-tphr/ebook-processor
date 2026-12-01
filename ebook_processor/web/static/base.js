/* What every script of the app shares: building an element, and asking the app.

     App.h(tag, attrs, ...kids)   an element. `class` is the class name, `html` the inner HTML (for text the app
                                  made itself), a key that starts with "on" a listener; null and false are left
                                  out, among the attributes and among the children alike.
     App.api(path, options)       a request to /api, with the header that says it comes from the app's own page.
                                  `options.json` is sent as JSON. An answer that is an error is thrown, with the
                                  app's message, its `status` and its `data`. An answer that worked but cannot be
                                  read is thrown too, and written to the console with its path and the error.
     App.outlives(body)           whether a request with this body can be sent with `keepalive`
     App.put(el, ...kids)         put these children in place of the element's own; arrays are flattened, and null
                                  and false are left out.
     App.notice(text, options)    a quiet notice at the edge of the window, in place of an alert: what failed, or
                                  what was done. `options`: `label` and `action` (a button), `bad` (a refusal or a
                                  failure), `at` (its place: a notice replaces the one of the same place, so two of
                                  different places may stand at once), `ms` (how long it stays).

   Loaded first by both pages. Each script takes what it needs under its own short names (h or el; api or call). */
"use strict";
window.App = (() => {
  // set as a property of the element, not as an attribute: an attribute would only give the first value
  const AS_PROPERTY = new Set(["checked", "disabled", "value", "hidden", "readOnly"]);
  function h(tag, attrs, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k === "class") el.className = v; else if (k === "html") el.innerHTML = v; else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
      else if (AS_PROPERTY.has(k)) el[k] = v; else el.setAttribute(k, v === true ? "" : v);
    }
    for (const kid of kids.flat(Infinity)) if (kid != null && kid !== false) el.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
    return el;
  }
  // Whether a request with this body can be sent with keepalive. A browser lets the keepalive requests in flight
  // carry 64 KiB between them, counted in bytes, and refuses a larger one outright, at any time. A larger body is
  // sent as an ordinary request, which a page that closes may cut off.
  const outlives = (body) => new TextEncoder().encode(body).length < 60000;
  async function api(path, options = {}) {
    const headers = { "X-Ebook-Processor": "1", ...(options.headers || {}) };
    if (options.json !== undefined) { options.body = JSON.stringify(options.json); headers["Content-Type"] = "application/json"; }
    if (options.keepalive && options.body && !outlives(options.body)) options.keepalive = false;
    const response = await fetch("/api" + path, { ...options, headers });
    let data;
    try { data = await response.json(); } catch (error) {
      // A body that cannot be parsed was cut off on its way. Thrown even for a 2xx status: a caller that went on
      // with `undefined` would draw an empty page as if the app had nothing to show.
      if (response.ok) {
        console.warn(`ebook-processor: an unreadable answer to /api${path} (${error && error.name}: ${error && error.message})`);
        throw new Error("The app gave an unreadable answer.");
      }
      data = { error: "The app gave an unreadable answer." };
    }
    if (!response.ok) throw Object.assign(new Error(data.error || response.statusText), { status: response.status, data });
    return data;
  }
  const style = document.createElement("style");
  style.textContent = `.notice { position: fixed; right: 18px; bottom: 18px; z-index: 60; max-width: min(420px, calc(100vw - 36px));
    background: var(--ink, #121212); color: var(--paper, #ebebeb); padding: 10px 14px; display: flex; gap: 14px; align-items: center;
    font: 14px/1.3 var(--grot, system-ui, sans-serif); }
  .notice[data-at=reader] { bottom: 74px; z-index: 18; }
  .notice.bad { border-left: 4px solid var(--blue, #1f4fd1); }
  .notice button { font: 12px/1 var(--mono, monospace); letter-spacing: 0.06em; text-transform: uppercase; background: transparent;
    color: var(--paper, #ebebeb); border: 1px solid var(--paper, #ebebeb); border-radius: 0; padding: 7px 9px; cursor: pointer; flex: none; }
  .notice button:hover { background: var(--paper, #ebebeb); color: var(--ink, #121212); }`;
  document.head.append(style);
  const timers = new Map();
  function notice(text, options = {}) {
    const at = options.at || "page";
    document.querySelector(`.notice[data-at="${at}"]`)?.remove(); clearTimeout(timers.get(at));
    const box = h("div", { class: "notice" + (options.bad ? " bad" : ""), role: options.bad ? "alert" : "status", "data-at": at },
      h("span", {}, text), options.action ? h("button", { type: "button", onclick: () => { box.remove(); options.action(); } }, options.label) : null);
    document.body.append(box);
    timers.set(at, setTimeout(() => box.remove(), options.ms || (options.action ? 15000 : options.bad ? 8000 : 4000)));
    return box;
  }
  const put = (el, ...kids) => el.replaceChildren(...kids.flat(Infinity).filter((k) => k != null && k !== false));
  return { h, api, put, notice, outlives };
})();
