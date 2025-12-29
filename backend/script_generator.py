from jinja2 import Environment, FileSystemLoader
import os
from datetime import datetime
import ipaddress


class ScriptGenerator:
    def __init__(self):
        # 设置模板环境
        self.env = Environment(
            loader=FileSystemLoader('templates'),
            trim_blocks=True,
            lstrip_blocks=True
        )

        # 注册自定义过滤器
        self.env.filters['get_gateway'] = self.get_gateway_from_subnet

    def generate_script(self, topology_data,emplate_name):
        """生成Mininet脚本"""

        # 准备模板数据
        template_data = self._prepare_template_data(topology_data)


        # 渲染模板
        template = self.env.get_template(emplate_name)
        script_content = template.render(**template_data)

        return script_content

    def _prepare_template_data(self, topology_data):
        """准备模板需要的数据 - 强制过滤控制器的数据链路"""
        devices = topology_data.get('devices', [])

        # 1. 找出所有控制器的名称
        controller_names = []
        for device in devices:
            if device.get('type') in ['controller', 'Controller']:
                controller_names.append(device.get('name', ''))

        print(f"🔍 发现控制器: {controller_names}")

        # 2. 生成链接，排除任何涉及控制器的链接
        links = []
        seen_links = set()  # 用于去重

        for device in devices:
            device_name = device.get('name', '')
            connections = device.get('connections', [])

            # 如果设备是控制器，跳过其所有连接
            if device_name in controller_names:
                print(f"⚠️  跳过控制器 {device_name} 的数据链路")
                continue

            for connected_device in connections:
                # 如果连接到的设备是控制器，也跳过
                if connected_device in controller_names:
                    print(f"⚠️  跳过连接到控制器 {connected_device} 的链路")
                    continue

                # 创建有序的链接对（去重）
                link_pair = tuple(sorted([device_name, connected_device]))

                if link_pair not in seen_links:
                    seen_links.add(link_pair)
                    links.append({
                        'device1': device_name,
                        'device2': connected_device
                    })

        print(f"📊 生成的链路数量: {len(links)}")
        for link in links:
            print(f"   {link['device1']} ↔ {link['device2']}")

        return {
            'devices': devices,
            'links': links,
            'topology_type': topology_data.get('topology_type', 'custom'),
            'vlan_requirements': topology_data.get('vlan_requirements', []),
            'vlan_mode': topology_data.get('vlan_mode', 'no_vlan'),
            'generation_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    def _extract_links(self, devices):
        """从设备列表中提取链接关系"""
        links = []
        link_pairs = set()  # 用于去重

        for device in devices:
            device_name = device['name']
            connections = device.get('connections', [])

            for connected_device in connections:
                # 避免重复添加链接
                link_pair = tuple(sorted([device_name, connected_device]))

                if link_pair not in link_pairs:
                    link_pairs.add(link_pair)
                    links.append({
                        'device1': device_name,
                        'device2': connected_device
                    })

        return links

    def _prepare_routes(self, devices):
        """准备路由配置"""
        routes = []

        # 查找路由器设备
        routers = [d for d in devices if d.get('type') == 'router']

        for router in routers:
            router_name = router.get('name')

            # 为每个接口添加直连路由
            interfaces = router.get('interfaces', [])
            for i, interface in enumerate(interfaces):
                if 'ip' in interface:
                    ip_parts = interface['ip'].split('/')
                    if len(ip_parts) == 2:
                        ip_address = ip_parts[0]
                        subnet_mask = int(ip_parts[1])

                        try:
                            # 计算网络地址
                            network = ipaddress.IPv4Network(f"{ip_address}/{subnet_mask}", strict=False)

                            routes.append({
                                'device': router_name,
                                'command': f'ip route add {network} dev {router_name}-eth{i}',
                                'description': f'{router_name} 接口{i} 直连路由'
                            })
                        except Exception:
                            pass

        return routes

    def get_gateway_from_subnet(self, subnet):
        """从子网中提取网关地址（通常是.1）"""
        try:
            if '/' in subnet:
                network = ipaddress.IPv4Network(subnet, strict=False)
                # 返回第一个可用地址（通常是.1）
                return str(network.network_address + 1)
        except Exception:
            pass
        return "10.0.0.1"  # 默认网关