import json
import re
from .local_ollama_client import LocalOllamaClient


class AdvancedTopologyParser:
    def __init__(self):
        self.client = LocalOllamaClient("deepseek-coder:6.7b")

    def parse_topology(self, user_input):
        """三步解析法：理解→规划→生成"""

        print(f"🚀 开始高级解析: {user_input}")

        # 第一步：理解网络概念
        concepts = self._understand_network_concepts(user_input)
        print(f"📖 理解的概念: {concepts}")

        # 第二步：规划网络结构
        plan = self._plan_network_structure(concepts, user_input)
        print(f"📋 网络规划: {plan}")

        # 第三步：生成详细拓扑
        topology = self._generate_detailed_topology(plan, user_input)
        print(f"🎯 最终拓扑: {json.dumps(topology, ensure_ascii=False, indent=2)}")

        return topology

    def _understand_network_concepts(self, user_input):
        """第一步：理解描述中的网络概念"""

        prompt = f"""
请分析以下网络描述，识别其中的网络概念：
用户描述：{user_input}
请按照以下JSON格式回答：
{{
  "network_devices": ["识别到的网络设备类型列表"],
  "network_connections": ["识别到的连接关系列表"],
  "special_requirements": ["特殊需求列表"]
}}

示例：
用户描述："两个主机连接一个交换机"
回答：
{{
  "network_devices": ["host", "switch"],
  "network_connections": ["主机连接交换机"],
  "special_requirements": []
}}

请分析上述描述：
"""

        result = self.client.chat(prompt)
        if not result:
            return {"network_devices": [], "network_connections": [], "special_requirements": []}

        try:
            concepts = json.loads(self._extract_json(result))
            return concepts
        except:
            return {"network_devices": [], "network_connections": [], "special_requirements": []}

    def _plan_network_structure(self, concepts, user_input):
        """第二步：根据概念规划网络结构"""

        network_devices = concepts.get("network_devices", [])

        prompt = f"""
根据以下网络概念，规划具体的网络拓扑结构：

网络概念：{json.dumps(concepts, ensure_ascii=False)}
原始描述：{user_input}

请规划一个完整的网络拓扑，包括：
1. 需要哪些具体的网络设备（路由器、交换机、主机等）
2. 每个设备需要多少数量
3. 设备之间的连接关系

以JSON格式回答：
{{
  "required_devices": {{
    "router": 需要的路由器数量,
    "switch": 需要的交换机数量,
    "host": 需要的主机数量,
    "controller": 需要的控制器数量
  }},
  "connection_pattern": "star|tree|mesh|bus|custom",
  "lan_segments": 局域网数量
}}

示例：
输入概念：{{"network_devices": ["router", "switch", "host"], "network_connections": ["两个局域网通过路由器互联"]}}
回答：
{{
  "required_devices": {{"router": 1, "switch": 2, "host": 4, "controller": 0}},
  "connection_pattern": "router_bridge",
  "lan_segments": 2
}}

请规划：
"""

        result = self.client.chat(prompt)
        if not result:
            return {"required_devices": {}, "connection_pattern": "custom", "lan_segments": 1}

        try:
            plan = json.loads(self._extract_json(result))
            return plan
        except:
            return {"required_devices": {}, "connection_pattern": "custom", "lan_segments": 1}

    def _generate_detailed_topology(self, plan, user_input):
        """第三步：生成详细的拓扑JSON"""

        required_devices = plan.get("required_devices", {})
        pattern = plan.get("connection_pattern", "custom")

        prompt = f"""
根据以下网络规划，生成详细的网络拓扑JSON：

网络规划：{json.dumps(plan, ensure_ascii=False)}
原始描述：{user_input}
连接模式：{pattern}

生成一个完整的网络拓扑JSON，包括所有设备和连接关系。

必须遵循以下规则：
1. 每个设备都必须有明确的type、name和connections
2. 如果A连接到B，那么B的connections中也要包含A
3. 设备命名规范：主机(h1,h2...)，交换机(s1,s2...)，路由器(r1,r2...)，控制器(c0,c1...)
4. 局域网必须用交换机实现
5. 每个局域网至少应有2台主机

拓扑JSON格式：
{{
  "topology_type": "拓扑类型",
  "devices": [
    {{"type": "设备类型", "name": "设备名", "connections": ["连接的设备名"]}}
  ]
}}

请生成针对上述规划的拓扑JSON：
"""

        result = self.client.chat(prompt)
        if not result:
            return self._create_fallback_topology(plan)

        try:
            topology = json.loads(self._extract_json(result))

            # 验证拓扑完整性
            topology = self._validate_topology_integrity(topology)

            return topology
        except Exception as e:
            print(f"❌ 生成拓扑失败: {e}")
            return self._create_fallback_topology(plan)

    def _create_fallback_topology(self, plan):
        """创建备用的拓扑结构"""

        devices = []
        device_counter = {
            "router": 1,
            "switch": 1,
            "host": 2,
            "controller": 0
        }

        # 合并plan中的数量
        for dev_type, count in plan.get("required_devices", {}).items():
            if dev_type in device_counter:
                device_counter[dev_type] = count

        # 创建路由器
        for i in range(device_counter["router"]):
            devices.append({
                "type": "router",
                "name": f"r{i + 1}",
                "connections": []
            })

        # 创建交换机
        for i in range(device_counter["switch"]):
            devices.append({
                "type": "switch",
                "name": f"s{i + 1}",
                "connections": []
            })

        # 创建主机
        for i in range(device_counter["host"]):
            devices.append({
                "type": "host",
                "name": f"h{i + 1}",
                "connections": []
            })

        # 建立基本连接
        if device_counter["router"] > 0 and device_counter["switch"] > 0:
            devices[0]["connections"].append("s1")  # r1连接s1

        if device_counter["switch"] > 0 and device_counter["host"] > 0:
            devices[device_counter["router"]]["connections"].append("h1")
            if device_counter["host"] > 1:
                devices[device_counter["router"]]["connections"].append("h2")

        return {
            "topology_type": plan.get("connection_pattern", "custom"),
            "devices": devices
        }

    def _validate_topology_integrity(self, topology):
        """验证拓扑完整性，修复双向连接"""

        if "devices" not in topology:
            return topology

        devices = topology["devices"]
        device_dict = {d["name"]: d for d in devices}

        # 确保连接是双向的
        for device in devices:
            for conn in device.get("connections", []):
                if conn in device_dict:
                    connected_device = device_dict[conn]
                    if "connections" not in connected_device:
                        connected_device["connections"] = []
                    if device["name"] not in connected_device["connections"]:
                        connected_device["connections"].append(device["name"])

        return topology

    def _extract_json(self, text):
        """从文本中提取JSON"""
        text = text.strip()
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            return json_match.group()
        return text