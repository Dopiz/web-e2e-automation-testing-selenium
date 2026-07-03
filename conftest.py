import logging
import os
from pathlib import Path

import allure
import pytest

from utils.allure_report import split_data_parameter

logger = logging.getLogger("automation")


def pytest_addoption(parser):
    parser.addoption("--env", action="store", default="default", help="Config environment name (default, staging, etc)")
    parser.addoption("--headless", action="store_true", default=False)
    parser.addoption("--browser", action="store", default="chrome")
    parser.addoption("--device", action="store", default=None)


def pytest_configure(config):
    from utils.helper import ConfigHelper

    config_helper = ConfigHelper(env=config.getoption("--env"))

    config.artifact_path = Path(__file__).parent / "artifacts"
    os.makedirs(config.artifact_path, exist_ok=True)

    log_path = config.artifact_path / "auto_test.log"
    handler = logging.FileHandler(log_path, mode="w", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

    logger.info(f"Env: {config.getoption('--env')}")
    logger.info(f"Config: {config_helper.all}")


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()

    # Store result on node so fixtures can check pass/fail during teardown
    setattr(item, f"rep_{report.when}", report)

    if report.when == "call":
        logger.info(f"Result: {report.outcome.upper()}")
        if report.failed:
            logger.error(f"Failure reason: {report.longreprtext}")

    # Split on call, or on setup for tests skipped before the call phase
    # (is_skip cases never reach "call" but still report the blob otherwise).
    if report.when == "call" or (report.when == "setup" and report.outcome != "passed"):
        split_data_parameter(item)

    if report.when != "call":
        return

    driver = item.funcargs.get("driver")
    if not driver:
        return

    case_name = item.name.replace("[", "_").replace("]", "")

    # Screenshot
    try:
        screenshot_path = os.path.join(item.config.artifact_path, f"{case_name}.png")
        screenshot_bytes = driver.get_screenshot_as_png()
        with open(screenshot_path, "wb") as f:
            f.write(screenshot_bytes)
        allure.attach(
            screenshot_bytes,
            name="Screenshot",
            attachment_type=allure.attachment_type.PNG,
        )
    except Exception:
        logger.warning("Fail to save screenshot")

    # HTML snapshot (only on failure)
    if not report.failed:
        return

    try:
        html_content = driver.page_source
        html_path = os.path.join(item.config.artifact_path, f"{case_name}.html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        allure.attach(html_content, name="Page HTML", attachment_type=allure.attachment_type.HTML)
    except Exception:
        logger.warning("Fail to save HTML snapshot")
