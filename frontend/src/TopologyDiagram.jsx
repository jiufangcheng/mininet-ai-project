import React, { useEffect, useRef } from 'react';
import { Network } from 'vis-network';

const TopologyDiagram = ({ topology }) => {
  const containerRef = useRef(null);
  const networkRef = useRef(null);

  useEffect(() => {
    if (containerRef.current && topology && topology.nodes) {
      // 转换数据格式适配 vis-network
      const nodes = topology.nodes.map((node) => ({
        id: node.id,
        label: `${node.id}\n(${node.type})`,
        shape: node.type === 'switch' ? 'box' : 'ellipse',
        color: node.type === 'switch' ? '#FFA500' : '#97C2FC', // 交换机橙色，主机蓝色
        font: { color: '#333' }
      }));

      const edges = topology.links.map((link) => ({
        from: link.from,
        to: link.to,
        length: 200 // 连线长度
      }));

      const data = { nodes, edges };
      const options = {
        layout: { hierarchical: false },
        physics: { enabled: true }, // 启用物理引擎，让节点自然散开
        height: '100%',
        width: '100%'
      };

      // 如果网络实例已存在，则销毁重建（防止内存泄漏）
      if (networkRef.current) {
        networkRef.current.destroy();
      }

      networkRef.current = new Network(containerRef.current, data, options);
    }
  }, [topology]);

  return <div ref={containerRef} style={{ height: '400px', border: '1px solid #ddd', borderRadius: '8px' }} />;
};

export default TopologyDiagram;
