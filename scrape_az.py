"""抓取微博 + 抖音热门内容中含「啊这」的评论，导出到 Excel。"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path
from typing import Any

import requests
from openpyxl import Workbook
from openpyxl.utils import get_column_letter

API_KEY = "kMsQD9sg026lpmTPLZ/Fmzr3KTnecIJusjT+nmuBZt/jlVawLF2OeAy1DQ=="
BASE = "https://api.tikhub.io"
HEADERS = {"Authorization": f"Bearer {API_KEY}", "accept": "application/json"}
KEYWORD = "啊这"
KEYWORD_PATTERN = re.compile(r"啊[，,\s…\.]*这")
RAW_DIR = Path("scrape_data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)

WEIBO_POST_LIMIT = 100
WEIBO_COMMENT_PAGES = 15
DOUYIN_POST_LIMIT = 80
DOUYIN_COMMENT_PAGES = 15
COMMENT_PAGE_SIZE = 50
SLEEP = 0.25

TAG_RE = re.compile(r"<[^>]+>")


def strip_html(text: str | None) -> str:
    if not text:
        return ""
    no_tag = TAG_RE.sub("", text)
    return no_tag.replace("​", "").strip()


def get(path: str, params: dict[str, Any] | None = None, cache_name: str | None = None) -> dict[str, Any]:
    url = f"{BASE}{path}"
    for attempt in range(3):
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=60)
            if r.status_code == 200:
                data = r.json()
                if cache_name:
                    (RAW_DIR / cache_name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                return data
            else:
                print(f"  ! HTTP {r.status_code} on {path} {params}", flush=True)
        except Exception as e:
            print(f"  ! {e} on {path} {params}", flush=True)
        time.sleep(1 + attempt)
    return {}


# --- 微博 ---


def fetch_weibo_hot_posts(limit: int) -> list[dict[str, Any]]:
    posts: list[dict[str, Any]] = []
    seen: set[str] = set()
    for ranking in ("hour", "yesterday", "day_before", "week", "male", "female"):
        if len(posts) >= limit * 2:
            break
        max_id = "0"
        for page in range(10):
            if len(posts) >= limit * 2:
                break
            d = get(
                "/api/v1/weibo/web_v2/fetch_hot_ranking_timeline",
                params={"ranking_type": ranking, "max_id": max_id, "count": 20},
                cache_name=f"wb_hot_{ranking}_{page}.json",
            )
            statuses = (d.get("data") or {}).get("statuses") or []
            if not statuses:
                break
            for s in statuses:
                sid = s.get("idstr") or str(s.get("id") or "")
                if not sid or sid in seen:
                    continue
                seen.add(sid)
                posts.append(
                    {
                        "platform": "weibo",
                        "post_id": sid,
                        "ranking": ranking,
                        "author": (s.get("user") or {}).get("screen_name", ""),
                        "comment_count": s.get("comments_count", 0),
                        "like_count": s.get("attitudes_count", 0),
                        "repost_count": s.get("reposts_count", 0),
                        "text": strip_html(s.get("text_raw") or s.get("text") or ""),
                        "url": f"https://weibo.com/{(s.get('user') or {}).get('id', '')}/{s.get('mblogid', '')}",
                    }
                )
            max_id = str((d.get("data") or {}).get("max_id") or "")
            if not max_id or max_id == "0":
                break
            time.sleep(SLEEP)
    posts.sort(key=lambda p: p["comment_count"], reverse=True)
    return posts[:limit]


def fetch_weibo_comments(post_id: str, pages: int) -> list[dict[str, Any]]:
    comments: list[dict[str, Any]] = []
    max_id = ""
    for page in range(pages):
        params: dict[str, Any] = {"id": post_id, "count": COMMENT_PAGE_SIZE}
        if max_id:
            params["max_id"] = max_id
        d = get(
            "/api/v1/weibo/web_v2/fetch_post_comments",
            params=params,
            cache_name=f"wb_cmt_{post_id}_{page}.json",
        )
        data = d.get("data") or {}
        items = data.get("data") or []
        if not items:
            break
        for c in items:
            comments.append(
                {
                    "comment_id": c.get("idstr") or str(c.get("id") or ""),
                    "user": (c.get("user") or {}).get("screen_name", ""),
                    "text": strip_html(c.get("text") or ""),
                    "like_count": c.get("like_counts") or c.get("like_count") or 0,
                    "created_at": c.get("created_at", ""),
                }
            )
        max_id = str(data.get("max_id") or "")
        if not max_id or max_id == "0":
            break
        time.sleep(SLEEP)
    return comments


# --- 抖音 ---


def fetch_douyin_videos(limit: int) -> list[dict[str, Any]]:
    videos: list[dict[str, Any]] = []
    seen: set[str] = set()

    # 1) home_feed 多次刷新（每次给 2 个高互动视频）
    for idx in range(120):
        if len(videos) >= limit * 2:
            break
        d = get(
            "/api/v1/douyin/web/fetch_home_feed",
            params={"count": 30, "refresh_index": idx},
            cache_name=f"dy_feed_{idx}.json",
        )
        al = (d.get("data") or {}).get("aweme_list") or []
        for a in al:
            aid = a.get("aweme_id") or ""
            if not aid or aid in seen:
                continue
            seen.add(aid)
            stats = a.get("statistics") or {}
            videos.append(
                {
                    "platform": "douyin",
                    "post_id": aid,
                    "ranking": f"home_feed_{idx}",
                    "author": (a.get("author") or {}).get("nickname", ""),
                    "comment_count": stats.get("comment_count", 0),
                    "like_count": stats.get("digg_count", 0),
                    "repost_count": stats.get("share_count", 0),
                    "text": (a.get("desc") or "").strip(),
                    "url": f"https://www.douyin.com/video/{aid}",
                }
            )
        time.sleep(SLEEP)
    # 评论数排序
    videos.sort(key=lambda v: v["comment_count"], reverse=True)
    return videos[:limit]


def fetch_douyin_comments(aweme_id: str, pages: int) -> list[dict[str, Any]]:
    comments: list[dict[str, Any]] = []
    cursor = 0
    for page in range(pages):
        d = get(
            "/api/v1/douyin/web/fetch_video_comments",
            params={"aweme_id": aweme_id, "cursor": cursor, "count": COMMENT_PAGE_SIZE},
            cache_name=f"dy_cmt_{aweme_id}_{page}.json",
        )
        data = d.get("data") or {}
        items = data.get("comments") or []
        if not items:
            break
        for c in items:
            comments.append(
                {
                    "comment_id": c.get("cid") or "",
                    "user": (c.get("user") or {}).get("nickname", ""),
                    "text": (c.get("text") or "").strip(),
                    "like_count": c.get("digg_count", 0),
                    "created_at": c.get("create_time", ""),
                }
            )
        if not data.get("has_more"):
            break
        cursor = data.get("cursor") or cursor + COMMENT_PAGE_SIZE
        time.sleep(SLEEP)
    return comments


# --- 主流程 ---


def run() -> None:
    print(f"[1/4] 抓取微博热门博文（目标 {WEIBO_POST_LIMIT} 条）...", flush=True)
    weibo_posts = fetch_weibo_hot_posts(WEIBO_POST_LIMIT)
    print(f"  得到 {len(weibo_posts)} 条微博", flush=True)

    print(f"[2/4] 抓取抖音热门视频（目标 {DOUYIN_POST_LIMIT} 条）...", flush=True)
    douyin_videos = fetch_douyin_videos(DOUYIN_POST_LIMIT)
    print(f"  得到 {len(douyin_videos)} 条抖音视频", flush=True)

    rows: list[dict[str, Any]] = []

    print(f"[3/4] 抓取微博评论并过滤含「{KEYWORD}」的评论...", flush=True)
    for i, p in enumerate(weibo_posts, 1):
        cmts = fetch_weibo_comments(p["post_id"], WEIBO_COMMENT_PAGES)
        hits = [c for c in cmts if KEYWORD_PATTERN.search(c["text"])]
        print(f"  ({i}/{len(weibo_posts)}) weibo {p['post_id']} 评论 {len(cmts)} 命中 {len(hits)}", flush=True)
        for c in hits:
            rows.append(
                {
                    "平台": "微博",
                    "正文ID": p["post_id"],
                    "正文作者": p["author"],
                    "正文评论数": p["comment_count"],
                    "正文点赞数": p["like_count"],
                    "正文链接": p["url"],
                    "正文内容": p["text"],
                    "命中评论ID": c["comment_id"],
                    "评论用户": c["user"],
                    "评论点赞数": c["like_count"],
                    "评论时间": c["created_at"],
                    "评论内容": c["text"],
                }
            )

    print(f"[3/4] 抓取抖音评论并过滤含「{KEYWORD}」的评论...", flush=True)
    for i, v in enumerate(douyin_videos, 1):
        cmts = fetch_douyin_comments(v["post_id"], DOUYIN_COMMENT_PAGES)
        hits = [c for c in cmts if KEYWORD_PATTERN.search(c["text"])]
        print(f"  ({i}/{len(douyin_videos)}) douyin {v['post_id']} 评论 {len(cmts)} 命中 {len(hits)}", flush=True)
        for c in hits:
            rows.append(
                {
                    "平台": "抖音",
                    "正文ID": v["post_id"],
                    "正文作者": v["author"],
                    "正文评论数": v["comment_count"],
                    "正文点赞数": v["like_count"],
                    "正文链接": v["url"],
                    "正文内容": v["text"],
                    "命中评论ID": c["comment_id"],
                    "评论用户": c["user"],
                    "评论点赞数": c["like_count"],
                    "评论时间": c["created_at"],
                    "评论内容": c["text"],
                }
            )

    print(f"[4/4] 导出 Excel...共 {len(rows)} 条命中评论", flush=True)
    out_path = Path("scrape_data/啊这_评论_v2.xlsx")
    wb = Workbook()
    ws = wb.active
    ws.title = "啊这评论"
    headers = [
        "平台",
        "正文ID",
        "正文作者",
        "正文评论数",
        "正文点赞数",
        "正文链接",
        "正文内容",
        "命中评论ID",
        "评论用户",
        "评论点赞数",
        "评论时间",
        "评论内容",
    ]
    ws.append(headers)
    for r in rows:
        ws.append([r.get(h, "") for h in headers])
    widths = [6, 22, 16, 10, 10, 50, 60, 22, 16, 10, 22, 60]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    wb.save(out_path)
    print(f"  已保存 -> {out_path}", flush=True)


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        print("中断", file=sys.stderr)
        sys.exit(1)
