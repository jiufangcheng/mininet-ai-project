# test_ports.py
import socket
import requests


def check_port(port):
    """检查端口是否可用"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex(('localhost', port))
    sock.close()
    return result == 0


def test_all_services():
    print("🔍 测试所有服务连接...")

    ports = {
        "Ollama": 11434,
        "后端API": 8001,
        "前端开发服务器": 5173
    }

    for service, port in ports.items():
        if check_port(port):
            print(f"✅ {service} (端口 {port}) 正在运行")
        else:
            print(f"❌ {service} (端口 {port}) 未运行")

    # 测试后端API
    print("\n🌐 测试后端API响应...")
    try:
        response = requests.get("http://localhost:8001/", timeout=5)
        if response.status_code == 200:
            print(f"✅ 后端API响应正常: {response.json().get('message')}")
        else:
            print(f"⚠️ 后端API返回异常状态码: {response.status_code}")
    except Exception as e:
        print(f"❌ 后端API请求失败: {e}")

    # 测试Ollama
    print("\n🤖 测试Ollama服务...")
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            models = response.json().get("models", [])
            print(f"✅ Ollama服务正常，找到 {len(models)} 个模型")
            for model in models:
                print(f"   - {model.get('name')}")
        else:
            print(f"⚠️ Ollama返回异常: {response.status_code}")
    except Exception as e:
        print(f"❌ 无法连接到Ollama: {e}")
        print("请运行: ollama serve")


if __name__ == "__main__":
    test_all_services()