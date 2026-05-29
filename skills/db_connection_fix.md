# SOP: SQLite 資料庫連接錯誤排查與修復指引

本標準作業程序 (SOP) 指引如何識別並修復 Python 後端程式碼中 SQLite `OperationalError` 的常見連線故障。

## 1. 故障識別 (Problem Identification)
當您執行 `pytest` 單元測試時，若捕獲到類似以下的 Traceback 報錯資訊：
```text
sqlalchemy.exc.OperationalError: (sqlite3.OperationalError) unable to open database file
```
這代表一個經典的連線 Bug：在資料庫連接字串中所指定的 SQLite 檔案目錄路徑（例如：`sqlite:///./invalid_directory_path/app.db`）**在主機檔案系統中並不存在**。

## 2. 排查與修復步驟 (Troubleshooting & Fixing Steps)
請遵循以下步驟修復該故障：
1. **定位資料庫配置**：搜尋程式碼庫（特別是 [database.py](file:///C:/Users/qd777/.gemini/antigravity/scratch/workflow-copilot/app/database.py)），尋找 `DATABASE_URL` 的定義行。
2. **修正路徑**：將連接字串修改為合法的本地路徑。最直接且符合標準的做法是將資料庫放在專案根目錄下：
   - **修改前**：`DATABASE_URL = "sqlite:///./invalid_directory_path/app.db"`
   - **修改後**：`DATABASE_URL = "sqlite:///./app.db"`
3. **重新驗證**：
   - 調用 MCP 中的 `execute_tests` 工具重新運行單元測試。
   - 確認連線錯誤消失，且所有的資料庫讀寫測試皆順利跑通 (Passed)。
