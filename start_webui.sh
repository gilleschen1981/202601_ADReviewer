#!/bin/bash
# ADReviewer Web UI 启动脚本

# 激活虚拟环境
source venv/bin/activate

# 启动Web服务器（带自动重载）
echo "Starting ADReviewer Web UI..."
echo "URL: http://127.0.0.1:8000"
echo "Press Ctrl+C to stop the server"
echo ""

python -m web.app
