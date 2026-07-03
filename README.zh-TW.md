[English](README.md) | 繁體中文

# Web E2E 自動化測試框架

以 **Selenium**、**Pytest**、**Allure** 建構，並遵循 **Page Object Model（POM）** 的通用 **Web 端對端（E2E）** 測試框架。框架核心——`BasePage`、driver 管理、分層設定、YAML 驅動的 selector 與測試資料——**與網站無關、可跨專案重用**；Twitch 行動版網頁（`m.twitch.tv`）為示範目標。

## Demo

**Live Allure Report：** [https://dopiz.github.io/web-e2e-automation-testing-selenium/](https://dopiz.github.io/web-e2e-automation-testing-selenium/)

![Demo](demo.gif)

示範情境操作 Twitch 行動版網頁，並驗證直播是否真的開始播放——影片的 `readyState` 必須達到 `HAVE_CURRENT_DATA`。

| 測試 | 案例 | 預期結果 |
|------|------|----------|
| `test_navbar_navigation` | 透過 navbar 跨頁導航 | ✅ 通過（smoke） |
| `test_search_by_term` | 搜尋關鍵字 `StarCraft II` 並播放頻道 | ✅ 通過 |
| `test_search_by_category` | 搜尋分類 `StarCraft II` 並播放頻道 | ✅ 通過 |
| `test_search_by_category` | 搜尋分類 `invalidCategory` | ⚠️ xfail——刻意失敗（報表示範用） |

## 技術棧

| 工具                                                                       | 版本    | 用途                                               |
| -------------------------------------------------------------------------- | ------- | -------------------------------------------------- |
| [uv](https://github.com/astral-sh/uv)                                      | latest  | Python 套件 / 虛擬環境管理器                       |
| [Pytest](https://docs.pytest.org/)                                         | 9.0.2   | 測試框架                                           |
| [Selenium](https://www.selenium.dev/)                                      | 4.27.1  | 瀏覽器自動化                                       |
| [webdriver-manager](https://github.com/SergeyPirogov/webdriver_manager)    | 4.0.2   | 自動管理瀏覽器 driver                              |
| [pytest-rerunfailures](https://github.com/pytest-dev/pytest-rerunfailures) | 16.1    | 自動重跑不穩定的測試                               |
| [allure-pytest](https://pypi.org/project/allure-pytest/)                   | 2.15.3  | 產出 Allure 結果、`@allure.step`、附件               |
| [Allure](https://allurereport.org/)                                        | 3.8.2   | 報表產生器與檢視器（`allure serve`）                |
| [PyYAML](https://pyyaml.org/)                                              | 6.0.3   | 設定、selector 與測試資料載入                       |
| [Ruff](https://github.com/astral-sh/ruff)                                  | 0.15.7  | Linter 與 formatter                                |

## 專案結構

下方結構區分**與網站無關的核心**（上層）與**示範目標**（`twitch/` 子資料夾）。要自動化一個新網站，只需在 `elements/`、`pages/`、`testdata/`、`tests/` 底下新增對應資料夾——核心完全不動。

```
.
├── .github/workflows/              # CI：執行測試、發佈 Allure 報表至 Pages
├── pages/
│   ├── base_page.py                # BasePage：WebDriverWait 包裝、@step 裝飾器、錯誤脈絡  ← 核心
│   └── twitch/                     # 示範 POM（一個 Page Object 對應一個畫面狀態）
│       ├── components/             # 可重用的跨頁元件（navbar）
│       ├── base.py                 # TwitchBasePage：設定初始化 / 元件組合
│       ├── root.py  directory.py  category.py  search.py  channel.py  streamer.py
├── elements/                       # YAML selector（XPath），結構與 pages/ 鏡像
│   └── twitch/                     # channel / directory / navbar / root / search / streamer .yaml
├── testdata/                       # 資料驅動案例——一個 yaml 對應一個測試類別，一個 key 對應一個測試
│   └── twitch/search_scenario.yaml
├── tests/
│   ├── conftest.py                 # Fixture 接線：driver / data / auth_session                    ← 核心
│   └── twitch/                     # test_navigation.py（smoke）/ test_search_scenario.py
├── configuration/                  # 分層設定（deep-merge）                                       ← 核心
│   ├── default.yaml                # element_wait_timeout、視窗大小、responsive profile、URL
│   └── staging.yaml                # 環境覆寫
├── common/                         # 具業務語意的常數（如 VideoReadyState）
├── utils/                          # 與網站無關的工具                                              ← 核心
│   ├── driver_factory.py           # 瀏覽器 factory registry（chrome / edge / firefox / safari）
│   ├── helper.py                   # 具快取的 YAML 載入器（Config / Element / Data），singleton
│   ├── auth.py                     # AuthSession：登入一次、cookie 於各新 driver 間重用
│   ├── allure_report.py            # Allure 整合（案例參數逐 key 拆分）
│   ├── decorator.py                # `parametrize` 資料驅動測試的簡寫
│   └── singleton.py                # Singleton metaclass
├── conftest.py                     # 根目錄 pytest hooks：logging、Allure 截圖 / HTML 快照         ← 核心
├── pytest.ini                      # 預設 pytest 選項與 markers
├── ruff.toml                       # Ruff lint / format 設定
├── .pre-commit-config.yaml         # Ruff pre-commit hook
└── pyproject.toml                  # 依賴（由 uv 管理、uv.lock 鎖定）
```

## 設計重點

### 與網站無關的框架核心

`pages/base_page.py`、`configuration/`，以及 `utils/`（driver factory、YAML 載入器、AuthSession、Allure 整合）——全都**不含任何業務語意**：它們知道如何等待、解析 selector、建立 driver、收集 artifact，但對 Twitch 一無所知。要接入一個新網站，只需每一層各新增一個資料夾：

- **BasePage** 包裝 `WebDriverWait` + `expected_conditions`，讓每次互動都先等待正確的條件；同時負責從 YAML 解析 selector，並產出帶脈絡的 timeout 錯誤（element key + XPath + 當下 URL）。
- **Page Object** 繼承各網站的基底（如 `TwitchBasePage`），由基底組合共用元件並從設定提供 `open()`。一個 class 對應一個畫面狀態；動作回傳下一個 Page Object 以支援流暢串接；**斷言保留在測試層**。
- **Driver factory**（`utils/driver_factory.py`）是以瀏覽器名稱為 key 的 registry——`chrome` / `edge` / `firefox` / `safari`——新增引擎只是一筆項目，未知名稱會直接明確報錯，而非靜默 fallback。

### YAML 元素管理

Selector 存放於 `elements/` 底下的 YAML，與頁面邏輯解耦。UI 改版時只需更新 YAML，不動 Python。Selector 支援 `{placeholder}` 模板，於呼叫時以 kwargs 填入。

```yaml
# elements/twitch/directory.yaml
SEARCH_INPUT: "//input[@type='search' and contains(@class, 'ScInputBase')]"
SEARCH_RESULT_TERM: "//a[contains(@href, 'term')]//p[@title='{title}']"
```

### 依環境的設定管理

設定位於 `configuration/`，透過三層由低至高解析：

- **`default.yaml`——共用基底。** 每個環境共通的參數（explicit-wait timeout、視窗大小、responsive profile、URL）在此宣告一次、處處重用。
- **各環境覆寫。** `--env=staging` 會將 `staging.yaml` deep-merge 到基底上，讓每個環境繼承預設值、只重新宣告需要改動的項目。
- **`TEST_*` 環境變數。** 覆寫任何值的執行期通道——讓 CI 動態注入密鑰（如帳號 token）而不必 commit。雙底線代表巢狀層級，例如 `TEST_TWITCH__ENTRY_URL` → `twitch.entry_url`。

行動裝置模擬則由 `--device`（Chrome DevTools 裝置名稱）獨立驅動；`responsive` 或任何未知名稱會 fallback 到設定中的 `browser.responsive` 視窗（寬 / 高 / 像素比 / user agent）。

### Page Object Model 搭配 explicit wait

混用 implicit 與 explicit wait 會使 timeout 疊加、造成不穩定且難以預測的行為，因此本框架**只採用 explicit wait**：

- `click` / `find_clickable` 等待元素可點擊
- `send_keys` / `find_element` 等待元素出現
- `find_visible` 等待可見；`find_elements` 等待至少一個匹配出現
- `click_element_by_index` 會 scroll into view，並在 stale / 被攔截的點擊時重試

```python
root_page.open()
directory_page = root_page.navbar.go_to_directory()
search_page = directory_page.search_by_terms(keyword="StarCraft II").open_channels_tab()
assert len(search_page.channels) > 0
```

### 資料驅動測試

測試資料位於 `testdata/{site}/*.yaml`——**一個檔案對應一個測試類別，一個 key 對應一個測試函式**。每個 key 底下是案例清單；每個案例自帶 `description`（作為 test id），以及可選的 `is_skip` / `is_xfail` 旗標（含 `skip_reason` / `xfail_reason`），由 `data` fixture 統一處理。

```yaml
# testdata/twitch/search_scenario.yaml
test_search_by_term:
  - keyword: "StarCraft II"
    description: "Search by term 'StarCraft II' and play a channel video"
```

一個小巧的 `parametrize` 裝飾器（`utils/decorator.py`）包裝了重複的 `pytest.mark.parametrize` 樣板，並將每個案例送入 indirect 的 `data` fixture：

```python
test_data = DataHelper().read("twitch/search_scenario")

class TestSearchScenario:
    @parametrize(test_data["test_search_by_term"])
    def test_search_by_term(self, data, root_page):
        ...  # `data` 為單一案例的 dict
```

不需要資料的測試，直接省略裝飾器與 `data` 參數即可。

### 登入狀態重用（`AuthSession`）

function-scoped driver 讓每個測試都拿到乾淨的瀏覽器，但也會一併清除登入狀態。為避免共用同一個瀏覽器造成狀態外洩，`utils/auth.py` 快取登入的**產物**——cookies——並透過 `logged_in_driver` fixture 重新注入每個新瀏覽器：登入每個 session 只跑一次，每個測試仍拿到隔離的瀏覽器。

過期處理分兩層：cookie 接近其 `expiry` 時間戳時主動重新登入；注入後再由可選的 `validate` callback 攔截 server 端撤銷（重登一次，仍失敗則明確拋錯）。各服務透過 override `auth_session` fixture 接上自己的登入流程——參見 `tests/conftest.py` 的 docstring。

### 自動收集 Artifact

根目錄的 `conftest.py` 掛入 pytest 的報告流程：每個測試後截圖（`driver.get_screenshot_as_png()`）、失敗時額外儲存 HTML 快照（`driver.page_source`），兩者皆附加到 Allure 報表。每個 Page Object 動作也透過 `@step` 裝飾器記錄為一個 Allure step。

### 程式碼品質與格式化

Ruff 作為 linter / formatter，已掛載 pre-commit hook：

```bash
pre-commit install       # 一次性設定
uv run ruff check .      # lint
uv run ruff format .     # 格式化
```

## 環境設定

### 1. 安裝依賴

依賴宣告於 `pyproject.toml`，並由 `uv.lock` 鎖定：

```bash
uv sync
```

> 首次執行時，`webdriver-manager` 會自動下載瀏覽器 driver——無需手動設定。需要本機瀏覽器（Chrome / Edge / Firefox / Safari）。

### 2. 執行測試

```bash
uv run pytest                 # 全部測試
uv run pytest -m smoke        # 僅 smoke 測試
```

## 測試選項

透過 `pytest_addoption` 定義的自訂選項：

| 選項         | 預設值    | 說明  |
| ------------ | --------- | ----- |
| `--env`      | `default` | 從 `configuration/` 合併的設定環境（如 `default`、`staging`） |
| `--browser`  | `chrome`  | 瀏覽器引擎：`chrome` / `edge` / `firefox` / `safari`。行動模擬（`--device`）僅 Chromium 系支援；Safari 不支援 headless，且需在 macOS 上一次性執行 `safaridriver --enable`。未知名稱會直接報錯並列出支援清單。 |
| `--headless` | `False`   | 以 headless 模式執行 |
| `--device`   | `None`    | 行動模擬用的 Chrome DevTools 裝置名稱（如 `iPhone 12 Pro`、`Pixel 7`）。`responsive` 或任何未知名稱會 fallback 到設定中的 `browser.responsive` profile。 |

```bash
# Firefox headless 模式
uv run pytest --browser=firefox --headless

# staging 環境
uv run pytest --env=staging

# 模擬特定行動裝置
uv run pytest --device="Pixel 7"

# 執行單一測試案例
uv run pytest tests/twitch/test_search_scenario.py::TestSearchScenario::test_search_by_term

# 依 marker 執行（已啟用 strict-markers；smoke / regression / slow / flaky）
uv run pytest -m smoke
```

任何設定值皆可於執行期以 `TEST_*` 環境變數覆寫；雙底線代表巢狀層級，例如 `TEST_TWITCH__ENTRY_URL` → `twitch.entry_url`。

## Allure 報表

```bash
# allure-pytest 會將結果寫入 allure-results/（pytest.ini 已預設啟用）
uv run pytest --alluredir=allure-results

# 產生並開啟 HTML 報表
allure serve allure-results
```

報表包含**測試結果**、**測試步驟**（每個 Page Object 動作透過 `@step`）、**截圖**（每個測試後）、**HTML 快照**（失敗時）。

## 測試策略

完整的 E2E 策略涵蓋多個層次——本範例已示範的以標記標出，其餘皆建立在同一套框架上。

### 1. 關鍵路徑 smoke

對核心導航進行快速、低不穩定性的 sanity check，標記為 `smoke`，讓 CI 能在跑更重的套件前先以它把關。*（範例：`test_navbar_navigation`）*

### 2. 端對端使用者旅程

驅動真實的使用者流程橫跨多個頁面，並斷言真正的終態——而不只是驗證元素存在。*（範例：搜尋 → 進入頻道 → 斷言影片達到 `HAVE_CURRENT_DATA`，即真的在播放）*

### 3. 資料驅動等價分類

透過 `testdata/*.yaml` 依輸入類別設計案例（每類取一個代表），在不犧牲覆蓋率的前提下縮短執行時間。預期失敗與跳過的案例宣告於資料、而非程式碼。*（範例：有效值 vs. `invalidCategory`，後者標記 `is_xfail`）*

### 4. 跨瀏覽器與 responsive 覆蓋

同一套套件可在 `chrome` / `edge` / `firefox` / `safari` 上執行，並透過 `--device` 進行行動模擬，因此版面與行為皆能跨引擎、跨視窗尺寸驗證。

### 5. Flaky 控制

處處 explicit wait、針對真正 stale 元素的定向重試（`click_element_by_index`），以及 `pytest-rerunfailures` 作為最外層的安全網。失敗時自動收集截圖 + HTML 快照供追查。

### 6. 可延伸的方向

同一套框架可延伸至示範以外：

- **需登入的流程** —— 透過 `AuthSession`（`utils/auth.py`）跨測試重用登入狀態，而非每個測試各自登入。
- **視覺回歸** —— 截圖 hook 已擷取每個測試的 PNG；與基準圖比對即可捕捉視覺回歸。
- **無障礙 / 效能** —— 在 Page Object step 中注入 axe-core 或讀取 `performance` timing 並對結果斷言。
- **平行執行** —— 待套件規模足以值得時加入 `pytest-xdist`（function-scoped driver 已具備隔離安全性）。

## 測試案例範例

測試為資料驅動：一個 YAML 檔對應一個測試類別，**一個 key 對應一個測試函式**，每個 key 底下是案例清單。

| 測試                      | 案例                                              | 預期結果                                          |
| ------------------------- | ------------------------------------------------- | ------------------------------------------------- |
| `test_navbar_navigation`  | 透過 navbar 於 root ↔ directory 間導航            | ✅ 每個著陸 URL 相符（smoke）                     |
| `test_search_by_term`     | 搜尋關鍵字 `StarCraft II` 並進入頻道              | ✅ 影片達到 `HAVE_CURRENT_DATA`                   |
| `test_search_by_category` | 搜尋分類 `StarCraft II` 並進入頻道                | ✅ 影片達到 `HAVE_CURRENT_DATA`                   |
| `test_search_by_category` | 搜尋分類 `invalidCategory`                        | ⚠️ xfail——供報表示範的刻意失敗                    |
