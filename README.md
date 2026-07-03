English | [繁體中文](README.zh-TW.md)

# Web E2E Automation Testing Framework

A general-purpose **web end-to-end (E2E)** testing framework built with **Selenium**, **Pytest**, and **Allure**, following the **Page Object Model (POM)**. The framework core — `BasePage`, driver management, layered configuration, and YAML-driven selectors / test data — is **site-agnostic and reusable across projects**; Twitch mobile web (`m.twitch.tv`) serves as the demo target.

## Demo

**Live Allure report:** [https://dopiz.github.io/web-e2e-automation-testing-selenium/](https://dopiz.github.io/web-e2e-automation-testing-selenium/)

![Demo](demo.gif)

The demo scenarios drive Twitch mobile web and verify that a live stream actually starts playing — the video's `readyState` must reach `HAVE_CURRENT_DATA`.

| Test | Case | Expected |
|------|------|----------|
| `test_navbar_navigation` | Navigate across pages via the navbar | ✅ pass (smoke) |
| `test_search_by_term` | Search term `StarCraft II`, play a channel | ✅ pass |
| `test_search_by_category` | Search category `StarCraft II`, play a channel | ✅ pass |
| `test_search_by_category` | Search category `invalidCategory` | ⚠️ xfail — intentional failure (report demo) |

## Tech Stack

| Tool                                                                       | Version | Purpose                                                           |
| -------------------------------------------------------------------------- | ------- | ----------------------------------------------------------------- |
| [uv](https://github.com/astral-sh/uv)                                      | latest  | Python package / venv manager                                     |
| [Pytest](https://docs.pytest.org/)                                         | 9.0.2   | Test framework                                                    |
| [Selenium](https://www.selenium.dev/)                                      | 4.27.1  | Browser automation                                                |
| [webdriver-manager](https://github.com/SergeyPirogov/webdriver_manager)    | 4.0.2   | Automatic browser-driver management                               |
| [pytest-rerunfailures](https://github.com/pytest-dev/pytest-rerunfailures) | 16.1    | Auto-retry flaky tests                                            |
| [allure-pytest](https://pypi.org/project/allure-pytest/)                   | 2.15.3  | Emits Allure results, `@allure.step`, attachments                 |
| [Allure](https://allurereport.org/)                                        | 3.8.2   | Report generator & viewer (`allure serve`)                        |
| [PyYAML](https://pyyaml.org/)                                              | 6.0.3   | Config, selector & test-data loading                             |
| [Ruff](https://github.com/astral-sh/ruff)                                  | 0.15.7  | Linter & formatter                                                |

## Project Structure

The tree below shows the **site-agnostic core** (top) and the **demo target** (`twitch/` subfolders). To automate a new site, add sibling folders under `elements/`, `pages/`, `testdata/`, and `tests/` — the core is untouched.

```
.
├── .github/workflows/              # CI: run tests, publish Allure report to Pages
├── pages/
│   ├── base_page.py                # BasePage: WebDriverWait wrappers, @step decorator, error context  ← CORE
│   └── twitch/                     # Demo POM (one Page Object per screen state)
│       ├── components/             # Reusable cross-page components (navbar)
│       ├── base.py                 # TwitchBasePage: config setup / component composition
│       ├── root.py  directory.py  category.py  search.py  channel.py  streamer.py
├── elements/                       # YAML selectors (XPath), mirrors pages/ layout
│   └── twitch/                     # channel / directory / navbar / root / search / streamer .yaml
├── testdata/                       # Data-driven cases — one yaml per test class, one key per test
│   └── twitch/search_scenario.yaml
├── tests/
│   ├── conftest.py                 # Fixture wiring: driver / data / auth_session                    ← CORE
│   └── twitch/                     # test_navigation.py (smoke) / test_search_scenario.py
├── configuration/                  # Layered config (deep-merged)                                    ← CORE
│   ├── default.yaml                # element_wait_timeout, window size, responsive profile, URLs
│   └── staging.yaml                # Environment overrides
├── common/                         # Business-semantic constants (e.g. VideoReadyState)
├── utils/                          # Site-agnostic utilities                                          ← CORE
│   ├── driver_factory.py           # Browser factory registry (chrome / edge / firefox / safari)
│   ├── helper.py                   # Cached YAML loaders (Config / Element / Data), singleton
│   ├── auth.py                     # AuthSession: login-once cookie reuse across fresh drivers
│   ├── allure_report.py            # Allure integration (per-case parameter splitting)
│   ├── decorator.py                # `parametrize` shorthand for data-driven tests
│   └── singleton.py                # Singleton metaclass
├── conftest.py                     # Root pytest hooks: logging, Allure screenshots / HTML snapshots  ← CORE
├── pytest.ini                      # Default pytest options & markers
├── ruff.toml                       # Ruff lint / format config
├── .pre-commit-config.yaml         # Ruff pre-commit hooks
└── pyproject.toml                  # Dependencies (managed by uv, locked by uv.lock)
```

## Design Highlights

### Site-agnostic framework core

Everything under `pages/base_page.py`, `configuration/`, and `utils/` (driver factory, YAML loaders, AuthSession, Allure integration) carries **no business semantics** — it knows how to wait, resolve selectors, build drivers, and collect artifacts, but nothing about Twitch. A new site plugs in by adding a folder per layer:

- **BasePage** wraps `WebDriverWait` + `expected_conditions` so every interaction waits for the right condition; it also resolves selectors from YAML and produces descriptive timeout errors (element key + XPath + current URL).
- **Page Objects** subclass a per-site base (e.g. `TwitchBasePage`) that composes shared components and exposes `open()` from config. One class per screen state; actions return the next Page Object for fluent chaining; **assertions stay in tests**.
- **Driver factory** (`utils/driver_factory.py`) is a registry keyed by browser name — `chrome` / `edge` / `firefox` / `safari` — so adding an engine is one entry, and an unknown name fails loudly instead of silently falling back.

### YAML-based element management

Selectors live in YAML under `elements/`, decoupled from page logic. When the UI changes, update the YAML — no Python touched. Selectors support `{placeholder}` templating, filled at call time via kwargs.

```yaml
# elements/twitch/directory.yaml
SEARCH_INPUT: "//input[@type='search' and contains(@class, 'ScInputBase')]"
SEARCH_RESULT_TERM: "//a[contains(@href, 'term')]//p[@title='{title}']"
```

### Environment-based configuration

Configuration lives in `configuration/` and resolves through three layers (low to high):

- **`default.yaml` — the shared base.** Parameters common to every environment (explicit-wait timeout, window size, responsive profile, URLs) are declared once and reused everywhere.
- **Per-environment overrides.** `--env=staging` deep-merges `staging.yaml` onto the base, so each environment inherits the defaults and only re-declares what it changes.
- **`TEST_*` environment variables.** A runtime channel overriding any value — letting CI inject secrets (e.g. account tokens) without committing them. Double underscore maps to nesting, e.g. `TEST_TWITCH__ENTRY_URL` → `twitch.entry_url`.

Mobile emulation is driven separately by `--device` (a Chrome DevTools device name); `responsive` or any unknown name falls back to the configured `browser.responsive` viewport (width / height / pixel ratio / user agent).

### Page Object Model with explicit waits

Mixing implicit and explicit waits compounds timeouts and causes flaky, hard-to-predict behavior, so this framework relies on **explicit waits only**:

- `click` / `find_clickable` wait for the element to be clickable
- `send_keys` / `find_element` wait for the element to be present
- `find_visible` waits for visibility; `find_elements` waits until at least one match appears
- `click_element_by_index` scrolls into view and retries on stale / intercepted clicks

```python
root_page.open()
directory_page = root_page.navbar.go_to_directory()
search_page = directory_page.search_by_terms(keyword="StarCraft II").open_channels_tab()
assert len(search_page.channels) > 0
```

### Data-driven tests

Test data lives in `testdata/{site}/*.yaml` — **one file per test class, one key per test function**. Each key holds a list of cases; every case carries its own `description` (used as the test id) plus optional `is_skip` / `is_xfail` flags (with `skip_reason` / `xfail_reason`), handled centrally by the `data` fixture.

```yaml
# testdata/twitch/search_scenario.yaml
test_search_by_term:
  - keyword: "StarCraft II"
    description: "Search by term 'StarCraft II' and play a channel video"
```

A small `parametrize` decorator (`utils/decorator.py`) wraps the repetitive `pytest.mark.parametrize` boilerplate and feeds each case into the indirect `data` fixture:

```python
test_data = DataHelper().read("twitch/search_scenario")

class TestSearchScenario:
    @parametrize(test_data["test_search_by_term"])
    def test_search_by_term(self, data, root_page):
        ...  # `data` is one case dict
```

Tests that need no data simply skip the decorator and the `data` parameter.

### Login state reuse (`AuthSession`)

Function-scoped drivers give every test a clean browser, which also wipes login state. Instead of sharing one browser across tests (state leakage), `utils/auth.py` caches the *product* of login — cookies — and re-injects them into each fresh browser via the `logged_in_driver` fixture: login runs once per session, every test still gets an isolated browser.

Expiry is handled in two layers: cookies nearing their `expiry` timestamp trigger a proactive re-login, and an optional `validate` callback catches server-side revocation after injection (one re-login retry, then fail loudly). Services opt in by overriding the `auth_session` fixture with their own login flow — see the docstring in `tests/conftest.py`.

### Automatic artifact collection

The root `conftest.py` hooks into pytest's reporting to capture screenshots (`driver.get_screenshot_as_png()`) after every test and HTML snapshots (`driver.page_source`) on failure, both attached to the Allure report. Each Page Object action is logged as an Allure step via the `@step` decorator.

### Code quality & formatting

Ruff is the linter / formatter, wired into a pre-commit hook:

```bash
pre-commit install       # one-time setup
uv run ruff check .      # lint
uv run ruff format .     # format
```

## Setup

### 1. Install dependencies

Dependencies are declared in `pyproject.toml` and locked in `uv.lock`:

```bash
uv sync
```

> Browser drivers are downloaded automatically by `webdriver-manager` on first run — no manual driver setup needed. A local browser (Chrome / Edge / Firefox / Safari) is required.

### 2. Run tests

```bash
uv run pytest                 # all tests
uv run pytest -m smoke        # only smoke tests
```

## Test Options

Custom options defined via `pytest_addoption`:

| Option       | Default   | Description  |
| ------------ | --------- | ------------ |
| `--env`      | `default` | Config environment merged from `configuration/` (e.g. `default`, `staging`) |
| `--browser`  | `chrome`  | Browser engine: `chrome` / `edge` / `firefox` / `safari`. Mobile emulation (`--device`) is Chromium-only; Safari has no headless mode and needs a one-time `safaridriver --enable` on macOS. An unsupported name fails with a usage error listing the supported browsers. |
| `--headless` | `False`   | Run in headless mode |
| `--device`   | `None`    | Chrome DevTools device name for mobile emulation (e.g. `iPhone 12 Pro`, `Pixel 7`). `responsive` or any unknown name falls back to the `browser.responsive` profile in config. |

```bash
# Firefox in headless mode
uv run pytest --browser=firefox --headless

# Staging environment
uv run pytest --env=staging

# Emulate a specific mobile device
uv run pytest --device="Pixel 7"

# A single test case
uv run pytest tests/twitch/test_search_scenario.py::TestSearchScenario::test_search_by_term

# By marker (strict-markers is enabled; smoke / regression / slow / flaky)
uv run pytest -m smoke
```

Any config value can also be overridden at runtime via `TEST_*` environment variables; double underscore maps to nesting, e.g. `TEST_TWITCH__ENTRY_URL` → `twitch.entry_url`.

## Allure Report

```bash
# allure-pytest writes results to allure-results/ (enabled by default in pytest.ini)
uv run pytest --alluredir=allure-results

# Generate & open the HTML report
allure serve allure-results
```

The report includes **test results**, **test steps** (each Page Object action via `@step`), **screenshots** (after every test), and **HTML snapshots** (on failure).

## Testing Strategy

A full E2E strategy spans several layers — the ones shown in this demo are marked; the rest build on the same framework.

### 1. Critical-path smoke

A fast, low-flakiness sanity check of core navigation, marked `smoke` so CI can gate on it before the heavier suite. *(example: `test_navbar_navigation`)*

### 2. End-to-end user journeys

Drive a real user flow across multiple pages and assert the true end state — not just that elements exist. *(example: search → open channel → assert the video reaches `HAVE_CURRENT_DATA`, i.e. it actually plays)*

### 3. Data-driven equivalence partitioning

Design cases by input class (one representative per class) via `testdata/*.yaml`, cutting run time without losing coverage. Expected-failure and skip cases are declared in data, not code. *(example: valid vs. `invalidCategory`, the latter marked `is_xfail`)*

### 4. Cross-browser & responsive coverage

The same suite runs on `chrome` / `edge` / `firefox` / `safari` and under mobile emulation via `--device`, so layout and behavior are verified across engines and viewports.

### 5. Flake control

Explicit waits everywhere, targeted retries for genuinely stale elements (`click_element_by_index`), and `pytest-rerunfailures` as an outer safety net. On failure, screenshots + HTML snapshots are captured automatically for triage.

### 6. Further directions

The same framework extends beyond the demo:

- **Authenticated flows** — reuse login state across tests via `AuthSession` (`utils/auth.py`) instead of logging in per test.
- **Visual regression** — the screenshot hook already captures per-test PNGs; diff them against baselines to catch visual regressions.
- **Accessibility / performance** — inject axe-core or read `performance` timings inside a Page Object step and assert on the result.
- **Parallel execution** — add `pytest-xdist` once the suite grows enough to warrant it (function-scoped drivers are already isolation-safe).

## Example Test Cases

Tests are data-driven: one YAML file per test class, **one key per test function**, each key holding a list of cases.

| Test                      | Case                                              | Expected                                          |
| ------------------------- | ------------------------------------------------- | ------------------------------------------------- |
| `test_navbar_navigation`  | Navigate root ↔ directory via the navbar          | ✅ each landing URL matches (smoke)               |
| `test_search_by_term`     | Search term `StarCraft II`, open a channel        | ✅ video reaches `HAVE_CURRENT_DATA`              |
| `test_search_by_category` | Search category `StarCraft II`, open a channel    | ✅ video reaches `HAVE_CURRENT_DATA`              |
| `test_search_by_category` | Search category `invalidCategory`                 | ⚠️ xfail — intentional failure for the report demo |
