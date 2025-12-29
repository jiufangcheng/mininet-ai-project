# test_vlan_modes.py
from backend.ai_parser import topology_parser


def test_vlan_modes():
    """测试两种VLAN模式"""

    # 测试用例1：不需要VLAN间通信
    test_1 = {
        "description": "创建两个VLAN：VLAN10和VLAN20，每个VLAN连接两台主机",
        "expected_mode": "single_switch",
        "expected_features": ["1个交换机", "4个主机", "无路由器", "不同子网"]
    }

    # 测试用例2：需要VLAN间通信
    test_2 = {
        "description": "创建两个VLAN，VLAN10和VLAN20，VLAN间需要通信",
        "expected_mode": "multi_switch_with_router",
        "expected_features": ["2个交换机", "1个路由器", "4个主机", "有路由需求"]
    }

    # 测试用例3：明确要求隔离
    test_3 = {
        "description": "为财务部和工程部划分独立的VLAN，实现网络隔离",
        "expected_mode": "single_switch",
        "expected_features": ["隔离", "无路由器"]
    }

    # 测试用例4：明确要求互通
    test_4 = {
        "description": "财务部VLAN10和工程部VLAN20通过路由器互联，可以互相访问",
        "expected_mode": "multi_switch_with_router",
        "expected_features": ["路由器", "互联", "访问"]
    }

    test_cases = [test_1, test_2, test_3, test_4]

    for i, test in enumerate(test_cases, 1):
        print(f"\n{'=' * 60}")
        print(f"测试 {i}: {test['description']}")
        print(f"期望模式: {test['expected_mode']}")

        # 调用AI解析
        topology_data = topology_parser.parse_topology(test["description"])

        if topology_data:
            vlan_mode = topology_data.get("vlan_mode")
            print(f"AI识别模式: {vlan_mode}")

            if vlan_mode == test["expected_mode"]:
                print(f"✅ 模式识别正确")
            else:
                print(f"❌ 模式识别错误")

            # 检查关键特征
            devices = topology_data.get("devices", [])
            router_count = len([d for d in devices if d.get("type") == "router"])
            switch_count = len([d for d in devices if d.get("type") == "switch"])

            print(f"   路由器数量: {router_count}")
            print(f"   交换机数量: {switch_count}")

            if vlan_mode == "single_switch" and router_count > 0:
                print("   ⚠️ 警告: 单交换机模式不应该有路由器")

            if vlan_mode == "multi_switch_with_router" and router_count == 0:
                print("   ⚠️ 警告: 多交换机模式应该有路由器")