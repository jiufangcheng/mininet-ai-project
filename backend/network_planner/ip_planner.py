"""
IP自动规划模块
负责为网络拓扑中的设备自动分配IP地址
"""

import ipaddress
import re
from typing import List, Dict, Any, Optional


class IPPlanner:
    def __init__(self, base_network: str = "10.0.0.0/16"):
        """
        初始化IP规划器

        Args:
            base_network: 基础网络地址，默认使用10.0.0.0/16
        """
        self.base_network = ipaddress.IPv4Network(base_network)
        self.used_subnets = set()  # 记录已使用的子网
        self.device_ip_map = {}  # 设备IP映射表
        self.subnet_counter = 0  # 子网计数器

        # 预定义子网规划
        self.subnet_plan = {
            "infrastructure": "10.0.0.0/24",  # 基础设施网络
            "management": "10.0.1.0/24",  # 管理网络
            "user": "10.0.2.0/24",  # 用户网络起点
        }

        # 设备类型到子网掩码的映射
        self.device_subnet_mask = {
            "host": 24,  # 主机使用/24网络
            "switch": 24,  # 交换机管理网络
            "router": 30,  # 路由器接口使用/30
            "controller": 24  # 控制器管理网络
        }

    def assign_ips(self, topology_data: Dict) -> Dict:
        """
        为拓扑中的所有设备分配IP地址

        Args:
            topology_data: 拓扑数据，包含devices列表

        Returns:
            增强后的拓扑数据，包含IP地址信息
        """
        if not topology_data or "devices" not in topology_data:
            return topology_data

        print("🔧 开始IP地址规划...")

        # 重置规划器状态
        self.used_subnets.clear()
        self.device_ip_map.clear()
        self.subnet_counter = 0

        # 按设备类型分组
        routers = []
        switches = []
        hosts = []
        controllers = []

        for device in topology_data["devices"]:
            device_type = device.get("type", "host")
            if device_type == "router":
                routers.append(device)
            elif device_type == "switch":
                switches.append(device)
            elif device_type == "controller":
                controllers.append(device)
            elif device_type == "host":
                hosts.append(device)

        # 1. 为控制器分配管理IP
        for i, controller in enumerate(controllers):
            controller_ip = f"10.0.0.{i + 10}/24"
            controller["ip"] = controller_ip
            controller["gateway"] = "10.0.0.1"
            controller["subnet"] = "10.0.0.0/24"
            self.device_ip_map[controller["name"]] = controller_ip
            print(f"  ✅ 控制器 {controller['name']} 分配IP: {controller_ip}")

        # 2. 为交换机分配管理IP
        for i, switch in enumerate(switches):
            switch_ip = f"10.0.1.{i + 10}/24"
            switch["management_ip"] = switch_ip
            switch["gateway"] = "10.0.1.1"
            switch["subnet"] = "10.0.1.0/24"
            self.device_ip_map[switch["name"]] = switch_ip
            print(f"  ✅ 交换机 {switch['name']} 管理IP: {switch_ip}")

            # 为交换机连接的设备分配子网
            self._assign_subnet_for_switch(switch, topology_data)

        # 3. 为主机分配IP地址
        host_subnet_base = 2  # 从10.0.2.0/24开始
        host_counter = 1

        for i, host in enumerate(hosts):
            # 确定主机属于哪个交换机
            switch = self._find_connected_switch(host, switches, topology_data)

            if switch and "subnets" in switch and switch["subnets"]:
                # 使用交换机分配的子网
                subnet = switch["subnets"][0]  # 使用第一个子网
                subnet_obj = ipaddress.IPv4Network(subnet)
                host_ip = str(subnet_obj.network_address + host_counter)
                host["ip"] = f"{host_ip}/{subnet_obj.prefixlen}"
                host["gateway"] = str(subnet_obj.network_address + 1)
                host["subnet"] = subnet
                host_counter += 1
            else:
                # 使用默认子网
                host_ip = f"10.0.{host_subnet_base}.{host_counter}/24"
                host["ip"] = host_ip
                host["gateway"] = f"10.0.{host_subnet_base}.1"
                host["subnet"] = f"10.0.{host_subnet_base}.0/24"
                host_subnet_base += 1
                host_counter += 1

            self.device_ip_map[host["name"]] = host["ip"]
            print(f"  ✅ 主机 {host['name']} 分配IP: {host['ip']} 网关: {host['gateway']}")

        # 4. 为路由器分配接口IP
        for i, router in enumerate(routers):
            self._assign_router_ips(router, topology_data)

        # 添加IP规划摘要
        topology_data["ip_summary"] = self._generate_ip_summary(topology_data)

        print("✅ IP地址规划完成")
        return topology_data

    def _find_connected_switch(self, host: Dict, switches: List[Dict], topology_data: Dict) -> Optional[Dict]:
        """查找主机连接的交换机"""
        host_connections = host.get("connections", [])

        for switch in switches:
            switch_name = switch.get("name")
            if switch_name in host_connections:
                return switch

        # 如果没有直接连接，检查间接连接
        for device in topology_data["devices"]:
            if device.get("type") == "switch" and device.get("name") in host_connections:
                return device

        return None

    def _assign_subnet_for_switch(self, switch: Dict, topology_data: Dict):
        """为交换机分配子网"""
        switch_name = switch.get("name")

        # 计算该交换机连接的主机数量
        connected_hosts = []
        for device in topology_data["devices"]:
            if device.get("type") == "host":
                connections = device.get("connections", [])
                if switch_name in connections:
                    connected_hosts.append(device)

        if connected_hosts:
            # 为交换机分配一个/24子网
            subnet_number = 2 + len(self.used_subnets)  # 从10.0.2.0开始
            subnet = f"10.0.{subnet_number}.0/24"

            if subnet not in self.used_subnets:
                self.used_subnets.add(subnet)
                if "subnets" not in switch:
                    switch["subnets"] = []
                switch["subnets"].append(subnet)

                # 为交换机分配接口IP（作为网关）
                gateway_ip = f"10.0.{subnet_number}.1"
                switch["gateway_ip"] = gateway_ip

                print(f"  📡 交换机 {switch_name} 分配子网: {subnet} 网关: {gateway_ip}")

    def _assign_router_ips(self, router: Dict, topology_data: Dict):
        """为路由器分配接口IP"""
        router_name = router.get("name")
        connections = router.get("connections", [])

        if not connections:
            return

        # 为每个连接分配/30子网
        for i, connected_device_name in enumerate(connections):
            # 查找连接设备
            connected_device = None
            for device in topology_data["devices"]:
                if device.get("name") == connected_device_name:
                    connected_device = device
                    break

            if connected_device:
                # 分配/30子网
                subnet_number = 100 + i  # 从10.0.100.0开始
                subnet = f"10.0.{subnet_number}.0/30"

                router_interface_ip = f"10.0.{subnet_number}.1/30"
                device_interface_ip = f"10.0.{subnet_number}.2/30"

                # 为路由器接口分配IP
                if "interfaces" not in router:
                    router["interfaces"] = []
                router["interfaces"].append({
                    "name": f"eth{i}",
                    "ip": router_interface_ip,
                    "connected_to": connected_device_name
                })

                # 为连接设备分配IP
                if connected_device.get("type") in ["switch", "router"]:
                    if "interfaces" not in connected_device:
                        connected_device["interfaces"] = []
                    connected_device["interfaces"].append({
                        "name": f"eth{i}",
                        "ip": device_interface_ip,
                        "connected_to": router_name
                    })

                self.device_ip_map[f"{router_name}_eth{i}"] = router_interface_ip
                print(f"  🌐 路由器 {router_name} 接口{i} IP: {router_interface_ip}")

    def _generate_ip_summary(self, topology_data: Dict) -> Dict:
        """生成IP规划摘要"""
        summary = {
            "total_devices": len(topology_data.get("devices", [])),
            "device_types": {},
            "subnets": [],
            "routing_table": []
        }

        # 统计设备类型
        for device in topology_data.get("devices", []):
            device_type = device.get("type", "unknown")
            summary["device_types"][device_type] = summary["device_types"].get(device_type, 0) + 1

        # 收集所有子网
        subnets_set = set()
        for device in topology_data.get("devices", []):
            if "subnet" in device:
                subnets_set.add(device["subnet"])
            if "subnets" in device:
                for subnet in device["subnets"]:
                    subnets_set.add(subnet)

        summary["subnets"] = list(subnets_set)

        return summary

    def validate_ip_allocation(self, topology_data: Dict) -> Dict:
        """
        验证IP地址分配的合法性和唯一性

        Returns:
            验证结果
        """
        print("🔍 验证IP地址分配...")

        validation_result = {
            "status": "success",
            "errors": [],
            "warnings": [],
            "duplicate_ips": []
        }

        # 检查是否有重复的IP地址
        ip_counter = {}

        for device in topology_data.get("devices", []):
            # 检查设备IP
            if "ip" in device:
                ip = device["ip"].split("/")[0]  # 去掉掩码
                if ip in ip_counter:
                    ip_counter[ip].append(device["name"])
                else:
                    ip_counter[ip] = [device["name"]]

            # 检查管理IP
            if "management_ip" in device:
                ip = device["management_ip"].split("/")[0]
                if ip in ip_counter:
                    ip_counter[ip].append(f"{device['name']}(management)")
                else:
                    ip_counter[ip] = [f"{device['name']}(management)"]

        # 找出重复的IP
        for ip, devices in ip_counter.items():
            if len(devices) > 1:
                validation_result["duplicate_ips"].append({
                    "ip": ip,
                    "devices": devices
                })

        if validation_result["duplicate_ips"]:
            validation_result["status"] = "warning"
            validation_result["warnings"].append("发现重复的IP地址分配")
            for dup in validation_result["duplicate_ips"]:
                print(f"  ⚠️  IP {dup['ip']} 被多个设备使用: {', '.join(dup['devices'])}")
        else:
            print("  ✅ 所有IP地址分配唯一")

        return validation_result


