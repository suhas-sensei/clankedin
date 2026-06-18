from __future__ import annotations

import html
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from selenium.common.exceptions import (
    ElementClickInterceptedException,
    NoSuchElementException,
    StaleElementReferenceException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from clankedin.linkedin import extract_current_job, parse_job_id


DEFAULT_EMAIL = "suhas.ghosal2002@gmail.com"
DEFAULT_PHONE_COUNTRY = "India (+91)"

KNOWN_NUMERIC_ANSWERS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"notice|join(?:ing)? period|days.*join", re.I), "15"),
    (re.compile(r"overall.*experience|total.*experience|years.*experience", re.I), "3"),
    (re.compile(r"software development|software engineering", re.I), "3"),
    (re.compile(r"python", re.I), "3"),
    (re.compile(r"type\s*script|javascript|node|react|next", re.I), "2"),
    (re.compile(r"sql|postgres|mysql|database", re.I), "3"),
    (re.compile(r"aws|cloud", re.I), "2"),
    (re.compile(r"docker|kubernetes|devops", re.I), "2"),
    (re.compile(r"fastapi|django|flask|api|backend", re.I), "2"),
    (re.compile(r"graphql", re.I), "2"),
    (re.compile(r"kafka|redis|celery", re.I), "2"),
    (re.compile(r"machine learning|ml|llm|genai|ai agent|rag", re.I), "1"),
    (re.compile(r"solidity|rust|cairo|starknet|solana|web3|blockchain", re.I), "1"),
]

KNOWN_TEXT_ANSWERS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"notice|join(?:ing)? period|days.*join", re.I), "15 days"),
    (re.compile(r"email", re.I), DEFAULT_EMAIL),
    (re.compile(r"github", re.I), "https://github.com/suhas-sensei"),
    (re.compile(r"portfolio|website", re.I), "https://github.com/suhas-sensei"),
]

YES_PATTERNS = [
    re.compile(r"immediate|start.*immediately|join.*immediately", re.I),
    re.compile(r"remote|hybrid", re.I),
    re.compile(r"authorized.*work.*india|eligible.*work.*india|legally.*work.*india", re.I),
    re.compile(r"bachelor|degree|computer science|data science|related field", re.I),
    re.compile(r"professional experience|software.*work environment|internships|co-ops", re.I),
    re.compile(r"privacy policy|data processing|accurate information|dishonesty", re.I),
    re.compile(r"python|typescript|javascript|node|fastapi|django|flask|graphql|sql|postgres|aws|docker|kubernetes", re.I),
    re.compile(r"llm|genai|ai agent|rag|automation|backend|api|microservice", re.I),
]

NO_PATTERNS = [
    re.compile(r"sponsorship|visa sponsorship", re.I),
    re.compile(r"bond|training fee|unpaid", re.I),
]

UNKNOWN_BLOCKERS = [
    re.compile(r"current ctc|current compensation|current salary", re.I),
    re.compile(r"expected ctc|expected compensation|expected salary", re.I),
    re.compile(r"phone|mobile", re.I),
    re.compile(r"address", re.I),
]


@dataclass
class ApplicationResult:
    job: dict[str, Any]
    status: str
    reason: str = ""
    actions: list[str] = field(default_factory=list)
    blockers: list[str] = field(default_factory=list)
    attempted_at: str = field(default_factory=lambda: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))

    def as_dict(self) -> dict[str, Any]:
        return {
            "job": self.job,
            "status": self.status,
            "reason": self.reason,
            "actions": self.actions,
            "blockers": self.blockers,
            "attempted_at": self.attempted_at,
        }


def direct_job_url(job: dict[str, Any]) -> str:
    job_id = job.get("job_id") or parse_job_id(job.get("url", ""))
    return f"https://www.linkedin.com/jobs/view/{job_id}/"


def ranked_candidates(jobs: list[dict[str, Any]], unique_companies: bool = True) -> list[dict[str, Any]]:
    candidates = [
        job
        for job in jobs
        if job.get("easy_apply")
        and job.get("fit", {}).get("verdict") in {"strong", "good", "maybe"}
        and job.get("fit", {}).get("score", 0) >= 40
    ]
    candidates.sort(key=lambda item: item.get("fit", {}).get("score", 0), reverse=True)
    if not unique_companies:
        return candidates

    unique: list[dict[str, Any]] = []
    seen: set[str] = set()
    for job in candidates:
        company = (job.get("company") or "").casefold().strip()
        if company and company in seen:
            continue
        unique.append(job)
        if company:
            seen.add(company)
    for job in candidates:
        if job not in unique:
            unique.append(job)
    return unique


