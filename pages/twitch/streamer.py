from selenium.webdriver.remote.webdriver import WebDriver

from pages.twitch.base import TwitchBasePage


class StreamerPage(TwitchBasePage):
    element_file_path = "twitch/streamer"

    def __init__(self, driver: WebDriver) -> None:
        super().__init__(driver)
