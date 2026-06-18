from __future__ import annotations

import re
from typing import Any


def normalize(text: str | None) -> str:
    return re.sub(r"\s+", " ", (text or "").casefold()).strip()


def contains_any(haystack: str, needles: list[str]) -> list[str]:
    found: list[str] = []
    for needle in needles:
        if normalize(needle) in haystack:
            found.append(needle)
    return found


def experience_rejections(text: str) -> list[str]:
    hits: list[str] = []
    for match in re.finditer(r"\b([4-9]|1[0-9])\s*\+?\s*(?:years|yrs)\b", text):
        hits.append(match.group(0))
    return hits


def score_job(job: dict[str, Any], preferences: dict[str, Any]) -> dict[str, Any]:
    title = normalize(job.get("title"))
    company = normalize(job.get("company"))
    location = normalize(job.get("location"))
    description = normalize(job.get("description"))
    combined = " ".join([title, company, location, description])

    reject_hits = contains_any(combined, preferences.get("reject_if_mentions", []))
    reject_hits.extend(experience_rejections(combined))
    downrank_hits = contains_any(combined, preferences.get("downrank_if_mentions", []))

    target_title_hits = contains_any(title, preferences.get("target_roles", []))
    target_body_hits = contains_any(combined, preferences.get("target_roles", []))
    secondary_title_hits = contains_any(title, preferences.get("secondary_roles", []))
    secondary_body_hits = contains_any(combined, preferences.get("secondary_roles", []))
    high_priority_hits = contains_any(combined, preferences.get("high_priority_keywords", []))
    boost_hits = contains_any(combined, preferences.get("boost_if_mentions", []))
    skill_hits = contains_any(combined, preferences.get("strong_skills", []))
    domain_hits = contains_any(combined, preferences.get("technical_domains", []))
    company_type_hits = contains_any(combined, preferences.get("preferred_company_types", []))
    location_hits = contains_any(location, preferences.get("preferred_location", []))

    score = 0
    score += 20 * len(set(target_title_hits))
    score += 8 * len(set(target_body_hits))
    score += 12 * len(set(secondary_title_hits))
    score += 5 * len(set(secondary_body_hits))
    score += min(60, 5 * len(set(high_priority_hits)))
    score += min(70, 4 * len(set(boost_hits)))
    score += min(50, 3 * len(set(skill_hits)))
    score += min(40, 3 * len(set(domain_hits)))
    score += 10 * len(set(company_type_hits))
    score += 8 * len(set(location_hits))

    if "remote" in location or "remote" in combined:
        score += 15
    if job.get("easy_apply"):
        score += 10

    score -= min(45, 12 * len(set(downrank_hits)))

    if reject_hits:
        verdict = "reject"
        score = min(score, 20)
    elif score >= 95:
        verdict = "strong"
    elif score >= 65:
        verdict = "good"
    elif score >= 40:
        verdict = "maybe"
    else:
        verdict = "weak"

    return {
        "score": score,
        "verdict": verdict,
        "reject_hits": sorted(set(reject_hits)),
        "downrank_hits": sorted(set(downrank_hits)),
        "target_role_hits": sorted(set(target_title_hits + target_body_hits)),
        "secondary_role_hits": sorted(set(secondary_title_hits + secondary_body_hits)),
        "high_priority_hits": sorted(set(high_priority_hits)),
        "boost_hits": sorted(set(boost_hits)),
        "skill_hits": sorted(set(skill_hits)),
        "domain_hits": sorted(set(domain_hits)),
        "company_type_hits": sorted(set(company_type_hits)),
        "location_hits": sorted(set(location_hits)),
    }