def visible_text(element: WebElement) -> str:
    try:
        return re.sub(r"\s+", " ", element.text or "").strip()
    except StaleElementReferenceException:
        return ""


def element_context(driver: WebDriver, element: WebElement) -> str:
    parts: list[str] = []
    for attr in ("aria-label", "placeholder", "name"):
        try:
            value = element.get_attribute(attr)
        except StaleElementReferenceException:
            value = None
        if value:
            parts.append(value)

    try:
        element_id = element.get_attribute("id")
        if element_id:
            labels = driver.find_elements(By.CSS_SELECTOR, f"label[for='{element_id}']")
            parts.extend(visible_text(label) for label in labels)
    except WebDriverException:
        pass

    try:
        parent_text = driver.execute_script(
            """
            const el = arguments[0];
            const container = el.closest('label, fieldset, li, .jobs-easy-apply-form-section__grouping, .fb-dash-form-element, .artdeco-text-input--container') || el.parentElement;
            return container ? container.innerText : '';
            """,
            element,
        )
        if parent_text:
            parts.append(parent_text)
    except WebDriverException:
        pass

    return re.sub(r"\s+", " ", " ".join(parts)).strip()


def set_value(driver: WebDriver, element: WebElement, value: str) -> None:
    driver.execute_script(
        """
        const el = arguments[0];
        const value = arguments[1];
        el.focus();
        el.value = value;
        el.dispatchEvent(new Event('input', { bubbles: true }));
        el.dispatchEvent(new Event('change', { bubbles: true }));
        """,
        element,
        value,
    )


def is_required(element: WebElement) -> bool:
    try:
        return (
            element.get_attribute("required") is not None
            or element.get_attribute("aria-required") == "true"
        )
    except StaleElementReferenceException:
        return False


def visible_enabled(element: WebElement) -> bool:
    try:
        return element.is_displayed() and element.is_enabled()
    except StaleElementReferenceException:
        return False


def pick_known_numeric(context: str) -> str | None:
    for pattern, answer in KNOWN_NUMERIC_ANSWERS:
        if pattern.search(context):
            return answer
    return None


def pick_known_text(context: str) -> str | None:
    for pattern, answer in KNOWN_TEXT_ANSWERS:
        if pattern.search(context):
            return answer
    return None


def pick_yes_no(context: str) -> str | None:
    for pattern in NO_PATTERNS:
        if pattern.search(context):
            return "No"
    for pattern in YES_PATTERNS:
        if pattern.search(context):
            return "Yes"
    return None


def xpath_literal(value: str) -> str:
    if "'" not in value:
        return f"'{value}'"
    if '"' not in value:
        return f'"{value}"'
    return "concat(" + ", \"'\", ".join(f"'{part}'" for part in value.split("'")) + ")"


def has_unknown_blocker(context: str) -> bool:
    return any(pattern.search(context) for pattern in UNKNOWN_BLOCKERS)


def is_answerable_context(context: str) -> bool:
    context_lower = context.casefold()
    if DEFAULT_EMAIL.casefold() in context_lower:
        return True
    if DEFAULT_PHONE_COUNTRY.casefold() in context_lower:
        return True
    return (
        pick_known_numeric(context) is not None
        or pick_known_text(context) is not None
        or pick_yes_no(context) is not None
    )


def find_dialog(driver: WebDriver) -> WebElement:
    return WebDriverWait(driver, 15).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "div[role='dialog']"))
    )


def find_button_by_text(root: WebElement, patterns: list[str]) -> WebElement | None:
    buttons = root.find_elements(By.CSS_SELECTOR, "button")
    for button in buttons:
        if not visible_enabled(button):
            continue
        text = " ".join(
            filter(
                None,
                [
                    visible_text(button),
                    button.get_attribute("aria-label") or "",
                    button.get_attribute("data-control-name") or "",
                ],
            )
        )
        if any(re.search(pattern, text, re.I) for pattern in patterns):
            return button
    return None


