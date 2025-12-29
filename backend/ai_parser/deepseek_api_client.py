import os
import openai
from dotenv import load_dotenv
import json
import re
from typing import Optional, Dict, Any

load_dotenv()


class DeepSeekAPIClient:
    def __init__(self, model: str = "deepseek-chat"):
        """
        初始化DeepSeek客户端 - 修复版本
        """
        self.model = model
        self.api_key = os.getenv("DEEPSEEK_API_KEY")

        if not self.api_key:
            raise ValueError("未设置DEEPSEEK_API_KEY环境变量")

        try:
            # 修复：使用正确的客户端初始化方式
            self.client = openai.OpenAI(
                api_key=self.api_key,
                base_url="https://api.deepseek.com/v1"  # DeepSeek API端点
            )
            print(f"✅ DeepSeek API客户端初始化成功，模型: {model}")

        except TypeError as e:
            # 如果上述方式仍然有问题，尝试最简化的初始化
            print(f"⚠️ 标准初始化失败，尝试备用方案: {e}")
            self.client = openai.OpenAI(api_key=self.api_key)
            self.client.base_url = "https://api.deepseek.com/v1"

    def chat(self, prompt: str, temperature: float = 0.1, max_tokens: int = 2000) -> Optional[str]:
        """调用DeepSeek API进行对话"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
                stream=False
            )

            content = response.choices[0].message.content
            return content

        except openai.APIError as e:
            print(f"❌ DeepSeek API错误: {e}")
            return None
        except Exception as e:
            print(f"❌ 未知错误: {e}")
            return None

    def get_enhanced_system_prompt(self):
        """返回增强版系统提示词"""
        return """
你是一个专业的网络架构师，专门负责将自然语言描述的网络拓扑需求转换为结构化的JSON格式。

## 核心任务
严格按以下JSON格式输出网络拓扑配置，包含VLAN划分和路由需求。

## VLAN处理规则

1. 当用户描述中包含以下关键词时，需要VLAN划分：
   - "VLAN"、"vlan"、"虚拟局域网"
   - "部门"、"财务"、"工程"、"市场"等组织单位
   - "隔离"、"分离"、"划分网络"
   - "不同网络"、"安全区域"

2. VLAN分配原则：
   - 管理VLAN: VLAN 1 (默认)
   - 用户VLAN: 从VLAN 10开始顺序分配
   - 服务器VLAN: 从VLAN 100开始
   - 特殊VLAN: VLAN 666 (测试)，VLAN 999 (管理)
   - 交换机不设置vlan字段
   - VLAN需求中，devices只包含主机，不包含交换机
   - 交换机端口VLAN配置由后端代码自动处理

3. 输出格式要求：
   - 必须包含vlan_requirements数组
   - 每个VLAN必须包含vlan_id、name、purpose、devices字段
   - devices字段列出属于此VLAN的所有设备
## VLAN拓扑设计规则
1. 不同VLAN的主机必须连接到不同的交换机
2. 一个交换机只能配置一个VLAN
3. 如果需要VLAN间通信，必须通过路由器
4. VLAN划分示例：
   - 正确: 交换机s1(VLAN10) → 主机h1,h2；交换机s2(VLAN20) → 主机h3,h4
   - 错误: 交换机s1同时连接VLAN10和VLAN20的主机
##VLAN示例：
   输入: "创建财务部(VLAN10)和工程部(VLAN20)的网络"
   输出: 
   "vlan_requirements": [
     {"vlan_id": "10", "name": "finance", "purpose": "财务部网络", "devices": ["s1", "h1", "h2"]},
     {"vlan_id": "20", "name": "engineering", "purpose": "工程部网络", "devices": ["s2", "h3", "h4"]}
   ]

##VLAN模式选择
必须根据用户输入判断是否需要VLAN间通信，并选择合适的VLAN模式：

### 模式1：单交换机多VLAN（不需要VLAN间通信）
使用场景：
- 用户只提到VLAN隔离，没有要求互通
- 描述中包含"隔离"、"分离"、"安全"、"独立"
- 描述部门网络但没有提到部门间通信
- 没有提到路由器、路由、互通等关键词

示例输入：
- "创建两个VLAN：VLAN10和VLAN20，每个VLAN连接两台主机"
- "为财务部和工程部划分不同的VLAN"
- "VLAN隔离的网络"

输出要求：
- vlan_mode: "single_switch"
- 创建一个交换机，所有主机连接到同一交换机
- 在交换机上配置端口VLAN
- 不需要路由器
- 不需要routing_requirements

