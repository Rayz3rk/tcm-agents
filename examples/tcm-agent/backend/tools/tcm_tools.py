import os

import httpx
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool

load_dotenv()

# 初始化一个用于内部推理的模型实例
_reasoning_model = None
try:
    from backend.model_manager import create_model_from_config, load_model_config

    _config = load_model_config()
    _reasoning_model = create_model_from_config(_config, "reasoning_model")
except Exception as e:
    # 回退到默认配置（如果环境变量未设置，则为 None）
    print(f"警告: 无法从配置文件加载推理模型: {e}")
    try:
        _reasoning_model = init_chat_model(
            "openrouter:minimax/minimax-m2.5:free",
            temperature=0,
        )
    except Exception:
        _reasoning_model = None
        print("提示: 推理模型未初始化，某些功能可能受限")


@tool
def search_herb_kg(herb_name: str) -> str:
    """查询中药材的性味归经、功效主治及现代药理研究。

    Args:
        herb_name: 中药材名称。

    Returns:
        药材的详细专业描述。
    """
    prompt = f"""你是一名中药学专家。请根据《中国药典》及中医经典，详细介绍药材【{herb_name}】。
    请包含以下信息：
    1. 【性味归经】：四气五味及归经。
    2. 【功能主治】：核心功效与适应症。
    3. 【用法用量】：常规煎服剂量。
    4. 【使用注意】：禁忌症及副作用。
    请保持专业、简洁。"""

    try:
        response = _reasoning_model.invoke(prompt)
        # 确保返回的是字符串类型
        content = response.content
        if isinstance(content, str):
            return content
        elif isinstance(content, list):
            # 处理列表类型的内容，提取文本部分
            text_parts = []
            for item in content:
                if isinstance(item, str):
                    text_parts.append(item)
                elif isinstance(item, dict) and item.get("type") == "text":
                    text_parts.append(item.get("text", ""))
            return "\n".join(text_parts)
        else:
            # 其他类型转换为字符串
            return str(content)
    except Exception as e:
        return f"查询失败: {str(e)}"


@tool
def check_incompatibility(prescription: str) -> str:
    """检查中药处方中是否存在"十八反"、"十九畏"或妊娠禁忌等配伍禁忌。

    Args:
        prescription: 处方内容（可以是药材列表或一段描述）。

    Returns:
        安全评估报告。
    """
    prompt = f"""你是一名资深中药师。请审查以下处方是否存在配伍禁忌（如十八反、十九畏、妊娠禁忌等）：

    处方内容：{prescription}

    请按以下步骤分析：
    1. 识别处方中的所有药材。
    2. 逐一核对是否存在相反、相畏的药材组合。
    3. 如果存在禁忌，明确指出哪两味药冲突及其后果。
    4. 如果没有发现明显禁忌，请回复"配伍安全检查通过"。"""

    try:
        response = _reasoning_model.invoke(prompt)
        # 确保返回的是字符串类型
        content = response.content
        if isinstance(content, str):
            return content
        elif isinstance(content, list):
            # 处理列表类型的内容，提取文本部分
            text_parts = []
            for item in content:
                if isinstance(item, str):
                    text_parts.append(item)
                elif isinstance(item, dict) and item.get("type") == "text":
                    text_parts.append(item.get("text", ""))
            return "\n".join(text_parts)
        else:
            # 其他类型转换为字符串
            return str(content)
    except Exception as e:
        return f"检查失败: {str(e)}"


@tool
def query_acupoint(keyword: str) -> str:
    """检索经络穴位的定位、主治病症及针刺/艾灸方法。

    Args:
        keyword: 穴位名称（如"足三里"）或病症关键词（如"胃痛"）。

    Returns:
        相关的穴位信息及操作建议。
    """
    prompt = f"""你是一名针灸推拿专家。请针对关键词【{keyword}】提供专业建议：
    1. 如果是穴位名，请给出其【标准定位】、【主治病症】和【操作方法】。
    2. 如果是病症，请推荐 2-3 个最常用的对症穴位，并说明理由。
    请引用《针灸甲乙经》或现代针灸学标准。"""

    try:
        response = _reasoning_model.invoke(prompt)
        # 确保返回的是字符串类型
        content = response.content
        if isinstance(content, str):
            return content
        elif isinstance(content, list):
            # 处理列表类型的内容，提取文本部分
            text_parts = []
            for item in content:
                if isinstance(item, str):
                    text_parts.append(item)
                elif isinstance(item, dict) and item.get("type") == "text":
                    text_parts.append(item.get("text", ""))
            return "\n".join(text_parts)
        else:
            # 其他类型转换为字符串
            return str(content)
    except Exception as e:
        return f"检索失败: {str(e)}"


@tool
def search_tcm_literature(
    query: str,
    max_results: int = 3,
) -> str:
    """使用 Tavily 搜索引擎搜索中医药相关的最新文献、临床研究和资讯。

    该工具可以搜索：
    - 最新的中医药临床研究
    - 中药药理研究进展
    - 中医诊疗指南和规范
    - 名老中医经验总结
    - 中医药相关新闻和动态

    Args:
        query: 搜索查询（建议使用中文关键词，如"黄芪治疗气虚"、"针灸治疗失眠"）。
        max_results: 返回结果数量（默认 5，最多 10）。

    Returns:
        搜索结果摘要，包含标题、URL、内容片段和发布日期。

    Note:
        需要设置 TAVILY_API_KEY 环境变量。
        获取 API Key: https://app.tavily.com/
    """
    api_key = os.environ.get("TAVILY_API_KEY")
    if not api_key:
        return "错误: 未设置 TAVILY_API_KEY 环境变量。请在 .env 文件中添加 TAVILY_API_KEY=your_api_key"

    try:
        # 调用 Tavily API 进行真实搜索
        response = httpx.post(
            "https://api.tavily.com/search",
            json={
                "api_key": api_key,
                "query": query,
                "max_results": max_results,
                "search_depth": "advanced",  # 深度搜索，获取更相关的内容
                "include_answer": True,  # 包含 AI 生成的答案摘要
                "include_raw_content": False,  # 不包含完整网页内容，节省 token
            },
            timeout=30.0,
        )
        response.raise_for_status()
        data = response.json()

        # 解析搜索结果
        results = data.get("results", [])
        answer = data.get("answer", "")

        if not results:
            return f"未找到与 '{query}' 相关的搜索结果。"

        # 格式化输出
        output_parts = []

        # 如果有 AI 生成的答案摘要，先显示
        if answer:
            output_parts.append(f"📝 AI 摘要:\n{answer}\n")

        output_parts.append(f"🔍 找到 {len(results)} 条相关结果:\n")

        for i, result in enumerate(results, 1):
            title = result.get("title", "无标题")
            url = result.get("url", "")
            content = result.get("content", "")
            published_date = result.get("published_date", "")
            score = result.get("score", 0)

            output_parts.append(f"{i}. **{title}**")
            if published_date:
                output_parts.append(f"   📅 发布日期: {published_date}")
            output_parts.append(f"   🔗 链接: {url}")
            if content:
                # 截取前 300 个字符作为摘要
                snippet = content[:300] + "..." if len(content) > 300 else content
                output_parts.append(f"   📄 摘要: {snippet}")
            output_parts.append(f"   📊 相关度: {score:.2f}")
            output_parts.append("")

        return "\n".join(output_parts)

    except httpx.HTTPError as e:
        return f"搜索请求失败: {str(e)}"
    except Exception as e:
        return f"搜索出错: {str(e)}"
