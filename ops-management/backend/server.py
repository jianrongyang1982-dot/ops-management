"""
PyCharm / 命令行一键启动入口
用法：直接运行本文件（右键 Run 'server'），或 python server.py
"""
import os
import sys

# 关键：把工作目录切到 backend（.env 和 app 包都在这里）
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)
sys.path.insert(0, BASE_DIR)

import uvicorn

if __name__ == "__main__":
    # 默认监听所有网卡，方便手机模拟器/真机通过局域网 IP 访问。
    # 生产环境请由 Nginx 反向代理，不要让 8001 直接暴露到公网。
    host = os.getenv("OPS_HOST", "0.0.0.0")
    port = int(os.getenv("OPS_PORT", "8001"))
    print("=" * 50)
    print("运营管理系统启动中...")
    print(f"本机访问: http://127.0.0.1:{port}/")
    print(f"局域网访问: http://<本机IP>:{port}/")
    print("=" * 50)
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=True,  # 代码修改后自动重启，开发友好
    )