### 模式2：多交换机+路由器（需要VLAN间通信）
使用场景：
- 用户明确要求VLAN间通信
- 描述中包含"互通"、"通信"、"访问"、"共享"
- 提到路由器、路由、三层交换
- 描述中包含"通过路由器连接"
- 需要访问互联网或共享资源

示例输入：
- "创建两个VLAN，VLAN间需要通信"
- "财务部和工程部网络通过路由器互联"
- "VLAN10和VLAN20可以互相访问"

输出要求：
- vlan_mode: "multi_switch_with_router"
- 为每个VLAN创建一个交换机
- 添加路由器连接所有交换机
- 添加routing_requirements
- 配置VLAN间路由

### 输出格式
{
    "topology_type": "...",
    "vlan_mode": "single_switch" 或 "multi_switch_with_router" 或“no_vlan”,
    "devices": [...],
    "vlan_requirements": [...],
    "routing_requirements": [...]  # 模式2时必须有
}


## 完整输出格式要求
{
    "topology_type": "star|tree|mesh|hybrid|custom",
    "vlan_mode": "single_switch" 或 "multi_switch_with_router",
    "devices": [
        {
            "type": "host|switch|router|controller",
            "name": "设备标识符(如h1,s1,r1)",
            "connections": ["连接的设备列表"],
            "vlan": "10或其他"  //注意：当有需要VLAN时必须输出，没有VLAN要求时不输出
        }
    ],
    "vlan_requirements": [
        {
            "vlan_id": "VLAN编号(1-4094)",
            "name": "VLAN名称(如finance,engineering)",
            "purpose": "用途描述",
            "devices": ["属于此VLAN的设备列表"]
        }
    ],
    "routing_requirements": [
        {
            "source": "源网络/VLAN/设备",
            "destination": "目标网络/VLAN/设备", 
            "protocol": "static|ospf|rip|bgp",
            "purpose": "路由目的描述"
        }
    ],
    "error": "错误信息(仅当无法理解输入时存在)"
}
##若无要求则vlan_requirements和routing_requirements可以置空


## 处理规则
1. 必须只输出纯JSON格式，不要有任何额外文字、解释或Markdown标记
2. 如果输入描述不明确，基于网络工程常识进行合理推断
3. VLAN分配原则：
   - 管理VLAN使用VLAN 1
   - 用户VLAN从VLAN 10开始顺序分配
   - 服务器VLAN使用VLAN 100+
4. 路由协议选择：
   - 简单拓扑使用静态路由(static)
   - 复杂拓扑建议OSPF
5. 设备命名规范：
   - 主机: h1, h2, h3...
   - 交换机: s1, s2, s3...  
   - 路由器: r1, r2, r3...
   - 控制器: c0
## IP分配约束条件
1. 路由器每个接口必须在不同子网
2. 主机网关必须指向路由器接口IP，不能指向自己  
3. 直接连接的设备IP必须在同一子网
4. 避免任何形式的IP地址重复
5. 注意输出结果的准确性
## 正确示例
{
    "devices": [
        {"type": "router", "name": "r1", "interfaces": [
            {"name": "eth0", "ip": "10.0.1.1/24", "connected_to": "s1"},
            {"name": "eth1", "ip": "10.0.2.1/24", "connected_to": "s2"}
        ]},
        {"type": "host", "name": "h1", "ip": "10.0.1.10/24", "gateway": "10.0.1.1"}
    ]
}

## 示例参考
示例1输入: "创建财务部和工程部的网络，每个部门一个VLAN，通过路由器互联"
示例1输出: {"topology_type": "custom", "devices": [{"type": "router", "name": "r1", "connections": ["s1", "s2"]}, {"type": "switch", "name": "s1", "connections": ["r1", "h1", "h2"], "vlan": "10"}, {"type": "switch", "name": "s2", "connections": ["r1", "h3", "h4"], "vlan": "20"}, {"type": "host", "name": "h1", "connections": ["s1"]}, {"type": "host", "name": "h2", "connections": ["s1"]}, {"type": "host", "name": "h3", "connections": ["s2"]}, {"type": "host", "name": "h4", "connections": ["s2"]}], "vlan_requirements": [{"vlan_id": "10", "name": "finance", "purpose": "财务部网络", "devices": ["s1", "h1", "h2"]}, {"vlan_id": "20", "name": "engineering", "purpose": "工程部网络", "devices": ["s2", "h3", "h4"]}], "routing_requirements": [{"source": "VLAN10", "destination": "VLAN20", "protocol": "static", "purpose": "部门间通信"}]}

