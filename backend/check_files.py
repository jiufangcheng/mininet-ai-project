# check_files.py
import os
import sys


def check_project_structure():
    print("🔍 检查项目文件结构...")

    required_files = [
        ("main.py", True),
        ("ai_parser/__init__.py", True),
        ("ai_parser/topology_parser.py", True),
        ("ai_parser/deepseek_api_client.py", True),
        ("script_generator.py", True),
        ("network_planner/ip_planner.py", False),  # 可选，但推荐有
        ("templates/mininet_template.j2", True),
        (".env", False)  # 可选，但推荐有
    ]

    for filepath, required in required_files:
        exists = os.path.exists(filepath)
        status = "✅ 存在" if exists else ("⚠️ 缺失" if not required else "❌ 缺失")
        print(f"  {filepath}: {status}")

    # 检查Python路径
    print(f"\n📁 当前工作目录: {os.getcwd()}")
    print(f"🐍 Python路径:")
    for path in sys.path:
        print(f"  - {path}")


if __name__ == "__main__":
    check_project_structure()