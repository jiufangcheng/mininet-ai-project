# test_modules.py
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))


def test_topology_parser():
    print("🧪 测试拓扑解析器...")
    try:
        from ai_parser.topology_parser import TopologyParser
        parser = TopologyParser(use_api=True, model="deepseek-chat")
        print("  ✅ 拓扑解析器导入成功")

        # 测试解析
        result = parser.parse_topology("两个主机连接一个交换机")
        if result and "topology_type" in result:
            print(f"  ✅ 解析测试成功，拓扑类型: {result.get('topology_type')}")
        else:
            print(f"  ❌ 解析测试失败: {result}")

    except ImportError as e:
        print(f"  ❌ 导入失败: {e}")
    except Exception as e:
        print(f"  ❌ 初始化失败: {e}")
        import traceback
        traceback.print_exc()


def test_script_generator():
    print("\n🧪 测试脚本生成器...")
    try:
        from script_generator import ScriptGenerator
        generator = ScriptGenerator()
        print("  ✅ 脚本生成器导入成功")

        # 测试生成
        test_data = {
            "topology_type": "star",
            "devices": [
                {"type": "host", "name": "h1", "connections": ["s1"]},
                {"type": "host", "name": "h2", "connections": ["s1"]},
                {"type": "switch", "name": "s1", "connections": ["h1", "h2"]}
            ]
        }

        script = generator.generate_script(test_data)
        if script and len(script) > 100:
            print(f"  ✅ 脚本生成成功，长度: {len(script)} 字符")
        else:
            print("  ❌ 脚本生成失败，返回空或太短")

    except ImportError as e:
        print(f"  ❌ 导入失败: {e}")
    except Exception as e:
        print(f"  ❌ 初始化失败: {e}")


def test_ip_planner():
    print("\n🧪 测试IP规划器...")
    try:
        from network_planner.ip_planner import IPPlanner
        planner = IPPlanner()
        print("  ✅ IP规划器导入成功")

        # 测试规划
        test_topology = {
            "topology_type": "star",
            "devices": [
                {"type": "host", "name": "h1", "connections": ["s1"]},
                {"type": "host", "name": "h2", "connections": ["s1"]},
                {"type": "switch", "name": "s1", "connections": ["h1", "h2"]}
            ]
        }

        result = planner.assign_ips(test_topology)
        if result and "devices" in result:
            print(f"  ✅ IP规划成功，设备数量: {len(result['devices'])}")
        else:
            print("  ❌ IP规划失败")

    except ImportError as e:
        print(f"  ❌ 导入失败: {e}")
    except Exception as e:
        print(f"  ❌ 初始化失败: {e}")


if __name__ == "__main__":
    test_topology_parser()
    test_script_generator()
    test_ip_planner()