def click_visible_option(driver: WebDriver, target: str) -> bool:
    literal = xpath_literal(target)
    xpaths = [
        f"//*[self::li or self::div or self::span or self::button][normalize-space()={literal}]",
        f"//*[self::li or self::div or self::span or self::button][contains(normalize-space(), {literal})]",
    ]
    for xpath in xpaths:
        for option in driver.find_elements(By.XPATH, xpath):
            if visible_enabled(option):
                try:
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", option)
                    driver.execute_script("arguments[0].click()", option)
                    return True
                except WebDriverException:
                    continue
    return False


def fill_custom_dropdowns(driver: WebDriver, dialog: WebElement, actions: list[str]) -> None:
    controls = dialog.find_elements(
        By.CSS_SELECTOR,
        "button[aria-haspopup], button[aria-expanded], div[role='combobox'], input[role='combobox']",
    )
    for control in controls:
        if not visible_enabled(control):
            continue
        context = element_context(driver, control)
        compact = context.casefold()
        target: str | None = None
        if "email" in compact:
            if DEFAULT_EMAIL.casefold() in compact:
                continue
            target = DEFAULT_EMAIL
        elif "phone country" in compact or "country code" in compact:
            if DEFAULT_PHONE_COUNTRY.casefold() in compact:
                continue
            target = DEFAULT_PHONE_COUNTRY
        else:
            yes_no = pick_yes_no(context)
            if yes_no:
                target = yes_no
        if not target:
            continue
        try:
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", control)
            driver.execute_script("arguments[0].click()", control)
            time.sleep(0.5)
            if click_visible_option(driver, target):
                actions.append(f"selected `{target}` for `{context[:80]}`")
        except WebDriverException:
            continue


def click_button(button: WebElement) -> None:
    try:
        button.click()
    except ElementClickInterceptedException:
        button.parent.execute_script("arguments[0].click()", button)


def close_easy_apply(driver: WebDriver) -> None:
    try:
        dialog = find_dialog(driver)
    except TimeoutException:
        return
    close_button = find_button_by_text(dialog, [r"dismiss", r"close"])
    if close_button:
        try:
            close_button.click()
            time.sleep(0.5)
        except WebDriverException:
            return
    try:
        discard = find_button_by_text(driver.find_element(By.TAG_NAME, "body"), [r"discard"])
        if discard:
            discard.click()
    except WebDriverException:
        pass


def fill_uploads(dialog: WebElement, resume_path: str, actions: list[str]) -> bool:
    resume_name = Path(resume_path).name
    dialog_text = visible_text(dialog)
    if resume_name in dialog_text or resume_name.replace("_", " ") in dialog_text:
        actions.append(f"verified updated resume `{resume_name}`")
        return True

    for button in dialog.find_elements(By.CSS_SELECTOR, "button, a"):
        if not visible_enabled(button):
            continue
        label = " ".join(
            filter(
                None,
                [
                    visible_text(button),
                    button.get_attribute("aria-label") or "",
                    button.get_attribute("title") or "",
                ],
            )
        )
        if re.search(r"upload.*resume|replace.*resume|change.*resume", label, re.I):
            try:
                button.click()
                time.sleep(1)
                actions.append(f"opened resume upload control `{label[:80]}`")
            except WebDriverException:
                pass

    uploaded = False
    inputs = dialog.find_elements(By.CSS_SELECTOR, "input[type='file']")
    for input_element in inputs:
        try:
            input_element.send_keys(resume_path)
            uploaded = True
            actions.append(f"uploaded updated resume `{resume_name}`")
            time.sleep(1.5)
        except WebDriverException as exc:
            actions.append(f"resume upload failed: {exc.__class__.__name__}")
    return uploaded


def fill_text_inputs(driver: WebDriver, dialog: WebElement, actions: list[str], blockers: list[str]) -> None:
    controls = dialog.find_elements(By.CSS_SELECTOR, "input:not([type='hidden']):not([type='file']), textarea")
    for control in controls:
        if not visible_enabled(control):
            continue
        try:
            value = control.get_attribute("value") or ""
            input_type = (control.get_attribute("type") or "text").casefold()
        except StaleElementReferenceException:
            continue
        if value.strip() or input_type in {"checkbox", "radio", "submit", "button"}:
            continue

        context = element_context(driver, control)
        context_lower = context.casefold()
        if "email" in context_lower and DEFAULT_EMAIL.casefold() in context_lower:
            continue
        if ("phone country" in context_lower or "country code" in context_lower) and DEFAULT_PHONE_COUNTRY.casefold() in context_lower:
            continue
        if has_unknown_blocker(context) and is_required(control):
            blockers.append(context)
            continue

        answer: str | None = None
        if input_type == "email":
            answer = DEFAULT_EMAIL
        if input_type in {"number", "tel"}:
            answer = pick_known_numeric(context)
        if answer is None:
            answer = pick_known_text(context)
        if answer is None and input_type == "number":
            answer = pick_known_numeric(context)

        if answer is not None:
            set_value(driver, control, answer)
            actions.append(f"answered `{context[:80]}` with `{answer}`")
        elif is_required(control):
            blockers.append(context)


