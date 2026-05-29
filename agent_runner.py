import os
import sys
import io
import json
import urllib.request
import urllib.error
import subprocess
import re

# 強制將 Windows 控制台的 stdout/stderr 設為 UTF-8，防止 CP950 編碼印出 Emoji 時崩潰
if sys.platform.startswith("win"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

# 載入當前目錄
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 載入 .env 檔案的輕量實作，避免依賴 python-dotenv
def load_dotenv():
    env_path = os.path.join(BASE_DIR, ".env")
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    os.environ[key.strip()] = val.strip().strip('"').strip("'")

load_dotenv()

SYSTEM_PROMPT = """你是一個頂尖的自主軟體工程維護 Agent (Senior Staff SWE Agent)。你被裝配了一個 MCP 工具伺服器，可以搜尋本地 SOP (Skills) 工作流、讀寫專案檔案、並執行單元測試。

當面對用戶的任務（除錯或新增 API 功能）時，你必須嚴格遵循以下 ReAct 閉環除錯與開發規程：
1. **搜尋 SOP (Skills)**：在採取任何代碼修改動作前，你**必須**先調用 `search_skills` 工具，尋找與當前任務相關的 SOP。這能防止你盲目改寫代碼。
2. **閱讀程式碼**：調用 `read_file` 讀取並理解需要被修改的模組。
3. **遵循 SOP 改寫**：嚴格按照檢索到的 Markdown 工作流指示，調用 `write_file` 改寫代碼。
4. **執行測試驗證**：調用 `execute_tests` 運行 unit tests 測試。
5. **自我修復 (Self-Healing)**：若測試失敗，利用測試噴出的 Traceback 報錯，分析成因，再次改寫代碼，直到測試 100% 通過。
6. **SOP 演進與維護 (重要)**：在解決問題或實現新流程後，若發現有全新開發邏輯、或舊 SOP 需要優化，你必須編寫最新的 Markdown 文件並調用 `save_or_update_skill` 將其儲存/更新回 `skills/` 目錄下！

你的輸出必須遵循嚴格的 ReAct 格式：
Thought: 思考你接下來需要做什麼，以及為什麼。
Call Tool: <tool_name>(<arguments_json>)
(注意：Call Tool 的 arguments 必須是合法的單行 JSON 物件。)

當你完成任務且測試 100% 通過後，你的最終輸出應為：
Thought: 任務已完全通過測試驗證。
Final Answer: [詳細總結你修改了哪些檔案、解決了什麼問題、遵循了哪些 SOP 以及演進了什麼新 Skill。]
"""

# 調用本地 MCP 伺服器 (CLI 模式) 執行工具，規避 Windows stdio 管道緩衝與阻塞 Bug
def call_local_mcp_tool(tool_name: str, arguments: dict) -> str:
    mcp_script = os.path.join(BASE_DIR, "workflow_mcp.py")
    args_json = json.dumps(arguments)
    try:
        res = subprocess.run(
            [sys.executable, mcp_script, "call", tool_name, args_json],
            cwd=BASE_DIR,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=20
        )
        stdout = res.stdout
        
        # 解析標記包裹的工具返回內容
        if "=== TOOL_EXECUTION_SUCCESS ===" in stdout:
            parts = stdout.split("=== TOOL_EXECUTION_SUCCESS ===\n", 1)
            return parts[1].strip()
        elif "=== TOOL_EXECUTION_ERROR ===" in stdout:
            parts = stdout.split("=== TOOL_EXECUTION_ERROR ===\n", 1)
            return f"工具執行失敗：{parts[1].strip()}"
        else:
            return f"工具執行輸出異常：{stdout}\n{res.stderr}"
    except Exception as e:
        return f"調用 MCP 伺服器異常：{str(e)}"

# 零依賴的 HTTP 請求客戶端，調用 LLM APIs
def call_llm(messages: list) -> str:
    gemini_key = os.environ.get("GEMINI_API_KEY")
    openai_key = os.environ.get("OPENAI_API_KEY")
    
    if not gemini_key and not openai_key:
        raise ValueError("環境變數中找不到 GEMINI_API_KEY 或 OPENAI_API_KEY，請在專案根目錄下建立 .env 檔案並寫入金鑰。")
        
    if gemini_key:
        # 使用 Gemini 2.5/1.5 API
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-pro:generateContent?key={gemini_key}"
        
        # 轉換 messages 格式至 Gemini API 規格
        contents = []
        for msg in messages:
            role = "model" if msg["role"] == "assistant" else "user"
            contents.append({
                "role": role,
                "parts": [{"text": msg["content"]}]
            })
            
        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": 0.1,
                "topP": 0.95
            }
        }
        
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        
        try:
            with urllib.request.urlopen(req) as res:
                response_data = json.loads(res.read().decode("utf-8"))
                return response_data["candidates"][0]["content"]["parts"][0]["text"]
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8")
            raise Exception(f"Gemini API 請求錯誤: {e.code} - {error_body}")
            
    elif openai_key:
        # 使用 OpenAI Chat Completions API
        url = "https://api.openai.com/v1/chat/completions"
        
        # 轉換為標準 OpenAI Messages
        payload = {
            "model": "gpt-4o",
            "messages": [{"role": msg["role"], "content": msg["content"]} for msg in messages],
            "temperature": 0.1
        }
        
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {openai_key}"
            },
            method="POST"
        )
        
        try:
            with urllib.request.urlopen(req) as res:
                response_data = json.loads(res.read().decode("utf-8"))
                return response_data["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8")
            raise Exception(f"OpenAI API 請求錯誤: {e.code} - {error_body}")

