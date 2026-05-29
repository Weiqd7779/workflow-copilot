import os
import sys
import json
import subprocess
import glob

# 設定工作目錄為當前檔案所在路徑，確保相對路徑一致
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SKILLS_DIR = os.path.join(BASE_DIR, "skills")
os.makedirs(SKILLS_DIR, exist_ok=True)

# 宣告所有的 Tools 規格符合 MCP 標準
TOOLS = [
    {
        "name": "search_skills",
        "description": "搜尋本地 skills 目錄下的 SOP 工作流與解決方案檔案 (Markdown 格式)。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜尋關鍵字，例如 'database connection error' 或 'add API'"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "save_or_update_skill",
        "description": "建立新的或更新現有的本地 SOP 技能檔案 (Markdown 格式)，維護 Agent 知識庫演進。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "技能檔案名稱（不含 .md 尾綴），例如 'user_status_workflow'"},
                "content": {"type": "string", "description": "完整的 Markdown 內容"}
            },
            "required": ["name", "content"]
        }
    },
    {
        "name": "execute_tests",
        "description": "在背景調用 pytest 執行軟體測試，並捕獲完整的 Traceback 輸出。",
        "inputSchema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "read_file",
        "description": "讀取專案內指定路徑的檔案內容。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "相對於專案根目錄的檔案路徑，例如 'app/database.py'"}
            },
            "required": ["path"]
        }
    },
    {
        "name": "write_file",
        "description": "寫入或修改專案內指定檔案的內容。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "相對於專案根目錄的檔案路徑，例如 'app/database.py'"},
                "content": {"type": "string", "description": "要寫入的完整程式碼內容"}
            },
            "required": ["path", "content"]
        }
    }
]

def tool_search_skills(query: str):
    query_lower = query.lower()
    # 支援以空白字元拆分成多個關鍵字詞進行分詞檢索，確保中英文跨語系適配度
    query_words = [w.strip() for w in query_lower.split() if w.strip()]
    if not query_words:
        return "請輸入有效的搜尋關鍵字。"
        
    matches = []
    
    # 遍歷 skills 目錄下的所有 markdown 檔案
    for file_path in glob.glob(os.path.join(SKILLS_DIR, "*.md")):
        file_name = os.path.basename(file_path)
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
                
            # 關鍵字分詞匹配與加權計分機制
            score = 0
            content_lower = content.lower()
            file_name_lower = file_name.lower()
            
            # 1. 整個長句的精準匹配 (給予高額加成權重)
            if query_lower in file_name_lower:
                score += 50
            if query_lower in content_lower:
                score += content_lower.count(query_lower) * 20
                
            # 2. 分詞單字匹配 (給予基礎權重，支援跨語系局部關鍵字匹配)
            for word in query_words:
                if word in file_name_lower:
                    score += 10
                if word in content_lower:
                    score += content_lower.count(word) * 2
                    
            if score > 0:
                matches.append({
                    "name": file_name,
                    "path": file_path,
                    "content": content,
                    "score": score
                })
        except Exception as e:
            continue
            
    # 按匹配度降序排列
    matches.sort(key=lambda x: x["score"], reverse=True)
    
    if not matches:
        return f"找不到與 '{query}' 相關的 Skills 檔案。您可以嘗試更換搜尋關鍵字，或使用 save_or_update_skill 建立新的工作流 SOP。"
        
    result_str = f"尋找到 {len(matches)} 個相符的工作流 (Skills)：\n\n"
    for idx, match in enumerate(matches):
        result_str += f"=== [{idx+1}] {match['name']} ===\n"
        result_str += match['content'] + "\n\n"
    return result_str

def tool_save_or_update_skill(name: str, content: str):
    # 確保檔名安全，避免目錄遍歷漏洞
    safe_name = "".join([c for c in name if c.isalnum() or c in ("_", "-")]).strip()
    if not safe_name:
        raise ValueError("不合法的 Skill 檔案名稱")
        
    file_path = os.path.join(SKILLS_DIR, f"{safe_name}.md")
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"成功建立/更新技能 SOP 檔案：skills/{safe_name}.md！該技能已成功註冊入 Agent 工作流知識庫。"
    except Exception as e:
        return f"儲存技能檔案失敗：{str(e)}"

def tool_execute_tests():
    # 在背景呼叫 pytest 跑測試
    try:
        # 使用 Python 內置 subprocess 運行 pytest，並切換到專案根目錄
        # 加上 "-s" 參數以停用 pytest 的內部 stdout/stderr 捕獲，徹底規避 Windows 串流關閉錯誤
        res = subprocess.run(
            [sys.executable, "-m", "pytest", "-v", "-s"],
            cwd=BASE_DIR,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=15
        )
        output = res.stdout + "\n" + res.stderr
        status = "PASSED" if res.returncode == 0 else "FAILED"
        return f"測試執行完成！狀態：{status}\n\n=== pytest 輸出結果 ===\n{output}"
    except subprocess.TimeoutExpired:
        return "測試執行超時 (15秒)。請檢查是否有死鎖或無限循環。"
    except Exception as e:
        return f"執行測試套件失敗：{str(e)}"

