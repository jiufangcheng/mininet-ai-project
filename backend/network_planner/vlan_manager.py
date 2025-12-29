# vlan_manager.py
"""
VLAN智能参数填充模块
负责解析AI的VLAN需求，生成具体的VLAN配置
"""

from typing import List, Dict, Any, Set, Optional
import re


class VLANManager:
    def __init__(self):
        self.vlan_configs = []  # VLAN配置列表
        self.used_vlan_ids = set()  # 已使用的VLAN ID
        self.switch_port_vlans = {}  # 交换机端口VLAN映射

    def generate_vlan_configs(self, topology_data: Dict) -> List[Dict]:
        """
        生成VLAN配置

        Args:
            topology_data: 包含设备和VLAN需求的拓扑数据

        Returns:
            VLAN配置列表
        """
        print("🏷️  开始生成VLAN配置...")

        # 重置状态
        self.vlan_configs = []
        self.used_vlan_ids = set()
        self.switch_port_vlans = {}

        # 检查是否有VLAN需求
        if "vlan_requirements" not in topology_data:
            print("⚠️  无VLAN需求，跳过VLAN配置")
            return []

        devices = topology_data.get("devices", [])
        vlan_requirements = topology_data.get("vlan_requirements", [])

        # 1. 处理AI提供的VLAN需求
        for vlan_req in vlan_requirements:
            self._process_vlan_requirement(vlan_req, devices)

        # 2. 自动生成必要的VLAN配置
        self._generate_auto_vlan_configs(devices)

        # 3. 验证VLAN配置
        validation_result = self._validate_vlan_configs()

        print(f"✅ 生成 {len(self.vlan_configs)} 个VLAN配置")
        return self.vlan_configs

    # 修改 vlan_manager.py
    def _create_switch_vlan_config(self, switch: Dict, vlan_id: str, vlan_name: str) -> Optional[Dict]:
        """创建交换机VLAN配置 - 修正版"""
        switch_name = switch.get("name", "")
        connections = switch.get("connections", [])

        # 获取交换机连接的设备
        access_ports = []

        for i, connected_device in enumerate(connections):
            # 检查连接设备是否属于同一VLAN
            device_in_same_vlan = self._is_device_in_vlan(connected_device, vlan_id)

            if device_in_same_vlan:
                access_ports.append({
                    "port": f"eth{i}",
                    "connected_to": connected_device,
                    "vlan": vlan_id
                })

        if not access_ports:
            return None

        config = {
            "device": switch_name,
            "type": "switch",
            "vlan_id": vlan_id,
            "vlan_name": vlan_name,
            "access_ports": access_ports,
            "description": f"交换机 {switch_name} 配置VLAN{vlan_id}"
        }

        print(f"    📡 交换机 {switch_name}: 配置VLAN{vlan_id}, {len(access_ports)}个Access端口")
        return config
    def _process_vlan_requirement(self, vlan_req: Dict, devices: List[Dict]):
        """处理单个VLAN需求"""
        vlan_id = vlan_req.get("vlan_id", "")
        vlan_name = vlan_req.get("name", f"VLAN{vlan_id}")
        purpose = vlan_req.get("purpose", "")
        vlan_devices = vlan_req.get("devices", [])

        # 验证VLAN ID
        if not self._is_valid_vlan_id(vlan_id):
            print(f"  ⚠️  VLAN ID {vlan_id} 无效，跳过")
            return

        # 检查VLAN ID是否重复
        if vlan_id in self.used_vlan_ids:
            print(f"  ⚠️  VLAN ID {vlan_id} 已使用，跳过重复VLAN")
            return

        self.used_vlan_ids.add(vlan_id)

        print(f"  🔄 处理VLAN需求: {vlan_name} (VLAN {vlan_id}) - {purpose}")

        # 为每个设备生成VLAN配置
        for device_name in vlan_devices:
            device = self._find_device(device_name, devices)
            if device:
                self._create_device_vlan_config(device, vlan_id, vlan_name)

    def _create_device_vlan_config(self, device: Dict, vlan_id: str, vlan_name: str):
        """为设备创建VLAN配置"""
        device_type = device.get("type", "")
        device_name = device.get("name", "")

        if device_type == "switch":
            # 交换机VLAN配置
            config = self._create_switch_vlan_config(device, vlan_id, vlan_name)
            if config:
                self.vlan_configs.append(config)

        elif device_type == "host":
            # 主机VLAN配置
            config = self._create_host_vlan_config(device, vlan_id, vlan_name)
            if config:
                self.vlan_configs.append(config)

        elif device_type == "router":
            # 路由器VLAN配置（子接口）
            config = self._create_router_vlan_config(device, vlan_id, vlan_name)
            if config:
                self.vlan_configs.append(config)

    def _create_switch_vlan_config(self, switch: Dict, vlan_id: str, vlan_name: str) -> Optional[Dict]:
        """创建交换机VLAN配置"""
        switch_name = switch.get("name", "")
        connections = switch.get("connections", [])

        # 分析交换机连接的设备
        access_ports = []
        trunk_ports = []

        for i, connected_device in enumerate(connections):
            # 确定端口类型
            port_type = self._determine_port_type(connected_device, vlan_id)

            if port_type == "access":
                access_ports.append({
                    "port": f"eth{i}",
                    "connected_to": connected_device,
                    "vlan": vlan_id
                })
            elif port_type == "trunk":
                trunk_ports.append({
                    "port": f"eth{i}",
                    "connected_to": connected_device,
                    "vlans": [vlan_id]  # 可以允许多个VLAN
                })

        if not access_ports and not trunk_ports:
            return None

        config = {
            "device": switch_name,
            "type": "switch",
            "vlan_id": vlan_id,
            "vlan_name": vlan_name,
            "access_ports": access_ports,
            "trunk_ports": trunk_ports,
            "description": f"交换机 {switch_name} 的VLAN{vlan_id}配置"
        }

        print(f"    📡 交换机 {switch_name}: VLAN{vlan_id} ({vlan_name})")
        if access_ports:
            for port in access_ports:
                print(f"      Access端口 {port['port']} -> {port['connected_to']}")

        return config

    def _create_host_vlan_config(self, host: Dict, vlan_id: str, vlan_name: str) -> Optional[Dict]:
        """创建主机VLAN配置"""
        host_name = host.get("name", "")

        config = {
            "device": host_name,
            "type": "host",
            "vlan_id": vlan_id,
            "vlan_name": vlan_name,
            "description": f"主机 {host_name} 属于VLAN{vlan_id}"
        }

        print(f"    💻 主机 {host_name}: 属于VLAN{vlan_id} ({vlan_name})")
        return config

    def _create_router_vlan_config(self, router: Dict, vlan_id: str, vlan_name: str) -> Optional[Dict]:
        """创建路由器VLAN配置（子接口）"""
        router_name = router.get("name", "")

        # 创建子接口配置
        subinterface_config = {
            "device": router_name,
            "type": "router",
            "vlan_id": vlan_id,
            "vlan_name": vlan_name,
            "subinterface": f"{router_name}.{vlan_id}",
            "description": f"路由器 {router_name} 的VLAN{vlan_id}子接口"
        }

        print(f"    🌐 路由器 {router_name}: 创建子接口.{vlan_id} 用于VLAN{vlan_id}")
        return subinterface_config

    def _determine_port_type(self, connected_device: str, vlan_id: str) -> str:
        """确定交换机端口类型"""
        # 简化的判断逻辑
        # 实际应用中应该根据连接设备类型和VLAN需求判断

        if connected_device.startswith("h"):  # 连接主机
            return "access"
        elif connected_device.startswith("s"):  # 连接交换机
            return "trunk"
        elif connected_device.startswith("r"):  # 连接路由器
            return "trunk"

        return "access"  # 默认

    def _generate_auto_vlan_configs(self, devices: List[Dict]):
        """自动生成必要的VLAN配置"""
        # 自动添加管理VLAN (VLAN 1)
        if "1" not in self.used_vlan_ids:
            self._add_management_vlan(devices)

        # 自动为未分配VLAN的设备分配默认VLAN
        self._assign_default_vlans(devices)

    def _add_management_vlan(self, devices: List[Dict]):
        """添加管理VLAN"""
        print("  🔧 自动添加管理VLAN (VLAN 1)")

        for device in devices:
            if device.get("type") in ["switch", "router"]:
                config = {
                    "device": device.get("name"),
                    "type": device.get("type"),
                    "vlan_id": "1",
                    "vlan_name": "management",
                    "description": "管理VLAN"
                }
                self.vlan_configs.append(config)

        self.used_vlan_ids.add("1")

    def _assign_default_vlans(self, devices: List[Dict]):
        """为未分配VLAN的设备分配默认VLAN"""
        # 找出所有已分配VLAN的设备
        assigned_devices = set()
        for config in self.vlan_configs:
            assigned_devices.add(config["device"])

        # 为未分配VLAN的交换机分配默认VLAN
        for device in devices:
            if device.get("type") == "switch" and device.get("name") not in assigned_devices:
                # 分配一个新的VLAN ID
                new_vlan_id = self._get_next_available_vlan_id()
                if new_vlan_id:
                    config = {
                        "device": device.get("name"),
                        "type": "switch",
                        "vlan_id": new_vlan_id,
                        "vlan_name": f"vlan{new_vlan_id}",
                        "description": f"自动分配的默认VLAN"
                    }
                    self.vlan_configs.append(config)
                    self.used_vlan_ids.add(new_vlan_id)

                    print(f"  🔄 为交换机 {device.get('name')} 自动分配VLAN{new_vlan_id}")

    def _get_next_available_vlan_id(self) -> Optional[str]:
        """获取下一个可用的VLAN ID"""
        for vlan_id in range(10, 100):  # VLAN 10-99
            if str(vlan_id) not in self.used_vlan_ids:
                return str(vlan_id)
        return None

    def _validate_vlan_configs(self) -> Dict:
        """验证VLAN配置的合理性"""
        print("🔍 验证VLAN配置...")

        validation_result = {
            "status": "success",
            "errors": [],
            "warnings": [],
            "vlan_conflicts": []
        }

        # 检查VLAN ID冲突
        vlan_id_counter = {}
        for config in self.vlan_configs:
            vlan_id = config.get("vlan_id", "")
            device = config.get("device", "")

            if vlan_id in vlan_id_counter:
                vlan_id_counter[vlan_id].append(device)
            else:
                vlan_id_counter[vlan_id] = [device]

        # 检查重复VLAN配置
        for vlan_id, devices in vlan_id_counter.items():
            if len(devices) > 1:
                # 同一个VLAN ID被多个设备使用是正常的
                # 但需要确保配置合理
                pass

        # 检查VLAN ID范围
        for config in self.vlan_configs:
            vlan_id = config.get("vlan_id", "")
            if not self._is_valid_vlan_id(vlan_id):
                validation_result["errors"].append(f"VLAN ID {vlan_id} 超出有效范围(1-4094)")

        if validation_result["errors"]:
            validation_result["status"] = "error"
            for error in validation_result["errors"]:
                print(f"  ❌ {error}")
        else:
            print("  ✅ VLAN配置验证通过")

        return validation_result

    def _is_valid_vlan_id(self, vlan_id: str) -> bool:
        """检查VLAN ID是否有效"""
        if not vlan_id or not vlan_id.isdigit():
            return False

        vlan_num = int(vlan_id)
        return 1 <= vlan_num <= 4094

    def _find_device(self, device_name: str, devices: List[Dict]) -> Optional[Dict]:
        """在设备列表中查找设备"""
        for device in devices:
            if device.get("name") == device_name:
                return device
        return None

    def get_vlan_summary(self) -> Dict:
        """获取VLAN配置摘要"""
        summary = {
            "total_vlans": len(self.used_vlan_ids),
            "total_configs": len(self.vlan_configs),
            "vlan_ids": list(self.used_vlan_ids),
            "devices_with_vlan": set()
        }

        for config in self.vlan_configs:
            summary["devices_with_vlan"].add(config["device"])

        summary["devices_with_vlan"] = list(summary["devices_with_vlan"])

        return summary