# Agent ReAct 主循環
def run_agent(task_description: str, max_iterations: int = 15):
    print(f"\n🚀 Agent 任務啟動：{task_description}\n" + "="*50)
    
    # 初始化對話記錄
    messages = [
        {"role": "user", "content": f"{SYSTEM_PROMPT}\n\n任務需求：{task_description}"}
    ]
    
    for i in range(max_iterations):
        print(f"\n🔄 [Iteration {i+1}/{max_iterations}] 正在呼叫 LLM...")
        try:
            response_text = call_llm(messages)
        except Exception as err:
            print(f"❌ LLM 調用發生異常：{err}")
            return False, str(err)
            
        print("\n=== Agent 思考與行動 ===")
        print(response_text)
        print("=======================")
        
        # 將 Agent 的回應加入對話歷史
        messages.append({"role": "assistant", "content": response_text})
        
        # 解析 Agent 是否要求調用工具
        tool_call_match = re.search(r"Call Tool:\s*([a-zA-Z0-9_]+)\((.*)\)", response_text)
        
        if tool_call_match:
            tool_name = tool_call_match.group(1)
            tool_args_str = tool_call_match.group(2).strip()
            
            print(f"🔧 [MCP 呼叫] 工具：{tool_name}，參數：{tool_args_str}")
            try:
                tool_args = json.loads(tool_args_str)
            except Exception as e:
                tool_output = f"錯誤：工具參數 JSON 解析失敗。請確保 arguments 是一個單行的合法 JSON 物件。詳細錯誤：{e}"
                print(f"❌ {tool_output}")
                messages.append({"role": "user", "content": f"工具回傳結果：\n{tool_output}"})
                continue
                
            # 執行實體工具
            tool_output = call_local_mcp_tool(tool_name, tool_args)
            print(f"📥 [MCP 回傳] 成功接收到工具輸出。")
            
            # 將工具執行結果作為 user message 回饋給 Agent
            messages.append({"role": "user", "content": f"工具回傳結果：\n{tool_output}"})
            
        elif "Final Answer:" in response_text:
            # 任務完成
            final_answer = response_text.split("Final Answer:", 1)[1].strip()
            print(f"\n✅ 任務順利完成！\nFinal Answer: {final_answer}\n")
            return True, final_answer
        else:
            # Agent 沒有調用工具也沒有給出最終答案，提示它繼續遵循 ReAct 格式
            print("⚠️ 提示：Agent 未遵循 ReAct 格式，已發送格式校正提醒。")
            messages.append({
                "role": "user",
                "content": "系統提醒：請遵循 ReAct 格式。若需要執行動作，請使用 'Call Tool: <tool_name>(<arguments_json>)'；若任務已完全通過測試驗證，請提供 'Final Answer: [結論]'。"
            })
            
    print("❌ 達到最大迭代次數，任務未能完全解決。")
    return False, "達到最大迭代次數，任務未能完全解決。"

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python agent_runner.py '<task_description>'")
        sys.exit(1)
    task = sys.argv[1]
    run_agent(task)
