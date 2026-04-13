"""模型配置管理模块 - 支持多供应商和动态切换。

本模块提供统一的模型配置加载和初始化功能，支持：
- 多种模型供应商（OpenRouter, Anthropic, OpenAI, Google Gemini 等）
- Evolink 中转站集成
- 配置文件驱动的配置管理
- 环境变量覆盖
"""

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

# 加载 .env 文件（在项目根目录）
_load_dotenv_called = False


def _ensure_env_loaded():
    """确保 .env 文件已加载。"""
    global _load_dotenv_called
    if not _load_dotenv_called:
        # 尝试从当前目录或上级目录加载 .env
        env_paths = [
            Path(".env"),
            Path(__file__).parent.parent / ".env",  # backend/../.env
        ]
        for env_path in env_paths:
            if env_path.exists():
                load_dotenv(dotenv_path=env_path)
                _load_dotenv_called = True
                break


def load_model_config(config_path: str | None = None) -> dict[str, Any]:
    """加载模型配置文件。

    Args:
        config_path: 配置文件路径，默认为当前目录下的 model_config.yaml。

    Returns:
        解析后的配置字典。

    Raises:
        FileNotFoundError: 配置文件不存在。
        ValueError: 配置文件格式错误。
    """
    # 确保 .env 文件已加载
    _ensure_env_loaded()
    if config_path is None:
        # 默认查找当前目录或上级目录的配置文件
        possible_paths = [
            Path("model_config.yaml"),
            Path(__file__).parent / "model_config.yaml",
        ]
        for path in possible_paths:
            if path.exists():
                config_path = str(path)
                break

    if config_path is None or not Path(config_path).exists():
        raise FileNotFoundError(
            f"模型配置文件未找到: {config_path}。请创建 model_config.yaml 文件。"
        )

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    if not isinstance(config, dict):
        raise ValueError("配置文件格式错误：根节点必须是映射类型")

    return config


def get_active_model_config(
    config: dict[str, Any], model_key: str | None = None
) -> dict[str, Any]:
    """获取激活的模型配置。

    Args:
        config: 完整的配置字典。
        model_key: 指定的模型键名，如果为 None 则使用 active_model。
                  可以是 models 中的键名，也可以是顶层配置（如 reasoning_model）。

    Returns:
        模型配置字典。

    Raises:
        ValueError: 模型配置不存在或格式错误。
    """
    if model_key is None:
        model_key = config.get("active_model")
        if not model_key:
            raise ValueError("配置文件中未指定 active_model")

    # 首先尝试从顶层直接获取（支持 reasoning_model 等独立配置）
    if model_key in config and isinstance(config[model_key], dict):
        return config[model_key]

    # 然后尝试从 models 字典中获取
    models = config.get("models", {})
    if model_key in models:
        return models[model_key]

    # 如果都找不到，报错
    available_models = ", ".join(models.keys())
    available_top_level = ", ".join(
        [k for k, v in config.items() if isinstance(v, dict) and k != "models"]
    )
    available = f"models: {available_models}"
    if available_top_level:
        available += f", top-level: {available_top_level}"
    raise ValueError(f"模型配置 '{model_key}' 不存在。可用的配置: {available}")


def validate_api_key(model_config: dict[str, Any]) -> str | None:
    """验证并获取 API Key。

    Args:
        model_config: 模型配置字典。

    Returns:
        API Key 字符串，如果不需要则返回 None。

    Raises:
        EnvironmentError: 必需的 API Key 未设置。
    """
    api_key_env = model_config.get("api_key_env")
    if not api_key_env:
        # 某些模型（如 Ollama）可能不需要 API Key
        return None

    api_key = os.environ.get(api_key_env)
    if not api_key:
        provider = model_config.get("provider", "unknown")
        raise EnvironmentError(
            f"未设置必需的 API Key 环境变量: {api_key_env}\n"
            f"请在 .env 文件中添加: {api_key_env}=your_api_key_here\n"
            f"当前使用的模型提供商: {provider}"
        )

    return api_key


def initialize_model(model_config: dict[str, Any], api_key: str | None = None) -> Any:
    """根据配置初始化聊天模型。

    Args:
        model_config: 模型配置字典。
        api_key: API Key，如果为 None 则从环境变量获取。

    Returns:
        初始化的聊天模型实例。

    Raises:
        ImportError: 缺少必要的依赖包。
        ValueError: 配置参数错误。
    """
    provider = model_config.get("provider")
    model_name = model_config.get("model_name")
    temperature = model_config.get("temperature", 0.3)
    base_url = model_config.get("base_url")

    if not provider or not model_name:
        raise ValueError("模型配置必须包含 'provider' 和 'model_name'")

    # 构建模型标识符
    model_identifier = f"{provider}:{model_name}"

    # 准备传递给 init_chat_model 的参数
    # 注意：base_url 和 api_key 应该作为顶层参数，而不是 model_kwargs
    init_args = {
        "temperature": temperature,
    }

    # 如果有自定义 base_url，作为顶层参数传递
    if base_url:
        init_args["base_url"] = base_url

    # 如果有自定义 API Key，作为顶层参数传递
    if api_key:
        init_args["api_key"] = api_key

    # 初始化模型
    try:
        # model_identifier 作为第一个位置参数，其他作为关键字参数
        model = init_chat_model(model_identifier, **init_args)
        return model
    except ImportError as e:
        provider_name = provider.replace("-", "_")
        package_name = f"langchain-{provider_name}"
        raise ImportError(
            f"初始化 {provider} 模型需要安装 {package_name} 包。\n"
            f"请运行: pip install {package_name}\n"
            f"原始错误: {str(e)}"
        ) from e
    except Exception as e:
        raise ValueError(
            f"初始化模型失败: {provider}:{model_name}\n错误信息: {str(e)}"
        ) from e


def create_model_from_config(
    config: dict[str, Any], model_key: str | None = None
) -> Any:
    """从配置文件创建模型实例（便捷函数）。

    Args:
        config: 完整的配置字典。
        model_key: 指定的模型键名，如果为 None 则使用 active_model。

    Returns:
        初始化的聊天模型实例。
    """
    model_config = get_active_model_config(config, model_key)
    api_key = validate_api_key(model_config)
    return initialize_model(model_config, api_key)


def list_available_models(config: dict[str, Any]) -> list[str]:
    """列出所有可用的模型配置。

    Args:
        config: 完整的配置字典。

    Returns:
        模型键名列表。
    """
    return list(config.get("models", {}).keys())


if __name__ == "__main__":
    # 测试代码
    try:
        config = load_model_config()
        print("可用模型:", list_available_models(config))
        print("当前激活模型:", config.get("active_model"))

        # 尝试初始化模型
        model = create_model_from_config(config)
        print(f"模型初始化成功: {type(model).__name__}")
    except Exception as e:
        print(f"错误: {e}")
