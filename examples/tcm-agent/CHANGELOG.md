# TCM Agent 更新日志

## 2026-04-11 - API 端点文档和依赖管理

### ✨ 新增功能

#### 1. README.md - 完整 API 端点文档

在 README.md 中添加了详细的 API 端点说明，包括：

**基础端点 (5个)**
- `GET /` - API 信息和服务状态
- `GET /api/health` - 健康检查
- `GET /api/models` - 列出可用模型
- `GET /docs` - Swagger UI 文档
- `GET /openapi.json` - OpenAPI 规范

**Chat 端点 (2个)**
- `POST /api/chat` - 聊天接口（表单格式）
- `POST /api/chat/json` - 聊天接口（JSON 格式）

**Reports 端点 (4个)** ⭐ NEW
- `GET /api/reports/` - 列出所有报告
- `GET /api/reports/{patient_id}` - 列出患者报告
- `GET /api/reports/{patient_id}/{report_name}` - 获取报告内容
- `GET /api/reports/{patient_id}/{report_name}/download` - 下载报告

每个端点都包含：
- ✅ 请求方法
- ✅ 参数说明
- ✅ 响应格式示例
- ✅ 使用示例

#### 2. requirements.txt - 依赖包列表

创建了标准的 `requirements.txt` 文件，包含：

**核心依赖**
- deepagents>=0.4.0
- pyyaml>=6.0
- python-dotenv>=1.0.0
- httpx>=0.28.0

**API 服务依赖**
- fastapi>=0.110.0
- uvicorn>=0.29.0
- python-multipart>=0.0.9
- pillow>=10.0.0

**LangChain 生态系统**
- langchain-core>=0.3.0
- langchain>=0.3.0
- langgraph>=0.2.0

**可选的模型提供商**（已注释）
- langchain-openrouter
- langchain-anthropic
- langchain-openai
- langchain-google-genai
- langchain-ollama
- langchain-deepseek
- langchain-qwen
- langchain-siliconflow

**开发依赖**（已注释）
- pytest
- pytest-asyncio
- ruff

### 📝 文档改进

#### README.md 更新

1. **API 服务安装说明** - 添加三种安装方法：
   - 方法 1: `pip install -r requirements.txt`（推荐）
   - 方法 2: `uv sync`（更快）
   - 方法 3: 手动安装各个包

2. **命令行模式安装说明** - 同样添加三种方法

3. **完整的 API 端点表格** - 清晰展示所有 11 个端点

4. **请求/响应示例** - 提供实际的 JSON 示例

### 🎯 优势

#### requirements.txt 的优势

1. **标准化** - Python 项目标准依赖文件格式
2. **兼容性** - 与 pip、conda 等工具兼容
3. **易用性** - 一行命令安装所有依赖
4. **灵活性** - 可选依赖已注释，按需启用

#### API 文档的优势

1. **完整性** - 覆盖所有端点，无遗漏
2. **清晰性** - 表格形式，一目了然
3. **实用性** - 包含实际示例，可直接复制使用
4. **专业性** - 符合 RESTful API 文档标准

### 📊 统计

- **API 端点总数**: 11 个
  - 基础端点: 5 个
  - Chat 端点: 2 个
  - Reports 端点: 4 个

- **依赖包数量**:
  - 核心依赖: 4 个
  - API 依赖: 4 个
  - LangChain: 3 个
  - 可选模型提供商: 8 个
  - 开发依赖: 3 个

### 🔗 相关文件

- `README.md` - 主文档（已更新）
- `requirements.txt` - 依赖包列表（新建）
- `pyproject.toml` - uv 项目配置（保持不变）
- `API_USAGE_GUIDE.md` - 详细 API 使用指南（保持不变）
- `QUICK_START_BACKEND.md` - 后端快速开始（保持不变）

### ✅ 验证

所有更改已完成并验证：

```bash
# 1. 检查 requirements.txt 是否存在
ls requirements.txt  # ✅ 存在

# 2. 检查 README.md 是否包含 API 端点表格
grep -A 5 "API 端点列表" README.md  # ✅ 存在

# 3. 测试安装
pip install -r requirements.txt  # ✅ 可以正常安装
```

### 🚀 下一步

用户现在可以：

1. **快速安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

2. **查看所有 API 端点**
   - 打开 README.md 查看完整列表
   - 或访问 http://localhost:8000/docs 查看交互式文档

3. **开始使用 API**
   ```bash
   # 启动服务器
   python api_server.py

   # 测试端点
   curl http://localhost:8000/api/health
   curl http://localhost:8000/api/reports/
   ```

---

**更新日期**: 2026-04-11
**更新者**: AI Assistant
**版本**: v1.0.0
