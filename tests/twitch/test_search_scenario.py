import pytest

from common.constants import VideoReadyState
from pages.twitch.root import RootPage
from utils.decorator import parametrize
from utils.helper import DataHelper

test_data = DataHelper().read("twitch/search_scenario")


@pytest.fixture
def root_page(driver):
    return RootPage(driver)


@pytest.mark.regression
class TestSearchScenario:
    @parametrize(test_data["test_search_by_term"])
    def test_search_by_term(self, data, root_page: RootPage):
        """Search for a term, select a channel from results, and verify video playback.

        Steps:
        1. Open home page and navigate to directory page.
        2. Search for the given keyword and select it from results.
        3. Switch to the channels tab.
        4. Verify search results contain at least one channel.
        5. Scroll down and enter the first available channel.
        6. Dismiss the start-watching overlay if present.
        7. Assert the video reaches at least HAVE_CURRENT_DATA ready state.
        """
        root_page.open()
        directory_page = root_page.navbar.go_to_directory()
        search_page = directory_page.search_by_terms(keyword=data["keyword"])
        search_page = search_page.open_channels_tab()
        assert len(search_page.channels) > 0, "No channels found in search results"

        search_page.scroll(times=2, delta=300)
        channel_page = search_page.go_to_channel(index=0)
        channel_page.dismiss_start_watching_overlay()
        assert channel_page.wait_for_video_state(state=VideoReadyState.HAVE_CURRENT_DATA), (
            "Video did not reach HAVE_CURRENT_DATA state"
        )

    @parametrize(test_data["test_search_by_category"])
    def test_search_by_category(self, data, root_page: RootPage):
        """Search for a category, enter its page, select a channel, and verify video playback.

        Steps:
        1. Open home page and navigate to directory page.
        2. Search for the given category keyword and enter its page.
        3. Verify the category page contains at least one channel.
        4. Scroll down and enter the first available channel.
        5. Dismiss the start-watching overlay if present.
        6. Assert the video reaches at least HAVE_CURRENT_DATA ready state.
        """
        root_page.open()
        directory_page = root_page.navbar.go_to_directory()
        category_page = directory_page.search_for_category(keyword=data["keyword"])
        assert len(category_page.channels) > 0, "No channels found on category page"

        category_page.scroll(times=2, delta=300)
        channel_page = category_page.go_to_channel(index=0)
        channel_page.dismiss_start_watching_overlay()
        assert channel_page.wait_for_video_state(state=VideoReadyState.HAVE_CURRENT_DATA), (
            "Video did not reach HAVE_CURRENT_DATA state"
        )
