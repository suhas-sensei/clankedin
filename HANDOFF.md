# HANDOFF: Resume-Tailoring + Cold-DM Pipeline

This file is the full context for the resume-tailoring and cold-DM workflow Suhas built across many JDs. On a fresh machine or a new Claude session, paste this whole file at the start of a conversation and Claude will pick up exactly where this one left off.

---

## What this project does

For every JD or hiring post Suhas wants to apply to, the workflow produces:

1. A **tailored resume PDF** rendered from `resume.html` via headless Chrome.
2. A **cold DM / cover-letter / application email** matching the target's tone and channel.

The resume edits follow a strict set of rules so the resume stays coherent and the cold-DM tone stays consistent. Those rules live in `~/.claude/projects/-home-sensei-projects-job-applier/memory/` on this machine, and are reproduced verbatim below so they travel with this file.

---

## Setup on a new machine

```bash
# clone the repo
git clone <this repo url>
cd job-applier

# tools needed
sudo apt-get install -y google-chrome-stable poppler-utils python3
# (or use whatever Chrome / Chromium is available; pdftoppm comes from poppler-utils for previewing)
```

**Render a PDF from the current resume.html:**
```bash
google-chrome --headless --disable-gpu --no-sandbox --no-pdf-header-footer \
  --print-to-pdf=resume.pdf resume.html
# then for a preview image:
pdftoppm -r 140 -png resume.pdf preview
```

---

## File inventory

- `resume.html`: the single source of truth. All tailoring happens here. Each new target gets the same file edited in place, then re-rendered.
- `cover_letter_*.html`: cover letters for specific targets, rendered the same way.
- `Suhas_Ghosal_<Company>_<Role>.pdf`: output artifacts, one per target.
- `Suhas_Ghosal_XenonSeven_CoverLetter.txt`: scratch pad for in-progress DM drafts.
- `freelance_forhire_*.csv`: Reddit scraper output.
- `HANDOFF.md`: this file.

---

## The Reddit scraper

For pulling r/forhire-style posts as a hit list:

```python
import time, urllib.request, urllib.parse, json, csv
from datetime import datetime, timedelta, timezone

SUB = "freelance_forhire"   # or "forhire"
DAYS = 30
UA = "python:jobscout:0.1 (by u/suhas-sensei)"
cutoff = datetime.now(timezone.utc) - timedelta(days=DAYS)

def get(path, params):
    url = f"https://www.reddit.com{path}?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())["data"]

def paginate(path, base_params, max_pages=15):
    out, after = [], None
    for _ in range(max_pages):
        params = dict(base_params); params["limit"] = 100
        if after: params["after"] = after
        data = get(path, params)
        children = data.get("children", [])
        if not children: break
        out.extend(c["data"] for c in children)
        after = data.get("after")
        if not after: break
        time.sleep(1.2)
    return out

# Reddit caps listing pagination at ~1000 posts. To get more coverage,
# union multiple endpoints and dedupe by post id.
sources = [
    (f"/r/{SUB}/new.json", {}),
    (f"/r/{SUB}/top.json", {"t": "week"}),
    (f"/r/{SUB}/top.json", {"t": "month"}),
    (f"/r/{SUB}/hot.json", {}),
    (f"/r/{SUB}/search.json", {"q": 'flair_name:"Hiring"', "restrict_sr": "on", "sort": "new", "t": "month"}),
    (f"/r/{SUB}/search.json", {"q": 'flair_name:"Hiring"', "restrict_sr": "on", "sort": "top", "t": "month"}),
    (f"/r/{SUB}/search.json", {"q": "[Hiring]", "restrict_sr": "on", "sort": "new", "t": "month"}),
]

seen, posts = set(), []
for path, params in sources:
    for p in paginate(path, params):
        if p["id"] in seen: continue
        seen.add(p["id"])
        created = datetime.fromtimestamp(p["created_utc"], timezone.utc)
        if created < cutoff: continue
        flair = (p.get("link_flair_text") or "").lower()
        title = p.get("title", "")
        if flair != "hiring" and not title.lower().startswith("[hiring]"):
            continue
        posts.append({
            "created": created.isoformat(),
            "flair": p.get("link_flair_text") or "",
            "title": title,
            "author": "u/" + p.get("author", "[deleted]"),
            "link": "https://reddit.com" + p["permalink"],
        })

posts.sort(key=lambda x: x["created"], reverse=True)
with open(f"{SUB}_hiring_{DAYS}d.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["created","flair","title","author","link"])
    w.writeheader()
    for p in posts: w.writerow(p)
print(f"{len(posts)} hiring posts saved")
```

PullPush is unusable as of mid-2026 (their archive is ~12 months stale). Stick with the official Reddit JSON API + multi-source dedupe.

---

## The workflow, per target

