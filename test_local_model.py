# test_local_model.py
import requests
import json


def test_topology_parsing():
    """测试本地模型拓扑解析能力"""

    # Ollama API端点
    url = "http://localhost:11434/api/generate"

    test_cases = [
        "两个主机连接一个交换机",
        "三个主机通过一个交换机星型连接",
        "两个交换机连接一个路由器，每个交换机连接两个主机",
        "创建树形拓扑：根路由器连接两个交换机，每个交换机连接三个主机"
    ]

    for i, test_case in enumerate(test_cases, 1):
        print(f"\n=== 测试用例 {i} ===")
        print(f"输入: {test_case}")

        payload = {
            "model": "myds-coder:6.7b",  # 你在Ollama中创建的模型名称
            "prompt": test_case,
            "stream": False
        }

        try:
            response = requests.post(url, json=payload, timeout=30)
            response.raise_for_status()

            result = response.json()
            response_text = result["response"]

            print(f"模型原始输出: {response_text}")

            # 尝试解析JSON
            try:
                topology_data = json.loads(response_text)
                print("✅ JSON解析成功")
                print(json.dumps(topology_data, indent=2, ensure_ascii=False))
            except json.JSONDecodeError:
                print("❌ JSON解析失败，需要调整提示词")

        except Exception as e:
            print(f"❌ 请求失败: {e}")


if __name__ == "__main__":
    test_topology_parsing()