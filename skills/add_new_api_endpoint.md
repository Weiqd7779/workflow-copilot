# SOP: 新增 API 功能與端點之開發流程規範

本標準作業程序 (SOP) 規範如何為本 FastAPI 後端應用開發並新增一個基於資料庫儲存的全新 REST API 特性。

## 1. 開發目標 (Goal)
在使用者資源 (User) 上新增狀態欄位（例如新增 `status` 欄位），設計對應的 HTTP 更新/讀取接口，完成資料庫 Schema 的動態拓展，並撰寫測試閉環以確保功能正確。

## 2. 實作步驟流程 (Steps to Execute)

### 步驟 2.1：更新資料庫 Model
1. 開啟 [models.py](file:///C:/Users/qd777/.gemini/antigravity/scratch/workflow-copilot/app/models.py)。
2. 在 `User` 類別中新增所需的欄位。例如，要新增帳號啟用狀態：
   ```python
   from sqlalchemy import Column, String
   # 新增狀態欄位，預設為 "active"
   status = Column(String, default="active", nullable=False)
   ```

### 步驟 2.2：更新 Pydantic Schema
1. 開啟 [schemas.py](file:///C:/Users/qd777/.gemini/antigravity/scratch/workflow-copilot/app/schemas.py)。
2. 在 `UserResponse` Pydantic 類別中新增對應的屬性聲明，以利 JSON 序列化正確返回：
   ```python
   status: str
   ```

### 步驟 2.3：實作 API 路由端點
1. 開啟 [main.py](file:///C:/Users/qd777/.gemini/antigravity/scratch/workflow-copilot/app/main.py)。
2. 撰寫路由接口與控制邏輯。例如，新增一個修改使用者狀態的 PUT 端點：
   ```python
   @app.put("/users/{user_id}/status", response_model=UserResponse)
   def update_user_status(user_id: int, new_status: str, db: Session = Depends(get_db)):
       db_user = db.query(User).filter(User.id == user_id).first()
       if not db_user:
           raise HTTPException(status_code=404, detail="User not found")
       db_user.status = new_status
       db.commit()
       db.refresh(db_user)
       return db_user
   ```

### 步驟 2.4：擴充測試覆蓋
1. 開啟 [test_app.py](file:///C:/Users/qd777/.gemini/antigravity/scratch/workflow-copilot/tests/test_app.py)。
2. 新增一個測試函式，用以測試新端點的業務邊界與邏輯。
3. 調用 MCP 中的 `execute_tests` 工具重新運行單元測試，確保全數通過 (100% Passed)。
