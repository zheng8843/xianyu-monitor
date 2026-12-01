#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
闲鱼监控脚本 (Apify 版)
运行在 GitHub Actions (免费定时), 调用 Apify 闲鱼搜索 API (已处理好风控/海外IP),
新商品推送到微信 (Server酱)。

核心: 用 Apify 的 onlyNew 去重 (云端记住已见过的商品ID, 重复不收费)。
"""

import json
import os
import sys
import logging

import requests
from apify_client import ApifyClient

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("xianyu")

ACTOR = "unitbytes/goofish-xianyu-search-scraper"


def load_config():
    base = os.path.dirname(os.path.abspath(__file__))
    cfg = {}
    cfg_file = os.path.join(base, "config.json")
    if os.path.exists(cfg_file):
        with open(cfg_file, encoding="utf-8") as f:
            cfg = json.load(f)
    # 敏感信息优先从环境变量 (GitHub Secrets) 读
    cfg["apify_token"] = os.environ.get("APIFY_TOKEN", "") or cfg.get("apify_token", "")
    cfg["serverchan_key"] = os.environ.get("SERVERCHAN_KEY", "") or cfg.get("serverchan_key", "")
    return cfg


def push_serverchan(key, title, body):
    if not key:
        log.warning("未配置 Server酱 key, 新商品只打印到日志")
        print("=" * 50)
        print(title)
        print(body)
        print("=" * 50)
        return
    try:
        r = requests.post(
            f"https://sctapi.ftqq.com/{key}.send",
            data={"title": title, "desp": body.replace("\n", "\n\n")},
            timeout=10,
        )
        log.info("Server酱返回: %s", r.json())
    except Exception as e:
        log.error("Server酱推送失败: %s", e)


def main():
    cfg = load_config()
    if not cfg.get("apify_token"):
        log.error("缺少 apify_token (Apify 的 API token)")
        sys.exit(1)
    keywords = cfg.get("keywords") or []
    if not keywords:
        log.error("缺少 keywords")
        sys.exit(1)

    client = ApifyClient(cfg["apify_token"])

    run_input = {
        "keywords": keywords,
        "detailLevel": "summary",
        "sort": "newest",
        "maxItemsPerKeyword": int(cfg.get("max_items_per_keyword", 20)),
        "onlyNew": True,
        "monitorStateName": "goofish-watchlist-state",
        "proxyConfiguration": {
            "useApifyProxy": True,
            "apifyProxyGroups": ["RESIDENTIAL"],
            "apifyProxyCountry": "HK",
        },
    }
    if cfg.get("price_min") is not None:
        run_input["priceMin"] = cfg["price_min"]
    if cfg.get("price_max") is not None:
        run_input["priceMax"] = cfg["price_max"]

    log.info("调用 Apify 搜索: %s", keywords)
    run = client.actor(ACTOR).call(run_input=run_input)
    # 新版 apify-client 返回 Run 对象, 旧版返回 dict, 两种都兼容
    if isinstance(run, dict):
        ds_id = run.get("defaultDatasetId")
    else:
        ds_id = getattr(run, "default_dataset_id", None) or getattr(run, "defaultDatasetId", None)
    items = list(client.dataset(ds_id).iterate_items()) if ds_id else []
    log.info("返回 %d 条新商品", len(items))

    if not items:
        log.info("本次无新商品")
        return

    lines = []
    for it in items:
        title = it.get("title") or ""
        price = it.get("price") or ""
        iid = it.get("itemId") or it.get("id") or ""
        url = it.get("url") or (f"https://www.goofish.com/item?id={iid}" if iid else "")
        seller = it.get("sellerName") or ""
        lines.append(f"标题: {title}\n价格: {price}  卖家: {seller}\n{url}")

    if len(items) == 1:
        push_serverchan(cfg.get("serverchan_key"), f"闲鱼新货: {items[0].get('title', '')[:30]}", lines[0])
    else:
        body = "\n\n".join(f"{i + 1}. {ln}" for i, ln in enumerate(lines))
        push_serverchan(cfg.get("serverchan_key"), f"闲鱼上新 {len(items)} 条", body)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log.error("运行异常: %s", e, exc_info=True)
        sys.exit(1)
