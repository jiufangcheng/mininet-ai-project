import React, { useState } from 'react';
import axios from 'axios';
import TopologyDiagram from './TopologyDiagram.jsx';
import './App.css';

function App() {
  const [inputText, setInputText] = useState('创建一个网络，包含一个控制器，连接两台交换机，每台交换机连接三台主机。');
  const [script, setScript] = useState('');
  const [topology, setTopology] = useState({ nodes: [], links: [] });
  const [loading, setLoading] = useState(false);

  const handleGenerate = async () => {
    setLoading(true);
    setScript('# 正在生成脚本，请稍候...');
     try {
    // 1. 先测试后端连接
    console.log("测试后端连接...");
    const healthCheck = await axios.get('http://localhost:8001/health', { timeout: 5000 });
    console.log("健康检查结果:", healthCheck.data);

    // 2. 发送生成请求
    console.log("发送生成请求...");
    const res = await axios.post('http://localhost:8001/api/generate', {
      description: inputText
    }, { timeout: 30000 });

    if (res.data.status === 'success') {
      setScript(res.data.script);
      setTopology(res.data.topology);
    } else {
      setScript(`# 错误: ${res.data.message}\n${res.data.script}`);
    }
  } catch (error) {
    console.error("详细错误:", error);
    if (error.code === 'ECONNREFUSED') {
      setScript('# 错误: 无法连接到后端服务器。\n请确保后端服务正在运行：python main.py\n当前尝试连接: http://localhost:8001');
    } else if (error.response) {
      setScript(`# 错误: 后端返回错误 (${error.response.status})\n${error.response.data.message || '未知错误'}`);
    } else if (error.request) {
      setScript('# 错误: 请求已发送但没有收到响应\n可能是后端服务已崩溃或网络问题');
    } else {
      setScript(`# 错误: ${error.message}`);
    }
  }
  setLoading(false);
};


  // 下载脚本文件的功能
  const handleDownload = () => {
    const element = document.createElement("a");
    const file = new Blob([script], {type: 'text/plain'});
    element.href = URL.createObjectURL(file);
    element.download = "custom_topology.py";
    document.body.appendChild(element);
    element.click();
  };

  return (
    <div className="container">
      <header>
        <h1>🤖 AI Network Builder (DeepSeek Local)</h1>
        <p>Windows 端设计 → 生成脚本 → Ubuntu 端运行</p>
      </header>

      <div className="main-content">
        {/* 左侧：输入与控制 */}
        <div className="panel left-panel">
          <h3>1. 场景描述</h3>
          <textarea
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            placeholder="请描述你的网络拓扑..."
            rows={5}
          />
          <button 
            className="btn-primary" 
            onClick={handleGenerate} 
            disabled={loading}
          >
            {loading ? 'AI 思考中...' : '生成仿真脚本'}
          </button>
        </div>

        {/* 右侧：结果展示 */}
        <div className="panel right-panel">
          <div className="output-group">
            <div className="header-row">
              <h3>2. 可视化预览</h3>
            </div>
            <TopologyDiagram topology={topology} />
          </div>

          <div className="output-group">
            <div className="header-row">
              <h3>3. Mininet 脚本代码</h3>
              {script && script.startsWith('#') && !script.startsWith('# 正在') && (
                <button className="btn-secondary" onClick={handleDownload}>
                  ⬇️ 下载 .py 文件
                </button>
              )}
            </div>
            <textarea
              className="code-viewer"
              value={script}
              readOnly
            />
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
