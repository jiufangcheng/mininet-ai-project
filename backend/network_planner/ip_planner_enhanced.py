# backend/ip_planner_enhanced.py
import ipaddress
from typing import Dict, List, Set


class EnhancedIPPlanner:
    def __init__(self, base_network: str = "10.0.0.0/16"):
        self.base_network = ipaddress.IPv4Network(base_network)
        self.used_ips: Set[str] = set()
        self.subnet_counter = 0

    def assign_ips(self, topology_data: Dict) -> Dict:
        """增强版IP规划，避免冲突"""
        devices = topology_data.get("devices", [])

        # 首先识别所有路由器
        routers = [d for d in devices if d.get("type") == "router"]
        switches = [d for d in devices if d.get("type") == "switch"]
        hosts = [d for d in devices if d.get("type") == "host"]

        # 为每个路由器连接的网络分配不同子网
        for i, router in enumerate(routers):
            router_name = router["name"]
            connections = router.get("connections", [])

            # 为每个路由器接口分配不同子网
            for j, connected_dev in enumerate(connections):
                subnet_num = self.subnet_counter + 1
                subnet = f"10.0.{subnet_num}.0/24"
                gateway_ip = f"10.0.{subnet_num}.1"

                # 路由器接口IP
                if "interfaces" not in router:
                    router["interfaces"] = []
                router["interfaces"].append({
                    "name": f"eth{j}",
                    "ip": f"10.0.{subnet_num}.1/24",
                    "connected_to": connected_dev
                })

                # 为连接到此接口的设备分配IP
                self._assign_ips_to_connected_devices(
                    connected_dev, subnet, gateway_ip, devices, router_name
                )

                self.subnet_counter += 1

        return topology_data

    def _assign_ips_to_connected_devices(self, connected_dev: str, subnet: str,
                                         gateway: str, devices: List[Dict], router_name: str):
        """为连接到路由器接口的设备分配IP"""
        subnet_obj = ipaddress.IPv4Network(subnet)

        for device in devices:
            if device["name"] == connected_dev:
                if device["type"] == "switch":
                    # 交换机获取管理IP
                    device["management_ip"] = f"{str(subnet_obj.network_address + 2)}/24"
                    device["gateway"] = gateway

                    # 为交换机下的主机分配IP
                    self._assign_ips_to_switch_hosts(device, subnet, gateway, devices)
                else:
                    # 直接连接的主机
                    device["ip"] = f"{str(subnet_obj.network_address + 10)}/24"
                    device["gateway"] = gateway

    def _assign_ips_to_switch_hosts(self, switch: Dict, subnet: str, gateway: str, devices: List[Dict]):
        """为交换机下的主机分配IP"""
        switch_name = switch["name"]
        subnet_obj = ipaddress.IPv4Network(subnet)
        host_counter = 10  # 从 .10 开始分配

        for device in devices:
            if (device.get("type") == "host" and
                    switch_name in device.get("connections", [])):
                device["ip"] = f"{str(subnet_obj.network_address + host_counter)}/24"
                device["gateway"] = gateway
                host_counter += 1