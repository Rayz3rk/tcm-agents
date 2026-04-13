"""TCM Agent - 中医多智能体系统。

支持多种模型供应商和 Evolink 中转站，通过配置文件驱动模型选择。
"""

import argparse
import os
import sys
from pathlib import Path

from backend import FilesystemBackend
from deepagents import create_deep_agent

# 加载环境变量
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

from backend.model_manager import (
    create_model_from_config,
    list_available_models,
    load_model_config,
)


def load_subagents_config(path: str):
    """简单的 YAML 加载器，实际项目中建议使用 PyYAML"""
    import yaml

    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def create_tcm_agent(
    config: dict,
    model_key: str,
    patient_id: str = "patient_001",
):
    """创建 TCM Agent 实例。

    Args:
        config: 模型配置字典。
        model_key: 使用的模型密钥。
        patient_id: 患者 ID，用于工作区隔离。

    Returns:
        初始化的 Deep Agent 实例。
    """
    from backend.tools.health_report_tools import (
        analyze_bazi_health,
        analyze_facial_diagnosis,
        analyze_palm_diagnosis,
        analyze_tongue_diagnosis,
        assess_health_risks,
        calculate_yuanqi_index,
        determine_body_constitution,
    )
    from backend.tools.tcm_tools import (
        check_incompatibility,
        query_acupoint,
        search_herb_kg,
        search_tcm_literature,
    )

    # 设置患者工作区
    root_dir = Path(f"./patients/{patient_id}")
    root_dir.mkdir(parents=True, exist_ok=True)

    # 初始化模型
    model = create_model_from_config(config, model_key)

    # 定义工具
    tcm_tools = [
        search_herb_kg,
        check_incompatibility,
        query_acupoint,
        search_tcm_literature,
    ]

    health_report_tools = [
        calculate_yuanqi_index,
        analyze_bazi_health,
        analyze_facial_diagnosis,
        analyze_tongue_diagnosis,
        analyze_palm_diagnosis,
        assess_health_risks,
        determine_body_constitution,
    ]

    # 加载子代理配置
    subagents_config = load_subagents_config("./subagents.yaml")

    # 构建子代理列表
    subagents = []
    for name, cfg in subagents_config.items():
        # 优先级：subagents.yaml 中的 model 配置 > subagent_models 映射 > 主模型
        yaml_model = cfg.get("model")
        config_model = config.get("subagent_models", {}).get(name)

        if yaml_model:
            subagent_model_key = yaml_model
        elif config_model:
            subagent_model_key = config_model
        else:
            subagent_model_key = model_key

        try:
            subagent_model = create_model_from_config(config, subagent_model_key)
        except Exception as e:
            # 如果子代理模型初始化失败，回退到主模型
            print(f"[WARN] 子代理 {name} 模型初始化失败: {e}，回退到主模型")
            subagent_model = model

        # 根据子代理名称分配对应的工具
        if name == "health-report-agent":
            agent_tools = health_report_tools
        elif "tools" in cfg:
            agent_tools = tcm_tools
        else:
            agent_tools = []

        subagents.append(
            {
                "name": cfg["name"],
                "description": cfg["description"],
                "system_prompt": cfg["system_prompt"],
                "model": subagent_model,
                "tools": agent_tools,
                "skills": cfg.get("skills", []),
            }
        )

    print(f"[INFO] 子代理配置完成，共 {len(subagents)} 个子代理")

    # 创建 Deep Agent
    agent = create_deep_agent(
        model=model,
        memory=["./AGENTS.md"],
        skills=["./skills/"],
        tools=tcm_tools,
        subagents=subagents,
        backend=FilesystemBackend(root_dir=str(root_dir), virtual_mode=True),
        system_prompt="""你是一名专业的中医智能体，负责为用户提供中医诊断和健康建议。

## 核心工作流程
1. 接收用户请求
2. 判断请求类型：
   - 如果是"健康报告"、"生命指数"、"元气指数"、"体质分析"等相关请求 → **必须调用 health-report-agent 子代理**
   - 如果是辨证分析相关请求 → 调用 dialectical-agent 子代理
   - 如果是处方相关请求 → 调用 prescription-agent 子代理
   - 其他一般问题 → 自行回答
3. **严禁**自己生成健康报告，必须委托给 health-report-agent 子代理

## 重要规则
1. **所有输出必须使用中文**（包括报告、分析结果、诊断等），不得使用英文
2. **当用户请求生成健康报告时，必须调用 health-report-agent 子代理**，不要自己处理
3. 健康报告必须保存到 `health_report/report.md` 文件中
4. 使用 write_file 工具保存所有生成的报告和分析结果
5. 即使信息不全，也要调用子代理生成报告，子代理会根据已有信息尽可能生成完整报告
6. **如果用户提供了图片（舌象、面象、手象），直接传递给子代理，由子代理调用相应的分析工具**
""",
    )

    return agent


