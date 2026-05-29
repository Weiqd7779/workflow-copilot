import os
import json
import pytest
from workflow_mcp import (
    tool_search_skills,
    tool_save_or_update_skill,
    tool_read_file,
    tool_write_file,
    BASE_DIR,
    SKILLS_DIR
)

def test_file_read_write():
    test_file = "app/temp_test_mcp.py"
    test_content = "# Temp test content"
    
    # 寫入測試
    write_res = tool_write_file(test_file, test_content)
    assert "成功" in write_res
    
    # 讀取測試
    read_res = tool_read_file(test_file)
    assert read_res == test_content
    
    # 清理測試檔案
    full_path = os.path.join(BASE_DIR, test_file)
    if os.path.exists(full_path):
        os.remove(full_path)

def test_search_skills():
    # 建立一個測試用的臨時 Skill SOP 檔案
    temp_skill_name = "temp_test_skill"
    temp_skill_content = "# SOP: This is a temporary testing skill about oauth authentication"
    
    save_res = tool_save_or_update_skill(temp_skill_name, temp_skill_content)
    assert "成功" in save_res
    
    # 搜尋測試
    search_res = tool_search_skills("oauth")
    assert "temp_test_skill.md" in search_res
    assert "oauth" in search_res
    
    # 搜尋不存在的
    search_not_found = tool_search_skills("xyz_random_nonexistent_keyword")
    assert "找不到" in search_not_found
    
    # 清理臨時 Skill
    skill_file_path = os.path.join(SKILLS_DIR, f"{temp_skill_name}.md")
    if os.path.exists(skill_file_path):
        os.remove(skill_file_path)
