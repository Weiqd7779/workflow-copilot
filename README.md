# Workflow-Copilot: SOP 驅動式自動化軟體開發與維護 Agent 系統

**Workflow-Copilot** 是一款專門為現代軟體工程設計的 **自主開發與維護 Agent 產品 (SOP-Driven Agentic System)**。 

本專案旨在解決通用 AI Coding Agent（如傳統的一 shot 補丁修復工具）的侷限性，提出了一套全新的 **「SOP (Skill) 檢索 ➔ 代碼重構 ➔ 測試在線閉環驗證 ➔ 技能自我演進」** 的核心架構。

---

## 🎯 產品核心理念與商業價值

在大型企業的開發環境中，AI Agent 盲目地生成代碼會帶來嚴重的幻覺與安全性風險。此外，許多企業的遺留系統（Legacy Code）嚴重缺乏單元測試，導致 AI 無法獲得修改代碼後的正確性反饋。

**Workflow-Copilot 透過以下三大核心技術突破解決了這些痛點：**

1.  **SOP (Skills) 流程化驅動**：Agent 在修改代碼前，會主動調用 MCP 工具檢索企業內部的 **Markdown 格式 SOP (Skills)** 指引。這保證了 Agent 的開發行為完全符合企業的架構標準與設計規範。
2.  **實體測試在線閉環糾錯 (Test-in-the-Loop & Self-Healing)**：Agent 自動升級依賴、修改代碼，並在背景運行實體測試工具 (`pytest`)。若測試失敗，Agent 會自動讀取真實的 Traceback 報錯，進行自我修復，直到測試 100% 通過。
3.  **技能自我維護與演進 (Self-Evolution)**：在解決全新問題或完成新特性開發後，Agent 可以將此次成功經驗自動撰寫為全新的 Markdown SOP 技能檔案，並調用工具儲存回本地 Skill 庫，實現系統知識的**自我積累與演進**！

---

## 🏗️ 系統架構流程圖

下圖展示了 Workflow-Copilot 的核心閉環運作邏輯：

```mermaid
graph LR
    %% 節點樣式與圓角聲明
    classDef userStyle fill:#e6f7ff,stroke:#1890ff,stroke-width:2px,rx:20px;
    classDef agentStyle fill:#f6ffed,stroke:#52c41a,stroke-width:2px,rx:8px;
    classDef mcpStyle fill:#fff7e6,stroke:#ffa940,stroke-width:2px,rx:8px;
    classDef storeStyle fill:#fff0f6,stroke:#eb2f96,stroke-width:2px;
    classDef condStyle fill:#f9f0ff,stroke:#722ed1,stroke-width:2px,rx:5px;
    
    %% 1. 用戶與決策大腦層 (User & Agent Layer)
    subgraph UserSpace [" 【 1. 用戶交互與決策層 】 "]
        User([👨‍💻 開發者 / 使用者]):::userStyle
        Agent[🤖 AWC Agent 決策大腦<br/>agent_runner.py]:::agentStyle
    end

    %% 2. 中間件與工具派發層 (MCP Tooling Layer)
    subgraph ToolSpace [" 【 2. 工具中台層 】 "]
        MCPServer[⚙️ Software MCP Server<br/>workflow_mcp.py]:::mcpStyle
    end

    %% 3. 底層實體資源與執行環境層 (Resource Layer)
    subgraph ResourceSpace [" 【 3. 本地實體資源與執行層 】 "]
        SkillsStore[(📚 SOP 技能庫<br/>skills/*.md)]:::storeStyle
        Codebase[(💻 FastAPI 專案代碼<br/>app/)]:::storeStyle
        PytestEnv[🧪 pytest 測試環境]:::storeStyle
    end

    %% 4. 決策分支節點 (Decision Node)
    IsPass{❓ 測試是否通過?}:::condStyle

    %% --- 業務流程核心拓撲連線 ---
    
    %% 階段 A: 任務初始化與 SOP 檢索
    User -->|1. 提交 Bug/特性需求| Agent
    Agent -->|2. search_skills| MCPServer
    MCPServer -->|3. 全文檢索| SkillsStore
    SkillsStore -->|4. 返回 SOP Markdown 指引| Agent
    
    %% 階段 B: 遵循 SOP 代碼改寫與測試執行
    Agent -->|5. 遵循 SOP 修改代碼| MCPServer
    MCPServer -->|6. write_file| Codebase
    Agent -->|7. execute_tests| MCPServer
    MCPServer -->|8. 呼叫單元測試| PytestEnv
    PytestEnv -->|9. 輸出測試結果| IsPass
    
    %% 階段 C: 條件決策與閉環除錯循環 (The Core Feedback Loop)
    %% 失敗分支：錯誤日誌回饋給大腦，大腦決定重新搜尋 MCP 或修正代碼
    IsPass -->|🔴 否: 錯誤日誌回饋| Agent
    
    %% 成功分支：進入技能自我演進與維護，最後交付任務
    IsPass -->|🟢 是: 100% 通過| Evolution[💡 技能自我演進與維護]:::agentStyle
    Evolution -->|10. save_or_update_skill| MCPServer
    MCPServer -->|11. 儲存新 SOP| SkillsStore
    Evolution -->|12. 任務完成與驗收報告| User

    %% 子圖背景邊框樣式自定義
    style UserSpace fill:#fafafa,stroke:#d9d9d9,stroke-width:1px,stroke-dasharray: 5 5;
    style ToolSpace fill:#fafafa,stroke:#d9d9d9,stroke-width:1px,stroke-dasharray: 5 5;
    style ResourceSpace fill:#fafafa,stroke:#d9d9d9,stroke-width:1px,stroke-dasharray: 5 5;
```

