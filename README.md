# 🎣 闲鱼关键词/价格实时监控

> 完全零成本方案，用 GitHub Actions 免费定时跑，推送到你手机上。电脑不用开，路由器不用刷，躺着就能捡漏。

---

## ✅ 这个方案能干嘛

- 🔍 **设置多个关键词**：比如 "iPhone 15"、"大疆 Osmo"、"iPad Pro 2024"
- 💰 **设置价格范围**：只推送 ¥1000-5000 之间的商品
- 🚫 **自动去重**：同一个商品只推一次
- 📱 **实时推送手机**：新商品一出来就响通知
- ⏰ **10分钟一查**：GitHub Actions 定时自动运行
- 🌙 **完全零成本**：GitHub 公开仓库免费额度足够用

## 📦 你的硬件条件

| 条件 | 状态 |
|------|------|
| 电脑需要开着 | ❌ 不需要 |
| 路由器要刷固件 | ❌ 不需要 |
| 手机要常开充电 | ✅ 收到就行 |
| 需要花钱 | ❌ 零成本 |

---

## 🚀 5步上手

### 第1步：注册 GitHub 账号

去 https://github.com/signup 注册一个账号（国内访问慢的话开个梯子）。

### 第2步：创建一个仓库

1. 右上角 `+` → `New repository`
2. Repository name 随便起，比如 `xianyu-monitor`
3. **一定要选 Public**（私有仓库免费额度少一半）
4. **勾选 Add a README file**
5. 点 `Create repository`

### 第3步：把代码上传上去

最简单的方式：**在 GitHub 网页上直接创建文件**。

点仓库页面的 `Add file` → `Create new file`，然后把下面每个文件名和内容分别创建进去：

#### 📄 文件1: `monitor.py`
（内容就是本项目的 monitor.py，直接复制粘贴）

#### 📄 文件2: `config.json`
（内容就是本项目的 config.json，直接复制粘贴，然后改里面的关键词和价格）

#### 📄 文件3: `requirements.txt`
（内容就是本项目的 requirements.txt）

#### 📄 文件4: `.github/workflows/xianyu-monitor.yml`
⚠️ 注意：路径要对！点 `Add file` → `Create new file`，文件名填 `.github/workflows/xianyu-monitor.yml`，GitHub 会自动创建目录。内容直接复制粘贴。

### 第4步：配置手机推送（二选一）

#### 方案A：ntfy.sh（最推荐，完全免费无需注册）

1. 想一个随机字符串当你的专属订阅号，比如 `fish-wangwu-88`（随便想，没人知道就行）
2. 手机下载 APP：
   - iOS: App Store 搜 "ntfy" 或打开 https://apps.apple.com/us/app/ntfy/id1625347656
   - Android: Google Play 搜 "ntfy" 或打开 https://play.google.com/store/apps/details?id=io.heckel.ntfy
3. 打开 APP → 添加订阅 → 填你想的那个字符串（比如 `fish-wangwu-88`）→ 保存
4. 回到 GitHub 仓库，**Settings → Secrets and variables → Actions → New repository secret**
   - Name: `NTFY_TOPIC`
   - Value: `fish-wangwu-88`（你想的那个字符串）
   - 点 `Add secret`

#### 方案B：Telegram Bot（如果你用 Telegram）

1. Telegram 搜 `@BotFather`，发送 `/newbot`，按提示创建一个机器人，拿到 `token`
2. 给你的新机器人发一条消息（比如发个 "hi"）
3. Telegram 搜 `@userinfobot`，它会自动回复你的 `chat_id`
4. 到 GitHub Settings → Secrets 里加两个：
   - `TG_BOT_TOKEN` = BotFather 给你的 token
   - `TG_CHAT_ID` = userinfobot 给你的 chat_id

### 第5步：跑起来！

1. 回到 GitHub 仓库主页
2. 点 **Actions** 标签
3. 左边选 **"闲鱼商品监控"**
4. 点 **Run workflow** 按钮（手动触发一次试试）
5. 等 1-2 分钟，能看到运行日志

