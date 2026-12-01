# 🎣 闲鱼监控（GitHub Actions + Apify 版）

> 免费云服务器定时跑 + Apify 现成爬虫（已处理好闲鱼风控）+ 微信推送。
> 电脑不用开，路由器不用刷，备用机都不用了。有翻墙环境即可配置。

---

## 方案原理

```
GitHub Actions（免费云，每30分钟）
        ↓ 调用
Apify 闲鱼搜索 API（免费额度 $5/月，已处理风控/海外IP）
        ↓ 返回新商品
微信（Server酱服务号推送）
```

**关键优势**：Apify 的爬虫已经解决了闲鱼的登录验证和风控（这就是之前自己写脚本"0 个字段"失败的根因），而且 `onlyNew` 模式只返回新商品、重复不收费，免费额度足够日常用。

---

## 成本估算（Apify 免费额度 $5/月）

- 免费用户价格：$2.00 / 1000 条
- $5 额度 ≈ 2500 条/月
- 3 个关键词、每 30 分钟一次、每次最多 20 条新商品 → 一个月约 1000~2000 条，**免费额度够用**

---

## 落地步骤

### 第 1 步：注册 Apify，拿 API Token（需要翻墙）

1. 打开 https://console.apify.com/sign-up 注册（免费，无需信用卡，送 $5/月额度）
2. 登录后，进入 **Settings → Integrations**（或 https://console.apify.com/settings/integrations）
3. 复制你的 **Personal API token**（形如 `apify_api_xxxxxxxx`）

### 第 2 步：注册 Server酱，拿推送 Key（国内直连，无需翻墙）

1. 手机微信打开 https://sct.ftqq.com 扫码登录
2. 点 **SendKey** 页面，复制那串 `SCU` 开头的密钥

### 第 3 步：在 GitHub 建仓库（需要翻墙）

1. 打开 https://github.com/new
2. Repository name 填 `xianyu-monitor`，选 **Public**，**不要**勾选 Add README
3. 点 Create repository

### 第 4 步：把代码推上去

在你电脑上（已装 Git），打开 `D:\xianyu-monitor` 文件夹，依次执行：

```bash
git init
git add -A
git commit -m "init"
git branch -M main
git remote add origin https://github.com/你的用户名/xianyu-monitor.git
git push -u origin main
```

（`你的用户名` 换成你的 GitHub 用户名；push 时会让你在浏览器登录 GitHub 授权）

> 这些命令在电脑的 PowerShell 里执行。或者你告诉我，我帮你执行。

### 第 5 步：配置 GitHub Secrets（两个）

在仓库页面：**Settings → Secrets and variables → Actions → New repository secret**，加两个：

| Name | Value |
|------|-------|
| `APIFY_TOKEN` | 第 1 步拿到的 `apify_api_xxx` |
| `SERVERCHAN_KEY` | 第 2 步拿到的 `SCUxxx` |

### 第 6 步：改关键词和价格

在 GitHub 仓库里点 `config.json` → 铅笔图标编辑：

```json
{
  "keywords": ["iPhone 15", "大疆 Osmo", "iPad Pro 2024"],
  "price_min": 1000,
  "price_max": 5000,
  "max_items_per_keyword": 20
}
```

改成你想搜的商品、价格范围，然后点 **Commit changes**。

### 第 7 步：跑起来

1. 仓库页点 **Actions** 标签 → 选「闲鱼监控」→ **Run workflow**（手动触发一次测试）
2. 等 1~2 分钟看运行日志
3. 成功的话，手机微信会收到 Server酱 的推送

以后**每 30 分钟自动跑一次**，有符合价格的新商品就推微信。

---

## 调频率

编辑 `.github/workflows/xianyu-monitor.yml`，改 cron：

| 频率 | cron |
|------|------|
| 每 15 分钟 | `*/15 * * * *` |
| 每 30 分钟（默认） | `*/30 * * * *` |
| 每 1 小时 | `0 * * * *` |

注意：越频繁越费 Apify 额度，免费额度 $5/月，建议 30 分钟起步。

---

## 常见问题

**Q: Apify 免费额度会不会超？**
免费 $5/月。低频（30分钟+3关键词）约 1000~2000 条/月，够用。超了会在 Apify 后台看到用量，可付费或降低频率。

**Q: 微信没收到推送？**
1. 看 GitHub Actions 日志有没有报错
2. 确认 Server酱 SendKey 复制完整（SCU 开头）
3. 微信里搜索关注了「Server酱」服务号

**Q: 第一次跑报错「onlyNew」相关？**
Apify 偶尔改字段名，把 `monitor.py` 里的 `"onlyNew": True` 改成 `"monitorMode": True` 试试，或看日志报错信息告诉我。

---

祝你捡到好货！🎣💰