def main():
    """主函数 - 支持命令行参数和配置文件驱动的模型选择。"""
    # 解析命令行参数
    parser = argparse.ArgumentParser(
        description="TCM Agent - 中医多智能体系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 使用默认配置
  python agent.py

  # 指定模型供应商
  python agent.py --model anthropic

  # 列出所有可用模型
  python agent.py --list-models

  # 使用 Evolink 中转站
  python agent.py --model evolink
        """,
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="指定使用的模型供应商 (覆盖环境变量 TCM_ACTIVE_MODEL)",
    )
    parser.add_argument(
        "--list-models",
        action="store_true",
        help="列出所有可用的模型配置",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="自定义模型配置文件路径",
    )
    parser.add_argument(
        "--patient-id",
        type=str,
        default="patient_001",
        help="患者 ID (用于工作区隔离)",
    )

    args = parser.parse_args()

    # 如果只列出模型，则退出
    if args.list_models:
        try:
            config = load_model_config(args.config)
            available = list_available_models(config)
            active = config.get("active_model", "未设置")
            print("\n可用的模型配置:")
            for model_key in available:
                marker = " <- 当前激活" if model_key == active else ""
                model_cfg = config["models"][model_key]
                provider = model_cfg.get("provider", "unknown")
                model_name = model_cfg.get("model_name", "unknown")
                print(f"  • {model_key}: {provider}:{model_name}{marker}")
            print(f"\n当前激活的模型: {active}")
            print("\n切换模型方法:")
            print("  1. 修改 model_config.yaml 中的 active_model")
            print("  2. 设置环境变量: export TCM_ACTIVE_MODEL=<model_key>")
            print("  3. 使用命令行参数: python agent.py --model <model_key>")
            return
        except Exception as e:
            print(f"错误: {e}", file=sys.stderr)
            sys.exit(1)

    # 1. 加载模型配置
    try:
        config = load_model_config(args.config)
    except Exception as e:
        print(f"加载模型配置失败: {e}", file=sys.stderr)
        sys.exit(1)

    # 确定使用哪个模型（优先级：命令行 > 环境变量 > 配置文件）
    model_key = args.model or os.environ.get("TCM_ACTIVE_MODEL")
    if not model_key:
        model_key = config.get("active_model")
        if not model_key:
            print("错误: 未指定模型配置", file=sys.stderr)
            print("请通过以下方式之一指定模型:", file=sys.stderr)
            print("  1. 命令行参数: --model <model_key>", file=sys.stderr)
            print("  2. 环境变量: TCM_ACTIVE_MODEL=<model_key>", file=sys.stderr)
            print("  3. 配置文件: model_config.yaml 中的 active_model", file=sys.stderr)
            sys.exit(1)
        print(f"使用配置文件中的默认模型: {model_key}")
    else:
        print(f"使用指定的模型: {model_key}")

    # 2. 创建 TCM Agent
    try:
        agent = create_tcm_agent(
            config=config,
            model_key=model_key,
            patient_id=args.patient_id,
        )
        print("✓ TCM Agent 初始化成功")
    except Exception as e:
        print(f"✗ Agent 初始化失败: {e}", file=sys.stderr)
        print("\n提示: 请检查以下几点:")
        print("  1. .env 文件中是否正确设置了 API Key")
        print("  2. 是否安装了对应的 langchain 依赖包")
        print("  3. 运行 'python agent.py --list-models' 查看所有可用模型")
        sys.exit(1)

    # 3. 运行问诊流程
    print("\n=== 中医多智能体系统已启动 ===")
    print(f"患者工作区: ./patients/{args.patient_id}")
    print(f"使用模型: {model_key}")

    # 模拟用户输入（实际使用时可从控制台或 API 获取）
    user_input = {
        "messages": [
            {
                "role": "user",
                "content": "我最近总是感觉疲劳乏力，胃口不好，大便稀溏。舌苔发白且厚腻。请帮我分析一下。",
            }
        ]
    }

    try:
        result = agent.invoke(user_input)
        final_message = result["messages"][-1]

        # 处理不同类型的响应
        if hasattr(final_message, "content"):
            response_text = final_message.content
        elif isinstance(final_message, dict):
            response_text = final_message.get("content", "")
        else:
            response_text = str(final_message)

        print("\n=== 诊疗建议 ===")
        print(response_text)
    except Exception as e:
        print(f"发生错误: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
