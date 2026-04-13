# 中医多智能体系统 (TCM Multi-Agent System)

基于 Deep Agents 框架构建的中医智能诊疗系统，支持多模态问诊、药材查询、配伍禁忌检查、文献检索和 RESTful API 服务。

## 🎯 功能特性

### 🏥 核心工具

1. **search_herb_kg** - 中药材知识库查询
   - 查询药材的性味归经、功效主治
   - 提供用法用量和使用注意
   - 包含现代药理研究信息

2. **check_incompatibility** - 配伍禁忌检查
   - 检测“十八反”、“十九畏”
   - 检查妊娠禁忌
   - 提供安全评估报告

3. **query_acupoint** - 穴位信息查询
   - 穴位定位和主治病症
   - 针刺/艾灸操作方法
   - 病症推荐对症穴位

4. **search_tcm_literature** - 中医药文献检索 ⭐ NEW
   - 使用 Tavily API 进行真实的网络搜索
   - 搜索最新的中医药临床研究和资讯
   - 获取中药药理学研究进展
   - 返回包含标题、URL、摘要和发布日期的结构化结果
   - AI 自动生成搜索内容摘要

### 🤖 子代理系统

- **辨证分析专家**: 负责四诊合参和辨证论治
- **处方建议专家**: 负责方剂配伍和用药建议
- **健康报告生成专家**: 综合多维度信息生成标准化健康报告 ⭐ NEW

### 🌐 RESTful API 服务 ⭐ NEW

- **多模态输入支持** - 纯文本、图片上传、图文混合
- **FastAPI 框架** - 高性能异步 Web 服务
- **Swagger UI** - 交互式 API 文档
- **灵活接口** - 支持表单格式和 JSON 格式
- **生产就绪** - 支持热重载和多进程部署

#### 📡 API 端点列表

##### 基础端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/` | GET | API 信息和服务状态 |
| `/api/health` | GET | 健康检查，验证 Agent 初始化状态 |
| `/api/models` | GET | 列出所有可用的模型配置 |
| `/docs` | GET | Swagger UI 交互式文档 |
| `/openapi.json` | GET | OpenAPI 规范文件 |

##### Chat 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/chat` | POST | 聊天接口（表单格式，支持单张图片上传） |
| `/api/chat/json` | POST | 聊天接口（JSON 格式，支持 Base64 图片） |

**请求参数 (`/api/chat`):**
- `message` (必填): 问诊文本内容
- `image` (可选): 单个图片文件上传
- `patient_id` (可选): 患者 ID，默认 `api_patient`
- `model_key` (可选): 指定使用的模型

**请求参数 (`/api/chat/json`):**
```json
{
  "message": "请分析我的健康状况",
  "images": ["data:image/jpeg;base64,..."],
  "patient_id": "patient_001",
  "model_key": "evolink"
}
```

**响应格式:**
```json
{
  "success": true,
  "response": "AI 回复内容",
  "patient_id": "patient_001",
  "model_used": "evolink",
  "has_images": false
}
```

##### Reports 端点 ⭐ NEW

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/reports/` | GET | 列出所有患者的所有报告 |
| `/api/reports/{patient_id}` | GET | 列出指定患者的所有报告（包含内容） |
| `/api/reports/{patient_id}/{report_name}` | GET | 获取指定报告的详细内容 |
| `/api/reports/{patient_id}/{report_name}/download` | GET | 下载指定报告文件 |

**响应示例 (`/api/reports/`):**
```json
{
  "reports": [
    {
      "patient_id": "api_patient",
      "report_name": "report.md",
      "file_path": "api_patient/health_report/report.md",
      "size": 5432,
      "modified": 1712812800.0
    }
  ],
  "total": 1
}
```

**响应示例 (`/api/reports/{patient_id}/{report_name}`):**
```json
{
  "patient_id": "api_patient",
  "report_name": "report.md",
  "size": 5432,
  "modified": 1712812800.0,
  "content": "# 健康报告\n\n## 一、基本信息\n..."
}
```

详见：[API 使用指南](./API_USAGE_GUIDE.md)

### 📁 患者数据隔离

每个患者拥有独立的工作区，确保数据安全性和隐私保护：
```
patients/
├── patient_001/
│   ├── medical_records/
│   └── prescriptions/
└── patient_002/
    ├── medical_records/
    └── prescriptions/
