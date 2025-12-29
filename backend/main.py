from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import json
import sys
import os
from contextlib import asynccontextmanager
from datetime import datetime
from dotenv import load_dotenv
from network_planner.vlan_manager import VLANManager
from network_planner.routing_generator import RoutingGenerator
# 加载环境变量
load_dotenv()

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 全局服务实例
topology_parser = None
script_generator = None
ip_planner = None


def initialize_services():
    """初始化AI解析和脚本生成服务"""
    global topology_parser, script_generator, ip_planner

    try:
        from ai_parser.topology_parser import TopologyParser
        from script_generator import ScriptGenerator
        from network_planner.ip_planner import IPPlanner

        # 根据配置选择使用API还是本地模型
        use_api = os.getenv("USE_DEEPSEEK_API", "true").lower() == "true"
        model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

        # 初始化服务
        topology_parser = TopologyParser(use_api=use_api, model=model)
        script_generator = ScriptGenerator()
        ip_planner = IPPlanner()

        mode = "DeepSeek API" if use_api else "本地Ollama"
        print(f"✅ 服务初始化成功，模式: {mode}, 模型: {model}")
        return True

    except Exception as e:
        print(f"❌ 服务初始化失败: {e}")
        import traceback
        traceback.print_exc()
        return False


@asynccontextmanager
async def lifespan(app: FastAPI):
    """新的生命周期管理器 - 替换过时的on_event方法"""
    # 启动时初始化服务
    print("🚀 正在启动Mininet AI Builder后端服务...")
    if initialize_services():
        print("✅ 后端服务启动完成，等待请求...")
    else:
        print("❌ 服务启动失败，某些功能可能不可用")

    yield  # 应用运行期间

    # 关闭时清理资源
    print("👋 正在停止后端服务...")
    # 可以在这里添加资源清理代码


# 创建FastAPI应用实例
app = FastAPI(
    title="Mininet AI Builder API",
    version="1.0.0",
    lifespan=lifespan  # 使用新的生命周期管理器
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 数据模型
class PromptRequest(BaseModel):
    description: str


class GenerateResponse(BaseModel):
    script: str
    topology: dict
    status: str
    message: str = ""


# API端点
@app.get("/")
async def root():
    """根端点"""
    return {
        "message": "Mininet AI Builder API 服务运行中",
        "status": "active",
        "timestamp": datetime.now().isoformat(),
        "endpoints": {
            "generate": "POST /api/generate",
            "health": "GET /health",
            "docs": "GET /docs"
        }
    }


@app.get("/health")
async def health_check():
    """健康检查端点"""
    services_status = {
        "topology_parser": topology_parser is not None,
        "script_generator": script_generator is not None,
        "ip_planner": ip_planner is not None,
        "overall": all([topology_parser, script_generator, ip_planner])
    }

    return {
        "status": "healthy" if services_status["overall"] else "degraded",
        "services": services_status,
        "timestamp": datetime.now().isoformat()
    }


@app.post("/api/generate", response_model=GenerateResponse)
async def generate_network(request: PromptRequest):
    """生成网络拓扑的主接口"""

    # 检查服务是否就绪
    if not topology_parser:
        return GenerateResponse(
            script="# 错误: 拓扑解析器未初始化",
            topology={"nodes": [], "links": []},
            status="error",
            message="拓扑解析服务未就绪"
        )

    if not script_generator:
        return GenerateResponse(
            script="# 错误: 脚本生成器未初始化",
            topology={"nodes": [], "links": []},
            status="error",
            message="脚本生成服务未就绪"
        )

    try:
        # 1. 解析拓扑
        topology_data = topology_parser.parse_topology(request.description)

        if not topology_data or topology_data.get("topology_type") == "error":
            error_msg = topology_data.get("error", "解析失败") if topology_data else "无响应"
            return GenerateResponse(
                script=f"# 拓扑解析错误: {error_msg}",
                topology={"nodes": [], "links": []},
                status="error",
                message=f"拓扑解析失败: {error_msg}"
            )
        # 2. 检查VLAN模式
        vlan_mode = topology_data.get("vlan_mode", "unknown")
        if vlan_mode == "single_switch":
            print("🔧 VLAN模式: 单交换机多VLAN (隔离)")
        elif vlan_mode == "multi_switch_with_router":
            print("🔧 VLAN模式: 多交换机+路由器 (互通)")
        else:
            print("🔧 VLAN模式: 无VLAN")

        # 2. IP规划（如果可用）
        if ip_planner:
            topology_data = ip_planner.assign_ips(topology_data)

        # print("🏷️  正在生成VLAN配置...")
        # try:
        #     vlan_manager = VLANManager()
        #     vlan_configs = vlan_manager.generate_vlan_configs(topology_data)
        #
        #     if vlan_configs:
        #         topology_data["generated_vlans"] = vlan_configs
        #         vlan_summary = vlan_manager.get_vlan_summary()
        #         topology_data["vlan_summary"] = vlan_summary
        #
        #         print(f"✅ 生成 {len(vlan_configs)} 个VLAN配置")
        # except Exception as e:
        #     print(f"⚠️  VLAN生成失败: {e}")
        #     topology_data["generated_vlans"] = []
        #选择模板
        if vlan_mode in ["single_switch", "multi_switch_with_router"]:
                # 使用VLAN模板
            template_name = "mininet_template_vlan.j2"
        else:
            # 使用普通模板
            template_name = "mininet_template.j2"
        # # 3. 生成脚本
        # mininet_script = script_generator.generate_script(topology_data)
            # 5. 生成脚本
        mininet_script = script_generator.generate_script(
            topology_data,
            emplate_name=template_name
        )

        # 4. 转换为前端格式
        frontend_topology = convert_to_frontend_format(topology_data)

        return GenerateResponse(
            script=mininet_script,
            topology=frontend_topology,
            status="success",
            message="脚本生成成功"
        )

    except Exception as e:
        error_msg = f"处理请求时出错: {str(e)}"
        return GenerateResponse(
            script=f"# 错误: {error_msg}",
            topology={"nodes": [], "links": []},
            status="error",
            message=error_msg
        )


def convert_to_frontend_format(topology_data):
    """转换拓扑数据为前端需要的格式"""
    # 您的现有转换逻辑
    nodes = []
    links = []

    try:
        for device in topology_data.get("devices", []):
            nodes.append({
                "id": device.get("name", ""),
                "type": device.get("type", "host"),
                "label": f"{device.get('name', '')} ({device.get('type', '')})"
            })

            for conn in device.get("connections", []):
                link_exists = any(
                    (link["from"] == device["name"] and link["to"] == conn) or
                    (link["from"] == conn and link["to"] == device["name"])
                    for link in links
                )
                if not link_exists:
                    links.append({"from": device["name"], "to": conn})

    except Exception as e:
        print(f"拓扑转换错误: {e}")

    return {"nodes": nodes, "links": links}


if __name__ == "__main__":
    print("=" * 50)
    print("Mininet AI Builder 后端服务")
    print("=" * 50)

    uvicorn.run(
        "main:app",  # 使用字符串格式："文件名:应用实例名"
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )