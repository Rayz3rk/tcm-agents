@echo off
REM TCM Agent API Server 启动脚本 (Windows)

echo ==========================================
echo TCM Agent API Server
echo ==========================================

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到 Python
    pause
    exit /b 1
)

REM 设置环境变量（可选）
set MODEL_CONFIG_PATH=./model_config.yaml
set PATIENT_ID=api_patient
REM set TCM_ACTIVE_MODEL=openrouter

REM 启动服务器
echo.
echo 启动 API 服务器...
echo API 文档: http://localhost:8000/docs
echo 健康检查: http://localhost:8000/api/health
echo.

python api_server.py --host 0.0.0.0 --port 8000

pause
