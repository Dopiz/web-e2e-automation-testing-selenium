"""Reusable login-state management: log in once, reuse cookies across fresh browsers.

Mechanism
---------
Function-scoped drivers give every test a clean browser, which also wipes login state. Instead of sharing
one browser across tests (state leakage), AuthSession caches the *product* of login — cookies — and
re-injects them into each fresh browser:

1. `login` runs once (UI flow or API call) and returns `driver.get_cookies()`.
2. `apply_to(driver)` navigates to `base_url` first — the WebDriver protocol only allows `add_cookie`
   for the domain of the current page — then injects every cookie and refreshes so they take effect.

Expiry handling (two layers)
----------------------------
- Proactive: before reuse, any cookie whose `expiry` (epoch seconds) falls within `expiry_margin` from now
  marks the whole set stale -> re-login. Session cookies carry no `expiry` field and never trip this check.
- Reactive: expiry metadata cannot detect server-side revocation, so an optional `validate` callback checks
  real login state after injection (e.g. wait for an element that only exists when logged in).
  On failure the cache is invalidated and login retried exactly once.

Note: SPAs that keep tokens in localStorage need those injected separately
(`driver.execute_script("localStorage.setItem(...)")`) inside `login`/`validate`.
"""

import logging
import time
from typing import Callable, List, Optional

from selenium.webdriver.remote.webdriver import WebDriver

logger = logging.getLogger("automation")


class AuthSession:
    def __init__(
        self,
        login: Callable[[], List[dict]],
        base_url: str,
        validate: Optional[Callable[[WebDriver], bool]] = None,
        expiry_margin: int = 60,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._login = login
        self._validate = validate
        self._clock = clock
        self.base_url = base_url
        self.expiry_margin = expiry_margin
        self._cookies: Optional[List[dict]] = None

    def get_cookies(self) -> List[dict]:
        """Return cached cookies, re-running login if absent or near expiry."""
        if self._cookies is None:
            self._cookies = self._login()
        elif self._is_stale(self._cookies):
            logger.info("Auth cookies near expiry; re-running login.")
            self._cookies = self._login()
        return self._cookies

    def invalidate(self) -> None:
        self._cookies = None

    def _is_stale(self, cookies: List[dict]) -> bool:
        deadline = self._clock() + self.expiry_margin
        return any(cookie.get("expiry") is not None and cookie["expiry"] <= deadline for cookie in cookies)

    def _inject(self, driver: WebDriver) -> None:
        driver.get(self.base_url)
        for cookie in self.get_cookies():
            driver.add_cookie(cookie)
        driver.refresh()

    def apply_to(self, driver: WebDriver) -> None:
        """Inject the login state into a fresh driver, re-logging in once if validation fails."""
        self._inject(driver)
        if self._validate is None or self._validate(driver):
            return

        # Expiry metadata looked fine but the session is rejected (e.g. revoked server-side):
        # drop the cache, log in again, and give it one retry.
        logger.warning("Injected auth session failed validation; re-logging in.")
        self.invalidate()
        self._inject(driver)
        if not self._validate(driver):
            raise RuntimeError("Auth session still invalid after a fresh login; check the login flow/credentials.")
