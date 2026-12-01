#!/data/data/com.termux/files/usr/bin/bash
# ============================================================
# 闲鱼监控 - Termux 一键安装脚本
# 在 Termux 里执行: curl -sSL <脚本链接> | bash
# 或者: chmod +x install-termux.sh && ./install-termux.sh
# ============================================================

clear
echo "=========================================="
echo "  🎣 闲鱼监控 Termux 一键安装"
echo "=========================================="
echo ""

# 1. 更新包管理器
echo "[1/5] 更新系统包..."
pkg update -y && pkg upgrade -y

# 2. 安装 Python 和 git
echo "[2/5] 安装 Python + git..."
pkg install -y python git openssh cronie

# 3. 创建工作目录
WORKDIR="$HOME/xianyu-monitor"
mkdir -p "$WORKDIR"
cd "$WORKDIR"

# 4. 下载项目文件 (从 D 盘拷贝 或 从 GitHub raw 下载)
echo "[3/5] 下载监控脚本..."

# 方式A: 如果有 git 仓库就 clone (需要科学上网)
# git clone https://github.com/你的用户名/xianyu-monitor.git .

# 方式B: 直接用 Python 生成文件 (最稳, 不依赖网络)
python3 << 'PYEOF'
import os

files = {
    "requirements.txt": "requests>=2.28.0\n",
}

for name, content in files.items():
    with open(name, "w", encoding="utf-8") as f:
        f.write(content)

print("  ✅ requirements.txt 已创建")
PYEOF

# 5. 安装 Python 依赖
echo "[4/5] 安装 Python 依赖..."
pip install --quiet requests

# 6. 创建定时任务脚本
cat > "$WORKDIR/run.sh" << 'RUNEOF'
#!/data/data/com.termux/files/usr/bin/bash
cd ~/xianyu-monitor
python3 monitor.py >> monitor.log 2>&1
RUNEOF
chmod +x "$WORKDIR/run.sh"

# 7. 设置 crontab (每10分钟跑一次)
echo "[5/5] 设置定时任务..."
(crontab -l 2>/dev/null | grep -v "xianyu-monitor"; echo "*/10 * * * * ~/xianyu-monitor/run.sh") | crontab -
sv enable cronie 2>/dev/null || true
sv up cronie 2>/dev/null || true

echo ""
echo "=========================================="
echo "  ✅ 安装完成！"
echo "=========================================="
echo ""
echo "📁 脚本目录: $WORKDIR"
echo "⏰ 定时: 每10分钟自动跑一次"
echo ""
echo "👉 下一步: 把 monitor.py 和 config.json 放进来"
echo "   详见 README-Termux.md"
echo ""
