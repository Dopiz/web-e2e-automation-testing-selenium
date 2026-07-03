import pytest

from pages.twitch.root import RootPage


@pytest.fixture
def root_page(driver):
    return RootPage(driver)


@pytest.mark.smoke
class TestNavigation:
    def test_navbar_navigation(self, root_page: RootPage):
        """Navigate across pages via the navbar and verify each landing URL.

        Steps:
        1. Open home page.
        2. Navigate to the directory page via the navbar; verify the URL.
        3. Navigate back to the root page via the navbar; verify the URL.
        """
        root_page.open()
        directory_page = root_page.navbar.go_to_directory()
        assert directory_page.wait_until(lambda d: d.current_url.startswith(directory_page.config["directory_url"])), (
            "Did not land on the directory page"
        )

        root_page = directory_page.navbar.go_to_root()
        assert root_page.wait_until(lambda d: d.current_url == root_page.config["entry_url"]), (
            "Did not land back on the root page"
        )