def fill_selects(driver: WebDriver, dialog: WebElement, actions: list[str], blockers: list[str]) -> None:
    for select_element in dialog.find_elements(By.TAG_NAME, "select"):
        if not visible_enabled(select_element):
            continue
        context = element_context(driver, select_element)
        if has_unknown_blocker(context) and is_required(select_element):
            blockers.append(context)
            continue
        try:
            select = Select(select_element)
            current = select.first_selected_option.text.strip()
            options = [option.text.strip() for option in select.options if option.text.strip()]
        except WebDriverException:
            continue
        if current and not re.search(r"select|choose", current, re.I):
            continue

        yes_no = pick_yes_no(context)
        chosen: str | None = None
        if re.search(r"phone.*country|country.*code", context, re.I):
            for option in options:
                if "India (+91)" in option:
                    chosen = option
                    break
        if yes_no:
            for option in options:
                if option.casefold() == yes_no.casefold():
                    chosen = option
                    break
        if chosen is None and re.search(r"notice|join", context, re.I):
            for option in options:
                if re.search(r"15|0.?15|less than 15|0.?30", option, re.I):
                    chosen = option
                    break
        if chosen:
            select.select_by_visible_text(chosen)
            actions.append(f"selected `{chosen}` for `{context[:80]}`")
        elif is_required(select_element):
            blockers.append(context)


def fill_radios(driver: WebDriver, dialog: WebElement, actions: list[str], blockers: list[str]) -> None:
    radios = dialog.find_elements(By.CSS_SELECTOR, "input[type='radio']")
    groups: dict[str, list[WebElement]] = {}
    for radio in radios:
        if not visible_enabled(radio):
            continue
        name = radio.get_attribute("name") or radio.get_attribute("id") or str(id(radio))
        groups.setdefault(name, []).append(radio)

    for group in groups.values():
        if any((radio.get_attribute("checked") or "") for radio in group):
            continue
        context = element_context(driver, group[0])
        answer = pick_yes_no(context)
        if answer is None:
            if any(is_required(radio) for radio in group):
                blockers.append(context)
            continue
        for radio in group:
            radio_context = element_context(driver, radio)
            if re.search(rf"\b{answer}\b", radio_context, re.I):
                driver.execute_script("arguments[0].click()", radio)
                actions.append(f"selected `{answer}` for `{context[:80]}`")
                break


def fill_checkboxes(driver: WebDriver, dialog: WebElement, actions: list[str]) -> None:
    for checkbox in dialog.find_elements(By.CSS_SELECTOR, "input[type='checkbox']"):
        if not visible_enabled(checkbox):
            continue
        context = element_context(driver, checkbox)
        try:
            checked = checkbox.get_attribute("checked")
        except StaleElementReferenceException:
            continue
        if checked:
            continue
        if re.search(r"agree|confirm|consent|privacy|terms|accurate", context, re.I):
            driver.execute_script("arguments[0].click()", checkbox)
            actions.append(f"checked confirmation `{context[:80]}`")


def fill_current_step(driver: WebDriver, dialog: WebElement, resume_path: str) -> tuple[list[str], list[str], bool]:
    actions: list[str] = []
    blockers: list[str] = []
    resume_seen = fill_uploads(dialog, resume_path, actions)
    fill_custom_dropdowns(driver, dialog, actions)
    fill_text_inputs(driver, dialog, actions, blockers)
    fill_selects(driver, dialog, actions, blockers)
    fill_radios(driver, dialog, actions, blockers)
    fill_checkboxes(driver, dialog, actions)
    filtered_blockers = [
        item
        for item in sorted(set(item for item in blockers if item))
        if not is_answerable_context(item)
    ]
    return actions, filtered_blockers, resume_seen