# 测试函数
def test_ip_planner():
    """测试IP规划器"""
    print("🧪 测试IP规划器...")

    # 测试拓扑数据
    test_topology = {
        "topology_type": "star",
        "devices": [
            {"type": "controller", "name": "c0", "connections": ["s1"]},
            {"type": "switch", "name": "s1", "connections": ["c0", "h1", "h2", "s2"]},
            {"type": "switch", "name": "s2", "connections": ["s1", "h3", "h4"]},
            {"type": "host", "name": "h1", "connections": ["s1"]},
            {"type": "host", "name": "h2", "connections": ["s1"]},
            {"type": "host", "name": "h3", "connections": ["s2"]},
            {"type": "host", "name": "h4", "connections": ["s2"]}
        ]
    }

    planner = IPPlanner()
    result = planner.assign_ips(test_topology)

    # 显示结果
    print("\n📊 IP分配结果:")
    for device in result["devices"]:
        info = f"  - {device['name']} ({device['type']}):"
        if "ip" in device:
            info += f" IP={device['ip']}"
        if "management_ip" in device:
            info += f" 管理IP={device['management_ip']}"
        if "gateway" in device:
            info += f" 网关={device['gateway']}"
        print(info)

    # 验证
    validation = planner.validate_ip_allocation(result)
    print(f"\n验证状态: {validation['status']}")

    return result


if __name__ == "__main__":
    test_ip_planner()