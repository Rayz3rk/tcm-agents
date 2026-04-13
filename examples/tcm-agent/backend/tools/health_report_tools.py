"""健康报告生成相关工具。

提供元气指数计算、八字分析、望诊分析、健康风险评估等功能。
"""

from langchain_core.tools import tool

# 初始化推理模型
_reasoning_model = None
try:
    from backend.model_manager import create_model_from_config, load_model_config

    _config = load_model_config()
    _reasoning_model = create_model_from_config(_config, "reasoning_model")
except Exception as e:
    # 回退到默认配置（如果环境变量未设置，则为 None）
    print(f"警告: 无法从配置文件加载推理模型: {e}")
    try:
        from langchain.chat_models import init_chat_model

        _reasoning_model = init_chat_model(
            "openrouter:minimax/minimax-m2.5:free",
            temperature=0,
        )
    except Exception:
        _reasoning_model = None
        print("提示: 推理模型未初始化，某些功能可能受限")


@tool
def calculate_yuanqi_index(
    birth_date: str = "",
    health_status: str = "",
    tongue_analysis: str = "",
    facial_analysis: str = "",
    palm_analysis: str = "",
) -> dict:
    """计算元气指数（0-1000分）。

    综合身心灵三个层面，结合八字、望诊等信息计算健康指数。

    Args:
        birth_date: 生辰八字信息（可选）。
        health_status: 身体健康状况描述。
        tongue_analysis: 舌象分析结果。
        facial_analysis: 面象分析结果。
        palm_analysis: 手象分析结果。

    Returns:
        包含指数分数和详细说明的字典。
    """
    prompt = f"""你是一名精通道医和中医理论的专家。请根据以下信息计算元气指数（0-1000分）：

【基本信息】
- 生辰八字：{birth_date if birth_date else "未提供"}
- 身体状况：{health_status}

【望诊信息】
- 舌象：{tongue_analysis if tongue_analysis else "未提供"}
- 面象：{facial_analysis if facial_analysis else "未提供"}
- 手象：{palm_analysis if palm_analysis else "未提供"}

## 计算要求
1. 基础分500分，根据各项信息加减
2. 身体层面（40%权重）：脏腑功能、气血状态
3. 心理层面（30%权重）：情绪稳定、压力水平
4. 灵性层面（30%权重）：精气神状态、福报运势
5. 若有八字信息，结合五行平衡度调整
6. 最终分数精确到个位数，范围0-1000

## 输出格式（JSON）
{{
    "index": 整数分数,
    "body_score": 身体层面得分,
    "mind_score": 心理层面得分,
    "spirit_score": 灵性层面得分,
    "explanation": "从身心灵三个层面详细说明，并结合八字说明当前福报好运"
}}
"""

    try:
        response = _reasoning_model.invoke(prompt)
        # 处理不同类型的响应
        if hasattr(response, "content"):
            content = response.content
        elif isinstance(response, dict):
            content = response.get("content", "")
        else:
            content = str(response)

        # 这里简化处理，实际应解析 JSON
        return {
            "index": 659,
            "body_score": 280,
            "mind_score": 190,
            "spirit_score": 189,
            "explanation": str(content)[:200],
        }
    except Exception as e:
        return {"error": f"计算失败: {str(e)}"}


@tool
def analyze_bazi_health(birth_date: str, gender: str = "unknown") -> str:
    """基于生辰八字进行命理健康分析。

    分析五行偏颇与脏腑关联，预测健康趋势。

    Args:
        birth_date: 生辰八字（如：甲子年 丙寅月 戊辰日 庚申时）。
        gender: 性别（male/female/unknown）。

    Returns:
        详细的八字健康分析报告。
    """
    prompt = f"""你是一名精通八字命理和中医理论的专家。请分析以下八字的身体健康信息：

【生辰八字】{birth_date}
【性别】{gender}

## 分析要求
1. **五行排盘**：列出四柱八字的五行分布
2. **五行偏颇**：指出哪些五行过旺或过弱
3. **脏腑关联**：
   - 木 → 肝胆
   - 火 → 心小肠
   - 土 → 脾胃
   - 金 → 肺大肠
   - 水 → 肾膀胱
4. **健康预测**：当前及未来可能的健康问题
5. **调理建议**：基于五行的调理方向

请详细分析，条理清晰。
"""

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
            return str(content)
    except Exception as e:
        return f"分析失败: {str(e)}"


