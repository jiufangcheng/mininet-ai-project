# test_connection.py
import requests
import json


def test_backend_connection():
    print("🔍 测试后端连接状态...")

    # 测试不同端点
    endpoints = [
        "http://localhost:8001/",
        "http://localhost:8001/health",
        "http://localhost:8001/docs"
    ]

    for url in endpoints:
        try:
            response = requests.get(url, timeout=5)
            print(f"✅ {url} - 状态码: {response.status_code}")
            if "health" in url:
                data = response.json()
                print(f"   服务状态: {json.dumps(data, indent=2, ensure_ascii=False)}")
        except requests.exceptions.ConnectionError:
            print(f"❌ {url} - 无法连接")
        except Exception as e:
            print(f"⚠️  {url} - 错误: {e}")


def test_api_endpoint():
    print("\n🔍 测试API端点...")

    test_data = {
        "description": "两个主机连接一个交换机"
    }

    try:
        response = requests.post(
            "http://localhost:8001/api/generate",
            json=test_data,
            timeout=10
        )
        print(f"✅ API调用成功 - 状态码: {response.status_code}")
        print(f"响应内容: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    except Exception as e:
        print(f"❌ API调用失败: {e}")


if __name__ == "__main__":
    test_backend_connection()
    test_api_endpoint()