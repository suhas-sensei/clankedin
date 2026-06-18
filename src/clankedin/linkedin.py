from __future__ import annotations

import random
import re
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse

from selenium.common.exceptions import (
    ElementClickInterceptedException,
    NoSuchElementException,
    StaleElementReferenceException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from clankedin.hermes import HermesReporter, run_hermes_hook
from clankedin.scoring import score_job


JOB_CARD_SELECTORS = [
    "li.jobs-search-results__list-item",
    "li.scaffold-layout__list-item",
    "div.job-card-container",
]

TITLE_SELECTORS = [
    ".job-details-jobs-unified-top-card__job-title a",
    ".job-details-jobs-unified-top-card__job-title",
    ".jobs-unified-top-card__job-title a",
    ".jobs-unified-top-card__job-title",
    "h1",
]

COMPANY_SELECTORS = [
    ".job-details-jobs-unified-top-card__company-name a",
    ".job-details-jobs-unified-top-card__company-name",
    ".jobs-unified-top-card__company-name a",
    ".jobs-unified-top-card__company-name",
]

LOCATION_SELECTORS = [
    ".job-details-jobs-unified-top-card__primary-description-container",
    ".jobs-unified-top-card__bullet",
    ".jobs-unified-top-card__workplace-type",
]

DESCRIPTION_SELECTORS = [
    "#job-details",
    ".jobs-description__content",
    ".jobs-box__html-content",
]


@dataclass
class CollectOptions:
    limit_per_query: int = 8
    max_jobs: int = 80
    max_searches: int = 30
    pause_min: float = 1.5
    pause_max: float = 3.5


def linkedin_jobs_search_url(keywords: str, location: str) -> str:
    params = {
        "keywords": keywords,
        "location": location,
        "f_AL": "true",
        "sortBy": "DD",
    }
    if "remote" in location.casefold():
        params["f_WT"] = "2"
    return "https://www.linkedin.com/jobs/search/?" + urlencode(params)


def parse_job_id(url: str) -> str:
    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    if query.get("currentJobId"):
        return query["currentJobId"][0]
    match = re.search(r"/jobs/view/(\d+)", parsed.path)
    if match:
        return match.group(1)
    match = re.search(r"(?:currentJobId=|/)(\d{8,})", url)
    return match.group(1) if match else url


def first_text(driver: WebDriver, selectors: list[str]) -> str:
    for selector in selectors:
        try:
            element = driver.find_element(By.CSS_SELECTOR, selector)
        except NoSuchElementException:
            continue
        text = element.text.strip()
        if text:
            return text
    return ""


def page_text(driver: WebDriver) -> str:
    try:
        return driver.find_element(By.TAG_NAME, "body").text
    except WebDriverException:
        return ""


def is_easy_apply_visible(driver: WebDriver) -> bool:
    buttons = driver.find_elements(By.CSS_SELECTOR, "button, a")
    for button in buttons:
        try:
            text = " ".join(
                [
                    button.text or "",
                    button.get_attribute("aria-label") or "",
                    button.get_attribute("title") or "",
                ]
            ).casefold()
        except StaleElementReferenceException:
            continue
        if "easy apply" in text:
            return True
    return False


def collect_card_links(driver: WebDriver) -> list[str]:
    links: list[str] = []
    cards = driver.find_elements(By.CSS_SELECTOR, ", ".join(JOB_CARD_SELECTORS))
    for card in cards:
        try:
            anchor = card.find_element(By.CSS_SELECTOR, "a[href*='/jobs/view/']")
            href = anchor.get_attribute("href")
        except (NoSuchElementException, StaleElementReferenceException):
            continue
        if href and href not in links:
            links.append(href)

    if links:
        return links

    anchors = driver.find_elements(By.CSS_SELECTOR, "a[href*='/jobs/view/']")
    for anchor in anchors:
        try:
            href = anchor.get_attribute("href")
        except StaleElementReferenceException:
            continue
        if href and href not in links:
            links.append(href)
    return links


def scroll_results(driver: WebDriver, rounds: int = 4) -> None:
    containers = driver.find_elements(
        By.CSS_SELECTOR,
        ".jobs-search-results-list, .scaffold-layout__list, main",
    )
    container = containers[0] if containers else None
    for _ in range(rounds):
        if container:
            driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", container)
        else:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(1.2)


def extract_current_job(driver: WebDriver, source_url: str, search_role: str, search_location: str) -> dict[str, Any]:
    title = first_text(driver, TITLE_SELECTORS)
    company = first_text(driver, COMPANY_SELECTORS)
    location_text = first_text(driver, LOCATION_SELECTORS)
    description = first_text(driver, DESCRIPTION_SELECTORS)
    current_url = driver.current_url or source_url
    job_id = parse_job_id(current_url if "jobs/view" in current_url or "currentJobId" in current_url else source_url)

    return {
        "job_id": job_id,
        "title": title,
        "company": company,
        "location": location_text,
        "description": description,
        "url": current_url,
        "source_url": source_url,
        "search_role": search_role,
        "search_location": search_location,
        "easy_apply": is_easy_apply_visible(driver),
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


class LinkedInCollector:
    def __init__(
        self,
        driver: WebDriver,
        preferences: dict[str, Any],
        reporter: HermesReporter | None = None,
    ) -> None:
        self.driver = driver
        self.preferences = preferences
        self.reporter = reporter or HermesReporter()
        self.seen_ids: set[str] = set()

    def collect(
        self,
        roles: list[str],
        locations: list[str],
        options: CollectOptions,
    ) -> list[dict[str, Any]]:
        jobs: list[dict[str, Any]] = []
        searches_run = 0

        for role in roles:
            for location in locations:
                if searches_run >= options.max_searches or len(jobs) >= options.max_jobs:
                    return sorted(jobs, key=lambda item: item["fit"]["score"], reverse=True)
                searches_run += 1
                self.reporter.action(f"Searching {role} in {location}")
                jobs.extend(self.collect_search(role, location, options))

        return sorted(jobs, key=lambda item: item["fit"]["score"], reverse=True)

    def collect_search(
        self,
        role: str,
        location: str,
        options: CollectOptions,
    ) -> list[dict[str, Any]]:
        search_url = linkedin_jobs_search_url(role, location)
        self.driver.get(search_url)
        self._sleep(options)

        try:
            WebDriverWait(self.driver, 20).until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        except TimeoutException:
            return []

        body = page_text(self.driver).casefold()
        if "sign in" in body and "linkedin" in body and "jobs" not in self.driver.current_url.casefold():
            raise RuntimeError("LinkedIn appears to be logged out. Run `make login` again.")

        scroll_results(self.driver)
        links = collect_card_links(self.driver)[: options.limit_per_query]
        collected: list[dict[str, Any]] = []

        for link in links:
            if len(collected) >= options.limit_per_query:
                break
            job_id = parse_job_id(link)
            if job_id in self.seen_ids:
                continue
            try:
                job = self.open_and_extract(link, role, location, options)
            except WebDriverException as exc:
                self.reporter.action(f"Skipped one job after browser error: {exc.__class__.__name__}")
                continue
            if not job.get("easy_apply"):
                continue
            self.seen_ids.add(job["job_id"])
            fit = score_job(job, self.preferences)
            job["fit"] = fit
            hermes = run_hermes_hook(job)
            if hermes:
                job["hermes"] = hermes
            collected.append(job)
            self.reporter.action(f"Captured {job.get('title') or job['job_id']} - {fit['verdict']} ({fit['score']})")

        return collected

    def open_and_extract(
        self,
        link: str,
        role: str,
        location: str,
        options: CollectOptions,
    ) -> dict[str, Any]:
        clicked = self._click_card(link)
        if not clicked:
            self.driver.get(link)
        self._sleep(options)
        return extract_current_job(self.driver, link, role, location)

    def _click_card(self, link: str) -> bool:
        job_id = parse_job_id(link)
        candidates = self.driver.find_elements(By.CSS_SELECTOR, f"a[href*='{job_id}']")
        for candidate in candidates:
            try:
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", candidate)
                candidate.click()
                return True
            except (ElementClickInterceptedException, StaleElementReferenceException, WebDriverException):
                continue
        return False

    def _sleep(self, options: CollectOptions) -> None:
        time.sleep(random.uniform(options.pause_min, options.pause_max))

