# 🎣 闲鱼监控 —— 国内零翻墙版（备用机跑 + 主力机微信收通知）

> 全流程国内直连，不用翻墙，不用 GitHub，一分钱不花。
> 备用机插电 24 小时跑脚本，主力机微信自动弹通知。

---

## ✅ 这套方案要什么

| 东西 | 说明 |
|------|------|
| 备用安卓手机 | 插着充电器，放家里就行 |
| 主力手机（任何系统） | 装了**微信**就行 |
| Termux APP | 免费，手机上的 Linux 终端 |
| Server酱 | 免费，微信扫码注册，国内直连 |
| D 盘的 monitor.py + config.json | 拷到手机上 |

## ❌ 不需要

- ❌ 翻墙 / VPN
- ❌ 电脑常开
- ❌ GitHub / 云服务器
- ❌ 花一分钱
- ❌ 主力机装任何 APP（**只要有微信就行**）

---

## 🧠 工作原理

```
备用机（插电放家里）
┌────────────────────┐
│ Termux + Python    │  每10分钟
│ monitor.py         │ ─────────▶ 闲鱼API (国内直连)
└────────────────────┘
          │
          │ 有新商品
          ▼
┌────────────────────┐
│ Server酱 API       │  国内直连 sctapi.ftqq.com
└────────────────────┘
          │
          │ 微信服务号推送
          ▼
主力机微信（随身携带）
弹出通知 🔔
```

---

## 🚀 一步步来

### 第1步：备用机下载 Termux（国内直链）

**推荐：直接下国内网站的安装包**

打开 https://www.termux.com.cn/ → 页面上有百度网盘/夸克网盘链接，下载 APK 装上。

或者在 **酷安** 搜 "Termux" 也能找到。

**不要从 F-Droid / GitHub 下**，那两个国内打不开。

装完打开，屏幕上会出现 `$` 提示符，输个回车就行。

### 第2步：备用机一键装环境

打开 Termux，**复制粘贴这一整行，回车**：

```bash
pkg update -y && pkg upgrade -y && pkg install -y python git cronie && pip install --quiet requests
```

跑个 2-3 分钟，看到 `$` 提示符就好了。

**(可选) 换清华镜像加速**——如果 pkg 很慢的话：
```bash
sed -i 's|https://termux.dev/pkg|https://mirrors.tuna.tsinghua.edu.cn/termux|g' /data/data/com.termux/files/usr/etc/apt/sources.list
pkg update -y
```

### 第3步：主力机注册 Server酱（微信扫码，30秒）

1. 主力机微信扫这个二维码（或者浏览器打开 **https://sct.ftqq.com** 用微信扫码登录）
2. 登录后点菜单的 **「SendKey」**
3. 会看到一串以 `SCU` 开头的密钥（类似 `SCU88abcd1234efgh5678ijklmnop99`）
4. **长按复制这串密钥**

免费版每天 5 条推送，一次合并推一条新商品摘要，够用。如果以后不够了可以付费升级（9.9元/月）。

### 第4步：把脚本放到备用机

在备用机 Termux 里执行：

```bash
# 创建目录
mkdir -p ~/xianyu-monitor && cd ~/xianyu-monitor

# 允许 Termux 访问手机存储 (方便你从电脑拷文件)
termux-setup-storage
# 手机弹出权限请求, 点允许
```

然后把电脑 D 盘的 `monitor.py` 和 `config.json` 拷到手机的 `~/xianyu-monitor/` 目录下。

**怎么拷？最简单的方法：**
- 手机插电脑 → USB 文件传输模式 → 把两个文件复制进去
- 或者微信文件传输助手发到手机 → Termux 里执行：
  ```bash
  cp ~/storage/shared/Downloads/monitor.py ~/xianyu-monitor/
  cp ~/storage/shared/Downloads/config.json ~/xianyu-monitor/
  ```

### 第5步：改 config.json（在备用机上 nano 编辑）

```bash
cd ~/xianyu-monitor
nano config.json
```

改成这样（填你自己的内容）：

```json
{
  "keywords": ["iPhone 15", "大疆 Osmo Pocket 3", "iPad 2024"],
  "price_min": 1000,
  "price_max": 5000,
  "max_pages": 2,
  "serverchan_key": "SCU88abcd1234efgh5678ijklmnop99"
}
```

**操作：**
1. 把关键词改成你想搜的商品
2. 价格范围改好
3. **serverchan_key 填你第3步复制的那串 SCU 开头的密钥**
4. 按 `Ctrl+O` 保存 → 回车确认 → `Ctrl+X` 退出 nano

