import requests
import json
import re


class LocalOllamaClient:
    def __init__(self, model_name="myds2-coder:6.7b", base_url="http://localhost:11434"):
        self.model_name = model_name
        self.base_url = base_url
        self.api_url = f"{base_url}/api/generate"

    def chat(self, prompt, temperature=0.1):
        """调用本地Ollama模型"""
        try:
            payload = {
                "model": self.model_name,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": 2048
                }
            }

            response = requests.post(self.api_url, json=payload, timeout=60)
            response.raise_for_status()

            result = response.json()
            return result["response"]

        except Exception as e:
            print(f"本地模型调用错误: {e}")
            return None

    def parse_topology(self, user_input):
        """专门用于拓扑解析的方法"""
        # 直接使用用户输入，因为modelfile已经包含了系统提示词
        response = self.chat(user_input)

        if not response:
            return self._create_error_response("模型调用失败")

        # 清理响应，提取JSON
        clean_response = self._clean_json_response(response)
        #测试用
        print(f"📄 AI原始返回: {clean_response}")
        try:
            return json.loads(clean_response)
        except json.JSONDecodeError:
            return self._create_error_response("JSON解析失败")

    def _clean_json_response(self, text):
        """清理响应文本，提取JSON部分"""
        text = text.strip()

        # 尝试提取JSON对象
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            return json_match.group()

        return text

    def _create_error_response(self, error_msg):
        """创建错误响应"""
        return {
            "topology_type": "error",
            "devices": [],
            "error": error_msg
        }


# 测试函数
def test_local_client():
    client = LocalOllamaClient("myds2-coder:6.7b")

    # 测试简单拓扑
    result = client.parse_topology("创建一个网络，包含一个控制器，连接两台交换机，每台交换机连接三台主机。")
    print("测试结果:", json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    test_local_client()