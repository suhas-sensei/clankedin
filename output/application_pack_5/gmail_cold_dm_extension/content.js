const EXPERIENCE_LINE =
  "Built in early teams, took Blockooms from a $3K seed grant to $100K in grant interest, and worked on Larp handling ~$40-200K ADTV, so I understand the ownership and pace startups need.";

const DRAFTS = [
  {
    keys: ["oviguide", "ovi guide"],
    company: "Oviguide",
    role: "SDE Intern",
    defaultName: "Gunveer",
    problem:
      "The problem felt familiar. Most students still pick colleges from old cutoff PDFs, YouTube opinions, and WhatsApp advice, so a cleaner decision layer for JoSAA, CSAB, VITEEE, and state counseling is exactly the kind of product I wish existed earlier.",
    focus: "Backend systems, data workflows, and AI product tooling",
    why:
      "Built 20+ backend services with Python, FastAPI, Django, Node.js, PostgreSQL, Redis, Docker, and AWS. A few of my projects also line up with the backend, data, and recommendation workflows you are building."
  },
  {
    keys: ["curately", "curately ai"],
    company: "Curately AI",
    role: "Java Backend Engineer",
    defaultName: "Manish",
    problem:
      "The problem felt familiar. Hiring platforms live or die on clean backend systems, reliable integrations, and fast data flows, so Curately's backend-heavy work around scalable hiring workflows stood out to me.",
    focus: "Backend systems, API design, and distributed data workflows",
    why:
      "Built 20+ backend services with Python, FastAPI, Django, Node.js, PostgreSQL, Redis, Docker, Kafka-style queues, and AWS. A few of my projects also line up with the microservices, APIs, and system design work you are building."
  },
  {
    keys: ["radiansys", "radiansys inc"],
    company: "Radiansys",
    role: "MLOps Engineer",
    defaultName: "Neeraj",
    problem:
      "The problem felt familiar. ML workflows usually break before the model, in messy SQL, stale pipelines, and hard-to-debug data issues, so the Radiansys role around ADF, Databricks, and pipeline debugging caught my eye.",
    focus: "Backend systems, SQL-heavy data workflows, and AI product tooling",
    why:
      "Built 20+ backend services with Python, FastAPI, Django, Node.js, PostgreSQL, Redis, Docker, and AWS. A few of my projects also line up with the SQL, data-pipeline, debugging, and ML workflow support you are looking for."
  },
  {
    keys: ["acrosstek", "acrosstek tm"],
    company: "ACROSSTEK",
    role: "Computer Vision Engineer",
    defaultName: "Ambar",
    problem:
      "The problem felt familiar. Computer vision products depend as much on data prep, evaluation, and deployment discipline as model training, so ACROSSTEK's work across detection, OCR, segmentation, and video analytics stood out.",
    focus: "Backend systems, data workflows, and AI model tooling",
    why:
      "Built 20+ backend services with Python, FastAPI, Django, Node.js, PostgreSQL, Redis, Docker, and AWS. A few of my projects also line up with the dataset, evaluation, model-serving, and product workflow demands you are hiring for."
  },
  {
    keys: ["turing"],
    company: "Turing",
    role: "Remote Software Engineer - Rust",
    defaultName: "Jonathan",
    problem:
      "The problem felt familiar. LLM coding benchmarks need real repositories, reproducible environments, and clear test signals, not vague tasks, so Turing's work on verifiable SWE datasets immediately matched how I like to build.",
    focus: "Backend systems, open-source workflows, and AI evaluation tooling",
    why:
      "Built 20+ backend services with Python, FastAPI, Django, Node.js, PostgreSQL, Redis, Docker, and AWS. A few of my projects also line up with the repository triage, Docker setup, test coverage, and agent-evaluation workflows you are building."
  }
];

const DELETED_KEY = "clankedin-cold-dm-deleted-companies";

function deletedCompanies() {
  try {
    return JSON.parse(localStorage.getItem(DELETED_KEY)) || [];
  } catch (error) {
    return [];
  }
}

function saveDeletedCompanies(values) {
  localStorage.setItem(DELETED_KEY, JSON.stringify([...new Set(values)]));
}

