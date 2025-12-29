"""
修正版IP规划器 - 支持VLAN感知的IP分配
包含三种模式：
1. 无VLAN模式
2. 单交换机多VLAN模式
3. 多交换机+VLAN路由模式
"""

import ipaddress
from typing import List, Dict, Any, Optional, Set, Tuple


class IPPlanner:
    def __init__(self, base_network: str = "10.0.0.0/16"):
        """
        初始化IP规划器
        """
        self.base_network = ipaddress.IPv4Network(base_network)
        self.used_subnets = set()  # 已使用的子网
        self.device_ip_map = {}    # 设备IP映射
        self.interface_ip_map = {}  # 接口IP映射

        # 网络段规划
        self.segments = {
            "management": "10.0.0.0/24",    # 管理网络
            "infrastructure": "10.0.1.0/24",  # 基础设施
        }

        # 子网分配计数器
        self.subnet_counter = 2  # 从10.0.2.0开始分配主机子网
        self.router_link_counter = 100  # 路由器间链路从10.0.100.0开始

    def assign_ips(self, topology_data: Dict) -> Dict:
        """
        智能IP规划 - 支持VLAN感知
        """
        print("🔧 开始智能IP规划...")

        # 重置状态
        self.used_subnets.clear()
        self.device_ip_map.clear()
        self.interface_ip_map.clear()
        self.subnet_counter = 2
        self.router_link_counter = 100

        devices = topology_data.get("devices", [])

        # 检测VLAN模式
        vlan_mode = topology_data.get("vlan_mode", "unknown")
        vlan_requirements = topology_data.get("vlan_requirements", [])

        print(f"  📊 VLAN模式: {vlan_mode}")
        print(f"  📊 VLAN需求数量: {len(vlan_requirements)}")

        if vlan_mode == "single_switch" and vlan_requirements:
            # 单交换机多VLAN场景
            return self._assign_ips_single_switch_vlan(devices, vlan_requirements, topology_data)
        elif vlan_mode == "multi_switch_with_router":
            # 多交换机+路由器场景
            return self._assign_ips_multi_switch_vlan(devices, vlan_requirements, topology_data)
        else:
            # 无VLAN场景
            return self._assign_ips_no_vlan(devices, topology_data)

    def _assign_ips_no_vlan(self, devices: List[Dict], topology_data: Dict) -> Dict:
        """
        无VLAN场景的IP分配
        原有的逻辑，用于没有VLAN需求的场景
        """
        print("  🔧 无VLAN模式IP规划...")

        # 分析拓扑结构
        topology_info = self._analyze_topology(devices)

        # 为每个交换机分配子网
        self._assign_subnets_to_switches_no_vlan(topology_info)

        # 为主机分配IP
        self._assign_host_ips_no_vlan(topology_info)

        # 为路由器分配接口IP
        self._assign_router_interfaces_no_vlan(topology_info)
        # 验证和生成摘要
        topology_data["ip_summary"] = self._generate_summary(devices)
        topology_data["topology_info"] = topology_info

        return topology_data

    def _assign_router_interfaces_no_vlan(self, topology: Dict):
        """为路由器分配接口IP"""
        routers = topology["routers"]
        switches = topology["switches"]

        for router in routers:
            router_name = router.get("name")
            router_connections = router.get("connections", [])

            if "interfaces" not in router:
                router["interfaces"] = []

            # 为每个连接分配接口
            for i, connected_device in enumerate(router_connections):
                # 找到连接的交换机
                connected_switch = None
                for switch in switches:
                    if switch.get("name") == connected_device:
                        connected_switch = switch
                        break

                if connected_switch and "gateway" in connected_switch:
                    gateway_ip = connected_switch["gateway"]
                    subnet = connected_switch.get("subnet", "24")

                    interface = {
                        "name": f"eth{i}",
                        "ip": f"{gateway_ip}/{subnet.split('/')[1] if '/' in subnet else '24'}",
                        "connected_to": connected_device,
                        "subnet": connected_switch.get("subnet")
                    }

                    router["interfaces"].append(interface)

                    print(f"  🌐 路由器 {router_name} 接口{i}: IP={interface['ip']}, 连接={connected_device}")
    def _assign_ips_single_switch_vlan(self, devices: List[Dict], vlan_requirements: List[Dict], topology_data: Dict) -> Dict:
        """
        单交换机多VLAN的IP分配
        同一交换机，不同端口属于不同VLAN
        """
        print("  🔧 单交换机多VLAN IP规划...")

        # 构建VLAN到设备的映射
        vlan_to_devices = {}
        for vlan_req in vlan_requirements:
            vlan_id = vlan_req.get("vlan_id")
            vlan_to_devices[vlan_id] = vlan_req.get("devices", [])

        # 为设备添加vlan字段（如果缺失）
        for device in devices:
            device_name = device.get("name")

            # 如果设备没有vlan字段，从vlan_requirements中查找
            if "vlan" not in device and device.get("type") == "host":
                for vlan_id, vlan_devices in vlan_to_devices.items():
                    if device_name in vlan_devices:
                        device["vlan"] = vlan_id
                        print(f"  🔄 为主机 {device_name} 推断VLAN: {vlan_id}")
                        break

        # 为每个VLAN分配不同的子网
        vlan_subnets = {}

        for vlan_req in vlan_requirements:
            vlan_id = vlan_req.get("vlan_id")
            vlan_name = vlan_req.get("name", f"VLAN{vlan_id}")

            # 使用VLAN ID作为子网第三段
            subnet = f"10.0.{vlan_id}.0/24"
            vlan_subnets[vlan_id] = {
                "subnet": subnet,
                "name": vlan_name,
                "network": ipaddress.IPv4Network(subnet),
                "hosts": []  # 记录此VLAN下的主机
            }

            self.used_subnets.add(subnet)
            print(f"  📡 VLAN{vlan_id} ({vlan_name}) 分配子网: {subnet}")

        # 为主机分配IP
        for device in devices:
            if device.get("type") == "host":
                host_name = device.get("name")
                host_vlan = device.get("vlan")

                if host_vlan and host_vlan in vlan_subnets:
                    subnet_info = vlan_subnets[host_vlan]
                    network = subnet_info["network"]

                    # 从.2开始分配IP
                    host_count = len(subnet_info["hosts"])
                    host_ip = f"{network.network_address + 2 + host_count}/24"

                    device["ip"] = host_ip
                    device["subnet"] = subnet_info["subnet"]
                    device["vlan"] = host_vlan

                    # 不设置网关（单交换机VLAN间不通信）
                    if "gateway" in device:
                        del device["gateway"]

                    subnet_info["hosts"].append(host_name)
                    self.device_ip_map[host_name] = host_ip

                    print(f"  💻 主机 {host_name} (VLAN{host_vlan}): IP={host_ip}")
                else:
                    # 默认分配
                    host_ip = f"10.0.99.{2 + len(self.device_ip_map)}/24"
                    device["ip"] = host_ip
                    self.device_ip_map[host_name] = host_ip
                    print(f"  ⚠️ 主机 {host_name}: 无VLAN信息，默认分配 {host_ip}")

        # 为交换机分配管理IP
        for device in devices:
            if device.get("type") == "switch":
                switch_name = device.get("name")
                management_ip = f"10.0.0.{10 + len([d for d in devices if d.get('type') == 'switch'])}/24"
                device["management_ip"] = management_ip
                self.device_ip_map[switch_name] = management_ip
                print(f"  🔄 交换机 {switch_name} 管理IP: {management_ip}")

        topology_data["vlan_subnets"] = vlan_subnets
        topology_data["ip_summary"] = self._generate_summary(devices)

        return topology_data

    def _assign_ips_multi_switch_vlan(self, devices: List[Dict], vlan_requirements: List[Dict], topology_data: Dict) -> Dict:
        """
        多交换机+路由器的VLAN IP分配
        每个VLAN一个交换机，通过路由器连接
        """
        print("  🔧 多交换机+VLAN路由 IP规划...")

        # 查找路由器
        routers = [d for d in devices if d.get("type") == "router"]
        switches = [d for d in devices if d.get("type") == "switch"]

        if routers:
            router = routers[0]
            router_name = router.get("name")

            if "interfaces" not in router:
                router["interfaces"] = []

            # 为每个VLAN/交换机分配子网
            for i, vlan_req in enumerate(vlan_requirements):
                vlan_id = vlan_req.get("vlan_id")
                vlan_name = vlan_req.get("name", f"VLAN{vlan_id}")

                # 子网：10.0.{vlan_id}.0/24
                subnet = f"10.0.{vlan_id}.0/24"
                gateway_ip = f"10.0.{vlan_id}.1"

                self.used_subnets.add(subnet)

                print(f"  📡 VLAN{vlan_id} ({vlan_name}) 分配子网: {subnet}, 网关: {gateway_ip}")

                # 为此VLAN下的设备分配IP
                vlan_hosts = []
                for device_name in vlan_req.get("devices", []):
                    if device_name.startswith("h"):  # 主机
                        device = self._find_device(device_name, devices)
                        if device and device.get("type") == "host":
                            vlan_hosts.append(device)

                # 为每个主机分配IP
                for host_index, device in enumerate(vlan_hosts, 2):  # 从.2开始
                    if host_index > 254:
                        break

                    host_ip = f"10.0.{vlan_id}.{host_index}/24"
                    device["ip"] = host_ip
                    device["gateway"] = gateway_ip
                    device["subnet"] = subnet
                    device["vlan"] = vlan_id

                    self.device_ip_map[device.get("name")] = host_ip

                    print(f"  💻 主机 {device.get('name')}: IP={host_ip}, 网关={gateway_ip}")

                # 为路由器接口分配IP
                if i < len(router.get("connections", [])):
                    router_interface_ip = f"{gateway_ip}/24"

                    router["interfaces"].append({
                        "name": f"eth{i}",
                        "ip": router_interface_ip,
                        "vlan": vlan_id,
                        "subnet": subnet,
                        "connected_to": router.get("connections", [])[i] if i < len(router.get("connections", [])) else f"switch_for_vlan{vlan_id}"
                    })

                    self.interface_ip_map[f"{router_name}_eth{i}"] = router_interface_ip

                    print(f"  🌐 路由器 {router_name} 接口{i}: IP={router_interface_ip}, VLAN{vlan_id}")

        # 为交换机分配管理IP
        for switch in switches:
            switch_name = switch.get("name")
            management_ip = f"10.0.0.{10 + len([d for d in devices if d.get('type') == 'switch'])}/24"
            switch["management_ip"] = management_ip
            self.device_ip_map[switch_name] = management_ip
            print(f"  🔄 交换机 {switch_name} 管理IP: {management_ip}")

        topology_data["ip_summary"] = self._generate_summary(devices)

        return topology_data

    def _analyze_topology(self, devices: List[Dict]) -> Dict:
        """分析网络拓扑结构"""
        topology = {
            "routers": [],
            "switches": [],
            "hosts": [],
            "connections": {},
            "switch_hosts": {},
        }

        # 分类设备
        for device in devices:
            device_type = device.get("type", "")
            device_name = device.get("name", "")

            if device_type == "router":
                topology["routers"].append(device)
            elif device_type == "switch":
                topology["switches"].append(device)
            elif device_type == "host":
                topology["hosts"].append(device)

            # 记录连接关系
            connections = device.get("connections", [])
            topology["connections"][device_name] = connections

        # 分析交换机连接的主机
        for switch in topology["switches"]:
            switch_name = switch.get("name")
            connected_hosts = []

            for host in topology["hosts"]:
                host_connections = host.get("connections", [])
                if switch_name in host_connections:
                    connected_hosts.append(host)

            topology["switch_hosts"][switch_name] = connected_hosts
            print(f"  📡 交换机 {switch_name} 连接 {len(connected_hosts)} 个主机")

        return topology

    def _assign_subnets_to_switches_no_vlan(self, topology: Dict):
        """为每个交换机分配子网（无VLAN模式）"""
        switches = topology["switches"]

        for i, switch in enumerate(switches):
            switch_name = switch.get("name")

            # 检查交换机是否已有子网
            if "subnets" not in switch or not switch["subnets"]:
                # 为新交换机分配子网
                subnet = self._get_next_available_subnet("/24")
                switch["subnet"] = str(subnet)
                switch["network"] = str(subnet.network_address)
                switch["gateway"] = str(subnet.network_address + 1)  # 默认网关.1
                self.used_subnets.add(str(subnet))

                print(f"  🔄 交换机 {switch_name} 分配子网: {subnet}")

            # 分配管理IP
            management_ip = f"10.0.0.{10 + i}/24"
            switch["management_ip"] = management_ip
            self.device_ip_map[switch_name] = management_ip

    def _assign_host_ips_no_vlan(self, topology: Dict):
        """为主机分配IP（无VLAN模式）"""
        switches = topology["switches"]
        hosts = topology["hosts"]
        switch_hosts = topology["switch_hosts"]

        # 检查网络中是否有路由器
        has_router = len(topology["routers"]) > 0

        for switch in switches:
            switch_name = switch.get("name")
            connected_hosts = switch_hosts.get(switch_name, [])

            if not connected_hosts:
                continue

            # 确保交换机有子网
            if "subnet" not in switch:
                subnet = self._get_next_available_subnet("/24")
                switch["subnet"] = str(subnet)
                # 只有在有路由器时才设置网关
                if has_router and "gateway" not in switch:
                    switch["gateway"] = str(subnet.network_address + 1)

            subnet_str = switch["subnet"]
            subnet = ipaddress.IPv4Network(subnet_str)

            # 为主机分配IP
            for i, host in enumerate(connected_hosts, 2):
                if i > 254:
                    break

                host_ip = str(subnet.network_address + i)
                host["ip"] = f"{host_ip}/{subnet.prefixlen}"
                host["subnet"] = subnet_str

                # 只有在有路由器且交换机有网关时才设置主机网关
                if has_router and "gateway" in switch and switch["gateway"]:
                    host["gateway"] = switch["gateway"]

    def _get_next_available_subnet(self, mask: str) -> ipaddress.IPv4Network:
        """获取下一个可用子网"""
        if mask == "/24":
            while True:
                subnet = ipaddress.IPv4Network(f"10.0.{self.subnet_counter}.0/24")
                if str(subnet) not in self.used_subnets:
                    self.subnet_counter += 1
                    return subnet
                self.subnet_counter += 1

        elif mask == "/30":
            subnet = ipaddress.IPv4Network(f"10.0.{self.router_link_counter}.0/30")
            self.router_link_counter += 1
            return subnet

        # 默认返回/24
        subnet = ipaddress.IPv4Network(f"10.0.{self.subnet_counter}.0/24")
        self.subnet_counter += 1
        return subnet

    def _find_device(self, device_name: str, devices: List[Dict]) -> Optional[Dict]:
        """在设备列表中查找设备"""
        for device in devices:
            if device.get("name") == device_name:
                return device
        return None

    def _generate_summary(self, devices: List[Dict]) -> Dict:
        """生成IP规划摘要"""
        summary = {
            "total_devices": len(devices),
            "subnets": list(self.used_subnets),
            "device_ips": {},
            "switch_subnets": {},
            "router_interfaces": {}
        }

        for device in devices:
            name = device.get("name")
            device_type = device.get("type", "")

            # 记录设备IP
            if "ip" in device:
                summary["device_ips"][name] = device["ip"]
            elif "management_ip" in device:
                summary["device_ips"][name] = device["management_ip"]

            # 记录交换机子网
            if device_type == "switch" and "subnet" in device:
                summary["switch_subnets"][name] = {
                    "subnet": device["subnet"],
                    "gateway": device.get("gateway", "无"),
                    "management_ip": device.get("management_ip", "无")
                }

            # 记录路由器接口
            if device_type == "router" and "interfaces" in device:
                summary["router_interfaces"][name] = []
                for interface in device["interfaces"]:
                    summary["router_interfaces"][name].append({
                        "name": interface.get("name"),
                        "ip": interface.get("ip"),
                        "connected_to": interface.get("connected_to"),
                        "vlan": interface.get("vlan", "")
                    })

        return summary

    def validate_ip_allocation(self, topology_data: Dict) -> Dict:
        """验证IP分配的正确性"""
        print("🔍 验证IP分配...")

        devices = topology_data.get("devices", [])
        validation = {
            "status": "success",
            "errors": [],
            "warnings": [],
            "ip_conflicts": [],
            "gateway_issues": []
        }

        # 检查IP冲突
        ip_counter = {}
        for device in devices:
            device_name = device.get("name", "")

            # 设备IP
            if "ip" in device:
                ip = self._extract_ip(device["ip"])
                if ip:
                    self._count_ip(ip_counter, ip, device_name)

            # 管理IP
            if "management_ip" in device:
                ip = self._extract_ip(device["management_ip"])
                if ip:
                    self._count_ip(ip_counter, ip, f"{device_name}_mgmt")

            # 接口IP
            if "interfaces" in device:
                for interface in device["interfaces"]:
                    if "ip" in interface:
                        ip = self._extract_ip(interface["ip"])
                        if ip:
                            intf_name = interface.get("name", "")
                            self._count_ip(ip_counter, ip, f"{device_name}_{intf_name}")

        # 找出冲突
        for ip, device_list in ip_counter.items():
            if len(device_list) > 1:
                validation["ip_conflicts"].append({
                    "ip": ip,
                    "devices": device_list
                })

        # 检查网关问题
        for device in devices:
            if device.get("type") == "host" and "gateway" in device:
                gateway = device["gateway"]
                device_name = device.get("name")

                # 检查网关是否在IP映射中
                gateway_exists = False
                for ip, device_list in ip_counter.items():
                    if ip == gateway:
                        gateway_exists = True
                        break

                if not gateway_exists:
                    validation["gateway_issues"].append({
                        "device": device_name,
                        "gateway": gateway,
                        "issue": "网关IP不存在"
                    })

        # 检查VLAN子网分配
        vlan_mode = topology_data.get("vlan_mode", "unknown")
        vlan_requirements = topology_data.get("vlan_requirements", [])

        if vlan_mode == "single_switch" and vlan_requirements:
            # 检查单交换机多VLAN场景
            for vlan_req in vlan_requirements:
                vlan_id = vlan_req.get("vlan_id")
                vlan_hosts = [d for d in devices if d.get("vlan") == vlan_id and d.get("type") == "host"]

                if len(vlan_hosts) > 0:
                    # 检查同一VLAN的主机是否在同一子网
                    subnets = set()
                    for host in vlan_hosts:
                        if "ip" in host:
                            ip_parts = host["ip"].split(".")
                            if len(ip_parts) >= 3:
                                subnet = f"{ip_parts[0]}.{ip_parts[1]}.{ip_parts[2]}.0/24"
                                subnets.add(subnet)

                    if len(subnets) > 1:
                        validation["warnings"].append(
                            f"VLAN{vlan_id} 的主机在不同子网: {subnets}"
                        )

        # 汇总验证结果
        if validation["ip_conflicts"]:
            validation["status"] = "error"
            validation["errors"].append(f"发现 {len(validation['ip_conflicts'])} 个IP冲突")
            for conflict in validation["ip_conflicts"]:
                print(f"  ❌ IP冲突: {conflict['ip']} 被 {conflict['devices']} 使用")

        if validation["gateway_issues"]:
            validation["status"] = "warning" if validation["status"] != "error" else "error"
            validation["warnings"].append(f"发现 {len(validation['gateway_issues'])} 个网关问题")
            for issue in validation["gateway_issues"]:
                print(f"  ⚠️ 网关问题: 主机 {issue['device']} 的网关 {issue['gateway']} {issue['issue']}")

        if validation["warnings"]:
            for warning in validation["warnings"]:
                if "VLAN" in warning:  # VLAN子网警告
                    print(f"  ⚠️ {warning}")

        if validation["status"] == "success":
            print("  ✅ 所有IP和网关配置正确")

        return validation

    def _extract_ip(self, ip_str: str) -> Optional[str]:
        """从IP字符串中提取IP地址"""
        if not ip_str:
            return None
        # 去掉掩码部分
        return ip_str.split("/")[0] if "/" in ip_str else ip_str

    def _count_ip(self, counter: Dict, ip: str, device_name: str):
        """计数IP使用情况"""
        if ip in counter:
            if device_name not in counter[ip]:
                counter[ip].append(device_name)
        else:
            counter[ip] = [device_name]