def click_easy_apply(driver: WebDriver) -> str | None:
    body = driver.find_element(By.TAG_NAME, "body")
    text = visible_text(body).casefold()
    if "applied" in text and "easy apply" not in text:
        return "already_applied"
    anchors = driver.find_elements(By.CSS_SELECTOR, "a[href*='/apply/']")
    for anchor in anchors:
        try:
            label = " ".join(
                [
                    visible_text(anchor),
                    anchor.get_attribute("aria-label") or "",
                    anchor.get_attribute("title") or "",
                ]
            )
            href = anchor.get_attribute("href")
        except StaleElementReferenceException:
            continue
        if href and re.search(r"\beasy apply\b", label, re.I) and visible_enabled(anchor):
            driver.get(href)
            return None

    buttons = driver.find_elements(By.CSS_SELECTOR, "button, a")
    for button in buttons:
        try:
            label = " ".join(
                [
                    visible_text(button),
                    button.get_attribute("aria-label") or "",
                    button.get_attribute("title") or "",
                ]
            )
        except StaleElementReferenceException:
            continue
        if re.search(r"\beasy apply\b", label, re.I) and visible_enabled(button):
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
            time.sleep(0.4)
            driver.execute_script("arguments[0].click()", button)
            return None
    return "no_easy_apply_button"


class EasyApplyRunner:
    def __init__(self, driver: WebDriver, resume_path: str) -> None:
        self.driver = driver
        self.resume_path = resume_path

    def apply_to_job(self, job: dict[str, Any]) -> ApplicationResult:
        url = direct_job_url(job)
        self.driver.get(url)
        time.sleep(3)
        live_job = extract_current_job(
            self.driver,
            url,
            job.get("search_role", ""),
            job.get("search_location", ""),
        )
        merged_job = {**job, **{key: value for key, value in live_job.items() if value}}
        preflight = click_easy_apply(self.driver)
        if preflight == "already_applied":
            return ApplicationResult(merged_job, "already_applied", "LinkedIn already shows this job as applied.")
        if preflight:
            return ApplicationResult(merged_job, "skipped", preflight)

        all_actions: list[str] = []
        all_blockers: list[str] = []
        updated_resume_seen = False

        try:
            WebDriverWait(self.driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, "div[role='dialog']")))
        except TimeoutException:
            return ApplicationResult(merged_job, "skipped", "Easy Apply modal did not open.")

        for _ in range(12):
            dialog = find_dialog(self.driver)
            actions, blockers, resume_seen = fill_current_step(self.driver, dialog, self.resume_path)
            updated_resume_seen = updated_resume_seen or resume_seen
            all_actions.extend(actions)
            all_blockers.extend(blockers)

            submit = find_button_by_text(dialog, [r"submit application"])
            if submit:
                if not updated_resume_seen:
                    blockers.append("Updated tailored resume PDF was not uploaded or visible in the Easy Apply flow.")
                if blockers:
                    close_easy_apply(self.driver)
                    return ApplicationResult(
                        merged_job,
                        "skipped",
                        "Required unknown fields before submit.",
                        all_actions,
                        sorted(set(all_blockers)),
                    )
                submit.click()
                time.sleep(3)
                page = visible_text(self.driver.find_element(By.TAG_NAME, "body"))
                if re.search(r"application submitted|your application was sent|applied", page, re.I):
                    done = find_button_by_text(self.driver.find_element(By.TAG_NAME, "body"), [r"done"])
                    if done:
                        try:
                            done.click()
                        except WebDriverException:
                            pass
                    return ApplicationResult(merged_job, "submitted", "Submitted through LinkedIn Easy Apply.", all_actions)
                return ApplicationResult(merged_job, "submitted", "Submit button clicked; LinkedIn did not expose a confirmation string.", all_actions)

            next_button = find_button_by_text(dialog, [r"next", r"review", r"continue"])
            if not next_button:
                close_easy_apply(self.driver)
                return ApplicationResult(
                    merged_job,
                    "skipped",
                    "No next/review/submit button found.",
                    all_actions,
                    sorted(set(all_blockers)),
                )

            before = visible_text(dialog)
            next_button.click()
            time.sleep(2)
            try:
                after = visible_text(find_dialog(self.driver))
            except TimeoutException:
                return ApplicationResult(merged_job, "submitted", "Easy Apply modal closed after advancing.", all_actions)
            if after == before and blockers:
                close_easy_apply(self.driver)
                return ApplicationResult(
                    merged_job,
                    "skipped",
                    "Could not advance because required fields remained unknown.",
                    all_actions,
                    sorted(set(all_blockers)),
                )

        close_easy_apply(self.driver)
        return ApplicationResult(merged_job, "skipped", "Stopped after too many Easy Apply steps.", all_actions, sorted(set(all_blockers)))


