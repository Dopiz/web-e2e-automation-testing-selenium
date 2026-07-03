import allure
import pytest

from utils.auth import AuthSession
from utils.driver_factory import create_driver


@pytest.fixture
def data(request) -> dict:
    """Indirect parametrize fixture that handles is_skip / is_xfail and allure description."""
    data = request.param
    if data.get("is_skip"):
        pytest.skip(reason=data.get("skip_reason", "Skipped by test data"))
    if data.get("is_xfail"):
        request.node.add_marker(pytest.mark.xfail(reason=data.get("xfail_reason", "Expected failure by test data")))
    if data.get("description"):
        allure.dynamic.description(data["description"])
    return data


@pytest.fixture
def driver(request):
    """Function-scoped driver: fresh browser for each test."""
    driver = create_driver(
        request.config.getoption("--browser"),
        request.config.getoption("--headless"),
        request.config.getoption("--device"),
    )
    yield driver
    driver.quit()


@pytest.fixture(scope="session")
def auth_session(request) -> AuthSession:
    """Login-once session whose cookies are re-injected into every fresh driver.

    Override this fixture in a service-level conftest with a real login flow, e.g.:

        @pytest.fixture(scope="session")
        def auth_session(request):
            def login() -> list[dict]:
                driver = create_driver(
                    request.config.getoption("--browser"),
                    request.config.getoption("--headless"),
                    request.config.getoption("--device"),
                )
                try:
                    LoginPage(driver).login(username, password)  # or an API call
                    return driver.get_cookies()
                finally:
                    driver.quit()

            return AuthSession(
                login=login,
                base_url=ConfigHelper().get("twitch")["entry_url"],
                validate=lambda d: bool(d.get_cookie("auth-token")),
            )
    """
    pytest.skip("No auth_session configured for this service; override the fixture with a real login flow.")


@pytest.fixture
def logged_in_driver(driver, auth_session):
    """Fresh browser per test, with the session's login state injected."""
    auth_session.apply_to(driver)
    return driver
