from selenium.common.exceptions import TimeoutException
from selenium.webdriver.remote.webdriver import WebDriver

from common.constants import VideoReadyState
from pages.base_page import step
from pages.twitch.base import TwitchBasePage


class ChannelPage(TwitchBasePage):
    element_file_path = "twitch/channel"

    def __init__(self, driver: WebDriver) -> None:
        super().__init__(driver)

    @step("Dismiss the start-watching overlay if present")
    def dismiss_start_watching_overlay(self, timeout: int = 3) -> bool:
        return self.click_if_visible("START_WATCHING_BUTTON", timeout=timeout)

    @step("Assert the video reaches at least {state} ready state")
    def wait_for_video_state(self, state: VideoReadyState, timeout: int = 5) -> bool:
        try:
            self.wait_until(
                lambda d: d.execute_script(
                    """
                    const video = document.querySelector('div[class*="playerContainer"] video');
                    return video && video.readyState >= arguments[0];
                    """,
                    int(state),
                ),
                timeout=timeout,
            )
            return True
        except TimeoutException:
            return False