For a regular company JD (e.g. Founder's Office at a D2C brand, or a SWE role):

1. **Read the JD.** Identify role type (engineer, founder's office, designer, etc.) and what category the company is (consumer D2C, fintech, AI-forward, ed-tech, IoT, marketplace, etc.).
2. **Edit `resume.html`** following the **Resume Tailoring Playbook** below.
3. **Render the PDF** with the Chrome headless command. Save as `Suhas_Ghosal_<Company>_<Role>.pdf`.
4. **Generate a preview** with `pdftoppm` and visually check it looks right.
5. **Write the cold DM / cover letter** following the **Cold DM Playbook** below.

For a Reddit r/forhire-style post: usually skip the resume tailoring (waste of effort for small gigs) and just write the Reddit DM following its specific style rules.

---

## Resume Tailoring Playbook

The resume has the following structure in `resume.html`:

1. **Header**: name, email, GitHub, portfolio link.
2. **Education**: Army Public School and Heritage Institute of Technology. Untouched.
3. **Skills Summary**: Languages / Frameworks / Tools / Platforms / Soft Skills (or Operations for Founder's Office targets / Design Tools for design targets).
4. **Experience**: Freelance, OneRare, OnlyDust, Starknet Outpost (Blockooms).
5. **Projects**: Invox, Rez, and one **new project per target** that mirrors the target's product surface.
6. **Extra Curricular Activities + Volunteer Experience**: untouched.

### The flavor-distribution rule (very important)

Do NOT concentrate all target-fit in the new project. Spread it:

- **Newly-added project** → 100% target-aligned.
- **One existing project (Invox or Rez, pick whichever bridges more naturally)** → 20-30% of sentences reframed toward the target's domain. Other existing project stays clean.
- **Freelance bullets** → untouched. (If switching role *category* between engineer ↔ Founder's Office ↔ design ↔ backend, the freelance title and bullets can be re-shaped to fit the category. Within a category, freelance stays stable.)
- **OneRare / OnlyDust / Blockooms** → collectively carry 20-30% of target flavor, spread across where it fits most naturally. Blockooms (onchain FPS grant) is fixed-identity for most targets; only tweak for games/simulation targets. OneRare is a Web3 food-brand community role that bends easily toward consumer/D2C/content targets. OnlyDust lists specific OSS protocol contributions; tweak one sub-clause's *framing* (e.g., "rate-limiting for consumer-billing endpoints") while keeping the protocol names factual.
- **Text length is fixed.** Swap words, don't add.

### Picking which existing project to flavor

- Fintech / invoicing / payments / compliance / marketplaces with transactions / supplier-invoice ops → tweak **Invox**.
- AI agents / trading / real-time signals / LLMs / risk / guardrails / policy engines / adaptive decisioning → tweak **Rez**.
- When both fit, pick whichever has the loosest original anchor so swapping hurts least.

### Skills Summary rule

Include **every** tech the JD names; do not self-censor. Languages, Frameworks, Tools, Platforms all get inflated to cover the JD keyword inventory. Hiring managers and ATS scanners both check this line for keyword overlap.

For Founder's Office targets, add an **Operations** line: P&L modeling, growth experiments, GTM, distribution, fundraising support, content, community.

For design targets, add a **Design Tools** line: Figma (auto-layout, variables, components, tokens), axe-core, Lighthouse, VoiceOver, TalkBack, NVDA, WCAG 2.2 AA, Storybook.

For backend/infra targets, lean Languages toward Python/Go/Java first, expand Tools with the full AWS service inventory the JD names.

### Naming the new project

Make it sound like an internal tool or platform built for that exact category. Pattern: `<CatchyName>: <One-line product subtitle> (<Key Tech>):` followed by a paragraph that mentions the JD's exact pain points (specific integrations, specific metrics, specific operational nightmares).

Always pick a `Month 'YY` that's plausible and not on the current resume.

---

## Cold DM Playbook (Soham-style for founders / cover letters)

This applies to: founder cold emails, cover letters, structured application emails to recruiters.

**Five-part structure:**

1. **tldr**: three short sentences. Format: `tldr; [Company] [funding amount] [one-clause what they do]. I've spent the last two years [pattern phrase]. I want to be on the early [team].` Funding amount required in sentence 1. If you don't have a confident public number, ask the user, don't guess.
2. **Vulnerability paragraph**: "I don't have many hobbies outside of shipping software, I'm not athletic, I don't drink, building is basically the only thing I do well. At this point I want to spend my next three years heads down on one hard problem with a lean team, and [target-specific category framing]."
3. **Background snippet**: bent version of the canonical paragraph (see below).
4. **Technical flex paragraph**: specific operator pain point named in detail ("the dashboard that tells you X is dropping in Y because Z"), followed by a long "from A to B to C to D" sweep matching the target's exact stack.
5. **Flip close**: "I'd love to be part of the early team at [Company] and help define how it builds and what it stands for. Looking forward to hearing from you soon."

### The canonical background paragraph (bend per target)

**Base form (for AI-forward, LLM-heavy, agent-building targets):**

> I have 2 years of relevant experience building full-stack AI-native products primarily policy-engine and LLM-agent driven at Invox (https://invox-solana.vercel.app/), Rez (https://rezlabs.org/), and Blockooms ($3K Starknet seed grant), alongside open-source contributions into Paystell. DEXs like Hyperliquid, Scaffold-Stark, ZeroXbridge, and the Flex NFT Marketplace, as a part of their early teams where I helped ship policy engines, configurable approval flows, and LLM-agent guardrails against noisy real-world data.

**Fixed (never edit):** project names, links, "$3K Starknet seed grant", OSS list, the period after Paystell (it's intentional), "as a part of their early teams where I helped ship", "2 years of relevant experience".

**Bendable phrases per target type:**

- **AI-forward:** keep base form.
- **Consumer / D2C / Marketplace / Founder's Office:** "full-stack products primarily policy-engine and workflow-driven" + closing "policy engines, configurable approval and subscription flows, and rule-based decisioning against noisy real-world data".
- **Backend / Infra:** "full-stack products primarily backend-service and policy-engine driven" + closing "REST APIs and microservice boundaries, configurable approval flows, and data-pipeline guardrails against noisy real-world data".
- **Fintech / Compliance / Identity:** keep "AI-native" + "policy engines, configurable approval flows, and LLM-agent guardrails for identity, compliance, or transaction decisions against noisy real-world data".
- **Ed-tech / Connected-device / IoT:** "full-stack products primarily device-connectivity and policy-engine driven" + closing "policy engines, device-sync and approval flows, and guardrails against noisy real-world data" (or "real-world sensor data" if telemetry-heavy).

Hard rule: never invent skills. If a bent version feels forced, revert to the base form.

---

## Reddit cold-DM style (different from Soham-style)

For r/forhire and r/freelance_forhire posts:

- **Skip the "hey" preamble.**
- **Do NOT open with a tech-stack token.** Leading with "next.js, supabase, ..." reads as recruiter-spam keyword cloud. Open with a **verb or practice statement** instead: "been running claude code first-class for the last year on python fastapi backends with strict TDD..." or "shipped two production fastapi backends in...".
- **Never use plus signs** for joining tech. Use commas or "and".
- **Never paste product URLs** (rezlabs.org, invox-solana.vercel.app, etc.). Describe in one phrase and offer GitHub as the proof handle: `github at suhas-sensei has the code`.
- **Lowercase, 2-3 short sentences max.** Reddit voice, not corporate.
- **No em dashes** (per the global em-dash rule).

---

## Global writing rules (apply everywhere)

1. **NEVER use em dashes (em dash U+2014) or en dashes (en dash U+2013).** Use commas, periods, parentheses, or rephrase. Hyphen is fine for compound words. Number ranges like `2023-2024` are fine. Em dashes are an AI-text tell and the user is specifically avoiding them.
2. **Never invent skills or experience.** All resume tailoring must describe genuinely shipped work. Bending framing is fine; fabrication is not.
3. **Cover letter PDFs** use Liberation Serif at 10.5pt, 0.65in margins, justified text. One page max. Same render command as resume.

---

## Memory files (the source of truth for these rules)

These live at `~/.claude/projects/-home-sensei-projects-job-applier/memory/` on this machine. The full text of each rule is inlined above so this HANDOFF.md is self-contained. To restore them as actual memory on a new machine, copy that directory to the equivalent path under `~/.claude/projects/-home-<projectname>/memory/`.

Files:
- `MEMORY.md`: index pointing to the others
- `feedback_no_em_dashes.md`
- `feedback_full_jd_coverage.md`
- `reference_cold_dm_background_snippet.md`
- `feedback_short_background_paragraph.md`
- `feedback_cold_dm_tldr_format.md`
- `feedback_target_flavor_distribution.md`
- `feedback_reddit_cold_dm_style.md`

---

## Quick reference: render commands

```bash
# render resume
google-chrome --headless --disable-gpu --no-sandbox --no-pdf-header-footer \
  --print-to-pdf=resume.pdf resume.html

# save target-named copy
cp resume.pdf "Suhas_Ghosal_<Company>_<Role>.pdf"

# preview as png
pdftoppm -r 140 -png resume.pdf preview
# produces preview-1.png, preview-2.png

# verify no em dashes
grep -c "$(printf '\xe2\x80\x94')" resume.html  # should be 0
```

---

## How to use this file on a new machine

Two options:

**Option A (lightweight):** Paste this entire HANDOFF.md as the first message in a fresh Claude conversation on the new PC. Claude reads the rules, picks up the project state, and you continue with "next JD: <paste JD>" exactly like before. No memory transfer needed; Claude builds new memory in the new project location based on what it reads here.

**Option B (full state):** Copy the `~/.claude/projects/-home-sensei-projects-job-applier/memory/` directory to the equivalent path on the new PC. Claude will see the same memory and the same project. Same workflow as before.

Either way, `git pull` to get the latest `resume.html` and the per-target PDFs.