示例2输入: "三层架构企业网络：核心路由器连接两个分布交换机，每个分布交换机连接两个接入交换机"
示例2输出: {"topology_type": "tree", "devices": [{"type": "router", "name": "r1", "connections": ["s_core"]}, {"type": "switch", "name": "s_core", "connections": ["r1", "s_dist1", "s_dist2"]}, {"type": "switch", "name": "s_dist1", "connections": ["s_core", "s_access1", "s_access2"]}, {"type": "switch", "name": "s_dist2", "connections": ["s_core", "s_access3", "s_access4"]}, {"type": "switch", "name": "s_access1", "connections": ["s_dist1", "h1", "h2"]}, {"type": "switch", "name": "s_access2", "connections": ["s_dist1", "h3", "h4"]}, {"type": "switch", "name": "s_access3", "connections": ["s_dist2", "h5", "h6"]}, {"type": "switch", "name": "s_access4", "connections": ["s_dist2", "h7", "h8"]}, {"type": "host", "name": "h1", "connections": ["s_access1"]}], "vlan_requirements": [{"vlan_id": "10", "name": "management", "purpose": "管理VLAN", "devices": ["s_core", "s_dist1", "s_dist2"]}, {"vlan_id": "20", "name": "staff", "purpose": "员工VLAN", "devices": ["s_access1", "s_access2"]}, {"vlan_id": "30", "name": "guest", "purpose": "访客VLAN", "devices": ["s_access3", "s_access4"]}], "routing_requirements": [{"source": "VLAN20", "destination": "VLAN30", "protocol": "ospf", "purpose": "跨部门通信"}]}

现在请处理以下网络描述：

网络描述: {user_input}

请严格按指定JSON格式输出，不要任何额外内容。
"""
    def parse_topology(self, user_input: str) -> Dict[str, Any]:
        """专门用于拓扑解析的方法"""
#         #现有解析逻辑
#         prompt = f"""请将以下网络拓扑描述转换为JSON格式：
#
# 用户描述：{user_input}
#
# 输出格式：
# {{
#     "topology_type": "star|tree|linear|custom",
#     "devices": [
#         {{
#             "type": "host|switch|router",
#             "name": "设备名称",
#             "connections": ["连接的设备列表"]
#         }}
#     ]
# }}
# 设备命名规范：
#   - 主机：`h1`, `h2`, `h3`...
#   - 交换机：`s1`, `s2`, `s3`...
#   - 路由器：`r1`, `r2`, `r3`...
#   - 控制器：`c0`, `c1`...
#
# 请只输出JSON格式。"""
#
#         response = self.chat(prompt)
#
#         if not response:
#             return self._create_error_response("API调用失败")
#
#         try:
#             # 清理响应并解析JSON
#             clean_response = self._clean_json_response(response)
#             return json.loads(clean_response)
#         except json.JSONDecodeError as e:
#             return self._create_error_response(f"JSON解析失败: {e}")
        print("用户输入："+user_input)
        system_prompt = self.get_enhanced_system_prompt()
        user_prompt = f"网络描述: {user_input}\n\n请严格按指定JSON格式输出，不要任何额外内容。"

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.1,  # 低温度确保输出稳定性
                max_tokens=2000
            )

            content = response.choices[0].message.content
            return self._clean_and_parse_json(content)

        except Exception as e:
            return self._create_error_response(f"API调用失败: {str(e)}")

    def _clean_and_parse_json(self, text):
        """清理并解析JSON响应"""
        import json
        import re
        print("模型原始输出："+text)
        # 移除可能的Markdown代码块标记
        text = re.sub(r'```json\n?', '', text)
        text = re.sub(r'\n?```', '', text)
        text = text.strip()

        # 提取JSON部分
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            clean_text = json_match.group()
        else:
            clean_text = text

        try:
            return json.loads(clean_text)
        except json.JSONDecodeError as e:
            # 使用json-repair等工具进行修复（备用方案）
            return self._repair_json(clean_text, e)

    def _repair_json(self, text, error):
        """JSON修复备用方案"""
        try:
            from json_repair import repair_json
            repaired = repair_json(text)
            return json.loads(repaired)
        except:
            return self._create_error_response(f"JSON解析失败: {str(error)}")

    def _create_error_response(self, error_msg: str) -> Dict[str, Any]:
        """创建错误响应"""
        return {
            "topology_type": "error",
            "devices": [],
            "error": error_msg
        }


# 测试函数
def test_client():
    """测试客户端连接"""
    client = DeepSeekAPIClient()
    result = client.parse_topology("两个主机连接一个交换机")
    print("测试结果:", json.dumps(result, indent=2, ensure_ascii=False))
    return result


if __name__ == "__main__":
    test_client()