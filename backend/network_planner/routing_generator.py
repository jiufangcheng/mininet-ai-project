"""
静态路由自动生成模块
基于AI解析的拓扑和路由需求，生成具体的路由配置
"""

import ipaddress
import re
from typing import List, Dict, Any, Optional, Set, Tuple


class RoutingGenerator:
    def __init__(self):
        self.routes = []
        self.device_ip_map = {}
        self.device_subnet_map = {}

    def generate_routes(self, topology_data: Dict) -> List[Dict]:
        """
        生成静态路由配置

        Args:
            topology_data: 包含IP规划后的拓扑数据

        Returns:
            路由配置列表
        """
        print("🛣️  开始生成静态路由配置...")

        # 重置状态
        self.routes = []
        self.device_ip_map = {}
        self.device_subnet_map = {}

        # 1. 构建设备IP和子网映射
        self._build_ip_mappings(topology_data)

        # 2. 如果有AI提供的路由需求，优先处理
        if "routing_requirements" in topology_data:
            self._process_ai_routing_requirements(topology_data)

        # 3. 自动生成必要的直连和默认路由
        self._generate_necessary_routes(topology_data)

        # 4. 验证路由配置
        self._validate_routes()

        print(f"✅ 生成 {len(self.routes)} 条路由配置")
        return self.routes

    # 在 routing_generator.py 的 _build_ip_mappings 方法中更新
    def _build_ip_mappings(self, topology_data: Dict):
        """构建设备IP映射 - 更新版"""
        devices = topology_data.get("devices", [])

        for device in devices:
            device_name = device.get("name", "")

            # 处理子网映射
            if device_name not in self.device_subnet_map:
                self.device_subnet_map[device_name] = []

            # 添加子网
            if "subnet" in device:
                subnet = device["subnet"]
                if isinstance(subnet, str) and subnet not in self.device_subnet_map[device_name]:
                    self.device_subnet_map[device_name].append(subnet)

            if "subnets" in device:
                subnets = device["subnets"]
                if isinstance(subnets, list):
                    for subnet in subnets:
                        if subnet not in self.device_subnet_map[device_name]:
                            self.device_subnet_map[device_name].append(subnet)
                elif isinstance(subnets, str) and subnets not in self.device_subnet_map[device_name]:
                    self.device_subnet_map[device_name].append(subnets)

            # 处理IP映射
            if "ip" in device:
                self.device_ip_map[device_name] = device["ip"]

            if "management_ip" in device:
                self.device_ip_map[device_name] = device["management_ip"]

            # 处理路由器接口IP
            if "interfaces" in device:
                for interface in device.get("interfaces", []):
                    intf_name = interface.get("name", "")
                    intf_ip = interface.get("ip", "")
                    if intf_ip:
                        # 记录接口映射
                        map_key = f"{device_name}_{intf_name}"
                        self.device_ip_map[map_key] = intf_ip

                        # 记录对端设备
                        connected_to = interface.get("connected_to", "")
                        if connected_to:
                            # 在子网映射中添加关联
                            subnet = interface.get("subnet", "")
                            if subnet and device_name not in self.device_subnet_map:
                                self.device_subnet_map[device_name] = []
                            if subnet and subnet not in self.device_subnet_map[device_name]:
                                self.device_subnet_map[device_name].append(subnet)
    def _process_ai_routing_requirements(self, topology_data: Dict):
        """处理AI提供的路由需求"""
        routing_requirements = topology_data.get("routing_requirements", [])
        devices = topology_data.get("devices", [])

        for req in routing_requirements:
            source = req.get("source", "")
            destination = req.get("destination", "")
            protocol = req.get("protocol", "static")
            purpose = req.get("purpose", "")

            print(f"  🔄 处理路由需求: {source} -> {destination} ({protocol})")

            # 根据协议类型生成路由
            if protocol == "static":
                self._generate_static_route(source, destination, purpose, devices)
            # 可以扩展支持其他协议
            elif protocol in ["ospf", "rip", "bgp"]:
                print(f"  ⚠️  暂不支持 {protocol} 路由协议，将使用静态路由替代")
                self._generate_static_route(source, destination, purpose, devices)
            else:
                print(f"  ⚠️  未知路由协议: {protocol}，跳过")

    def _generate_static_route(self, source: str, destination: str, purpose: str, devices: List[Dict]):
        """生成静态路由"""
        # 解析源和目标
        src_info = self._parse_network_source(source, devices)
        dst_info = self._parse_network_destination(destination, devices)

        if not src_info or not dst_info:
            print(f"  ⚠️  无法解析路由: {source} -> {destination}")
            return

        # 生成路由命令
        route_cmds = self._create_route_commands(src_info, dst_info)

        for device_name, route_cmd in route_cmds:
            route_config = {
                "device": device_name,
                "command": route_cmd,
                "description": f"{source} -> {destination}",
                "purpose": purpose,
                "type": "static"
            }
            self.routes.append(route_config)
            print(f"  ✅ 为设备 {device_name} 生成路由: {route_cmd}")

    def _parse_network_source(self, source: str, devices: List[Dict]) -> Optional[Dict]:
        """解析源网络信息"""
        # 尝试匹配不同的源格式
        patterns = [
            (r'^VLAN(\d+)$', self._parse_vlan_source),  # VLAN10
            (r'^(\d+\.\d+\.\d+\.\d+/\d+)$', self._parse_subnet_source),  # 10.0.1.0/24
            (r'^(h\d+|s\d+|r\d+|c\d+)$', self._parse_device_source),  # 设备名
        ]

        for pattern, parser in patterns:
            match = re.match(pattern, source)
            if match:
                return parser(match, devices)

        # 默认处理
        return {"type": "unknown", "value": source}

    def _parse_vlan_source(self, match, devices: List[Dict]) -> Dict:
        """解析VLAN源"""
        vlan_id = match.group(1)

        # 查找属于这个VLAN的设备
        vlan_devices = []
        for device in devices:
            if device.get("vlan") == vlan_id:
                vlan_devices.append(device.get("name"))

        return {
            "type": "vlan",
            "vlan_id": vlan_id,
            "devices": vlan_devices
        }

    def _parse_subnet_source(self, match, devices: List[Dict]) -> Dict:
        """解析子网源"""
        subnet = match.group(1)

        # 查找属于这个子网的设备
        subnet_devices = []
        for device in devices:
            if device.get("subnet") == subnet:
                subnet_devices.append(device.get("name"))
            elif "subnets" in device and subnet in device.get("subnets", []):
                subnet_devices.append(device.get("name"))

        return {
            "type": "subnet",
            "subnet": subnet,
            "devices": subnet_devices
        }

    def _parse_device_source(self, match, devices: List[Dict]) -> Dict:
        """解析设备源"""
        device_name = match.group(1)

        # 查找设备
        device = next((d for d in devices if d.get("name") == device_name), None)

        if device:
            return {
                "type": "device",
                "device": device_name,
                "subnet": device.get("subnet"),
                "ip": device.get("ip") or device.get("management_ip")
            }

        return {"type": "device", "device": device_name}

    def _parse_network_destination(self, destination: str, devices: List[Dict]) -> Optional[Dict]:
        """解析目标网络信息"""
        # 与源解析类似
        return self._parse_network_source(destination, devices)

    def _create_route_commands(self, src_info: Dict, dst_info: Dict) -> List[Tuple[str, str]]:
        """创建具体的路由命令"""
        commands = []

        # 根据源和目标类型生成不同的路由命令
        src_type = src_info.get("type")
        dst_type = dst_info.get("type")

        if src_type == "device" and dst_type == "subnet":
            # 设备到子网的路由
            device_name = src_info.get("device")
            dst_subnet = dst_info.get("subnet")

            if device_name and dst_subnet:
                # 需要找到下一跳
                next_hop = self._find_next_hop(device_name, dst_subnet)
                if next_hop:
                    cmd = f"ip route add {dst_subnet} via {next_hop}"
                    commands.append((device_name, cmd))

        elif src_type == "subnet" and dst_type == "subnet":
            # 子网到子网的路由（需要找到连接两个子网的路由器）
            src_subnet = src_info.get("subnet")
            dst_subnet = dst_info.get("subnet")

            if src_subnet and dst_subnet:
                routers = self._find_routers_between_subnets(src_subnet, dst_subnet)
                for router_name, next_hop in routers:
                    cmd = f"ip route add {dst_subnet} via {next_hop}"
                    commands.append((router_name, cmd))

        elif src_type == "vlan" and dst_type == "vlan":
            # VLAN到VLAN的路由
            src_vlan = src_info.get("vlan_id")
            dst_vlan = dst_info.get("vlan_id")

            if src_vlan and dst_vlan:
                # 查找三层交换机或路由器
                layer3_devices = self._find_layer3_devices_for_vlans(src_vlan, dst_vlan)
                for device_name, dst_subnet, next_hop in layer3_devices:
                    cmd = f"ip route add {dst_subnet} via {next_hop}"
                    commands.append((device_name, cmd))

        return commands

    def _find_next_hop(self, device_name: str, dst_subnet: str) -> Optional[str]:
        """查找下一跳地址"""
        # 简化的下一跳查找逻辑
        # 在实际网络中，这需要复杂的路由计算

        # 如果目标子网是直连的，返回None（直连路由自动存在）
        if device_name in self.device_subnet_map:
            device_subnets = self.device_subnet_map[device_name]
            if isinstance(device_subnets, list):
                if dst_subnet in device_subnets:
                    return None
            elif device_subnets == dst_subnet:
                return None

        # 默认下一跳：如果是路由器，使用第一个接口的网关
        if device_name.startswith("r"):
            # 查找路由器的默认网关
            for name, ip in self.device_ip_map.items():
                if name.startswith(device_name) and "_eth" in name:
                    # 返回接口IP
                    return ip.split("/")[0]

        # 默认网关
        return "10.0.0.254"

    def _find_routers_between_subnets(self, src_subnet: str, dst_subnet: str) -> List[Tuple[str, str]]:
        """查找连接两个子网的路由器"""
        routers = []

        # 查找连接源子网的路由器
        src_routers = []
        for device_name, subnets in self.device_subnet_map.items():
            if device_name.startswith("r"):  # 路由器
                device_subnets = [subnets] if isinstance(subnets, str) else subnets
                if src_subnet in device_subnets:
                    src_routers.append(device_name)

        # 查找连接目标子网的路由器
        dst_routers = []
        for device_name, subnets in self.device_subnet_map.items():
            if device_name.startswith("r"):  # 路由器
                device_subnets = [subnets] if isinstance(subnets, str) else subnets
                if dst_subnet in device_subnets:
                    dst_routers.append(device_name)

        # 如果同一个路由器连接两个子网，不需要额外路由
        common_routers = set(src_routers) & set(dst_routers)
        if common_routers:
            return []

        # 否则，为源路由器添加目标子网路由
        for src_router in src_routers:
            # 简单假设下一跳是第一个目标路由器
            if dst_routers:
                next_hop = self._get_router_interface_ip(dst_routers[0])
                if next_hop:
                    routers.append((src_router, next_hop))

        return routers

    def _find_layer3_devices_for_vlans(self, src_vlan: str, dst_vlan: str) -> List[Tuple[str, str, str]]:
        """查找连接VLAN的三层设备"""
        devices = []

        # 这里简化处理，实际需要查询拓扑数据
        # 假设所有路由器都能处理VLAN间路由
        for device_name in self.device_ip_map:
            if device_name.startswith("r"):  # 路由器
                # 为路由器添加目标VLAN的路由
                dst_subnet = f"10.0.{dst_vlan}.0/24"  # 简化映射
                next_hop = self._get_router_gateway(device_name)
                if next_hop:
                    devices.append((device_name, dst_subnet, next_hop))

        return devices

    def _get_router_interface_ip(self, router_name: str) -> Optional[str]:
        """获取路由器接口IP"""
        for name, ip in self.device_ip_map.items():
            if name.startswith(router_name) and "_eth" in name:
                return ip.split("/")[0]
        return None

    def _get_router_gateway(self, router_name: str) -> Optional[str]:
        """获取路由器网关IP"""
        # 默认网关
        return "10.0.0.254"

    def _generate_necessary_routes(self, topology_data: Dict):
        """自动生成必要的直连和默认路由"""
        devices = topology_data.get("devices", [])

        # 1. 为所有路由器生成默认路由
        routers = [d for d in devices if d.get("type") == "router"]
        for router in routers:
            router_name = router.get("name")
            if router_name:
                # 添加默认路由
                default_route = {
                    "device": router_name,
                    "command": "ip route add default via 10.0.0.254",
                    "description": "默认路由",
                    "purpose": "访问外部网络",
                    "type": "default"
                }
                self.routes.append(default_route)
                print(f"  ✅ 为路由器 {router_name} 添加默认路由")

        # 2. 为主机生成默认路由
        hosts = [d for d in devices if d.get("type") == "host"]
        for host in hosts:
            host_name = host.get("name")
            gateway = host.get("gateway")

            if host_name and gateway:
                route_cmd = f"ip route add default via {gateway}"
                host_route = {
                    "device": host_name,
                    "command": route_cmd,
                    "description": "主机默认路由",
                    "purpose": "访问其他网络",
                    "type": "default"
                }
                self.routes.append(host_route)
                print(f"  ✅ 为主机 {host_name} 添加默认路由: 网关 {gateway}")

    def _validate_routes(self):
        """验证路由配置"""
        print("🔍 验证路由配置...")

        # 检查重复路由
        route_set = set()
        duplicates = []

        for route in self.routes:
            route_key = f"{route['device']}:{route['command']}"
            if route_key in route_set:
                duplicates.append(route_key)
            else:
                route_set.add(route_key)

        if duplicates:
            print(f"  ⚠️  发现 {len(duplicates)} 条重复路由")

        # 检查无效设备
        valid_devices = set(self.device_ip_map.keys())
        invalid_routes = []

        for route in self.routes:
            device = route["device"]
            if device not in valid_devices and not device.startswith("r") and not device.startswith("h"):
                invalid_routes.append(route)

        if invalid_routes:
            print(f"  ⚠️  发现 {len(invalid_routes)} 条无效设备路由")

        print(f"  ✅ 路由验证完成，有效路由: {len(self.routes) - len(invalid_routes)} 条")

    def get_routing_summary(self) -> Dict:
        """获取路由摘要"""
        summary = {
            "total_routes": len(self.routes),
            "route_types": {},
            "devices_with_routes": set()
        }

        for route in self.routes:
            route_type = route.get("type", "unknown")
            summary["route_types"][route_type] = summary["route_types"].get(route_type, 0) + 1
            summary["devices_with_routes"].add(route["device"])

        summary["devices_with_routes"] = list(summary["devices_with_routes"])

        return summary


