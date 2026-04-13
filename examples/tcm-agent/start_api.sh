#!/bin/bash
# TCM Agent API Server 启动脚本

echo "=========================================="
echo "TCM Agent API Server"
echo "=========================================="

# 检查依赖
if ! command -v python &> /dev/null; then
    echo "错误: 未找到 Python"
    exit 1
fi

# 安装依赖（如果需要）
echo "检查依赖..."
pip install fastapi uvicorn python-multipart pillow pyyaml python-dotenv httpx deepagents 2>/dev/null

# 设置环境变量（可选）
export MODEL_CONFIG_PATH="./model_config.yaml"
export PATIENT_ID="api_patient"
# export TCM_ACTIVE_MODEL="openrouter"

# 启动服务器
echo ""
echo "启动 API 服务器..."
echo "API 文档: http://localhost:8000/docs"
echo "健康检查: http://localhost:8000/api/health"
echo ""

python api_server.py --host 0.0.0.0 --port 8000 --reload
