import functools
import inspect
import logging
import time
from typing import Callable, List, Optional

import allure
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    ElementNotInteractableException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from utils.helper import ConfigHelper, ElementHelper

logger = logging.getLogger("automation")


def step(description: str):
    """Decorator that combines allure.step and logging.

    Placeholders in `description` are resolved against the bound arguments (positional, keyword, and defaults alike).
    """

    def decorator(func):
        signature = inspect.signature(func)
        # Apply allure.step to the original function so allure formats the title from the real signature
        # (a *args/**kwargs wrapper would break placeholder resolution for positional calls).
        stepped = allure.step(description)(func)

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            bound = signature.bind(*args, **kwargs)
            bound.apply_defaults()
            logger.info(f"Step: {description.format(**bound.arguments)}", stacklevel=2)
            return stepped(*args, **kwargs)

        return wrapper

    return decorator


class BasePage:
    element_file_path: Optional[str] = None

    def __init__(self, driver: WebDriver) -> None:
        self.driver = driver
        self._config = ConfigHelper()
        self._default_timeout = self._config.get("browser", {}).get("element_wait_timeout", 5)
        self.wait = WebDriverWait(self.driver, self._default_timeout)
        if self.element_file_path is not None:
            self.elements = ElementHelper().read(self.element_file_path)

    def open(self, url: str = ""):
        self.driver.get(url)

    def _resolve_xpath(self, element_key: str, **kwargs) -> str:
        xpath = self.elements[element_key]
        if kwargs:
            xpath = xpath.format(**kwargs)
        return xpath

    def _describe(self, xpath: str) -> str:
        return f"XPath: {xpath} | URL: {self.driver.current_url}"

    def _wait_for(
        self,
        condition: Callable,
        element_key: str,
        xpath: str,
        error_hint: str,
        timeout: Optional[int] = None,
    ):
        """Wait for an expected condition on an XPath locator, raising a descriptive TimeoutException."""
        wait = self.wait if timeout is None else WebDriverWait(self.driver, timeout)
        try:
            return wait.until(condition((By.XPATH, xpath)))
        except TimeoutException:
            raise TimeoutException(
                f"Element '{element_key}' {error_hint} within {timeout or self._default_timeout}s. "
                f"{self._describe(xpath)}"
            )

    def find_element(self, element_key: str, **kwargs) -> WebElement:
        xpath = self._resolve_xpath(element_key, **kwargs)
        return self._wait_for(EC.presence_of_element_located, element_key, xpath, "not found")

    def find_clickable(self, element_key: str, **kwargs) -> WebElement:
        xpath = self._resolve_xpath(element_key, **kwargs)
        return self._wait_for(EC.element_to_be_clickable, element_key, xpath, "not clickable")

    def find_visible(self, element_key: str, **kwargs) -> WebElement:
        xpath = self._resolve_xpath(element_key, **kwargs)
        return self._wait_for(EC.visibility_of_element_located, element_key, xpath, "not visible")

    def find_elements(self, element_key: str, **kwargs) -> List[WebElement]:
        xpath = self._resolve_xpath(element_key, **kwargs)
        return self._wait_for(EC.presence_of_all_elements_located, element_key, xpath, "matched no elements")

    def send_keys(self, element_key: str, value: str, clear: bool = False, **kwargs) -> None:
        xpath = self._resolve_xpath(element_key, **kwargs)
        el = self._wait_for(EC.presence_of_element_located, element_key, xpath, "not found")
        try:
            if clear:
                el.clear()
            el.send_keys(value)
        except ElementNotInteractableException:
            raise ElementNotInteractableException(
                f"Element '{element_key}' is present but cannot receive input (may be hidden or disabled). "
                f"{self._describe(xpath)}"
            )

    def click(self, element_key: str, **kwargs) -> None:
        xpath = self._resolve_xpath(element_key, **kwargs)
        el = self._wait_for(EC.element_to_be_clickable, element_key, xpath, "not clickable")
        try:
            el.click()
        except ElementNotInteractableException:
            raise ElementNotInteractableException(
                f"Element '{element_key}' is present but not interactable (may be hidden or covered). "
                f"{self._describe(xpath)}"
            )
        except ElementClickInterceptedException:
            raise ElementClickInterceptedException(
                f"Element '{element_key}' click was intercepted by another element. {self._describe(xpath)}"
            )

    def click_element_by_index(
        self,
        element_key: str,
        index: int = 0,
        retries: int = 3,
        **kwargs,
    ):
        """Locate elements by key and click the one at `index`, retrying on stale or intercepted clicks."""
        for attempt in range(retries):
            try:
                target = self.find_elements(element_key, **kwargs)[index]
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", target)
                self.wait.until(EC.element_to_be_clickable(target))
                target.click()
                return
            except (StaleElementReferenceException, ElementClickInterceptedException):
                if attempt == retries - 1:
                    raise
                time.sleep(0.5)

    def click_if_visible(self, element_key: str, timeout: Optional[int] = None, **kwargs) -> bool:
        """Click an element if it becomes clickable within timeout. Returns True if clicked."""
        xpath = self._resolve_xpath(element_key, **kwargs)
        try:
            wait = WebDriverWait(self.driver, timeout or self._default_timeout)
            button = wait.until(EC.element_to_be_clickable((By.XPATH, xpath)))
            button.click()
            return True
        except TimeoutException:
            return False

    def wait_until(self, condition, timeout: Optional[int] = None):
        """Wait for a custom condition (lambda/callable) to be truthy."""
        wait = WebDriverWait(self.driver, timeout or self._default_timeout)
        return wait.until(condition)

    @step("Scroll {times} time(s)")
    def scroll(self, times: int = 1, delta: int = 300):
        for _ in range(times):
            self.driver.execute_script(f"window.scrollBy(0, {delta});")