```

## 快速开始

### 🌐 API 服务（推荐）

#### 1. 安装依赖

**方法 1: 使用 pip + requirements.txt（推荐）**
```bash
cd examples/tcm-agent
pip install -r requirements.txt
```

**方法 2: 使用 uv（更快）**
```bash
cd examples/tcm-agent
uv sync
```

**方法 3: 手动安装**
```bash
pip install fastapi uvicorn python-multipart pillow pyyaml python-dotenv httpx deepagents
```

#### 2. 配置环境变量

编辑 `.env` 文件，设置必要的 API Key。

#### 3. 启动服务器

**Linux/Mac:**
```bash
bash start_api.sh
```

**Windows:**
```bash
start_api.bat
```

或直接运行：
```bash
python api_server.py --host 0.0.0.0 --port 8000
```

#### 4. 访问 API 文档

浏览器打开：http://localhost:8000/docs

#### 5. 测试 API

```bash
# 健康检查
curl http://localhost:8000/api/health

# 纯文本问诊
curl -X POST "http://localhost:8000/api/chat" \
  -F "message=我最近感觉疲劳乏力" \
  -F "patient_id=patient_001"

# 带图片问诊
curl -X POST "http://localhost:8000/api/chat" \
  -F "message=请分析我的舌象" \
  -F "images=@tongue.jpg" \
  -F "patient_id=patient_001"
```

详见：[API 使用指南](./API_USAGE_GUIDE.md)

---

### 💻 命令行模式

### 环境配置

1. 安装依赖：

**方法 1: 使用 requirements.txt（推荐）**
```bash
cd examples/tcm-agent
pip install -r requirements.txt
```

**方法 2: 使用 uv**
```bash
cd examples/tcm-agent
uv sync
```

**方法 3: 手动安装**
```bash
cd examples/tcm-agent
pip install -e ../../libs/deepagents
pip install pyyaml python-dotenv

# 根据需要安装模型提供商（可选）
pip install langchain-openrouter        # OpenRouter
pip install langchain-anthropic         # Anthropic Claude
pip install langchain-openai            # OpenAI GPT
pip install langchain-google-genai      # Google Gemini
pip install langchain-ollama            # Ollama 本地模型

# 或一次性安装所有提供商
pip install langchain-openrouter langchain-anthropic langchain-openai langchain-google-genai langchain-ollama
```

2. 配置环境变量：
创建 `.env` 文件：
```env
# OpenRouter API Key（默认）
OPENROUTER_API_KEY=your_openrouter_api_key_here

# 其他可选的 API Keys
# ANTHROPIC_API_KEY=your_anthropic_api_key_here
# OPENAI_API_KEY=your_openai_api_key_here
# GOOGLE_API_KEY=your_google_api_key_here
# EVOLINK_API_KEY=your_evolink_api_key_here

# Tavily API Key（必需，用于文献搜索）
TAVILY_API_KEY=your_tavily_api_key_here

# 模型选择（可选，默认为 openrouter）
TCM_ACTIVE_MODEL=openrouter
```

获取 API Keys:
- **OpenRouter**: https://openrouter.ai/keys
- **Anthropic**: https://console.anthropic.com/settings/keys
- **OpenAI**: https://platform.openai.com/api-keys
- **Google Gemini**: https://aistudio.google.com/app/apikey
- **Evolink**: https://evolink.cn/
- **Tavily**: https://app.tavily.com/ （免费套餐每月 1000 次搜索）

### 运行示例

```bash
# 使用默认模型（openrouter）
python agent.py

# 查看所有可用模型
python agent.py --list-models

# 切换到其他模型
python agent.py --model anthropic
python agent.py --model openai
python agent.py --model evolink
```

**提示**: 详细配置说明请查看 `MODEL_CONFIG_GUIDE.md`

### 测试搜索工具

```bash
python test_search_tool.py
```

## 使用示例

### 中药材查询

```python
from tools.tcm_tools import search_herb_kg

result = search_herb_kg.invoke({"herb_name": "黄芪"})
print(result)
```

### 配伍禁忌检查

```python
from tools.tcm_tools import check_incompatibility

prescription = "黄芪、当归、人参、附子"
result = check_incompatibility.invoke({"prescription": prescription})
print(result)
```

### 文献检索（真实网络搜索）

```python
from tools.tcm_tools import search_tcm_literature

# 基本搜索
result = search_tcm_literature.invoke({
    "query": "黄芪治疗气虚",
    "max_results": 5
})

# 临床研究搜索
result = search_tcm_literature.invoke({
    "query": "针灸治疗失眠临床研究",
    "max_results": 3
})