function activeDrafts() {
  const deleted = new Set(deletedCompanies());
  return DRAFTS.filter((draft) => !deleted.has(normalize(draft.company)));
}

function normalize(value) {
  return String(value || "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
}

function findDraft(companyInput) {
  const query = normalize(companyInput);
  const drafts = activeDrafts();
  if (!query) return drafts[0] || null;
  return drafts.find((draft) => {
    const company = normalize(draft.company);
    const role = normalize(draft.role);
    return (
      company === query ||
      role === query ||
      draft.keys.some((key) => {
        const normalizedKey = normalize(key);
        return normalizedKey === query;
      })
    );
  }) || null;
}

function completeCompany(value) {
  const query = normalize(value);
  const drafts = activeDrafts();
  if (!query) return drafts[0] ? drafts[0].company : value;
  const draft = drafts.find((item) => {
    const company = normalize(item.company);
    return company.startsWith(query) || item.keys.some((key) => normalize(key).startsWith(query));
  });
  return draft ? draft.company : value;
}

function companySuggestion(value) {
  const completed = completeCompany(value);
  if (!value || completed === value) return "";
  return completed.toLowerCase().startsWith(value.toLowerCase()) ? completed.slice(value.length) : completed;
}

function completeName(value, draft) {
  const query = normalize(value);
  const savedNames = activeDrafts().map((item) => item.defaultName).filter(Boolean);
  if (!query) return (draft && draft.defaultName) || savedNames[0] || value;
  const currentSaved = draft && draft.defaultName ? draft.defaultName : "";
  if (normalize(currentSaved).startsWith(query)) return currentSaved;
  return savedNames.find((saved) => normalize(saved).startsWith(query)) || value;
}

function nameSuggestion(value, draft) {
  const completed = completeName(value, draft);
  if (!value || completed === value) return "";
  return completed.toLowerCase().startsWith(value.toLowerCase()) ? completed.slice(value.length) : completed;
}

function cleanName(value) {
  let name = String(value || "").trim();
  name = name.replace(/^["']|["']$/g, "");
  name = name.replace(/\s+/g, " ");
  if (!name || name.includes("@")) return "";
  return name.split(" ")[0] || "";
}

function detectNameFromGmail() {
  const selectors = [
    ".gD[name]",
    ".gD[data-hovercard-id]",
    "[email][name]",
    ".go"
  ];
  for (const selector of selectors) {
    const node = document.querySelector(selector);
    if (!node) continue;
    const name = cleanName(node.getAttribute("name") || node.textContent);
    if (name) return name;
  }

  const text = document.body.innerText || "";
  const match = text.match(/^From:\s*([A-Z][A-Za-z .'-]{1,60})/m);
  return cleanName(match && match[1]) || "there";
}

function buildMessage(name, draft) {
  const firstName = cleanName(name) || "there";
  return `Hi ${firstName},

I could write a long paragraph about why I'd be a great fit for your team, but I know your inbox is probably full of those.

${draft.problem}

So here's a quick snapshot of me:

Degree: B.Tech, Electrical Engineering
Focus: ${draft.focus}
Experience: ${EXPERIENCE_LINE}
Why ${draft.company}: ${draft.why}

I've attached my resume for the ${draft.role} role at ${draft.company}. Thanks for taking the time to read, hoping to speak more on this on a call!

Best,
Suhas`;
}

function renderPanel() {
  if (document.getElementById("clankedin-cold-dm-panel")) return;

  const panel = document.createElement("aside");
  panel.id = "clankedin-cold-dm-panel";
  panel.innerHTML = `
    <div class="clankedin-head">
      <strong>Cold DM</strong>
      <div class="clankedin-window-actions">
        <button type="button" id="clankedin-clear">Clear</button>
        <button type="button" id="clankedin-delete-saved">Delete</button>
        <button type="button" id="clankedin-minimize" title="Minimize">-</button>
        <button type="button" id="clankedin-close" title="Hide">x</button>
      </div>
    </div>
    <div class="clankedin-body">
      <label>Company</label>
      <div class="clankedin-search-row">
        <div class="clankedin-complete-field">
          <input id="clankedin-company" type="text" list="clankedin-company-list" placeholder="Company" autocomplete="off">
          <span id="clankedin-company-ghost" class="clankedin-ghost"></span>
          <span id="clankedin-company-measure" class="clankedin-measure"></span>
        </div>
        <button type="button" id="clankedin-search">Search</button>
      </div>
      <datalist id="clankedin-company-list"></datalist>
      <div id="clankedin-match"></div>
      <label>Name</label>
      <div class="clankedin-name-row">
        <div class="clankedin-complete-field">
          <input id="clankedin-name" type="text" autocomplete="off">
          <span id="clankedin-name-ghost" class="clankedin-ghost"></span>
          <span id="clankedin-name-measure" class="clankedin-measure"></span>
        </div>
        <button type="button" id="clankedin-use-saved">Saved</button>
      </div>
      <label>Draft</label>
      <textarea id="clankedin-output" spellcheck="false"></textarea>
      <div class="clankedin-actions">
        <span id="clankedin-count"></span>
        <div class="clankedin-action-buttons">
          <button type="button" id="clankedin-copy">Copy</button>
        </div>
      </div>
    </div>
  `;
  document.body.appendChild(panel);

  const company = panel.querySelector("#clankedin-company");
  const companyGhost = panel.querySelector("#clankedin-company-ghost");
  const companyMeasure = panel.querySelector("#clankedin-company-measure");
  const name = panel.querySelector("#clankedin-name");
  const nameGhost = panel.querySelector("#clankedin-name-ghost");
  const nameMeasure = panel.querySelector("#clankedin-name-measure");
  const output = panel.querySelector("#clankedin-output");
  const count = panel.querySelector("#clankedin-count");
  const copy = panel.querySelector("#clankedin-copy");
  const clear = panel.querySelector("#clankedin-clear");
  const deleteSaved = panel.querySelector("#clankedin-delete-saved");
  const useSaved = panel.querySelector("#clankedin-use-saved");
  const search = panel.querySelector("#clankedin-search");
  const match = panel.querySelector("#clankedin-match");
  const minimize = panel.querySelector("#clankedin-minimize");
  const close = panel.querySelector("#clankedin-close");
  let currentDraft = null;
  let nameTouched = false;

  function setGhost(input, ghost, measure, suggestion) {
    measure.textContent = input.value;
    ghost.textContent = suggestion;
    ghost.style.left = `${8 + measure.offsetWidth}px`;
  }

  function updateGhosts() {
    setGhost(company, companyGhost, companyMeasure, companySuggestion(company.value));
    setGhost(name, nameGhost, nameMeasure, nameSuggestion(name.value, currentDraft || findDraft(company.value)));
  }

  function renderCompanyOptions() {
    const list = panel.querySelector("#clankedin-company-list");
    list.innerHTML = activeDrafts()
      .map((draft) => `<option value="${draft.company.replace(/"/g, "&quot;")}"></option>`)
      .join("");
  }

  function update() {
    const draft = findDraft(company.value);
    currentDraft = draft;
    if (!company.value.trim()) {
      output.value = "";
      count.textContent = "0 chars";
      match.textContent = "Write a company name to load a saved draft";
      match.className = "";
      copy.disabled = true;
      updateGhosts();
      return;
    }
    if (!draft) {
      const saved = activeDrafts().map((item) => item.company).join(", ") || "none";
      output.value = `No saved draft for this company yet. Saved companies: ${saved}.`;
      count.textContent = "0 chars";
      match.textContent = "No local match";
      match.className = "clankedin-match-missing";
      copy.disabled = true;
      updateGhosts();
      return;
    }
    const message = buildMessage(name.value, draft);
    output.value = message;
    count.textContent = `${message.length} chars`;
    match.textContent = `Showing saved draft for ${draft.company} (${draft.role})`;
    match.className = "clankedin-match-ok";
    copy.disabled = !nameTouched || !name.value.trim();
    updateGhosts();
  }

  function useSavedName() {
    const draft = findDraft(company.value);
    if (!draft) return;
    name.value = draft.defaultName || "there";
    nameTouched = true;
    update();
  }

  function clearCurrentInputs() {
    company.value = "";
    name.value = "";
    output.value = "";
    count.textContent = "0 chars";
    match.textContent = "Write a company name to load a saved draft";
    match.className = "";
    currentDraft = null;
    nameTouched = false;
    copy.disabled = true;
    updateGhosts();
  }

  function deleteCurrentDraft() {
    const draft = currentDraft || findDraft(company.value);
    if (!draft) return;
    const ok = window.confirm(`Delete ${draft.company} from saved extension drafts on this browser?`);
    if (!ok) return;
    saveDeletedCompanies([...deletedCompanies(), normalize(draft.company)]);
    renderCompanyOptions();
    clearCurrentInputs();
    match.textContent = `${draft.company} deleted from saved searches in this browser`;
    match.className = "clankedin-match-missing";
  }

  company.value = "";
  name.value = "";
  renderCompanyOptions();
  update();

  company.addEventListener("input", update);
  company.addEventListener("change", useSavedName);
  company.addEventListener("keydown", (event) => {
    if (event.key !== "Tab") return;
    const completed = completeCompany(company.value);
    if (completed !== company.value) {
      event.preventDefault();
      company.value = completed;
      useSavedName();
      company.setSelectionRange(company.value.length, company.value.length);
    }
  });
  search.addEventListener("click", useSavedName);
  name.addEventListener("input", () => {
    nameTouched = true;
    update();
  });
  name.addEventListener("keydown", (event) => {
    if (event.key !== "Tab") return;
    const completed = completeName(name.value, currentDraft || findDraft(company.value));
    if (completed !== name.value) {
      event.preventDefault();
      name.value = completed;
      nameTouched = true;
      update();
      name.setSelectionRange(name.value.length, name.value.length);
    }
  });
  useSaved.addEventListener("click", useSavedName);
  minimize.addEventListener("click", () => {
    panel.classList.toggle("clankedin-minimized");
    minimize.textContent = panel.classList.contains("clankedin-minimized") ? "+" : "-";
  });
  copy.addEventListener("click", async () => {
    await navigator.clipboard.writeText(output.value);
    copy.textContent = "Copied";
    setTimeout(() => {
      copy.textContent = "Copy";
    }, 1200);
  });
  clear.addEventListener("click", clearCurrentInputs);
  deleteSaved.addEventListener("click", deleteCurrentDraft);
  close.addEventListener("click", () => {
    panel.hidden = true;
  });
  makePanelDraggable(panel);
}

function makePanelDraggable(panel) {
  const handle = panel.querySelector(".clankedin-head");
  let startX = 0;
  let startY = 0;
  let startLeft = 0;
  let startTop = 0;
  let dragging = false;

  handle.addEventListener("mousedown", (event) => {
    if (event.target.closest("button")) return;
    const rect = panel.getBoundingClientRect();
    dragging = true;
    startX = event.clientX;
    startY = event.clientY;
    startLeft = rect.left;
    startTop = rect.top;
    panel.style.left = `${rect.left}px`;
    panel.style.top = `${rect.top}px`;
    panel.style.right = "auto";
    panel.style.bottom = "auto";
    document.body.classList.add("clankedin-dragging");
    event.preventDefault();
  });

  document.addEventListener("mousemove", (event) => {
    if (!dragging) return;
    const width = panel.offsetWidth;
    const height = panel.offsetHeight;
    const left = Math.min(Math.max(8, startLeft + event.clientX - startX), window.innerWidth - width - 8);
    const top = Math.min(Math.max(8, startTop + event.clientY - startY), window.innerHeight - height - 8);
    panel.style.left = `${left}px`;
    panel.style.top = `${top}px`;
  });

  document.addEventListener("mouseup", () => {
    if (!dragging) return;
    dragging = false;
    document.body.classList.remove("clankedin-dragging");
  });
}

function addLauncher() {
  if (document.getElementById("clankedin-cold-dm-launcher")) return;
  const launcher = document.createElement("button");
  launcher.id = "clankedin-cold-dm-launcher";
  launcher.type = "button";
  launcher.textContent = "Cold DM";
  launcher.addEventListener("click", () => {
    renderPanel();
    document.getElementById("clankedin-cold-dm-panel").hidden = false;
  });
  document.body.appendChild(launcher);
}

addLauncher();
renderPanel();