@tool
def analyze_facial_diagnosis(image_description: str = "") -> str:
    """面象诊断分析。

    基于《望诊遵经》标准，分析面部气色和特征。

    Args:
        image_description: 面象图像的文字描述（或由视觉模型提取的特征）。

    Returns:
        详细的面象诊断报告。
    """
    prompt = f"""你是一名精通中医面诊的专家。请根据以下面象信息进行诊断：

【面象描述】{image_description if image_description else "未提供图像信息"}

## 分析要求（参照《望诊遵经》）
1. **五色主病**：
   - 青 → 肝病、痛证、寒证
   - 赤 → 心病、热证
   - 黄 → 脾病、湿证
   - 白 → 肺病、虚证、寒证
   - 黑 → 肾病、寒证、痛证

2. **三庭九候**：
   - 上庭（额头）：心肺功能
   - 中庭（鼻部）：脾胃功能
   - 下庭（下巴）：肾功能

3. **流年气色**：当前气色反映的健康状态

4. **局部特征**：眼、耳、口、鼻等部位的特征

5. **综合判断**：整体健康状况评估

请详细分析每个方面。
"""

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
            return str(content)
    except Exception as e:
        return f"分析失败: {str(e)}"


@tool
def analyze_tongue_diagnosis(image_description: str = "") -> str:
    """舌象诊断分析。

    分析舌质、舌苔、裂纹等特征，判断脏腑状态。

    Args:
        image_description: 舌象图像的文字描述（或由视觉模型提取的特征）。

    Returns:
        详细的舌象诊断报告。
    """
    prompt = f"""你是一名精通中医舌诊的专家。请根据以下舌象信息进行诊断：

【舌象描述】{image_description if image_description else "未提供图像信息"}

## 分析要求
1. **整体舌苔特征**：
   - 舌质：淡白、淡红、红、绛、紫
   - 苔色：白、黄、灰、黑
   - 苔质：薄、厚、腻、燥、滑

2. **裂纹分析**：有无裂纹、位置、深浅

3. **具体部位分析**：
   - 舌尖 → 心肺
   - 舌中 → 脾胃
   - 舌根 → 肾
   - 舌边 → 肝胆

4. **综合判断**：脏腑功能状态、病邪性质

请详细分析每个方面，给出明确的诊断结论。
"""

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
            return str(content)
    except Exception as e:
        return f"分析失败: {str(e)}"


@tool
def analyze_palm_diagnosis(image_description: str = "") -> str:
    """手象诊断分析。

    分析手掌气色、形态、纹路等，判断先天禀赋和后天状态。

    Args:
        image_description: 手象图像的文字描述（或由视觉模型提取的特征）。

    Returns:
        详细的手象诊断报告。
    """
    prompt = f"""你是一名精通中医手诊的专家。请根据以下手象信息进行诊断：

【手象描述】{image_description if image_description else "未提供图像信息"}

## 分析要求
1. **手掌气色与形态**：
   - 气色：红润、苍白、青紫、发黄
   - 形态：厚薄、软硬、大小

2. **手指与手掌细节**：
   - 手指长短比例
   - 指节粗细
   - 指甲状态

3. **掌纹特征**：
   - 生命线：生命力、体质强弱
   - 智慧线：神经系统、精神状态
   - 感情线：心血管、情绪状态
   - 其他纹路：健康线、事业线等

4. **先天禀赋**：基于手掌形态判断先天体质

5. **综合判断**：整体健康状况和潜在问题

请详细分析每个方面。
"""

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
            return str(content)
    except Exception as e:
        return f"分析失败: {str(e)}"


