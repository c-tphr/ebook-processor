// The checks of the hand-written scripts of the app's pages. Run from the repository's root:
//   npm ci --prefix tools/lint
//   tools/lint/node_modules/.bin/eslint -c tools/lint/eslint.config.mjs ebook_processor/web/static --max-warnings 20
// editor.js is built from editor/ and is not checked here.

// The one inline script of a page, with every character before it replaced by nothing but its line breaks, so that
// a message names the page's own line.
const page = {
  meta: { name: "page-script" },
  preprocess(text) {
    const open = text.lastIndexOf("<script>");
    const close = text.indexOf("</script>", open);
    if (open < 0 || close < 0) return [];
    const before = text.slice(0, open + "<script>".length).replace(/[^\n]/g, "");
    return [{ text: before + text.slice(open + "<script>".length, close), filename: "page.js" }];
  },
  postprocess(messages) {
    return messages.flat();
  },
  supportsAutofix: false,
};

// What a browser gives every page, as far as these scripts use it.
const browser = Object.fromEntries([
  "window", "document", "navigator", "location", "history", "localStorage", "sessionStorage", "console", "fetch",
  "setTimeout", "clearTimeout", "setInterval", "clearInterval", "requestAnimationFrame", "cancelAnimationFrame",
  "queueMicrotask", "alert", "confirm", "prompt", "getComputedStyle", "matchMedia", "getSelection", "scrollTo",
  "addEventListener", "removeEventListener", "innerWidth", "innerHeight", "devicePixelRatio", "performance",
  "URL", "URLSearchParams", "Blob", "File", "FileReader", "FormData", "Headers", "Request", "Response",
  "AbortController", "TextEncoder", "TextDecoder", "Event", "CustomEvent", "KeyboardEvent", "MouseEvent",
  "Node", "Element", "HTMLElement", "HTMLInputElement", "HTMLTextAreaElement", "DocumentFragment", "Range",
  "NodeFilter", "MutationObserver", "ResizeObserver", "IntersectionObserver", "DOMParser", "Intl", "CSS",
  "Image", "BroadcastChannel", "structuredClone", "crypto", "screen", "print", "open", "close", "Option",
  "DataTransfer", "ClipboardItem", "EventSource", "WebSocket", "Worker", "caches", "indexedDB", "scrollY", "scrollX",
  "parent", "top", "dispatchEvent", "Highlight",
].map(name => [name, "readonly"]));

// What base.js, settings.js, forms.js and notes.js give the other scripts of a page.
const shared = { App: "readonly", AppSettings: "readonly", QForms: "readonly", Notes: "readonly", NoteEditor: "readonly" };

const rules = {
  "no-undef": "error",
  "no-redeclare": "error",
  "no-dupe-keys": "error",
  "no-const-assign": "error",
  "no-unreachable": "error",
  "no-unused-vars": ["warn", { args: "none", caughtErrors: "none", vars: "local" }],
};

export default [
  { ignores: ["**/editor.js"] },
  { files: ["**/*.html"], processor: page },
  {
    files: ["**/*.js"],
    languageOptions: { ecmaVersion: 2023, sourceType: "script", globals: { ...browser, ...shared } },
    rules,
  },
];
