#!/usr/bin/env node

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const companyInput = process.argv.slice(2).join(" ").trim();
if (!companyInput) {
  console.error("Usage: node delete_saved_company.js <company>");
  process.exit(1);
}

const contentPath = path.join(__dirname, "content.js");
const source = fs.readFileSync(contentPath, "utf8");

function normalize(value) {
  return String(value || "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
}

const startToken = "const DRAFTS = ";
const endToken = "\n\nconst DELETED_KEY";
const start = source.indexOf(startToken);
const end = source.indexOf(endToken);

if (start === -1 || end === -1 || end <= start) {
  console.error("Could not locate DRAFTS block in content.js");
  process.exit(1);
}

const draftsLiteral = source.slice(start + startToken.length, end).replace(/;\s*$/, "");
const context = {};
vm.createContext(context);
const drafts = vm.runInContext(`(${draftsLiteral})`, context);
const query = normalize(companyInput);

const nextDrafts = drafts.filter((draft) => {
  const company = normalize(draft.company);
  const role = normalize(draft.role);
  const keys = (draft.keys || []).map(normalize);
  return !(company === query || role === query || keys.some((key) => key === query));
});

if (nextDrafts.length === drafts.length) {
  console.error(`No matching company found for: ${companyInput}`);
  process.exit(1);
}

const removed = drafts.filter((draft) => !nextDrafts.includes(draft)).map((draft) => draft.company);
const replacement = `const DRAFTS = ${JSON.stringify(nextDrafts, null, 2)};`;
const updated = source.slice(0, start) + replacement + source.slice(end);
fs.writeFileSync(contentPath, updated, "utf8");

console.log(`Removed from content.js: ${removed.join(", ")}`);
console.log("Reload the extension in chrome://extensions and refresh Gmail.");
