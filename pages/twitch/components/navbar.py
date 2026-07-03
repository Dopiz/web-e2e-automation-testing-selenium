from selenium.webdriver.remote.webdriver import WebDriver

from pages.base_page import BasePage, step


class NavbarComponent(BasePage):
    element_file_path = "twitch/navbar"

    def __init__(self, driver: WebDriver) -> None:
        super().__init__(driver)

    @step("Navigate to Root page")
    def go_to_root(self):
        from pages.twitch.root import RootPage

        self.click("ROOT_PAGE_BUTTON")
        return RootPage(self.driver)

    @step("Navigate to Directory page")
    def go_to_directory(self):
        from pages.twitch.directory import DirectoryPage

        self.click("DIRECTORY_PAGE_BUTTON")
        return DirectoryPage(self.driver)

    # TODO: go_to_activity, go_to_home
