#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
闲鱼关键词/价格监控脚本
运行环境: GitHub Actions (免费定时执行)
功能:
  1. 按配置的关键词搜索闲鱼
  2. 按价格范围过滤
  3. 与历史记录对比去重
  4. 推送新发布的商品到手机 (ntfy.sh / Telegram)

作者: 给你写监控的那个助手
"""

import json
import os
import sys
import time
import hashlib
import logging
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ============================================================
# 日志配置
# ============================================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("xianyu-monitor")

# ============================================================
# 闲鱼 mtop 接口签名 & 请求
# ============================================================
MTOP_URL = "https://h5api.m.goofish.com/h5/mtop.taobao.idlemtopsearch.pc.search/1.0/"
APP_KEY = "12574478"  # 闲鱼PC端固定appKey

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": "https://www.goofish.com/",
    "Accept": "application/json",
    "Accept-Language": "zh-CN,zh;q=0.9",
}


class XianyuSearch:
    """闲鱼搜索客户端, 自动处理签名和cookie"""

    def __init__(self):
        # 自动初始化 cookie 和 token (首次访问闲鱼网页获取)
        self.session = self._build_session()
        self.cookie = self._init_cookie()
        self.token = self._extract_token(self.cookie)

    def _build_session(self):
        s = requests.Session()
        retry = Retry(total=3, backoff_factor=1, status_forcelist=[502, 503, 504])
        s.mount("https://", HTTPAdapter(max_retries=retry))
        s.mount("http://", HTTPAdapter(max_retries=retry))
        return s

    def _init_cookie(self):
        """首次访问闲鱼首页, 让服务器种下 cookie (含 _m_h5_tk)"""
        try:
            resp = self.session.get("https://www.goofish.com/", headers=HEADERS, timeout=15)
            cookies = resp.cookies.get_dict()
            cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())
            log.info(f"✅ 成功获取 cookie, 共 {len(cookies)} 个字段")
            return cookie_str
        except Exception as e:
            log.error(f"❌ 初始化 cookie 失败: {e}")
            raise

    @staticmethod
    def _extract_token(cookie_str):
        """从 cookie 中提取 _m_h5_tk 的值 (取分号分隔后的最后一段)"""
        for pair in cookie_str.split("; "):
            if pair.startswith("_m_h5_tk="):
                full_val = pair.split("=", 1)[1]
                token = full_val.split("_")[-1]  # 取最后一段
                if token:
                    log.info(f"✅ 成功提取 token (长度 {len(token)})")
                    return token
        raise RuntimeError("cookie 中找不到 _m_h5_tk, 签名无法生成")

    def _make_sign(self, data_json):
        """
        生成 mtop sign:
        sign = MD5( token + '&' + timestamp + '&' + appKey + '&' + data )
        注意闲鱼接口用的不是本地时间, 需要减去时区偏移 (约 16 小时)
        """
        timestamp = str(int(time.time() * 1000) - 16 * 60 * 60 * 1000)
        raw = f"{self.token}&{timestamp}&{APP_KEY}&{data_json}"
        sign = hashlib.md5(raw.encode("utf-8")).hexdigest()
        return timestamp, sign

    def search(self, keyword, page=1, rows=30):
        """
        搜索闲鱼商品
        返回: list[dict], 每个元素含 title / price / url / sellerId / itemId 等
        """
        payload = {
            "pageNumber": page,
            "keyword": keyword,
            "fromFilter": False,
            "rowsPerPage": rows,
            "sortValue": "",
            "sortField": "",
            "customDistance": "",
            "gps": "",
            "propValueStr": {},
            "customGps": "",
            "searchReqFromPage": "pcSearch",
            "extraFilterValue": "{}",
            "userPositionJson": "{}",
        }
        data_json = json.dumps(payload, separators=(",", ":"))

        timestamp, sign = self._make_sign(data_json)

        params = {
            "jsv": "2.7.4",
            "appKey": APP_KEY,
            "t": timestamp,
            "sign": sign,
            "api": "mtop.taobao.idlemtopsearch.pc.search",
            "v": "1.0",
            "type": "originaljson",
            "dataType": "json",
            "timeout": "20000",
            "data": data_json,
        }

        headers = {**HEADERS, "cookie": self.cookie}

        try:
            resp = self.session.get(MTOP_URL, headers=headers, params=params, timeout=15)
            resp.raise_for_status()
            body = resp.json()
        except Exception as e:
            log.error(f"❌ 搜索请求失败 [{keyword}]: {e}")
            return []

        # 闲鱼返回结构: { data: { resultList: [...] } }
        data = body.get("data") or {}
        result_list = data.get("resultList") or []

        items = []
        for item in result_list:
            try:
                # 解析商品字段
                title = item.get("title", "")
                price_info = item.get("price", {}) or {}
                price_text = price_info.get("priceText", "0")
                # 把 "199.00" / "¥199" / "面议" 转成 float (如果是面议/空则跳过价格过滤)
                price_num = self._parse_price(price_text)
                item_id = item.get("itemId") or item.get("id") or ""
                seller = item.get("nick", "")
                # 闲鱼PC端商品链接
                url = f"https://www.goofish.com/item?id={item_id}" if item_id else ""

                items.append({
                    "item_id": str(item_id),
                    "title": title,
                    "price_text": price_text,
                    "price_num": price_num,   # None = 面议/无法解析
                    "url": url,
                    "seller": seller,
                    "keyword": keyword,
                })
            except Exception as e:
                log.debug(f"跳过一条异常数据: {e}")

        log.info(f"🔍 关键词 [{keyword}] 第{page}页: 收到 {len(items)} 条商品")
        return items

    @staticmethod
    def _parse_price(text):
        """从 '¥199.00' / '199' / '面议' 等提取 float, 无法解析返回 None"""
        if not text:
            return None
        t = text.replace("¥", "").replace("￥", "").strip()
        if not t or t in ("面议", "免费", "0"):
            return None
        # 只保留数字和小数点
        import re
        match = re.search(r"(\d+\.?\d*)", t)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                return None
        return None


# ============================================================
# 推送模块
# ============================================================
class PushNotifier:
    """
    支持 4 种推送渠道 (按推荐顺序):
      1. Server酱 (国内微信推送, 最推荐! sct.ftqq.com)
      2. PushPlus (国内微信推送 pushplus.plus)
      3. ntfy.sh (需翻墙)
      4. Telegram (需翻墙)
    """

    def __init__(self, config):
        self.serverchan_key = config.get("serverchan_key", "")      # Server酱 SendKey
        self.pushplus_token = config.get("pushplus_token", "")     # PushPlus token
        self.ntfy_topic = config.get("ntfy_topic", "")
        self.tg_bot_token = config.get("tg_bot_token", "")
        self.tg_chat_id = config.get("tg_chat_id", "")

    def send(self, title, body, url=None):
        """向所有已配置的通道推送一条消息"""
        success = False

        # ==== 国内优先 ====
        if self.serverchan_key:
            if self._push_serverchan(title, body, url):
                success = True

        if self.pushplus_token:
            if self._push_pushplus(title, body, url):
                success = True

        # ==== 备用 (需翻墙) ====
        if self.ntfy_topic:
            if self._push_ntfy(title, body, url):
                success = True

        if self.tg_bot_token and self.tg_chat_id:
            if self._push_telegram(title, body, url):
                success = True

        if not success:
            log.warning("⚠️ 没有配置任何推送渠道, 新商品只会输出到日志")
            log.warning("   推荐注册 Server酱: https://sct.ftqq.com (微信扫码, 国内直连)")

        return success

    # ----------------------------------------------------------
    # Server酱 (国内微信推送, 最推荐!)
    # https://sct.ftqq.com
    # ----------------------------------------------------------
    def _push_serverchan(self, title, body, url=None):
        try:
            desp = body.replace("\n", "\n\n")  # Markdown 需要空行
            if url:
                desp += f"\n\n[点击查看商品]({url})"
            resp = requests.post(
                f"https://sctapi.ftqq.com/{self.serverchan_key}.send",
                data={"title": title, "desp": desp},
                timeout=10,
            )
            data = resp.json()
            if data.get("code") == 0:
                log.info(f"📱 Server酱(微信) 推送成功")
                return True
            else:
                log.error(f"❌ Server酱 推送失败: {data}")
                return False
        except Exception as e:
            log.error(f"❌ Server酱 推送异常: {e}")
            return False

    # ----------------------------------------------------------
    # PushPlus (国内微信推送, 备用)
    # https://www.pushplus.plus
    # ----------------------------------------------------------
    def _push_pushplus(self, title, body, url=None):
        try:
            content = body
            if url:
                content += f"\n🔗 {url}"
            resp = requests.post(
                "http://www.pushplus.plus/send",
                json={
                    "token": self.pushplus_token,
                    "title": title,
                    "content": content,
                },
                timeout=10,
            )
            data = resp.json()
            if data.get("code") == 200:
                log.info(f"📱 PushPlus(微信) 推送成功")
                return True
            else:
                log.error(f"❌ PushPlus 推送失败: {data}")
                return False
        except Exception as e:
            log.error(f"❌ PushPlus 推送异常: {e}")
            return False

    # ----------------------------------------------------------
    # ntfy.sh (需翻墙)
    # ----------------------------------------------------------
    def _push_ntfy(self, title, body, url=None):
        try:
            full_body = body
            if url:
                full_body += f"\n🔗 {url}"
            resp = requests.post(
                f"https://ntfy.sh/{self.ntfy_topic}",
                data=full_body.encode("utf-8"),
                headers={
                    "Title": title.encode("utf-8"),
                    "Tags": "fish,fishing",
                    "Priority": "high",
                    "Click": url or "",
                },
                timeout=10,
            )
            resp.raise_for_status()
            log.info(f"📱 ntfy 推送成功")
            return True
        except Exception as e:
            log.error(f"❌ ntfy 推送失败 (需要翻墙?): {e}")
            return False

    # ----------------------------------------------------------
    # Telegram (需翻墙)
    # ----------------------------------------------------------
    def _push_telegram(self, title, body, url=None):
        try:
            text = f"<b>{title}</b>\n\n{body}"
            if url:
                text += f"\n\n🔗 <a href='{url}'>点击查看</a>"
            resp = requests.post(
                f"https://api.telegram.org/bot{self.tg_bot_token}/sendMessage",
                json={
                    "chat_id": self.tg_chat_id,
                    "text": text,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": True,
                },
                timeout=10,
            )
            resp.raise_for_status()
            log.info(f"📱 Telegram 推送成功")
            return True
        except Exception as e:
            log.error(f"❌ Telegram 推送失败 (需要翻墙?): {e}")
            return False


# ============================================================
# 配置 & 历史记录
# ============================================================
BASE_DIR = Path(__file__).resolve().parent
SEEN_FILE = BASE_DIR / "seen.json"   # 已推送过的商品ID, 用于去重
CONFIG_FILE = BASE_DIR / "config.json"


def load_config():
    """加载用户配置"""
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    # GitHub Actions 环境下也可以从 secrets 读取
    return {
        "keywords": [k for k in os.environ.get("KEYWORDS", "").split("|") if k],
        "price_min": float(os.environ.get("PRICE_MIN", "0")),
        "price_max": float(os.environ.get("PRICE_MAX", "999999")),
        "ntfy_topic": os.environ.get("NTFY_TOPIC", ""),
        "tg_bot_token": os.environ.get("TG_BOT_TOKEN", ""),
        "tg_chat_id": os.environ.get("TG_CHAT_ID", ""),
        "max_pages": int(os.environ.get("MAX_PAGES", "2")),
    }


def load_seen():
    if SEEN_FILE.exists():
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def save_seen(seen_set):
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(list(seen_set), f, ensure_ascii=False, indent=2)


# ============================================================
# 主流程
# ============================================================
def match_filters(item, cfg):
    """判断一条商品是否符合价格/关键词等条件"""
    pmin = cfg.get("price_min", 0) or 0
    pmax = cfg.get("price_max", 999999) or 999999
    pnum = item["price_num"]
    # 如果价格可以解析, 则必须在范围内
    if pnum is not None:
        if pnum < pmin or pnum > pmax:
            return False
    return True


def run_once():
    log.info("=" * 50)
    log.info("🎣 闲鱼监控启动")
    log.info("=" * 50)

    cfg = load_config()
    keywords = cfg.get("keywords", [])
    if not keywords:
        log.error("❌ 没有配置任何关键词, 请在 config.json 或环境变量 KEYWORDS 中设置")
        sys.exit(1)

    log.info(f"📋 监控关键词: {keywords}")
    log.info(f"💰 价格范围: ¥{cfg.get('price_min', 0)} ~ ¥{cfg.get('price_max', '∞')}")
    log.info(f"📡 推送: Server酱={'yes' if cfg.get('serverchan_key') else 'no'} | PushPlus={'yes' if cfg.get('pushplus_token') else 'no'}")
    log.info(f"📡       ntfy={'yes' if cfg.get('ntfy_topic') else 'no'} | TG={'yes' if cfg.get('tg_bot_token') else 'no'}")

    # 1. 初始化搜索客户端
    try:
        searcher = XianyuSearch()
    except Exception as e:
        log.error(f"❌ 初始化闲鱼搜索失败: {e}")
        sys.exit(1)

    # 2. 加载历史已推送
    seen = load_seen()
    log.info(f"📚 历史已推送: {len(seen)} 条")

    # 3. 搜索所有关键词
    notifier = PushNotifier(cfg)
    new_items = []  # 先收集所有新商品, 最后合并推一条 (节省免费额度)

    for kw in keywords:
        max_pages = cfg.get("max_pages", 2)
        for page in range(1, max_pages + 1):
            items = searcher.search(kw, page=page)
            for item in items:
                # 跳过已推送
                if item["item_id"] in seen:
                    continue
                # 跳过不符合价格
                if not match_filters(item, cfg):
                    log.debug(f"💸 价格不匹配, 跳过: [{item['price_text']}] {item['title'][:30]}")
                    continue

                # 新商品! 加入列表等最后统一推送
                new_items.append(item)
                seen.add(item["item_id"])

            # 每个请求之间稍微停一下, 避免被限流
            time.sleep(2)

    # 4. 合并推送 (一次发多条 → 省 Server酱/PushPlus 额度)
    if new_items:
        if len(new_items) == 1:
            # 只有一条, 正常推
            item = new_items[0]
            title = f"🎣 闲鱼新货: {item['title'][:35]}"
            body = (
                f"🔑 关键词: {item['keyword']}\n"
                f"💰 价格: {item['price_text']}\n"
                f"🧑‍💼 卖家: {item['seller']}"
            )
            notifier.send(title, body, item["url"])
        else:
            # 多条合并成一条推送
            title = f"🎣 闲鱼上新 {len(new_items)} 条好货!"
            body_parts = []
            for i, item in enumerate(new_items, 1):
                body_parts.append(
                    f"**{i}. {item['title'][:40]}**\n"
                    f"   💰 {item['price_text']} · 🔑 {item['keyword']}\n"
                    f"   🔗 [查看商品]({item['url']})"
                )
            body = "\n\n".join(body_parts)
            notifier.send(title, body)
    else:
        log.info("😅 本次没有新商品, 下次再看")

    # 5. 保存历史
    save_seen(seen)
    log.info(f"✅ 本次发现 {len(new_items)} 条新商品, 累计已记录 {len(seen)} 条")
    log.info("=" * 50)


if __name__ == "__main__":
    try:
        run_once()
    except KeyboardInterrupt:
        log.info("👋 手动退出")
    except Exception as e:
        log.error(f"💥 未预期异常: {e}", exc_info=True)
        sys.exit(1)