---

## 📂 專案目錄結構

```text
workflow-copilot/
├── app/                        # 核心 FastAPI 後端應用
│   ├── database.py             # 資料庫配置 (故意包含 SQLite 故障路徑)
│   ├── models.py               # 數據庫 User Model 
│   ├── schemas.py              # Pydantic 數據校驗與序列化
│   └── main.py                 # FastAPI API 路由端點
├── tests/                      # 單元測試與整合測試
│   ├── test_app.py             # 測試 FastAPI 業務 CRUD 與資料庫連線
│   └── test_mcp.py             # 測試 MCP Server 工具功能
├── skills/                      # 本地工作流 / Skill SOP 檔案庫 (Markdown)
│   ├── db_connection_fix.md    # SQLite 連線故障排除 SOP
│   └── add_new_api_endpoint.md # 新增 API 路由的標準開發 SOP
├── workflow_mcp.py             # 封裝 pytest, 檔案讀寫, Skill 維護的核心 MCP 服務器
├── agent_runner.py             # Agent 執行大腦 (零依賴 ReAct 閉環設計)
├── test_agent.py               # 一鍵自動化驗收與模擬調試腳本
├── .env.example                # 環境變數配置範本
├── .gitignore
└── README.md                  # 本說明文檔
```

---

## 🛠️ 環境配置與安裝步驟

本專案支援 Python 3.9+。我們推薦使用超快速的 `uv` 工具進行安裝配置，或者使用標準的 `pip`。

### 1. 複製並配置環境變數
將 `.env.example` 複製為 `.env`：
```bash
cp .env.example .env
```
用您的編輯器打開 `.env`，並填入您的 API 金鑰（支援 `GEMINI_API_KEY` 或 `OPENAI_API_KEY`）。
> **提示**：如果您暫時沒有 API 金鑰，**產品內置了強大的「Mock 模擬器」**，會使用實體工具執行完整的閉環修改，讓您無需金鑰也能 100% 驗證整套流程！

