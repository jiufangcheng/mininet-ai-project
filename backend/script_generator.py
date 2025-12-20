# script_generator.py
from jinja2 import Environment, FileSystemLoader
import os


class ScriptGenerator:
    def __init__(self):
        # 设置模板环境
        self.env = Environment(
            loader=FileSystemLoader('../templates'),
            trim_blocks=True,  # 清理空白
            lstrip_blocks=True
        )

    def generate_script(self, topology_data):
        """生成Mininet脚本"""

        # 准备模板数据
        template_data = self._prepare_template_data(topology_data)

        # 渲染模板
        template = self.env.get_template('mininet_template.j2')
        script_content = template.render(**template_data)

        return script_content

    def _prepare_template_data(self, topology_data):
        """准备模板需要的数据"""

        devices = topology_data.get('devices', [])

        # 提取所有链接关系
        links = self._extract_links(devices)

        return {
            'devices': devices,
            'links': links,
            'topology_type': topology_data.get('topology_type', 'custom')
        }

    def _extract_links(self, devices):
        """从设备列表中提取链接关系"""
        links = []

        for device in devices:
            device_name = device['name']
            connections = device.get('connections', [])

            for connected_device in connections:
                # 避免重复添加链接 (A-B 和 B-A)
                link = sorted([device_name, connected_device])
                link_str = f"{link[0]}-{link[1]}"

                # 检查是否已经存在这个链接
                if not any(link_str == f"{l['device1']}-{l['device2']}" for l in links):
                    links.append({
                        'device1': device_name,
                        'device2': connected_device
                    })

        return links


# 测试函数
def test_generator():
    generator = ScriptGenerator()

    # 测试数据（这是你从AI解析得到的数据）
    test_topology = {
        "topology_type": "star",
        "devices": [
            {"type": "host", "name": "h1", "connections": ["s1"]},
            {"type": "host", "name": "h2", "connections": ["s1"]},
            {"type": "switch", "name": "s1", "connections": ["h1", "h2"]}
        ]
    }

    script = generator.generate_script(test_topology)
    print("生成的脚本:")
    print(script)

    # 保存到文件
    with open('../generated_topology.py', 'w', encoding='utf-8') as f:
        f.write(script)

    print("脚本已保存到 generated_topology.py")


if __name__ == "__main__":
    test_generator()