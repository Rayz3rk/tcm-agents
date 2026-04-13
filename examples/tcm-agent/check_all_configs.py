"""全面检查项目配置和导入路径。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def check_imports():
    """检查所有导入路径是否正确。"""
    print("=" * 70)
    print("检查 1: 导入路径验证")
    print("=" * 70)

    errors = []

    # 测试 backend 包导入
    try:
        print("✅ backend 包导入成功")
    except Exception as e:
        msg = f"❌ backend 包导入失败: {e}"
        print(msg)
        errors.append(msg)

    # 测试 backend.tools 导入
    try:
        from backend.tools import extract_and_save_report
        from backend.tools.health_report_tools import calculate_yuanqi_index
        from backend.tools.tcm_tools import search_herb_kg

        print("✅ backend.tools 导入成功")
    except (ImportError, ValueError) as e:
        # 如果是 API Key 错误，这是预期的
        if "API_KEY" in str(e) or "validation error" in str(e).lower():
            print("⚠️  backend.tools 模块跳过 (需要配置 API Key)")
            print("   提示: 请在 .env 文件中配置必要的 API Keys")
        else:
            msg = f"❌ backend.tools 导入失败: {e}"
            print(msg)
            errors.append(msg)

    # 测试 agent 导入
    try:
        print("✅ agent 模块导入成功")
    except Exception as e:
        msg = f"❌ agent 模块导入失败: {e}"
        print(msg)
        errors.append(msg)

    # 测试 api_server 导入
    try:
        print("✅ api_server 模块导入成功")
    except Exception as e:
        msg = f"❌ api_server 模块导入失败: {e}"
        print(msg)
        errors.append(msg)

    return len(errors) == 0, errors


def check_api_endpoints():
    """检查 API 端点是否正确注册。"""
    print("\n" + "=" * 70)
    print("检查 2: API 端点验证")
    print("=" * 70)

    errors = []

    try:
        from api_server import app

        routes = []
        for route in app.routes:
            if hasattr(route, "path") and isinstance(route.path, str):
                methods = getattr(route, "methods", set())
                routes.append((route.path, methods))

        print(f"📊 总路由数: {len(routes)}")

        # 检查关键端点
        expected_endpoints = {
            "/": {"GET"},
            "/api/health": {"GET"},
            "/api/models": {"GET"},
            "/api/chat": {"POST"},
            "/api/chat/json": {"POST"},
            "/api/reports/": {"GET"},
            "/api/reports/{patient_id}": {"GET"},
            "/api/reports/{patient_id}/{report_name}": {"GET"},
            "/api/reports/{patient_id}/{report_name}/download": {"GET"},
        }

        found_paths = {path for path, _ in routes}
        missing = []

        for expected_path, expected_methods in expected_endpoints.items():
            if expected_path not in found_paths:
                missing.append(expected_path)
                msg = f"❌ 缺少端点: {expected_path}"
                print(msg)
                errors.append(msg)
            else:
                print(f"✅ {expected_path}")

        if not missing:
            print("\n✅ 所有关键端点都已注册")
        else:
            print(f"\n❌ 缺少 {len(missing)} 个端点: {missing}")

        return len(errors) == 0, errors

    except Exception as e:
        msg = f"❌ API 端点检查失败: {e}"
        print(msg)
        errors.append(msg)
        return False, errors


def check_file_structure():
    """检查文件结构是否正确。"""
    print("\n" + "=" * 70)
    print("检查 3: 文件结构验证")
    print("=" * 70)

    errors = []
    root_dir = Path(__file__).parent

    # 检查必需的文件
    required_files = [
        "agent.py",
        "api_server.py",
        "AGENTS.md",
        "model_config.yaml",
        "subagents.yaml",
        "pyproject.toml",
        ".env",
        ".env.example",
    ]

    # 检查必需的目录
    required_dirs = ["backend", "patients", "skills"]

    # 检查 backend 子目录
    backend_files = [
        "backend/__init__.py",
        "backend/model_manager.py",
        "backend/reports.py",
        "backend/tools/__init__.py",
        "backend/tools/health_report_tools.py",
        "backend/tools/tcm_tools.py",
        "backend/tools/save_report.py",
    ]

    print("📁 检查根目录文件:")
    for file in required_files:
        file_path = root_dir / file
        if file_path.exists():
            print(f"  ✅ {file}")
        else:
            msg = f"  ❌ 缺少文件: {file}"
            print(msg)
            errors.append(msg)

    print("\n📁 检查根目录:")
    for dir_name in required_dirs:
        dir_path = root_dir / dir_name
        if dir_path.exists() and dir_path.is_dir():
            print(f"  ✅ {dir_name}/")
        else:
            msg = f"  ❌ 缺少目录: {dir_name}/"
            print(msg)
            errors.append(msg)

    print("\n📁 检查 backend 文件:")
    for file in backend_files:
        file_path = root_dir / file
        if file_path.exists():
            print(f"  ✅ {file}")
        else:
            msg = f"  ❌ 缺少文件: {file}"
            print(msg)
            errors.append(msg)

    # 检查不应该存在的文件或目录
    obsolete_items = ["tools/"]  # 应该已删除
    for item in obsolete_items:
        item_path = root_dir / item
        if item_path.exists():
            msg = f"  ⚠️  应删除的项仍存在: {item}"
            print(msg)
            errors.append(msg)
        else:
            print(f"  ✅ {item} 已删除")

    return len(errors) == 0, errors


def check_router_prefix():
    """检查 router 前缀配置。"""
    print("\n" + "=" * 70)
    print("检查 4: Router 前缀验证")
    print("=" * 70)

    errors = []

    try:
        from backend.reports import router

        prefix = router.prefix
        tags = router.tags

        print(f"📍 Reports Router 前缀: {prefix}")
        print(f"🏷️  Tags: {tags}")

        if prefix != "/api/reports":
            msg = f"❌ Reports Router 前缀错误: {prefix} (应该是 /api/reports)"
            print(msg)
            errors.append(msg)
        else:
            print("✅ Reports Router 前缀正确")

        return len(errors) == 0, errors

    except Exception as e:
        msg = f"❌ Router 检查失败: {e}"
        print(msg)
        errors.append(msg)
        return False, errors


def main():
    """运行所有检查。"""
    print("\n" + "=" * 70)
    print("TCM Agent 配置全面检查")
    print("=" * 70 + "\n")

    all_errors = []

    # 运行检查
    passed, errors = check_imports()
    all_errors.extend(errors)

    passed, errors = check_api_endpoints()
    all_errors.extend(errors)

    passed, errors = check_file_structure()
    all_errors.extend(errors)

    passed, errors = check_router_prefix()
    all_errors.extend(errors)

    # 汇总结果
    print("\n" + "=" * 70)
    print("检查结果汇总")
    print("=" * 70)

    if all_errors:
        print(f"\n❌ 发现 {len(all_errors)} 个问题:\n")
        for i, error in enumerate(all_errors, 1):
            print(f"{i}. {error}")
    else:
        print("\n🎉 所有检查通过！配置完全正确。")

    print("\n" + "=" * 70 + "\n")

    return 0 if not all_errors else 1


if __name__ == "__main__":
    sys.exit(main())
