from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import json
import sys
import os

# 添加当前目录到Python路径，确保可以导入你的模块
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# ==========================================
import ai_parser
# ==========================================
try:
    # 导入你的拓扑解析器
    from ai_parser.topology_parser import TopologyParser
    # 导入脚本生成器
    from script_generator import ScriptGenerator

    print("✅ 模块导入成功")
except ImportError as e:
    print(f"❌ 导入错误: {e}")
    print("请确保以下文件存在:")
    print("- ai_parser/topology_parser.py")
    print("- script_generator.py")

app = FastAPI(title="Mininet AI Builder API", version="1.0.0")

# --- CORS 配置 (允许 React 前端访问) ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境允许所有来源，生产环境应限制
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- 数据模型 ---
class PromptRequest(BaseModel):
    description: str


class GenerateResponse(BaseModel):
    script: str
    topology: dict
    status: str
    message: str = ""


# --- 全局变量，用于存储解析器和生成器实例 ---
topology_parser = None
script_generator = None


def initialize_services():
    """初始化AI解析和脚本生成服务"""
    global topology_parser, script_generator

    try:
        # 初始化拓扑解析器
        topology_parser = TopologyParser()
        print("✅ 拓扑解析器初始化成功")

        # 初始化脚本生成器
        script_generator = ScriptGenerator()
        print("✅ 脚本生成器初始化成功")

        # 测试一下基础功能
        test_result = topology_parser.parse_topology("两个主机连接一个交换机")
        if test_result and "topology_type" in test_result:
            print("✅ 基础功能测试通过")
        else:
            print("⚠️ 基础功能测试异常，但服务将继续启动")

    except Exception as e:
        print(f"❌ 服务初始化失败: {e}")
        raise


@app.on_event("startup")
async def startup_event():
    """应用启动时初始化服务"""
    print("🚀 正在启动Mininet AI Builder后端服务...")
    initialize_services()
    print("✅ 后端服务启动完成，等待请求...")


@app.get("/")
async def root():
    """根路径，返回服务状态"""
    return {
        "message": "Mininet AI Builder API 服务运行中",
        "status": "active",
        "endpoints": {
            "generate": "POST /api/generate"
        }
    }


@app.get("/health")
async def health_check():
    """健康检查端点"""
    if topology_parser and script_generator:
        return {"status": "healthy", "services": "all_ready"}
    else:
        return {"status": "unhealthy", "services": "not_initialized"}


@app.post("/api/generate", response_model=GenerateResponse)
async def generate_network(request: PromptRequest):
    """生成网络拓扑和Mininet脚本的主接口"""
    print(f"📨 收到生成请求: {request.description}")

    # 检查服务是否就绪
    if not topology_parser or not script_generator:
        return GenerateResponse(
            script="# 错误: 后端服务未正确初始化",
            topology={"nodes": [], "links": []},
            status="error",
            message="后端服务未就绪，请检查控制台输出"
        )

    try:
        # 1. 使用你的拓扑解析器解析自然语言
        print("🔍 正在解析拓扑描述...")
        topology_data = topology_parser.parse_topology(request.description)

        # 验证解析结果
        if not topology_data:
            raise ValueError("拓扑解析返回空结果")

        if "topology_type" in topology_data and topology_data["topology_type"] == "error":
            error_msg = topology_data.get("error", "未知解析错误")
            raise ValueError(f"拓扑解析错误: {error_msg}")

        print(f"✅ 拓扑解析成功，类型: {topology_data.get('topology_type', 'unknown')}")

        # 2. 验证拓扑数据完整性
        if "devices" not in topology_data:
            raise ValueError("拓扑数据缺少设备信息")

        # 3. 生成Mininet脚本
        print("🛠️ 正在生成Mininet脚本...")
        mininet_script = script_generator.generate_script(topology_data)

        if not mininet_script or len(mininet_script.strip()) == 0:
            raise ValueError("脚本生成返回空结果")

        print("✅ Mininet脚本生成成功")

        # 4. 转换拓扑数据为前端需要的格式
        frontend_topology = convert_to_frontend_format(topology_data)

        return GenerateResponse(
            script=mininet_script,
            topology=frontend_topology,
            status="success",
            message="脚本生成成功"
        )

    except Exception as e:
        error_msg = f"处理请求时出错: {str(e)}"
        print(f"❌ {error_msg}")

        # 返回详细的错误信息
        error_script = f"""#!/usr/bin/env python
# 脚本生成失败
# 错误信息: {str(e)}

from mininet.net import Mininet
from mininet.cli import CLI
from mininet.log import setLogLevel

def createTopology():
    net = Mininet()
    print("这是一个错误恢复脚本，实际脚本生成失败")
    return net

if __name__ == '__main__':
    setLogLevel('error')
    net = createTopology()
    net.start()
    CLI(net)
    net.stop()
"""

        return GenerateResponse(
            script=error_script,
            topology={"nodes": [], "links": []},
            status="error",
            message=error_msg
        )


def convert_to_frontend_format(topology_data):
    """修复拓扑数据转换，确保主机也被显示"""
    nodes = []
    links = []

    try:
        # 提取所有设备
        for i, device in enumerate(topology_data.get("devices", [])):
            node_id = device.get("name", f"device_{i}")
            node_type = device.get("type", "host")

            # 设置不同的颜色和形状
            color = "#97C2FC"  # 默认蓝色（主机）
            shape = "ellipse"

            if node_type == "switch":
                color = "#FFA500"  # 橙色
                shape = "box"
            elif node_type == "router":
                color = "#32CD32"  # 绿色
                shape = "diamond"
            elif node_type == "controller":
                color = "#9370DB"  # 紫色
                shape = "triangle"

            nodes.append({
                "id": node_id,
                "label": f"{node_id}\n({node_type})",
                "type": node_type,
                "shape": shape,
                "color": color
            })

        # 提取所有连接
        link_set = set()  # 用集合避免重复

        for device in topology_data.get("devices", []):
            device_name = device.get("name")
            connections = device.get("connections", [])

            for connected_device in connections:
                # 创建有序的连接对，确保唯一性
                link_pair = tuple(sorted([device_name, connected_device]))
                link_set.add(link_pair)

        # 转换为前端需要的格式
        for link in link_set:
            links.append({
                "from": link[0],
                "to": link[1],
                "length": 150
            })

        print(f"✅ 拓扑转换: {len(nodes)}节点, {len(links)}链接")

    except Exception as e:
        print(f"⚠️ 拓扑转换错误: {e}")
        return {"nodes": [], "links": []}

    return {"nodes": nodes, "links": links}


if __name__ == "__main__":
    import uvicorn

    print("=" * 50)
    print("Mininet AI Builder 后端服务")
    print("=" * 50)

    # 使用新的生命周期事件方式
    uvicorn.run(
        "main:app",  # 改为字符串格式
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )