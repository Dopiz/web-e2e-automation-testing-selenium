"""Site-agnostic WebDriver construction.

One factory per supported browser with a uniform signature `(headless, device) -> WebDriver`, dispatched by
name through `create_driver`. Adding an engine is one registry entry; an unknown name fails loudly with the
supported list instead of silently falling back.
"""

import logging
from typing import Callable, Optional

import pytest
from selenium import webdriver
from selenium.common.exceptions import InvalidArgumentException
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.chromium.options import ChromiumOptions
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.firefox.service import Service as FirefoxService
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.firefox import GeckoDriverManager
from webdriver_manager.microsoft import EdgeChromiumDriverManager

from utils.helper import ConfigHelper

logger = logging.getLogger("automation")


def _chromium_options(options: ChromiumOptions, headless: bool, mobile_emulation: dict | None) -> ChromiumOptions:
    """Common option setup shared by Chromium-based browsers (Chrome, Edge)."""
    if headless:
        options.add_argument("--headless=new")
    if mobile_emulation:
        options.add_experimental_option("mobileEmulation", mobile_emulation)
    else:
        window_size = ConfigHelper().get("browser")["window_size"]
        options.add_argument(f"--window-size={window_size['width']},{window_size['height']}")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    return options


def _responsive_emulation() -> dict:
    """Build a custom mobileEmulation dict from the configured responsive profile."""
    responsive = ConfigHelper().get("browser")["responsive"]
    emulation = {
        "deviceMetrics": {
            "width": responsive["width"],
            "height": responsive["height"],
            "pixelRatio": responsive.get("pixel_ratio", 1.0),
            "touch": True,
        }
    }
    user_agent = responsive.get("user_agent")
    if user_agent:
        emulation["userAgent"] = user_agent
    return emulation


def _launch_chrome(headless: bool, mobile_emulation: dict | None) -> webdriver.Chrome:
    service = ChromeService(ChromeDriverManager().install())
    options = _chromium_options(ChromeOptions(), headless, mobile_emulation)
    return webdriver.Chrome(service=service, options=options)


def _launch_edge(headless: bool, mobile_emulation: dict | None) -> webdriver.Edge:
    service = EdgeService(EdgeChromiumDriverManager().install())
    options = _chromium_options(EdgeOptions(), headless, mobile_emulation)
    return webdriver.Edge(service=service, options=options)


def _create_chromium_driver(launch: Callable, headless: bool, device: Optional[str]) -> webdriver.Remote:
    """Device-emulation dispatch shared by Chromium-based browsers."""
    if not device:
        return launch(headless, None)

    # Explicit responsive mode: skip the preset lookup and use the configured viewport.
    if device.lower() == "responsive":
        return launch(headless, _responsive_emulation())

    # Prefer the browser's built-in device preset (e.g. "iPhone 14 Pro Max", "Pixel 7").
    try:
        return launch(headless, {"deviceName": device})
    except InvalidArgumentException:
        # Unknown device name -> fall back to responsive emulation with configured width/height.
        logger.warning(f"Device preset '{device}' not found; falling back to responsive emulation.")
        return launch(headless, _responsive_emulation())


def _create_chrome_driver(headless: bool, device: Optional[str]) -> webdriver.Chrome:
    return _create_chromium_driver(_launch_chrome, headless, device)


def _create_edge_driver(headless: bool, device: Optional[str]) -> webdriver.Edge:
    return _create_chromium_driver(_launch_edge, headless, device)


def _create_firefox_driver(headless: bool, device: Optional[str]) -> webdriver.Firefox:
    if device:
        logger.warning("Firefox does not support mobile emulation; ignoring --device.")
    options = FirefoxOptions()
    if headless:
        options.add_argument("--headless")
    service = FirefoxService(GeckoDriverManager().install())
    return webdriver.Firefox(service=service, options=options)


def _create_safari_driver(headless: bool, device: Optional[str]) -> webdriver.Safari:
    # safaridriver ships with macOS (enable once via `safaridriver --enable`); no driver manager needed.
    if headless:
        raise pytest.UsageError("Safari does not support headless mode; drop --headless or pick another browser.")
    if device:
        logger.warning("Safari does not support mobile emulation; ignoring --device.")
    return webdriver.Safari()


# One factory per supported browser, uniform signature: (headless, device) -> WebDriver.
_DRIVER_FACTORIES: dict[str, Callable[[bool, Optional[str]], webdriver.Remote]] = {
    "chrome": _create_chrome_driver,
    "edge": _create_edge_driver,
    "firefox": _create_firefox_driver,
    "safari": _create_safari_driver,
}


def create_driver(browser_name: str, headless: bool, device: Optional[str]) -> webdriver.Remote:
    """Build a WebDriver for `browser_name`, failing loudly on unsupported names."""
    factory = _DRIVER_FACTORIES.get(browser_name.lower())
    if factory is None:
        supported = ", ".join(sorted(_DRIVER_FACTORIES))
        raise pytest.UsageError(f"Unsupported browser '{browser_name}'. Supported: {supported}")
    return factory(headless, device)
