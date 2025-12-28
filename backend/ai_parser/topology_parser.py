import json
import sys
import os

# 添加当前文件所在目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from deepseek_api_client import DeepSeekAPIClient
print("✅ 使用DeepSeek API客户端")



class TopologyParser:
    def __init__(self, use_api: bool = True, model: str = "deepseek-chat"):
        """
        初始化拓扑解析器

        Args:
            use_api: 是否使用DeepSeek API（True）或本地模型（False）
            model: 模型名称
        """
        if use_api:
            self.client = DeepSeekAPIClient(model)
        else:
            # 备用本地方案
            self.client = DeepSeekAPIClient()  # 回退到本地

        print(f"✅ 拓扑解析器初始化成功，使用: {model if use_api else '本地模型'}")

    def parse_topology(self, user_input: str) -> dict:
        """解析用户输入的自然语言描述"""
        if not self.client:
            return self._create_error_response("客户端未初始化")

        try:
            result = self.client.parse_topology(user_input)
            return result
        except Exception as e:
            print(f"❌ 拓扑解析错误: {e}")
            return self._create_error_response(f"解析失败: {e}")

    def validate_topology(self, topology_data: dict) -> tuple[bool, str]:
        """验证拓扑数据的完整性"""
        if not topology_data:
            return False, "拓扑数据为空"

        if topology_data.get("topology_type") == "error":
            return False, topology_data.get("error", "未知错误")

        if "devices" not in topology_data:
            return False, "缺少设备信息"

        return True, "拓扑数据有效"

    def _create_error_response(self, error_msg: str) -> dict:
        """创建错误响应"""
        return {
            "topology_type": "error",
            "devices": [],
            "error": error_msg
        }


# 测试函数
def test_parser():
    """测试拓扑解析器"""
    parser = TopologyParser()

    test_cases = [
        "两个主机连接一个交换机",
        "三个主机通过一个交换机星型连接",
        "错误测试用例应该返回错误信息"
    ]

    for i, test_case in enumerate(test_cases, 1):
        print(f"\n=== 测试用例 {i} ===")
        print(f"输入: {test_case}")

        result = parser.parse_topology(test_case)
        is_valid, message = parser.validate_topology(result)
        print(f"有效: {is_valid}, 消息: {message}")
        print(f"结果: {json.dumps(result, indent=2, ensure_ascii=False)}")


if __name__ == "__main__":
    test_parser()