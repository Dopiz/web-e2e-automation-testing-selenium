from selenium.webdriver.remote.webdriver import WebDriver

from pages.base_page import step
from pages.twitch.base import TwitchBasePage


class CategoryPage(TwitchBasePage):
    element_file_path = "twitch/category"

    def __init__(self, driver: WebDriver) -> None:
        super().__init__(driver)

    @property
    def channels(self):
        return self.find_elements("CHANNELS")

    @step("Go to channel at index {index}")
    def go_to_channel(self, index: int = 0):
        from pages.twitch.channel import ChannelPage

        self.click_element_by_index("CHANNELS", index)
        return ChannelPage(self.driver)