以后 **每10分钟** GitHub 自动跑一次，发现新商品就推送到你手机！

---

## 🛠️ 改配置

### 方式1：改 config.json（推荐）

直接在 GitHub 仓库里点 `config.json` 文件 → 右上 **铅笔图标**编辑 → 改完点 **Commit changes**。

改完下次运行就生效。

### 方式2：改 Secrets

Settings → Secrets and variables → Actions → 点已有 secret 的铅笔图标改值。适合不想让别人看到的推送配置。

### 配置项说明

```json
{
  "keywords": ["iPhone 15", "iPad Pro 2024"],   // 搜什么商品，可以多个
  "price_min": 1000,                            // 最低价格（元）
  "price_max": 5000,                             // 最高价格（元）
  "max_pages": 2,                                // 每个关键词翻几页（1-3，多了易限流）
  "ntfy_topic": "fish-wangwu-88",                // ntfy 订阅号
  "tg_bot_token": "",                            // Telegram bot token
  "tg_chat_id": ""                               // Telegram chat id
}
```

---

## ❓ 常见问题

### Q: GitHub Actions 免费额度够不够？
公开仓库**完全免费**，没有时间限制，随便用。私有仓库每月2000分钟，建议改成每20分钟跑一次（cron: `*/20 * * * *`）。

### Q: 为什么没有推送到我手机？
1. 先去 Actions 标签看运行日志有没有报错
2. 如果 ntfy：确认手机 APP 里订阅的 topic 和你配的完全一样
3. 如果 Telegram：确认 bot token 和 chat_id 都对
4. 也可能是你搜的关键词+价格范围内暂时没人发布，等一等

### Q: 我搜的关键词没结果怎么办？
闲鱼的关键词搜索和APP里不一样，试试：
- 用更简单的词（比如 "iPhone" 而不是 "iPhone 15 Pro Max 256G"）
- 把 `max_pages` 改成 3 或 4

### Q: 会不会封号？
不会。脚本只做搜索请求，不登录不发布。但闲鱼偶尔会调整接口，可能一段时间抓不到数据了，这时需要更新一下签名算法（提 issue 或者用 apify 付费方案）。

### Q: 手机APP一直要开着吗？
不需要。ntfy/Telegram 推送会通过系统通知进来，手机解锁就能看到，关掉 APP 也能收到。

### Q: 想加更多关键词？
直接在 config.json 里加就行：
```json
"keywords": ["iPhone 15", "iPad Pro 2024", "大疆 Osmo Pocket 3", "MacBook Air M2"]
```

---

## 📁 项目结构

```
xianyu-monitor/
├── monitor.py              # 主监控脚本（签名+搜索+过滤+推送）
├── config.json              # 你的关键词/价格配置
├── requirements.txt         # Python 依赖（只有 requests）
├── seen.json                # 自动生成：已推送商品记录（去重用）
└── .github/
    └── workflows/
        └── xianyu-monitor.yml   # GitHub Actions 定时配置
```

## 🔧 高级：GitHub Actions cron 表达式速查

| 频率 | cron |
|------|------|
| 每5分钟 | `*/5 * * * *` |
| 每10分钟 | `*/10 * * * *` |
| 每15分钟 | `*/15 * * * *` |
| 每小时整点 | `0 * * * *` |
| 每天早上9点 | `0 1 * * *`（UTC）|

注意 GitHub Actions 用 **UTC 时区**，北京时间 = UTC + 8。

---

## 💡 如果这个方案不稳定了

闲鱼偶尔会升级反爬。如果哪天脚本跑不通了：

1. 先看 Actions 日志的错误信息
2. 试试把 User-Agent 里的 Chrome 版本号更新到最新
3. 或者用 **付费方案**：
   - [Apify 闲鱼爬虫](https://apify.com/unitbytes/goofish-xianyu-search-scraper) - $1.60/1000次
   - [ai-goofish-monitor 云平台](https://usagi-org.github.io/ai-goofish-monitor/) - 即将内测
   - 淘宝搜 "闲鱼监控" - 9.9元买断软件

---

祝你捡到好货！🎣💰