### 第6步：手动测试一下

```bash
cd ~/xianyu-monitor && python3 monitor.py
```

看终端输出：
- ✅ 没有报错 → 成功
- ✅ 主力机微信收到"Server酱"服务号推送（可能是空消息，因为你搜的范围暂时没新商品）
- ❌ 如果报错 → 看最后几行红色错误，截图发给我

### 第7步：设置定时自动跑（每10分钟一次）

测试OK之后，复制粘贴这三行：

```bash
# 定时任务脚本
echo 'cd ~/xianyu-monitor && python3 monitor.py >> monitor.log 2>&1' > ~/run-xianyu.sh && chmod +x ~/run-xianyu.sh

# 加入 crontab (每10分钟)
(crontab -l 2>/dev/null; echo "*/10 * * * * ~/run-xianyu.sh") | crontab -

# 启动定时服务
sv enable cronie && sv up cronie
```

### 第8步：备用机电池设置（重要！）

备用机插着充电，还要做这些设置防止系统杀后台：

| 品牌 | 设置路径 |
|------|----------|
| 小米 | 设置→电池→省电策略→Termux选"无限制" |
| 华为 | 设置→电池→启动管理→Termux允许后台活动 |
| OPPO/vivo | 设置→电池→后台冻结/耗电保护→Termux白名单 |
| 三星 | 设置→电池和设备维护→电池→后台使用限制→Termux不限制 |

**打开自动启动：** 设置→应用管理→Termux→自启动开关打开

---

## 📲 主力机这边要做什么？

**什么都不用做**。就扫个码注册 Server酱就行，微信会自动收到服务号推送。

收到通知后，点开消息里的商品链接，直接跳到闲鱼 APP 里看详情。

---

## 🛠️ 日常运维命令

```bash
cd ~/xianyu-monitor

# 手动跑一次测试
python3 monitor.py

# 看运行日志 (看最后20行)
tail -20 monitor.log

# 实时看日志 (按 Ctrl+C 退出)
tail -f monitor.log

# 检查定时任务有没有在跑
crontab -l

# 重启定时服务
sv restart cronie

# 修改关键词/价格
nano config.json   # 改完 Ctrl+O 保存, Ctrl+X 退出

# 清空已推送记录 (重新开始, 下次会把之前推过的也再推一遍)
rm seen.json
```

---

## 📊 Server酱 额度说明

| 版本 | 费用 | 每日限额 | 够不够 |
|------|------|----------|--------|
| 免费版 | 0 元 | **5 条/天** | ✅ 一次合并推一条, 一天50次运行才用5条, 远远够 |
| 付费版 | 9.9元/月 | 不限 | 捡漏狂人/商家用 |

脚本已经做了**合并推送**——一轮里发现 N 条新商品，只推 1 条消息。所以免费版 5 条完全够用。

---

## ❓ 常见问题

### Q: Termux 里 pkg 装包很慢？
换清华镜像，见第2步末尾那条命令。

### Q: Server酱没收到推送？
1. 确认 config.json 里的 serverchan_key 是 SCU 开头、复制完整了
2. 手动跑一次 `python3 monitor.py`，看日志里有没有 "Server酱 推送成功"
3. 微信里搜 "Server酱" 看看服务号关注了没

### Q: 闲鱼 API 报错 "签名错误"？
闲鱼偶尔会升级反爬。打开 https://sct.ftqq.com 找客服/群，或者联系我更新 monitor.py 里的签名算法。

### Q: 备用机重启后还会自动跑吗？
✅ cronie 服务已经 `sv enable` 了，会开机自启。但有些系统会杀后台，建议开机后手动开一下 Termux 放一边。

### Q: 主力机和备用机不在同一个 Wi-Fi 下？
**没关系！** Server酱 是云端转发的，主力机用 4G/任何网络都能收到。

### Q: 我想加更多关键词？
```bash
cd ~/xianyu-monitor
nano config.json
```
改 `"keywords": ["iPhone 15", "新关键词1", "新关键词2"]`，保存退出就行。

---

## 📁 备用机里的文件结构

```
~/xianyu-monitor/
├── monitor.py          # 主脚本 (别改)
├── config.json          # 你的配置 (改这里的关键词/价格/key)
├── requirements.txt     # 依赖 (别改)
├── seen.json            # 自动生成: 已推送商品记录
└── monitor.log          # 运行日志

~/run-xianyu.sh          # 定时任务脚本
```

---

祝你捡到好货！🎣💰
