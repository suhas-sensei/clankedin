from __future__ import annotations

import os
import time
from contextlib import contextmanager
from typing import Iterator

from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options


LINKEDIN_LOGIN_URL = "https://www.linkedin.com/login"
LINKEDIN_FEED_URL = "https://www.linkedin.com/feed/"


def build_chrome_options() -> Options:
    options = Options()
    profile_dir = os.environ.get("LINKEDIN_PROFILE_DIR", "/home/seluser/chrome-profile")
    options.add_argument(f"--user-data-dir={profile_dir}")
    options.add_argument("--profile-directory=Default")
    options.add_argument("--window-size=1440,1000")
    options.add_argument("--lang=en-US")
    options.add_argument("--disable-dev-shm-usage")
    if os.environ.get("HEADLESS", "").lower() in {"1", "true", "yes"}:
        options.add_argument("--headless=new")
    return options


def create_driver() -> webdriver.Remote:
    remote_url = os.environ.get("SELENIUM_REMOTE_URL", "http://browser:4444/wd/hub")
    driver = webdriver.Remote(command_executor=remote_url, options=build_chrome_options())
    driver.set_page_load_timeout(90)
    driver.implicitly_wait(1)
    return driver


@contextmanager
def managed_driver() -> Iterator[webdriver.Remote]:
    driver = create_driver()
    try:
        yield driver
    finally:
        driver.quit()


def has_linkedin_session(driver: webdriver.Remote) -> bool:
    try:
        cookies = {cookie.get("name") for cookie in driver.get_cookies()}
    except WebDriverException:
        return False
    return "li_at" in cookies


def wait_for_manual_login(driver: webdriver.Remote, timeout_seconds: int = 1800) -> bool:
    print("Opening LinkedIn login in the isolated Chrome container.")
    print("Open noVNC at http://localhost:7900 and use password: linkedin")
    print("Log in there. This script will continue once the LinkedIn session cookie exists.")
    driver.get(LINKEDIN_LOGIN_URL)

    deadline = time.time() + timeout_seconds
    last_status = ""
    while time.time() < deadline:
        try:
            current_url = driver.current_url
            if has_linkedin_session(driver):
                print("LinkedIn session detected in the isolated Chrome profile.")
                return True
            status = f"Waiting for login. Current page: {current_url}"
            if status != last_status:
                print(status)
                last_status = status
        except WebDriverException as exc:
            print(f"Waiting for browser session: {exc}")
        time.sleep(5)

    return False


def ensure_logged_in(driver: webdriver.Remote) -> None:
    driver.get(LINKEDIN_FEED_URL)
    time.sleep(3)
    if has_linkedin_session(driver):
        return
    current_url = driver.current_url
    raise RuntimeError(
        "LinkedIn is not logged in inside the container profile. "
        f"Current URL: {current_url}. Run `make login` first."
    )

