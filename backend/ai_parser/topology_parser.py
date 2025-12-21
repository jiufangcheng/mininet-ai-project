from .local_ollama_client import LocalOllamaClient
import json


class TopologyParser:
    def __init__(self):
        # 使用本地Ollama客户端
        self.client = LocalOllamaClient("myds2-coder:6.7b")

    def parse_topology(self, user_input):
        """解析用户输入的自然语言描述"""
        return self.client.parse_topology(user_input)

    def validate_topology(self, topology_data):
        """验证拓扑数据的完整性"""
        if not topology_data:
            return False, "拓扑数据为空"

        if topology_data.get("topology_type") == "error":
            return False, topology_data.get("error", "未知错误")

        if "devices" not in topology_data:
            return False, "缺少设备信息"

        return True, "拓扑数据有效"


# 简单测试
if __name__ == "__main__":
    parser = TopologyParser()

    test_cases = [
        "两个主机连接一个交换机",
        "错误测试用例应该返回错误信息"
    ]

    for test_case in test_cases:
        print(f"\n输入: {test_case}")
        result = parser.parse_topology(test_case)
        is_valid, message = parser.validate_topology(result)
        print(f"有效: {is_valid}, 消息: {message}")
        print(f"结果: {json.dumps(result, indent=2, ensure_ascii=False)}")