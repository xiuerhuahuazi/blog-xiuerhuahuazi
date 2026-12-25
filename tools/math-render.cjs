"use strict";
const fs = require("node:fs");
const katex = require("katex");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
if (!Array.isArray(input) || input.length > 10000) throw new Error("invalid formula batch");
const result = input.map(({tex, display}, index) => {
  if (typeof tex !== "string" || tex.length > 16000 || typeof display !== "boolean") {
    return {error: "invalid or oversized formula"};
  }
  try {
    // Keep author-provided TeX local and fail the build on unsupported commands.
    if (/\\(?:href|url|includegraphics|htmlClass|htmlId|htmlStyle|htmlData)\b/.test(tex))
      throw new Error("external resources and HTML extensions are not allowed in math");
    return {html: katex.renderToString(tex, {
      displayMode: display, output: "htmlAndMathml", throwOnError: true,
      trust: () => {throw new Error("untrusted KaTeX command");}, strict: "error", maxExpand: 1000, maxSize: 20, macros: {}
    })};
  } catch (err) {
    return {error: String(err.message || err)};
  }
});
process.stdout.write(JSON.stringify(result));