# 药理研究搜索
result = search_tcm_literature.invoke({
    "query": "当归药理作用研究进展",
    "max_results": 3
})
```

**返回结果示例：**
```
📝 AI 摘要:
黄芪是常用的补气中药，现代研究表明其具有免疫调节、抗氧化等作用...

🔍 找到 5 条相关结果:

1. **黄芪多糖的药理作用研究进展**
   📅 发布日期: 2024-01-15
   🔗 链接: https://example.com/article1
   📄 摘要: 本文综述了黄芪多糖在免疫调节、抗肿瘤、降血糖等方面的药理作用...
   📊 相关度: 0.95
```

## 模型配置

### 多供应商支持

系统支持多种模型供应商，可在 `model_config.yaml` 中配置：

- **OpenRouter** - 支持多种开源模型（默认）
- **Anthropic Claude** - Claude 系列模型
- **OpenAI GPT** - GPT 系列模型
- **Google Gemini** - Gemini 系列模型
- **DeepSeek** - DeepSeek 官方 API
- **阿里云 Qwen** - 通义千问 DashScope API
- **硅基流动 SiliconFlow** - AI 模型推理服务平台
- **Evolink** - AI API 中转站
- **Ollama** - 本地部署模型

### 为不同智能体配置不同模型

您可以在同一个 provider 下为不同的智能体配置不同的模型：

```yaml
# model_config.yaml
models:
  # 主模型 - 多模态对话
  openrouter-main:
    provider: "openrouter"
    model_name: "qwen/qwen-vl-max"
    temperature: 0.3

  # 辨证分析 - 深度推理
  openrouter-dialectical:
    provider: "openrouter"
    model_name: "deepseek/deepseek-r1"
    temperature: 0.05

  # 处方建议 - 知识库丰富
  openrouter-prescription:
    provider: "openrouter"
    model_name: "qwen/qwen-2.5-72b-instruct"
    temperature: 0.2

# 子代理模型映射
subagent_models:
  dialectical-agent: "openrouter-dialectical"
  prescription-agent: "openrouter-prescription"
```

**优势**：
- ✅ 所有模型共享同一个 API Key
- ✅ 每个智能体使用最适合其任务的模型
- ✅ 灵活切换，无需修改代码

### 切换模型

有三种方式切换模型（优先级从高到低）：

1. **命令行参数**（临时）
   ```bash
   python agent.py --model anthropic
   ```

2. **环境变量**（会话级）
   ```bash
   export TCM_ACTIVE_MODEL=anthropic  # Linux/Mac
   $env:TCM_ACTIVE_MODEL="anthropic"  # PowerShell
   python agent.py
   ```

3. **配置文件**（永久）
   ```yaml
   # model_config.yaml
   active_model: "anthropic"
   ```

详细配置指南请查看 `MODEL_CONFIG_GUIDE.md`。

## 技术架构

- **框架**: LangGraph + Deep Agents
- **模型**: 支持多供应商（OpenRouter, Anthropic, OpenAI, Google, Evolink, Ollama）
- **后端**: FilesystemBackend (文件系统存储)
- **工具**: 自定义中医领域工具集
- **配置**: YAML 配置文件驱动，支持动态切换

## 扩展开发

### 添加新工具

在 `tools/tcm_tools.py` 中添加新的 `@tool` 装饰函数：

```python
@tool
def your_new_tool(param: str) -> str:
    """工具描述。

    Args:
        param: 参数说明。

    Returns:
        返回值说明。
    """
    # 实现逻辑
    return result
```

然后在 `agent.py` 中导入并添加到工具列表。

### 添加子代理

在 `subagents.yaml` 中配置新的子代理：

```yaml
your_agent:
  name: "Your Agent"
  description: "代理描述"
  system_prompt: "系统提示词"
  model: "openrouter:qwen/qwen-2.5-72b-instruct"
  tools: true  # 是否使用中医工具
  skills:
    - "./skills/your-skill"
```

## 注意事项

1. **API Key 安全**: 不要将 `.env` 文件提交到版本控制系统
2. **患者隐私**: 确保患者数据的安全存储和访问控制
3. **医疗免责声明**: 本系统仅供学习和研究使用，不能替代专业医疗建议

## 参考资源

- [Deep Agents 文档](https://docs.langchain.com/oss/python/deepagents/overview)
- [LangGraph 文档](https://langchain-ai.github.io/langgraph/)
- [中医经典文献数据库](http://www.zysj.com.cn/)

## License

MIT