# 测试函数
def test_routing_generator():
    """测试路由生成器"""
    print("🧪 测试路由生成器...")

    # 测试拓扑数据（包含IP规划后的数据）
    test_topology = {
        "topology_type": "custom",
        "devices": [
            {
                "type": "router",
                "name": "r1",
                "connections": ["s1", "s2"],
                "subnet": "10.0.100.0/24",
                "interfaces": [
                    {"name": "eth0", "ip": "10.0.100.1/24", "connected_to": "s1"},
                    {"name": "eth1", "ip": "10.0.100.2/24", "connected_to": "s2"}
                ]
            },
            {
                "type": "switch",
                "name": "s1",
                "connections": ["r1", "h1", "h2"],
                "management_ip": "10.0.1.10/24",
                "gateway": "10.0.1.1",
                "subnets": ["10.0.1.0/24"]
            },
            {
                "type": "switch",
                "name": "s2",
                "connections": ["r1", "h3", "h4"],
                "management_ip": "10.0.2.10/24",
                "gateway": "10.0.2.1",
                "subnets": ["10.0.2.0/24"]
            },
            {
                "type": "host",
                "name": "h1",
                "connections": ["s1"],
                "ip": "10.0.1.2/24",
                "gateway": "10.0.1.1",
                "subnet": "10.0.1.0/24"
            },
            {
                "type": "host",
                "name": "h2",
                "connections": ["s1"],
                "ip": "10.0.1.3/24",
                "gateway": "10.0.1.1",
                "subnet": "10.0.1.0/24"
            },
            {
                "type": "host",
                "name": "h3",
                "connections": ["s2"],
                "ip": "10.0.2.2/24",
                "gateway": "10.0.2.1",
                "subnet": "10.0.2.0/24"
            },
            {
                "type": "host",
                "name": "h4",
                "connections": ["s2"],
                "ip": "10.0.2.3/24",
                "gateway": "10.0.2.1",
                "subnet": "10.0.2.0/24"
            }
        ],
        "routing_requirements": [
            {
                "source": "VLAN10",
                "destination": "VLAN20",
                "protocol": "static",
                "purpose": "部门间通信"
            }
        ],
        "vlan_requirements": [
            {
                "vlan_id": "10",
                "name": "finance",
                "purpose": "财务部",
                "devices": ["s1", "h1", "h2"]
            },
            {
                "vlan_id": "20",
                "name": "engineering",
                "purpose": "工程部",
                "devices": ["s2", "h3", "h4"]
            }
        ]
    }

    generator = RoutingGenerator()
    routes = generator.generate_routes(test_topology)

    print("\n📊 生成的路由配置:")
    for i, route in enumerate(routes, 1):
        print(f"{i}. 设备: {route['device']}")
        print(f"   命令: {route['command']}")
        print(f"   描述: {route['description']}")
        print(f"   类型: {route['type']}")
        print()

    summary = generator.get_routing_summary()
    print(f"路由摘要:")
    print(f"  总路由数: {summary['total_routes']}")
    print(f"  路由类型: {summary['route_types']}")
    print(f"  有路由的设备: {', '.join(summary['devices_with_routes'])}")

    return routes


if __name__ == "__main__":
    test_routing_generator()