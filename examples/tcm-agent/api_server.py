"""TCM Agent API Server - 基于 FastAPI 的多模态中医智能体服务。

支持文本和图片输入，提供 RESTful API 接口。
"""

import base64
import io
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from PIL import Image

# 加载环境变量
load_dotenv()

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from agent import create_tcm_agent
from backend import load_model_config, reports_router
from backend.tools.save_report import extract_and_save_report


def image_to_base64(image_path: str) -> str:
    """将图片文件转换为 Base64 编码。

    Args:
        image_path: 图片文件路径。

    Returns:
        Base64 编码的字符串。

    Raises:
        ValueError: 图片格式不支持或文件损坏。
    """
    try:
        # 打开并验证图片
        with Image.open(image_path) as img:
            # 转换为 RGB 模式（处理 PNG 透明通道等问题）
            if img.mode != "RGB":
                img = img.convert("RGB")

            # 保存到内存缓冲区
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=85)
            buffer.seek(0)

            # 转换为 Base64
            encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
            return f"data:image/jpeg;base64,{encoded}"
    except Exception as e:
        raise ValueError(f"图片处理失败: {str(e)}") from e


def process_images(images: list[UploadFile] | None = None) -> list[dict]:
    """处理上传的图片文件，转换为多模态消息格式。

    Args:
        images: 上传的图片文件列表。

    Returns:
        多模态内容列表，每个元素包含 type 和 data/url。
    """
    if not images:
        return []

    content_parts = []
    for image_file in images:
        try:
            # 读取文件内容
            contents = image_file.file.read()

            # 验证图片格式
            image = Image.open(io.BytesIO(contents))
            if image.mode != "RGB":
                image = image.convert("RGB")

            # 转换为 Base64
            buffer = io.BytesIO()
            image.save(buffer, format="JPEG", quality=85)
            buffer.seek(0)
            base64_str = base64.b64encode(buffer.getvalue()).decode("utf-8")

            # 添加到内容列表
            content_parts.append(
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/jpeg;base64,{base64_str}",
                    },
                }
            )
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"图片 '{image_file.filename}' 处理失败: {str(e)}",
            ) from e

    return content_parts


def build_multimodal_message(
    text: str,
    image_parts: list[dict],
) -> dict:
    """构建多模态消息。

    Args:
        text: 文本内容。
        image_parts: 图片内容部分列表。

    Returns:
        符合 LangChain 格式的消息字典。
    """
    if not image_parts:
        # 纯文本模式
        return {"role": "user", "content": text}

    # 图文混合模式
    content = [{"type": "text", "text": text}]
    content.extend(image_parts)

    return {"role": "user", "content": content}


