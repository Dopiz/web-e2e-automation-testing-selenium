from selenium.webdriver.remote.webdriver import WebDriver

from pages.base_page import step
from pages.twitch.base import TwitchBasePage


class DirectoryPage(TwitchBasePage):
    element_file_path = "twitch/directory"

    def __init__(self, driver: WebDriver) -> None:
        super().__init__(driver)

    @step("Search by terms: {keyword}")
    def search_by_terms(self, keyword: str):
        from pages.twitch.search import SearchPage

        self.send_keys("SEARCH_INPUT", keyword, clear=True)
        self.click("SEARCH_RESULT_TERM", title=keyword)
        return SearchPage(self.driver)

    @step("Search for category: {keyword}")
    def search_for_category(self, keyword: str):
        from pages.twitch.category import CategoryPage

        self.send_keys("SEARCH_INPUT", keyword, clear=True)
        self.find_visible("SEARCH_RESULT_CATEGORY", title=keyword)
        self.click("SEARCH_RESULT_CATEGORY", title=keyword)
        return CategoryPage(self.driver)
