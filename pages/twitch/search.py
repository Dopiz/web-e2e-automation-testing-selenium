from selenium.webdriver.remote.webdriver import WebDriver

from pages.base_page import step
from pages.twitch.base import TwitchBasePage


class SearchPage(TwitchBasePage):
    element_file_path = "twitch/search"

    def __init__(self, driver: WebDriver) -> None:
        super().__init__(driver)

    @property
    def channels(self):
        return self.find_elements("CHANNELS")

    @property
    def streamers(self):
        return self.find_elements("STREAMERS")

    @step("Open the channels tab")
    def open_channels_tab(self):
        self.click("CHANNELS_BUTTON")
        return self

    @step("Go to channel at index {index}")
    def go_to_channel(self, index: int = 0):
        from pages.twitch.channel import ChannelPage

        self.click_element_by_index("CHANNELS", index)
        return ChannelPage(self.driver)

    @step("Go to streamer at index {index}")
    def go_to_streamer(self, index: int = 0):
        from pages.twitch.streamer import StreamerPage

        self.click_element_by_index("STREAMERS", index)
        return StreamerPage(self.driver)