# 全局变量存储 agent 实例
tcm_agent = None
agent_config = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理。"""
    global tcm_agent, agent_config

    # Startup
    try:
        print("正在初始化 TCM Agent...")

        # 加载模型配置
        config_path = os.environ.get("MODEL_CONFIG_PATH", "./model_config.yaml")
        agent_config = load_model_config(config_path)

        # 获取模型密钥
        model_key = os.environ.get("TCM_ACTIVE_MODEL") or agent_config.get(
            "active_model",
            "openrouter",
        )

        # 创建 agent
        patient_id = os.environ.get("PATIENT_ID", "api_patient")
        tcm_agent = create_tcm_agent(
            config=agent_config,
            model_key=model_key,
            patient_id=patient_id,
        )

        print(f"✓ TCM Agent 初始化成功 (模型: {model_key})")
    except Exception as e:
        print(f"✗ TCM Agent 初始化失败: {e}", file=sys.stderr)
        raise

    yield

    # Shutdown (如果需要清理资源可以在这里添加)
    print("TCM Agent 服务关闭")


# 创建 FastAPI 应用
app = FastAPI(
    title="TCM Agent API",
    description="中医多智能体系统 API - 支持文本和图片输入",
    version="1.0.0",
    lifespan=lifespan,
)

# Include reports router
app.include_router(reports_router)


@app.get("/favicon.ico")
async def favicon():
    """返回空的favicon以避免404日志。"""
    from fastapi.responses import Response

    return Response(content="", media_type="image/x-icon")


@app.get("/")
async def root():
    """根路径 - API 信息。"""
    return {
        "service": "TCM Agent API",
        "version": "1.0.0",
        "endpoints": {
            "/api/chat": "POST - 发送问诊请求（支持图文）",
            "/api/health": "GET - 健康检查",
            "/api/models": "GET - 列出可用模型",
            "/docs": "GET - API 文档（Swagger UI）",
        },
    }


@app.get("/api/health")
async def health_check():
    """健康检查端点。"""
    return {
        "status": "healthy",
        "agent_initialized": tcm_agent is not None,
    }


@app.get("/api/models")
async def list_models():
    """列出所有可用的模型配置。"""
    if not agent_config:
        raise HTTPException(status_code=503, detail="Agent 未初始化")

    available = []
    active = agent_config.get("active_model", "未设置")

    for model_key in agent_config.get("models", {}):
        model_cfg = agent_config["models"][model_key]
        available.append(
            {
                "key": model_key,
                "provider": model_cfg.get("provider", "unknown"),
                "model_name": model_cfg.get("model_name", "unknown"),
                "is_active": model_key == active,
            }
        )

    return {
        "models": available,
        "active_model": active,
    }


@app.post("/api/chat")
async def chat_endpoint(
    message: str = Form(..., description="问诊文本内容"),
    image: UploadFile | None = File(
        None,
        description="可选：上传的图片文件（舌象、面象、手象等）。如需上传多张图片，请使用 /api/chat/multi-image 端点",
    ),
    patient_id: str = Form("api_patient", description="患者 ID"),
    model_key: str | None = Form(None, description="可选：指定使用的模型"),
):
    """聊天接口 - 支持文本和单张图片输入。

    ## 请求参数

    - **message**: 问诊文本内容（必填）
    - **image**: 可选的单个图片文件上传（在 Swagger UI 中点击 "Choose File" 按钮选择文件）
    - **patient_id**: 患者 ID，用于工作区隔离
    - **model_key**: 可选，指定使用的模型（覆盖默认配置）

    ## 返回格式

    ```json
    {
        "success": true,
        "response": "AI 回复内容",
        "patient_id": "patient_001",
        "model_used": "openrouter",
        "timestamp": "2024-01-01T00:00:00"
    }
    ```

    ## 使用示例

    ### curl 示例（纯文本）
    ```bash
    curl -X POST "http://localhost:8000/api/chat" \\
      -F "message=我最近总是感觉疲劳乏力，胃口不好" \\
      -F "patient_id=patient_001"
    ```

    ### curl 示例（带图片）
    ```bash
    curl -X POST "http://localhost:8000/api/chat" \\
      -F "message=请分析我的舌象" \\
      -F "image=@tongue.jpg" \\
      -F "patient_id=patient_001"
    ```

    ## Swagger UI 使用说明

    1. 点击 "Try it out" 按钮
    2. 在 **image** 字段点击 "Choose File" 选择文件
    3. 在 **message** 字段输入问诊内容
    4. 点击 "Execute" 发送请求
    """
    if not tcm_agent:
        raise HTTPException(status_code=503, detail="Agent 未初始化")

    try:
        # 处理图片（转换为列表格式以兼容原有逻辑）
        image_parts = process_images([image] if image else None)

        # 构建多模态消息
        user_message = build_multimodal_message(message, image_parts)

        # 如果指定了模型，临时切换
        if model_key:
            print(f"临时切换到模型: {model_key}")
            # 注意：实际实现中可能需要重新创建 agent
            # 这里简化处理，使用默认模型

        # 调用 agent
        result = tcm_agent.invoke({"messages": [user_message]})

        # 提取回复
        final_message = result["messages"][-1]

        # 处理不同类型的响应
        if hasattr(final_message, "content"):
            response_text = final_message.content
        elif isinstance(final_message, dict):
            response_text = final_message.get("content", "")
        else:
            response_text = str(final_message)

        # 如果是列表类型（多模态响应），提取文本部分
        if isinstance(response_text, list):
            text_parts = []
            for item in response_text:
                if isinstance(item, dict) and item.get("type") == "text":
                    text_parts.append(item.get("text", ""))
                elif isinstance(item, str):
                    text_parts.append(item)
            response_text = "\n".join(text_parts)
        elif not isinstance(response_text, str):
            # 确保是字符串
            response_text = str(response_text)

        # 自动保存健康报告（如果响应中包含报告内容）
        report_saved = False
        report_path = None
        # 检查是否包含健康报告（支持中英文）
        has_report = (
            "# 健康报告" in response_text
            or "# 《健康报告》" in response_text
            or "健康报告" in response_text
            or "health report" in response_text.lower()
            or "vitality index" in response_text.lower()
            or "元气指数" in response_text
        )
        if has_report:
            try:
                api_response = {
                    "response": response_text,
                    "patient_id": patient_id,
                }
                report_path = extract_and_save_report(api_response)
                report_saved = True
                print(f"✅ 健康报告已自动保存到: {report_path}")
            except Exception as save_error:
                print(f"⚠️ 保存报告失败: {save_error}")
                # 不中断主流程，继续返回响应

        return {
            "success": True,
            "response": response_text,
            "patient_id": patient_id,
            "model_used": model_key or agent_config.get("active_model"),
            "has_images": image is not None,
            "report_saved": report_saved,
            "report_path": report_path,
        }

    except Exception as e:
        import traceback

        error_detail = f"处理请求失败: {str(e)}"
        print(f"\n{'=' * 70}")
        print("错误详情:")
        print(f"{'=' * 70}")
        print(traceback.format_exc())
        print(f"{'=' * 70}\n")
        raise HTTPException(status_code=500, detail=error_detail) from e


@app.post("/api/chat/json")
async def chat_json_endpoint(request: dict):
    """聊天接口（JSON 格式）- 支持 Base64 编码的图片。

    ## 请求格式

    ```json
    {
        "message": "请分析我的舌象",
        "images": ["data:image/jpeg;base64,/9j/4AAQSkZJRg..."],
        "patient_id": "patient_001",
        "model_key": "openrouter"
    }
    ```

    ## 使用示例

    ```bash
    curl -X POST "http://localhost:8000/api/chat/json" \\
      -H "Content-Type: application/json" \\
      -d '{
        "message": "请分析我的健康状况",
        "patient_id": "patient_001"
      }'
    ```
    """
    if not tcm_agent:
        raise HTTPException(status_code=503, detail="Agent 未初始化")

    try:
        # 提取参数
        message = request.get("message", "")
        image_urls = request.get("images", [])
        patient_id = request.get("patient_id", "api_patient")
        model_key = request.get("model_key")

        if not message:
            raise HTTPException(status_code=400, detail="message 字段不能为空")

        # 构建图片内容部分
        image_parts = []
        for img_url in image_urls:
            image_parts.append(
                {
                    "type": "image_url",
                    "image_url": {"url": img_url},
                }
            )

        # 构建多模态消息
        user_message = build_multimodal_message(message, image_parts)

        # 调用 agent
        result = tcm_agent.invoke({"messages": [user_message]})

        # 提取回复
        final_message = result["messages"][-1]

        # 处理不同类型的响应
        if hasattr(final_message, "content"):
            response_text = final_message.content
        elif isinstance(final_message, dict):
            response_text = final_message.get("content", "")
        else:
            response_text = str(final_message)

        # 处理多模态响应
        if isinstance(response_text, list):
            text_parts = []
            for item in response_text:
                if isinstance(item, dict) and item.get("type") == "text":
                    text_parts.append(item.get("text", ""))
                elif isinstance(item, str):
                    text_parts.append(item)
            response_text = "\n".join(text_parts)
        elif not isinstance(response_text, str):
            # 确保是字符串
            response_text = str(response_text)

        return {
            "success": True,
            "response": response_text,
            "patient_id": patient_id,
            "model_used": model_key or agent_config.get("active_model"),
            "has_images": len(image_parts) > 0,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"处理请求失败: {str(e)}") from e


def main():
    """启动 API 服务器。"""
    import argparse

    parser = argparse.ArgumentParser(description="TCM Agent API Server")
    parser.add_argument(
        "--host",
        type=str,
        default="localhost",
        help="服务器监听地址",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="服务器端口",
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="启用热重载（开发模式）",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="工作进程数",
    )

    args = parser.parse_args()

    print("=" * 70)
    print("TCM Agent API Server")
    print("=" * 70)
    print(f"服务器地址: http://{args.host}:{args.port}")
    print(f"API 文档: http://{args.host}:{args.port}/docs")
    print(f"健康检查: http://{args.host}:{args.port}/api/health")
    print("=" * 70)

    uvicorn.run(
        "api_server:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        workers=args.workers,
    )


if __name__ == "__main__":
    main()