def write_application_outputs(results: list[ApplicationResult | dict[str, Any]], output_dir: Path) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "applications.json"
    html_path = output_dir / "applications_report.html"
    data = [result.as_dict() if isinstance(result, ApplicationResult) else result for result in results]
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    html_path.write_text(render_html_report(data), encoding="utf-8")
    return {"json": json_path, "html": html_path}


def render_html_report(results: list[dict[str, Any]]) -> str:
    rows: list[str] = []
    for index, result in enumerate(results, 1):
        job = result.get("job", {})
        fit = job.get("fit", {})
        status = result.get("status", "")
        status_class = re.sub(r"[^a-z0-9_-]+", "-", status.casefold())
        actions = "<br>".join(html.escape(item) for item in result.get("actions", []))
        blockers = "<br>".join(html.escape(item) for item in result.get("blockers", []))
        rows.append(
            f"""
            <tr>
              <td>{index}</td>
              <td><span class="pill {status_class}">{html.escape(status)}</span><br>{html.escape(result.get("reason", ""))}</td>
              <td><a href="{html.escape(job.get("url", ""))}">{html.escape(job.get("title", ""))}</a><br><span>{html.escape(job.get("company", ""))}</span></td>
              <td>{html.escape(job.get("location", ""))}</td>
              <td>{html.escape(str(fit.get("score", "")))}<br>{html.escape(str(fit.get("verdict", "")))}</td>
              <td>{actions}</td>
              <td>{blockers}</td>
              <td>{html.escape(result.get("attempted_at", ""))}</td>
            </tr>
            """
        )
    submitted = sum(1 for result in results if result.get("status") == "submitted")
    already = sum(1 for result in results if result.get("status") == "already_applied")
    skipped = sum(1 for result in results if result.get("status") == "skipped")
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>LinkedIn Easy Apply Report</title>
  <style>
    body {{ font-family: Inter, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; margin: 32px; color: #17202a; }}
    h1 {{ margin-bottom: 4px; }}
    .summary {{ display: flex; gap: 12px; margin: 18px 0 24px; }}
    .metric {{ border: 1px solid #d7dde5; border-radius: 8px; padding: 10px 14px; min-width: 120px; }}
    .metric strong {{ display: block; font-size: 24px; }}
    table {{ border-collapse: collapse; width: 100%; font-size: 13px; }}
    th, td {{ border: 1px solid #d7dde5; padding: 10px; vertical-align: top; }}
    th {{ background: #f5f7fa; text-align: left; }}
    a {{ color: #0a66c2; }}
    .pill {{ display: inline-block; border-radius: 999px; padding: 3px 8px; font-weight: 700; font-size: 12px; margin-bottom: 5px; }}
    .submitted {{ background: #dff6e5; color: #166534; }}
    .already_applied {{ background: #e8f1ff; color: #1d4ed8; }}
    .skipped {{ background: #fff1d6; color: #92400e; }}
    span {{ color: #5b6470; }}
  </style>
</head>
<body>
  <h1>LinkedIn Easy Apply Report</h1>
  <p>Generated {html.escape(time.strftime("%Y-%m-%d %H:%M:%S %Z", time.localtime()))}</p>
  <div class="summary">
    <div class="metric"><strong>{submitted}</strong>Submitted</div>
    <div class="metric"><strong>{already}</strong>Already Applied</div>
    <div class="metric"><strong>{skipped}</strong>Skipped</div>
  </div>
  <table>
    <thead>
      <tr>
        <th>#</th>
        <th>Status</th>
        <th>Job</th>
        <th>Location</th>
        <th>Fit</th>
        <th>Actions</th>
        <th>Blockers</th>
        <th>Attempted At</th>
      </tr>
    </thead>
    <tbody>
      {''.join(rows)}
    </tbody>
  </table>
</body>
</html>
"""
