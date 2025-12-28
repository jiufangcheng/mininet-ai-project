import ipaddress
from typing import List, Set, Optional


class SubnetManager:
    """子网管理器"""

    def __init__(self):
        # 可用的私有地址空间
        self.available_ranges = [
            ipaddress.ip_network("10.0.0.0/8"),
            ipaddress.ip_network("172.16.0.0/12"),
            ipaddress.ip_network("192.168.0.0/16")
        ]

        # 已使用的子网
        self.used_subnets: Set[ipaddress.IPv4Network] = set()
        self.current_range_index = 0
        self.current_subnet_index = 0

    def allocate_subnet(self, prefix_len: int = 24,
                        subnet_count: int = 1) -> List[str]:
        """
        分配子网

        Args:
            prefix_len: 子网前缀长度
            subnet_count: 需要分配的子网数量

        Returns:
            分配的子网列表
        """
        subnets = []

        for _ in range(subnet_count):
            subnet = self._find_available_subnet(prefix_len)
            if subnet:
                self.used_subnets.add(subnet)
                subnets.append(str(subnet))
                self.current_subnet_index += 1

        return subnets

    def _find_available_subnet(self, prefix_len: int) -> Optional[ipaddress.IPv4Network]:
        """查找可用的子网"""
        range_index = 0
        while range_index < len(self.available_ranges):
            base_network = self.available_ranges[range_index]

            # 在地址空间内查找可用的子网
            for i in range(self.current_subnet_index, 2 ** (32 - prefix_len)):
                try:
                    subnet = list(base_network.subnets(new_prefix=prefix_len))[i]

                    # 检查是否与已使用的子网冲突
                    if not self._subnet_conflicts(subnet):
                        return subnet
                except IndexError:
                    # 当前地址空间已用完，切换到下一个
                    self.current_subnet_index = 0
                    self.current_range_index += 1
                    range_index += 1
                    break

        return None

    def _subnet_conflicts(self, subnet: ipaddress.IPv4Network) -> bool:
        """检查子网是否与已使用的子网冲突"""
        for used_subnet in self.used_subnets:
            if subnet.overlaps(used_subnet):
                return True
        return False

    def get_host_addresses(self, subnet: str, count: int) -> List[str]:
        """获取指定子网内的主机地址"""
        network = ipaddress.ip_network(subnet)
        hosts = list(network.hosts())

        if len(hosts) < count:
            raise ValueError(f"子网 {subnet} 没有足够的主机地址")

        return [str(host) for host in hosts[:count]]

    def get_gateway_address(self, subnet: str) -> str:
        """获取子网的网关地址（通常是第一个可用地址）"""
        network = ipaddress.ip_network(subnet)
        hosts = list(network.hosts())

        if not hosts:
            raise ValueError(f"子网 {subnet} 没有可用的主机地址")

        return f"{hosts[0]}/{network.prefixlen}"