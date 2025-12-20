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
      // 请求 Windows 本地的 FastAPI
      const res = await axios.post('http://localhost:8001/api/generate', {
        description: inputText
      });

      if (res.data.status === 'success') {
        setScript(res.data.script);
        setTopology(res.data.topology);
      } else {
        setScript(res.data.script); // 显示错误信息
      }
    } catch (error) {
      console.error(error);
      setScript('# 错误: 无法连接到后端服务器。\n# 请确保 python main.py 正在运行，并且 Ollama 服务正常。');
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
