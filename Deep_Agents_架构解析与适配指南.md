# Deep Agents 框架架构解析与垂直领域适配指南

本文档基于 `libs/deepagents` 核心库及 `examples` 中的示例项目，深入分析 Deep Agents 框架的设计哲学，并提供将框架适配到特定垂直领域的具体操作指南。

---

## 1. 核心机制解析：文件系统驱动的 Agent 行为

Deep Agents 的核心创新在于将 Agent 的配置从硬编码转向了**文件系统驱动**。这种设计使得 Agent 的行为、知识和工具调用逻辑可以通过修改文件来动态调整，而无需重新编译代码。

### 1.1 AGENTS.md：全局上下文与行为准则 (Memory)
*   **作用**：它是 Agent 的“大脑皮层”，定义了 Agent 的身份、语气、长期记忆和全局约束。
*   **机制**：通过 `MemoryMiddleware` 加载。在 `create_deep_agent` 中配置 `memory=["./AGENTS.md"]` 后，系统会自动读取该文件并将其内容注入到 System Prompt 中。
*   **示例**：在 `content-builder-agent` 中，`AGENTS.md` 规定了“专业但亲切”的语气以及“每段不超过25个单词”的写作标准。

### 1.2 Skills 目录：按需调用的工作流 (Progressive Disclosure)
*   **作用**：它是 Agent 的“技能包”。每个 Skill 是一个独立的文件夹，包含一个 `SKILL.md` 文件。只有当任务触发时，Agent 才会加载对应的 Skill 细节。
*   **结构**：
    *   `SKILL.md`：包含 YAML Frontmatter（定义名称、描述、适用场景）和详细的 Markdown 指令（步骤、模板、最佳实践）。
    *   **机制**：通过 `SkillsMiddleware` 管理。它实现了“渐进式披露”，避免了一次性将所有提示词塞入 Context Window，从而支持更复杂的任务。
*   **示例**：`skills/blog-post/SKILL.md` 详细规定了博客的结构（Hook -> Context -> Main Content），并强制要求先生成研究结果再生成文章。

### 1.3 subagents.yaml：任务分解与委派 (Sub-agents)
*   **作用**：实现复杂任务的并行处理或专业化分工。主 Agent 充当“协调者（Orchestrator）”，将特定子任务委派给具有专用模型或工具的子 Agent。
*   **机制**：在 `create_deep_agent` 中通过 `subagents` 参数传入。子 Agent 可以拥有独立的 `system_prompt`、`model` 甚至专属的 `tools`。
*   **示例**：`content-builder-agent` 定义了一个 `researcher` 子代理，专门负责使用 `web_search` 工具进行资料搜集，并将结果保存到指定路径。

---

## 2. 垂直领域适配操作指南

要将此框架适配到你的特定领域（如金融分析、医疗诊断或法律咨询），请遵循以下步骤：

### 第一步：定义领域身份 (AGENTS.md)
创建根目录下的 `AGENTS.md`，明确你的垂直领域专家人设。
*   **内容建议**：
    *   **角色定义**：例如“你是一名资深合规官，熟悉欧盟 GDPR 法规。”
    *   **安全红线**：明确哪些数据不能泄露，哪些操作必须经过人工确认。
    *   **输出规范**：规定报告的格式、引用标准等。

### 第二步：构建领域 Skills (Skills Directory)
参考 `examples/content-builder-agent/skills` 结构，为你的业务逻辑创建 Skills。

**Skill 模板：**
```markdown
---
name: financial-risk-assessment
description: 评估企业信贷风险，计算违约概率。
---

# 风险评估流程

## 前置条件
必须先调用 `fetch_financial_report` 工具获取最新财报。

## 执行步骤
1. 提取资产负债表中的关键指标（流动比率、速动比率）。
2. 使用 `calculate_ratios` 脚本进行标准化处理。
3. 对照行业基准进行对比。

## 输出模板
| 指标 | 当前值 | 行业平均 | 风险提示 |
| --- | --- | --- | --- |
```

### 第三步：配置子代理与工具 (subagents.yaml & Tools)
如果你的任务涉及多阶段处理，建议拆分 Agent。
*   **定制化子代理**：为数据处理创建一个子代理，为其分配高性能的计算模型（如 NVIDIA 示例中的 Nemotron）。
*   **工具集成**：在 Python 入口文件中定义 `@tool` 装饰的函数（如数据库查询、API 调用），并在 `subagents.yaml` 或 `create_deep_agent(tools=[...])` 中注册。

### 第四步：编写入口程序 (Entry Point)
参考 `content_writer.py` 或 `agent.py`，利用 `create_deep_agent` 组装所有组件：

```python
from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend

agent = create_deep_agent(
    memory=["./AGENTS.md"],           # 加载领域规则
    skills=["./skills/"],             # 加载领域技能
    tools=[your_domain_tools],        # 注册自定义工具
    subagents=load_subagents("./subagents.yaml"), # 加载子代理
    backend=FilesystemBackend(root_dir="./workspace"), # 持久化存储
)
```

---

## 3. 最佳实践建议

结合 `nvidia_deep_agent` 和 `text-to-sql-agent` 的案例，给出以下建议：

### A. 针对特定领域的工具集成
*   **沙箱化执行**：在处理代码生成或数据分析时（如 `nvidia_deep_agent`），务必使用 `CompositeBackend` 或沙箱环境执行代码，防止恶意操作。
*   **工具粒度控制**：不要把所有工具都暴露给主 Agent。像 SQL Agent 那样，将 `SQLDatabaseToolkit` 直接交给 Agent，但通过 `AGENTS.md` 限制其只能执行 `SELECT` 查询，禁止 `DROP` 或 `DELETE`。

### B. 上下文管理与性能优化
*   **渐进式披露 (Progressive Disclosure)**：不要在 System Prompt 中堆砌所有信息。利用 `Skills` 的描述字段（description）让 LLM 决定何时加载详细指令。
*   **文件后端路由**：使用 `FilesystemBackend` 时，确保 `root_dir` 指向一个隔离的工作区。Agent 产生的中间文件（如研究报告、临时 CSV）应统一存放在该目录下，便于追踪和清理。

### C. 调试与迭代
*   **模块化测试**：单独测试每个 `SKILL.md` 的有效性。你可以先手动模拟 Agent 的输入，看它是否能按照 Skill 里的步骤正确调用工具。
*   **日志监控**：利用 LangSmith 跟踪 Agent 的思考过程。观察 Agent 是否正确识别了应该触发的 Skill，以及在委派子任务时描述是否清晰。

---

## 总结

通过以上架构，你可以将一个通用的 Deep Agent 快速转化为精通特定垂直业务的专家系统。这种“文件系统即配置”的模式极大地降低了维护成本，并提高了 Agent 在不同业务场景下的可复用性。
