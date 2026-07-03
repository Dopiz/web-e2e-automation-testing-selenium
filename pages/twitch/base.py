from typing import Optional

from selenium.webdriver.remote.webdriver import WebDriver

from pages.base_page import BasePage
from pages.twitch.components.navbar import NavbarComponent


class TwitchBasePage(BasePage):
    def __init__(self, driver: WebDriver) -> None:
        super().__init__(driver)
        self.config = self._config.get("twitch")
        self.navbar = NavbarComponent(self.driver)

    def open(self, url: Optional[str] = None):
        self.driver.get(url or self.config["entry_url"])
