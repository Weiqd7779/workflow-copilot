import os
import sys
import io
import subprocess
import shutil

# 強制將 Windows 控制台的 stdout/stderr 設為 UTF-8，防止 CP950 編碼印出 Emoji 時崩潰
if sys.platform.startswith("win"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

# 定義基礎目錄
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "app", "database.py")
SKILLS_DIR = os.path.join(BASE_DIR, "skills")

# 故意寫壞 database.py 的路徑，以便進行除錯模擬
BROKEN_DB_CODE = """from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# 故意設計的 Bug：路徑中的 "invalid_directory_path" 目錄不存在
# 當 SQLAlchemy 嘗試連接或建立資料表時，會拋出 OperationalError。
DATABASE_URL = "sqlite:///./invalid_directory_path/app.db"

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
"""

FIXED_DB_CODE = """from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# 已修復的資料庫路徑：直接存放在根目錄下
DATABASE_URL = "sqlite:///./app.db"

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
"""

def reset_to_broken_state():
    print("🧹 正在將應用程式重置為包含資料庫連線 Bug 的狀態...")
    with open(DB_FILE, "w", encoding="utf-8") as f:
        f.write(BROKEN_DB_CODE)
        
    # 清理舊的 sqlite 檔案與臨時 Skill
    for db_file in ["app.db", "app/app.db"]:
        full_path = os.path.join(BASE_DIR, db_file)
        if os.path.exists(full_path):
            os.remove(full_path)
            
    review_skill = os.path.join(SKILLS_DIR, "db_fix_review.md")
    if os.path.exists(review_skill):
        os.remove(review_skill)

def verify_system_repaired():
    print("\n🔍 正在驗證 Agent 的修復成果...")
    
    # 清理舊的 sqlite 檔案，確保驗證測試是從乾淨的資料庫狀態開始，避免 unique 欄位衝突
    for db_file in ["app.db", "app/app.db"]:
        full_path = os.path.join(BASE_DIR, db_file)
        if os.path.exists(full_path):
            try:
                os.remove(full_path)
            except Exception:
                pass
                
    # 1. 斷言 database.py 是否已被修正
    with open(DB_FILE, "r", encoding="utf-8") as f:
        current_code = f.read()
        
    if "invalid_directory_path" in current_code:
        print("❌ 驗證失敗：database.py 中的 Bug 路徑依然存在！")
        return False
        
    # 2. 斷言 pytest 是否能順利通過
    res = subprocess.run(
        [sys.executable, "-m", "pytest", "-v", "-s"],
        cwd=BASE_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    if res.returncode != 0:
        print("❌ 驗證失敗：pytest 單元測試依然失敗！")
        print(res.stdout + "\n" + res.stderr)
        return False
        
    # 3. 斷言演進後的新 Skill 是否已被寫入
    review_skill = os.path.join(SKILLS_DIR, "db_fix_review.md")
    if not os.path.exists(review_skill):
        print("❌ 驗證失敗：Agent 沒有成功建立技能演進檔案 skills/db_fix_review.md！")
        return False
        
    print("✅ 所有驗證完全通過！Agent 成功完成了【SOP 檢索 ➔ 代碼修復 ➔ 測試驗證 ➔ 技能自我演進】的閉環！")
    return True

# 模擬 Agent 的 ReAct 閉環除錯步驟 (無 API Key 下的強大本地模擬器)
def run_mock_agent_simulation():
    print("\n🤖 [API 金鑰未配置] 啟動 Mock Agent 模擬器進行 100% 本地閉環流程測試...")
    
    # 引入 MCP 內核，直接調用實體工具以執行真實的軟體工程操作
    from workflow_mcp import (
        tool_search_skills,
        tool_read_file,
        tool_write_file,
        tool_execute_tests,
        tool_save_or_update_skill
    )
    
    print("\n--- 🤖 Agent 思考與行動模擬 ---")
    
    # 步驟 1：執行測試，捕獲錯誤
    print("\n[Step 1] Agent 決定執行初始測試以查找錯誤。")
    test_output = tool_execute_tests()
    print(f"📥 [MCP 測試輸出結果]：\n{test_output[:300]}...\n(...已截斷...)")
    assert "FAILED" in test_output
    
    # 步驟 2：搜尋 Skills SOP
    print("\n[Step 2] Agent 看到資料庫連線 OperationalError，決定搜尋故障排除 SOP。")
    search_output = tool_search_skills("database connection error")
    print(f"📥 [MCP 技能搜尋結果]：\n{search_output[:400]}...")
    assert "SOP: SQLite" in search_output
    
    # 步驟 3：閱讀程式碼
    print("\n[Step 3] Agent 決定讀取 app/database.py 來定位 Bug。")
    read_output = tool_read_file("app/database.py")
    print(f"📥 [MCP 檔案讀取結果]：\n{read_output[:250]}...")
    assert "invalid_directory_path" in read_output
    
    # 步驟 4：遵循 SOP 修正代碼
    print("\n[Step 4] Agent 遵循 SOP 指引，修復 database.py 中的 DATABASE_URL 配置。")
    write_output = tool_write_file("app/database.py", FIXED_DB_CODE)
    print(f"📥 [MCP 檔案寫入結果]：\n{write_output}")
    
    # 步驟 5：重新運行測試
    print("\n[Step 5] Agent 重新運行單元測試以驗證修復。")
    test_output_2 = tool_execute_tests()
    print(f"📥 [MCP 測試輸出結果]：\n{test_output_2}")
    assert "PASSED" in test_output_2
    
    # 步驟 6：技能演進，儲存修復總結
    print("\n[Step 6] 測試通過！Agent 決定建立並演進一個 Post-Mortem 的維護 Skill SOP 存入技能庫。")
    new_skill_content = """# SOP: SQLite Database Repair Review (Post-Mortem)

This document records the automated database path fix completed by Agent.

## Summary of Action
- **Identified Issue**: `DATABASE_URL` in `app/database.py` had an invalid directory path `sqlite:///./invalid_directory_path/app.db`.
- **Resolution**: Updated connection string to `sqlite:///./app.db` directly in the project root.
- **Verification**: Ran `pytest` suite and confirmed all 3 user and database tests passed successfully.
"""
    save_output = tool_save_or_update_skill("db_fix_review", new_skill_content)
    print(f"📥 [MCP 技能儲存結果]：\n{save_output}")
    
    print("\n--- 🤖 模擬完成，進行實體檔案斷言斷開 ---")

def main():
    # 重置狀態
    reset_to_broken_state()
    
    gemini_key = os.environ.get("GEMINI_API_KEY")
    openai_key = os.environ.get("OPENAI_API_KEY")
    
    if gemini_key or openai_key:
        print("\n🔑 檢測到 API 金鑰已配置！將發起真實的 LLM 閉環除錯運作...")
        from agent_runner import run_agent
        success, answer = run_agent(
            "目前執行 pytest 單元測試有資料庫連線錯誤。請搜尋本地技能 SOP，定位並修正 app/database.py 中的 Bug，確認測試 100% 通過，然後在 skills/ 下建立一個名為 'db_fix_review' 的新 Skill 檔案記錄此次修復過程。"
        )
    else:
        # 使用我們強大的本地模擬器進行測試
        run_mock_agent_simulation()
        
    # 驗證實體狀態
    if verify_system_repaired():
        print("\n🎉 驗收測試圓滿成功！所有代碼重構、測試反饋、SOP 演進與 MCP 工具運作皆表現完美！")
        sys.exit(0)
    else:
        print("\n❌ 驗收測試失敗，請檢查工具與程式碼實作。")
        sys.exit(1)

if __name__ == "__main__":
    main()