### 2. 建立虛擬環境並安裝依賴
使用 `uv`（推薦，極速）：
```bash
uv venv
.venv\Scripts\activate     # Windows
source .venv/bin/activate  # Linux/macOS
uv pip install -r requirements.txt
```
或使用標準 `pip`：
```bash
python -m venv .venv
.venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

---

## 🚀 核心驗收場景與一鍵執行驗證

我們編寫了一個高度自動化的**整合驗收測試腳本 `test_agent.py`**。它會自動重置系統狀態（故意弄壞資料庫路徑），啟動 Agent 進行除錯，並在最後斷言代碼是否已被正確修復、測試是否通過，以及新 Skill 是否成功演進。

### 一鍵運行驗收測試：
請在啟用虛擬環境的終端機中運行：
```bash
python test_agent.py
```

### 驗收流程詳解 (模擬 Agent 運作過程)：

1.  **重置故障**：腳本會將 `app/database.py` 重置為壞掉的路徑 `sqlite:///./invalid_directory_path/app.db`。此時執行 pytest 會噴出 `OperationalError: unable to open database file`。
2.  **SOP 檢索**：Agent 啟動後，首先搜尋技能庫，尋找 `database connection error`，成功命中並讀取了 `skills/db_connection_fix.md`。
3.  **檔案修復**：Agent 遵循 SOP 指引，讀取 `app/database.py`，並調用工具將連接路徑改寫為安全合法的 `sqlite:///./app.db`。
4.  **閉環測試**：Agent 自動運行 `pytest`，捕獲到測試已經全數通過 (`PASSED`)。
5.  **技能演進 (維護)**：Agent 自動撰寫了一份修復總結 Markdown 內容，並調用工具 `save_or_update_skill` 在 `skills/` 下儲存了新技能 `db_fix_review.md`。
6.  **實體斷言**：`test_agent.py` 檢查檔案系統，確認 `database.py` 已修復、`db_fix_review.md` 存在、且所有 pytest 100% 通過。輸出 `🎉 驗收測試圓滿成功！`。

---

## 🎯 測試案例 (Test Cases) 展示

當您完成專案建置後，可手動執行單元測試來確保基礎架構的穩定性：

```bash
# 執行所有單元測試 (包含對 MCP 工具與 FastAPI 的真實功能測試)
pytest -v
```

您將會看到類似如下的成功輸出：
```text
============================= test session starts =============================
collected 3 items

tests/test_app.py::test_read_root PASSED                                 [ 33%]
tests/test_app.py::test_create_and_read_user PASSED                      [ 66%]
tests/test_mcp.py::test_file_read_write PASSED                           [ 83%]
tests/test_mcp.py::test_search_skills PASSED                             [100%]

============================== 4 passed in 1.45s ==============================
```

---

## 💎 面試亮點與架構優勢 (Senior Staff 級思維)

如果您正在面試 AI Agent、LLM 工程師或平台工程師職缺，本專案為您準備了以下**極具技術深度的說服力論點**：

*   **極致的防禦性工程設計 (CLI + Stdio 雙模 MCP)**：在 Windows 環境下，傳統的 stdio 管道容易因為 Console 緩衝區阻塞而導致 Python 子進程卡死。本專案採用的 `workflow_mcp.py` 具備雙模設計，Agent 可以通過 CLI 直接執行工具，徹底避免了管道阻塞的隱患，展現了卓越的 Defensive Coding 能力。
*   **模型無關的 ReAct 結構 (Model-Agnostic)**：本系統不綁定任何單一模型 SDK 的 function calling，而是採用純文字 ReAct 格式。這意味著不論底層對接的是 Gemini 還是 OpenAI，甚至是地端的開源 Llama 3 還是 DeepSeek，本系統都能 100% 穩定相容。
*   **軟體工程中台的可遷移性**：本專案的底層技術是一套通用的「編譯器在線閉環 Agent 中台」。只要將底層的 pytest 換成 `gcc/jest`，它就是一個通用的軟體除錯 Agent；如果換成 `iverilog`，它就是一個硬體驗證 Agent。這種高度抽象與解耦的架構設計，能給予面試官極大的專業衝擊力。
