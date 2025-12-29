# test_routing_integration.py
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from network_planner.routing_generator import RoutingGenerator, test_routing_generator
from ai_parser.topology_parser import TopologyParser
from script_generator import ScriptGenerator
import json


def test_full_integration():
    """测试完整集成"""
    print("🧪 测试路由生成器完整集成...")

    # 1. AI解析拓扑
    print("🔍 步骤1: AI解析拓扑")
    parser = TopologyParser()
    topology = parser.parse_topology(
        "创建财务部(VLAN10)和工程部(VLAN20)的网络，通过路由器互联"
    )

    if not topology or topology.get("topology_type") == "error":
        print("❌ AI解析失败")
        return

    print(f"✅ AI解析成功，拓扑类型: {topology.get('topology_type')}")

    # 2. IP规划（使用现有IP规划器）
    print("🌐 步骤2: IP规划")
    from network_planner.ip_planner import IPPlanner
    ip_planner = IPPlanner()
    enhanced_topology = ip_planner.assign_ips(topology)

    # 3. 路由生成
    print("🛣️  步骤3: 路由生成")
    routing_gen = RoutingGenerator()
    routes = routing_gen.generate_routes(enhanced_topology)

    if routes:
        enhanced_topology["generated_routes"] = routes
        print(f"✅ 成功生成 {len(routes)} 条路由")
    else:
        print("⚠️  未生成路由")

    # 4. 脚本生成
    print("📜 步骤4: 脚本生成")
    script_gen = ScriptGenerator()
    script = script_gen.generate_script(enhanced_topology)

    if script and len(script) > 100:
        print("✅ 脚本生成成功")

        # 保存脚本
        with open("test_routing_script.py", "w", encoding="utf-8") as f:
            f.write(script)
        print("📁 脚本已保存到 test_routing_script.py")

        # 显示脚本片段
        print("\n📄 脚本预览（包含路由配置）:")
        lines = script.split("\n")
        for i, line in enumerate(lines):
            if "ip route" in line or "配置静态路由" in line:
                for j in range(max(0, i - 2), min(len(lines), i + 3)):
                    print(f"{j + 1:4d}: {lines[j]}")
                print()
    else:
        print("❌ 脚本生成失败")

    return enhanced_topology


if __name__ == "__main__":
    print("=" * 60)
    print("路由生成器集成测试")
    print("=" * 60)

    # 运行单元测试
    test_routing_generator()

    print("\n" + "=" * 60)
    print("完整流程集成测试")
    print("=" * 60)

    # 运行集成测试
    result = test_full_integration()

    if result and "generated_routes" in result:
        print(f"\n🎉 路由生成器集成成功!")
    else:
        print("\n⚠️  集成测试完成，但可能存在问题")