def tool_read_file(path: str):
    # 防禦性檢查，避免讀取專案外部的敏感檔案
    normalized_path = os.path.normpath(os.path.join(BASE_DIR, path))
    if not normalized_path.startswith(BASE_DIR):
        return f"錯誤：路徑 {path} 超出了專案安全範圍。"
        
    if not os.path.exists(normalized_path):
        return f"錯誤：找不到檔案 {path}。"
        
    try:
        with open(normalized_path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"讀取檔案失敗：{str(e)}"

def tool_write_file(path: str, content: str):
    normalized_path = os.path.normpath(os.path.join(BASE_DIR, path))
    if not normalized_path.startswith(BASE_DIR):
        return f"錯誤：路徑 {path} 超出了專案安全範圍。"
        
    # 確保父目錄存在
    os.makedirs(os.path.dirname(normalized_path), exist_ok=True)
    
    try:
        with open(normalized_path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"檔案 {path} 寫入/修復成功！"
    except Exception as e:
        return f"寫入檔案失敗：{str(e)}"

# 統一的工具派發路由
def dispatch_tool(name: str, arguments: dict):
    if name == "search_skills":
        return tool_search_skills(arguments.get("query", ""))
    elif name == "save_or_update_skill":
        return tool_save_or_update_skill(arguments.get("name", ""), arguments.get("content", ""))
    elif name == "execute_tests":
        return tool_execute_tests()
    elif name == "read_file":
        return tool_read_file(arguments.get("path", ""))
    elif name == "write_file":
        return tool_write_file(arguments.get("path", ""), arguments.get("content", ""))
    else:
        raise ValueError(f"未知的 Tool 名稱: {name}")

# 標準輸入/輸出處理的 JSON-RPC 2.0 協議循環 (MCP 模式)
def mcp_stdio_loop():
    sys.stderr.write("Workflow-Copilot MCP Server started (stdio loop)\n")
    sys.stderr.flush()
    
    while True:
        try:
            line = sys.stdin.readline()
            if not line:
                break
                
            request = json.loads(line)
            req_id = request.get("id")
            method = request.get("method")
            
            if method == "initialize":
                response = {
                    "jsonrpc": "2.0",
                    "result": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "serverInfo": {"name": "workflow-copilot-mcp", "version": "1.0.0"}
                    },
                    "id": req_id
                }
            elif method == "tools/list":
                response = {
                    "jsonrpc": "2.0",
                    "result": {"tools": TOOLS},
                    "id": req_id
                }
            elif method == "tools/call":
                params = request.get("params", {})
                tool_name = params.get("name")
                tool_args = params.get("arguments", {})
                
                try:
                    tool_output = dispatch_tool(tool_name, tool_args)
                    response = {
                        "jsonrpc": "2.0",
                        "result": {
                            "content": [{"type": "text", "text": tool_output}]
                        },
                        "id": req_id
                    }
                except Exception as err:
                    response = {
                        "jsonrpc": "2.0",
                        "error": {"code": -32603, "message": str(err)},
                        "id": req_id
                    }
            else:
                # 其他方法默認返回空成功或錯誤
                response = {
                    "jsonrpc": "2.0",
                    "error": {"code": -32601, "message": f"Method {method} not found"},
                    "id": req_id
                }
                
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()
            
        except Exception as e:
            sys.stderr.write(f"Error in stdio loop: {str(e)}\n")
            sys.stderr.flush()
            break

# 命令行直調模式 (CLI 模式) —— 供 Agent 腳本或本地測試繞過 stdio 呼叫，實現極致的防禦性工程
def cli_mode():
    if len(sys.argv) < 3:
        print("Usage: python workflow_mcp.py call <tool_name> [arguments_json]")
        print("Example: python workflow_mcp.py call execute_tests")
        print("Example: python workflow_mcp.py call search_skills '{\"query\": \"database\"}'")
        sys.exit(1)
        
    tool_name = sys.argv[2]
    tool_args = {}
    if len(sys.argv) >= 4:
        try:
            tool_args = json.loads(sys.argv[3])
        except Exception as e:
            print(f"Error parsing arguments JSON: {e}")
            sys.exit(1)
            
    try:
        output = dispatch_tool(tool_name, tool_args)
        # 用標記包裹輸出，利於 Agent 進行正則擷取
        print("=== TOOL_EXECUTION_SUCCESS ===")
        print(output)
    except Exception as e:
        print("=== TOOL_EXECUTION_ERROR ===")
        print(str(e))
        sys.exit(1)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "call":
        cli_mode()
    else:
        mcp_stdio_loop()
