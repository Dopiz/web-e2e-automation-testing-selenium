from typing import Optional

from selenium.webdriver.remote.webdriver import WebDriver

from pages.base_page import step
from pages.twitch.base import TwitchBasePage


class RootPage(TwitchBasePage):
    element_file_path = "twitch/root"

    def __init__(self, driver: WebDriver) -> None:
        super().__init__(driver)

    def open(self, url: Optional[str] = None):
        super().open(url)
        self.dismiss_cookie_banner()

    @step("Dismiss the cookie consent banner if present")
    def dismiss_cookie_banner(self, timeout: int = 3) -> bool:
        """Accept the consent banner if it appears (region-dependent; common on CI runners)."""
        return self.click_if_visible("ACCEPT_COOKIES_BUTTON", timeout=timeout)