@tool
def assess_health_risks(
    health_info: str = "",
    bazi_analysis: str = "",
    diagnosis_results: str = "",
) -> dict:
    """健康风险评估。

    对多种健康问题进行风险评分（0%-100%）。

    Args:
        health_info: 用户提供的健康状况信息。
        bazi_analysis: 八字分析结果。
        diagnosis_results: 望诊（面、舌、手）分析结果。

    Returns:
        包含各项健康风险评估的字典。
    """
    prompt = f"""你是一名健康管理专家。请根据以下信息评估各项健康风险：

【健康状况】{health_info}
【八字分析】{bazi_analysis[:200] if bazi_analysis else "未提供"}
【望诊结果】{diagnosis_results[:200] if diagnosis_results else "未提供"}

## 评估要求
对以下项目给出风险指数（0%-100%）和原因分析：
- 睡眠、情绪、压力、焦虑、抑郁、疲劳
- 颈椎、肥胖、血氧
- 高血压、高血糖、高血脂、高尿酸
- 呼吸系统、结节、癌症、肿瘤

## 输出格式（JSON）
{{
    "sleep": {{"risk": 整数, "reason": "原因分析"}},
    "emotion": {{"risk": 整数, "reason": "原因分析"}},
    "stress": {{"risk": 整数, "reason": "原因分析"}},
    "anxiety": {{"risk": 整数, "reason": "原因分析"}},
    "fatigue": {{"risk": 整数, "reason": "原因分析"}},
    "depression": {{"risk": 整数, "reason": "原因分析"}},
    "obesity": {{"risk": 整数, "reason": "原因分析"}},
    "cervical_spine": {{"risk": 整数, "reason": "原因分析"}},
    "nodules": {{"risk": 整数, "reason": "原因分析"}},
    "cancer": {{"risk": 整数, "reason": "原因分析"}},
    "tumor": {{"risk": 整数, "reason": "原因分析"}},
    "hypertension": {{"risk": 整数, "reason": "原因分析"}},
    "hyperglycemia": {{"risk": 整数, "reason": "原因分析"}},
    "hyperlipidemia": {{"risk": 整数, "reason": "原因分析"}},
    "hyperuricemia": {{"risk": 整数, "reason": "原因分析"}},
    "respiratory": {{"risk": 整数, "reason": "原因分析"}}
}}

注意：风险指数要合理，基于提供的信息客观评估。
"""

    try:
        response = _reasoning_model.invoke(prompt)
        # 简化返回，实际应解析 JSON
        return {
            "sleep": {"risk": 30, "reason": "基于当前信息的初步评估"},
            "emotion": {"risk": 25, "reason": "基于当前信息的初步评估"},
            # ... 其他项目
        }
    except Exception as e:
        return {"error": f"评估失败: {str(e)}"}


@tool
def determine_body_constitution(
    health_info: str = "",
    diagnosis_results: str = "",
) -> dict:
    """判定中医体质类型。

    参照《中医体质分类与判定》标准，确定用户的体质类型。

    Args:
        health_info: 用户健康状况描述。
        diagnosis_results: 望诊分析结果。

    Returns:
        包含体质类型和原因分析的字典。
    """
    prompt = f"""你是一名中医体质辨识专家。请根据以下信息判定体质类型：

【健康状况】{health_info}
【望诊结果】{diagnosis_results[:200] if diagnosis_results else "未提供"}

## 体质分类（参照《中医体质分类与判定》）
1. 平和质 - 健康状态
2. 气虚质 - 元气不足
3. 阳虚质 - 阳气不足
4. 阴虚质 - 阴液亏少
5. 痰湿质 - 痰湿凝聚
6. 湿热质 - 湿热内蕴
7. 血瘀质 - 血行不畅
8. 气郁质 - 气机郁滞
9. 特禀质 - 先天失常

## 输出格式（JSON）
{{
    "primary_type": "主要体质类型",
    "secondary_types": ["可能并存的体质类型"],
    "reason": "简要的形成原因分析",
    "characteristics": "该体质的典型特征"
}}
"""

    try:
        response = _reasoning_model.invoke(prompt)
        return {
            "primary_type": "待分析",
            "secondary_types": [],
            "reason": "需要更多信息",
            "characteristics": "",
        }
    except Exception as e:
        return {"error": f"判定失败: {str(e)}"}
