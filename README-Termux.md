# 🎣 闲鱼监控 —— 安卓手机 Termux 版

> 最简单的方案，不用翻墙，不用 GitHub，电脑不用开。手机插着充电器 + 装个 Termux 就搞定。

---

## ✅ 这个方案要什么

| 东西 | 说明 |
|------|------|
| 安卓手机 | 插着充电器 24 小时通电（或者常开充电） |
| Termux APP | 免费，类似手机上的 Linux 终端 |
| ntfy APP | 免费，收推送通知用 |
| D 盘的 monitor.py 和 config.json | 直接拷到手机上 |

## ❌ 不需要

- ❌ 电脑常开
- ❌ 路由器刷固件
- ❌ GitHub 账号
- ❌ 花一分钱
- ❌ 翻墙

---

## 🚀 5步搞定

### 第1步：下载安装 Termux

国内应用商店可能搜不到，**用 F-Droid 下载**：

1. 手机浏览器打开: https://f-droid.org/packages/com.termux/
2. 点页面上的 **Download APK** 下载
3. 允许安装未知来源，装上 Termux

或者 GitHub 下载（如果能访问）: https://github.com/termux/termux-app/releases

装完打开 Termux，首次启动会有欢迎界面，输个回车就行。

### 第2步：一键安装环境

打开 Termux，**复制粘贴下面这行命令，回车**：

```bash
pkg update -y && pkg upgrade -y && pkg install -y python git cronie openssh && pip install --quiet requests
```

等它跑完（大概2-3分钟，网络慢的话5分钟），看到 `$` 提示符就好了。

### 第3步：把脚本放到手机上

你电脑 D 盘有这两个文件需要拷到手机：

| 电脑上 | 手机上的目标路径 |
|--------|------------------|
| `D:\xianyu-monitor\monitor.py` | `/data/data/com.termux/files/home/xianyu-monitor/monitor.py` |
| `D:\xianyu-monitor\config.json` | 同上目录下 |

**怎么拷？最简单的方法：**

1. 手机插电脑，USB 文件传输模式
2. 或者用微信文件传输助手发到手机，在手机 Termux 里执行：
```bash
# 创建目录
mkdir -p ~/xianyu-monitor
# 允许 Termux 访问手机存储
termux-setup-storage
```

然后用文件管理器把 `monitor.py` 和 `config.json` 放到 Termux 的 `home/xianyu-monitor` 文件夹里。

或者更简单——**直接在 Termux 里输命令创建文件**：

```bash
mkdir -p ~/xianyu-monitor && cd ~/xianyu-monitor
```

然后用 `nano` 编辑器一个个粘贴（nano 简单易用）：
```bash
nano monitor.py
# 把 monitor.py 内容粘贴进去，Ctrl+O 保存，Ctrl+X 退出

nano config.json
# 改好你的关键词和价格，Ctrl+O 保存，Ctrl+X 退出
```

### 第4步：配置手机推送（ntfy.sh，完全免费）

1. 想一个随机字符串当你的专属订阅号，比如 `fish-zhangsan-42`
2. 手机装 ntfy APP（F-Droid 也有: https://f-droid.org/packages/io.heckel.ntfy/）
3. 打开 ntfy → 订阅管理 → 添加订阅 → 填 `fish-zhangsan-42` → 保存
4. 打开 config.json，把 `"ntfy_topic": ""` 改成 `"ntfy_topic": "fish-zhangsan-42"`（你想的那个）

### 第5步：设置定时 + 跑起来

在 Termux 里执行这几行：

```bash
# 创建定时运行脚本
cat > ~/run-xianyu.sh << 'EOF'
#!/data/data/com.termux/files/usr/bin/bash
cd ~/xianyu-monitor
python3 monitor.py >> monitor.log 2>&1
EOF
chmod +x ~/run-xianyu.sh

# 设置 crontab (每10分钟跑一次)
(crontab -l 2>/dev/null; echo "*/10 * * * * ~/run-xianyu.sh") | crontab -

# 启动 cron 服务
sv enable cronie
sv up cronie
```

**手动测试一次**（看看有没有报错）：
```bash
cd ~/xianyu-monitor && python3 monitor.py
```

如果没有报错，等10分钟，手机就会收到新商品推送了！

---

## 🛠️ 让手机保持 24 小时运行（重要！）

手机插着充电还不够，要做这几个设置：

### 1. 电池优化里白名单 Termux
- 打开 **设置 → 电池（或 电池和性能/省电管理）**
- 找到 Termux → **允许后台运行 / 不限制**
- 每个品牌手机叫法不一样，小米叫"省电无限制"，华为叫"允许后台活动"

### 2. 允许开机自启
- **设置 → 应用管理 → Termux → 自启动** → 打开
- **设置 → 应用管理 → Termux → 后台弹出界面** → 允许

### 3. 打开保持唤醒（可选但推荐）
在 Termux 里执行：
```bash
# 这个命令让脚本运行时手机不锁屏
pkg install -y termux-api
```
然后在 run-xianyu.sh 里加一行（暂时可以不加，先看效果）。

### 4. 关闭锁屏密码（最省心）
如果手机在家安全的话，设置里关掉锁屏密码，屏幕常亮。

---

## 📝 查看日志和调试

```bash
# 看最近的运行日志
cd ~/xianyu-monitor && tail -f monitor.log

# 手动跑一次看效果
python3 monitor.py

# 检查定时任务有没有生效
crontab -l

# 重启 cron 服务
sv restart cronie
```

---

## ❓ 常见问题

### Q: Termux 里 `pkg` 很慢怎么办？
换国内镜像源：
```bash
sed -i 's|^https://mirrors.tuna.tsinghua.edu.cn|https://mirrors.tuna.tsinghua.edu.cn|g' /data/data/com.termux/files/usr/etc/apt/sources.list
```
或者用其他国内源（清华、阿里等）。

### Q: 脚本一直跑但没推消息？
1. 先手动跑 `python3 monitor.py` 看报错
2. 确认 config.json 里的 ntfy_topic 和手机 APP 里订阅的一致
3. 确认你的关键词 + 价格范围内**确实有人在发布商品**
4. 试试把 max_pages 改成 3

### Q: 手机重启后定时任务还跑吗？
cronie 服务会开机自启（已经 `sv enable cronie`）。但有些手机系统会杀后台，可以用 Tasker + Termux:Boot 组合更稳。

### Q: 用了这个方案，电脑和路由器完全不用管了？
✅ 对！手机常开就行。电脑只需要偶尔改 config.json 的时候用一下（或者直接在 Termux 里 nano 改）。

### Q: 闲鱼反爬升级了怎么办？
如果脚本报签名错误，需要更新 monitor.py 里的签名算法。联系我或者搜 "闲鱼 mtop 签名 python" 就能找到新方案。付费方案在 README.md 最后一节。

---

## 📁 Termux 里的文件结构

```
~/xianyu-monitor/
├── monitor.py              # 主脚本
├── config.json              # 你的配置（改这里）
├── requirements.txt         # 依赖
├── seen.json                # 自动生成：已推送记录
└── monitor.log              # 运行日志

~/run-xianyu.sh              # 定时任务调用的脚本
```

---

祝你捡到好货！🎣💰
