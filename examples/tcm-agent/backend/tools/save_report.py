"""
从 API 响应中提取并保存健康报告到本地文件
"""

from pathlib import Path


def extract_and_save_report(api_response_json: dict, output_file: str | None = None):
    """
    从 API 响应中提取健康报告并保存为 Markdown 文件

    Args:
        api_response_json: API 响应的 JSON 数据
        output_file: 输出文件路径，默认自动命名
    """
    # 提取响应文本
    response_text = api_response_json.get("response", "")

    if not response_text:
        print("❌ API 响应中没有报告内容")
        return None

    # 提取报告部分（从第一个 # 标题开始）
    if "# 健康报告" in response_text:
        report_start = response_text.index("# 健康报告")
        report_content = response_text[report_start:]
    else:
        # 如果没有找到标题，使用整个响应
        report_content = response_text

    # 生成输出文件名
    if output_file is None:
        patient_id = api_response_json.get("patient_id", "unknown")
        output_file = f"patients/{patient_id}/health_report/report.md"

    # 创建目录
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # 保存文件
    output_path.write_text(report_content, encoding="utf-8")

    print(f"✅ 健康报告已保存到: {output_file}")
    print(f"📊 报告长度: {len(report_content)} 字符")

    return output_file


if __name__ == "__main__":
    # 示例：从 Swagger UI 复制的响应中提取报告
    print("使用方法：")
    print("1. 从 Swagger UI 的 /api/chat 端点获取响应")
    print("2. 复制 response 字段的内容")
    print("3. 运行此脚本并粘贴响应内容")
    print("\n或者直接在 Python 中调用：")
    print("```python")
    print("from save_report import extract_and_save_report")
    print("extract_and_save_report(api_response)")
    print("```")
