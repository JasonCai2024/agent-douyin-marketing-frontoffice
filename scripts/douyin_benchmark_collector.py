#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
营销前台智能体 - 抖音博主数据采集与归档引擎 (douyin_benchmark_collector.py)
专职负责：
1. 博主主页/视频数据采集与状态感知；
2. 工作目录下以博主名建立子文件夹；
3. 以视频为单位生成标准化 Markdown 视频档案；
4. SQLite 本地数据库 (douyin_benchmarks.db) 全量结构化持久化；
5. 针对重点/高赞视频提供原声 (ori) 与规整 (arr) 口播文案一键转录并回填更新。
"""

import os
import sys
import re
import json
import sqlite3
import argparse
import datetime
import subprocess
from pathlib import Path

# 配置默认常量
REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG_FILE = REPO_ROOT / "configs" / "config.json"

DEFAULT_WORKSPACE_DIR = Path(r"E:\BaiduSyncdisk\WorkSpace\社交媒体\营销解析\抖音博主")
DEFAULT_DB_PATH = DEFAULT_WORKSPACE_DIR / "douyin_benchmarks.db"
DEFAULT_TOOL_SCRIPT = Path(r"E:\BaiduSyncdisk\WorkSpace\ForAgent\SKILLS-自媒体\skill-douyin-media-assistant\scripts\douyin_tool.py")
DEFAULT_OPENCLI_FETCHER = Path(r"E:\BaiduSyncdisk\WorkSpace\ForAgent\SKILLS-自媒体\skill-douyin-opencli-fetcher\scripts\douyin_fetcher.py")
DEFAULT_ASR_SCRIPT = Path(r"E:\BaiduSyncdisk\WorkSpace\ForAgent\SKILLS-自媒体\skill-media-asr-transcriber\scripts\media_asr.py")
DEFAULT_VIDEO_DOWNLOAD_SCRIPT = Path(r"E:\BaiduSyncdisk\WorkSpace\ForAgent\SKILLS-自媒体\skill-video-download\scripts\download_video.py")

# 规范挂载 skill-douyin-opencli-fetcher 调度核心
OPENCLI_SCRIPTS_DIR = Path(r"E:\BaiduSyncdisk\WorkSpace\ForAgent\SKILLS-自媒体\skill-douyin-opencli-fetcher\scripts")
if OPENCLI_SCRIPTS_DIR.exists() and str(OPENCLI_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(OPENCLI_SCRIPTS_DIR))

try:
    from _douyin_core import DouyinDispatcher
    from resolve_shortlink import parse_douyin_target
    HAS_OPENCLI_FETCHER = True
except Exception:
    HAS_OPENCLI_FETCHER = False

def load_config() -> dict:
    if CONFIG_FILE.exists():
        try:
            cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            dy_cfg = cfg.get("douyin", {})
            return {
                "workspace_dir": dy_cfg.get("workspace_dir") or cfg.get("workspace_dir", str(DEFAULT_WORKSPACE_DIR)),
                "database_path": dy_cfg.get("database_path") or cfg.get("database_path", str(DEFAULT_DB_PATH)),
                "default_crawl_mode": dy_cfg.get("default_crawl_mode", "update"),
                "default_turns": dy_cfg.get("default_turns", 1),
                "comments_provider": dy_cfg.get("comments_provider", "opencli"),
                "opencli_skill_path": dy_cfg.get("opencli_skill_path", str(DEFAULT_OPENCLI_FETCHER)),
                "servicehub_skill_path": dy_cfg.get("servicehub_skill_path", str(DEFAULT_TOOL_SCRIPT)),
                "asr_skill_path": dy_cfg.get("asr_skill_path", str(DEFAULT_ASR_SCRIPT)),
            }
        except Exception:
            pass
    return {
        "workspace_dir": str(DEFAULT_WORKSPACE_DIR),
        "database_path": str(DEFAULT_DB_PATH),
        "default_crawl_mode": "update",
        "default_turns": 1,
        "comments_provider": "opencli",
        "opencli_skill_path": str(DEFAULT_OPENCLI_FETCHER),
        "servicehub_skill_path": str(DEFAULT_TOOL_SCRIPT),
        "asr_skill_path": str(DEFAULT_ASR_SCRIPT),
    }

def get_db_connection(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn

def init_db(conn: sqlite3.Connection):
    cursor = conn.cursor()
    # 1. 博主表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS bloggers (
        sec_user_id TEXT PRIMARY KEY,
        nickname TEXT NOT NULL,
        unique_id TEXT,
        follower_count INTEGER DEFAULT 0,
        total_favorited INTEGER DEFAULT 0,
        aweme_count INTEGER DEFAULT 0,
        signature TEXT,
        home_url TEXT,
        user_uid TEXT,
        source TEXT,
        fetched_at TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 2. 视频明细与档案表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS videos (
        aweme_id TEXT PRIMARY KEY,
        sec_user_id TEXT NOT NULL,
        nickname TEXT NOT NULL,
        title_desc TEXT,
        tags TEXT,
        publish_date TEXT,
        publish_timestamp INTEGER,
        duration_seconds INTEGER,
        digg_count INTEGER DEFAULT 0,
        collect_count INTEGER DEFAULT 0,
        comment_count INTEGER DEFAULT 0,
        share_count INTEGER DEFAULT 0,
        save_rate REAL DEFAULT 0.0,
        share_url TEXT,
        play_url TEXT,
        cover_url TEXT,
        has_transcript INTEGER DEFAULT 0,
        transcript_ori TEXT,
        transcript_arr TEXT,
        transcript_sum TEXT,
        transcript_segments TEXT,
        md_file_path TEXT,
        author_uid TEXT,
        source TEXT,
        fetched_at TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(sec_user_id) REFERENCES bloggers(sec_user_id)
    );
    """)

    # 3. 视频一级主评论表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS video_comments (
        cid TEXT PRIMARY KEY,
        aweme_id TEXT NOT NULL,
        root_cid TEXT,
        level INTEGER DEFAULT 1,
        reply_id TEXT DEFAULT '0',
        reply_to_reply_id TEXT DEFAULT '0',
        sec_user_id TEXT,
        user_uid TEXT,
        nickname TEXT,
        text TEXT,
        digg_count INTEGER DEFAULT 0,
        reply_comment_total INTEGER DEFAULT 0,
        ip_label TEXT,
        create_time INTEGER,
        source TEXT,
        fetched_at TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(aweme_id) REFERENCES videos(aweme_id)
    );
    """)

    # 4. 视频二级评论回复表 (楼中楼)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS video_comment_replies (
        cid TEXT PRIMARY KEY,
        root_cid TEXT NOT NULL,
        aweme_id TEXT NOT NULL,
        level INTEGER DEFAULT 2,
        reply_id TEXT DEFAULT '0',
        reply_to_reply_id TEXT DEFAULT '0',
        sec_user_id TEXT,
        user_uid TEXT,
        nickname TEXT,
        text TEXT,
        digg_count INTEGER DEFAULT 0,
        reply_comment_total INTEGER DEFAULT 0,
        ip_label TEXT,
        create_time INTEGER,
        source TEXT,
        fetched_at TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(root_cid) REFERENCES video_comments(cid),
        FOREIGN KEY(aweme_id) REFERENCES videos(aweme_id)
    );
    """)

    # 索引（基础）
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_videos_blogger ON videos(sec_user_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_videos_nickname ON videos(nickname);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_videos_digg ON videos(digg_count DESC);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_videos_date ON videos(publish_date DESC);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_videos_transcript ON videos(has_transcript);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_comments_aweme ON video_comments(aweme_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_comments_digg ON video_comments(digg_count DESC);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_comments_reply_total ON video_comments(reply_comment_total DESC);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_replies_root ON video_comment_replies(root_cid);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_replies_aweme ON video_comment_replies(aweme_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_replies_digg ON video_comment_replies(digg_count DESC);")

    # 迁移 1：为既有库补齐 transcript_segments
    existing_cols = {r["name"] for r in cursor.execute("PRAGMA table_info(videos)").fetchall()}
    if "transcript_segments" not in existing_cols:
        cursor.execute("ALTER TABLE videos ADD COLUMN transcript_segments TEXT")
        print("[*] 数据库迁移：已为 videos 表补齐 transcript_segments 列")

    # 迁移 2（v4.7.0）：为既有库补齐与 ServiceHub / 抖音原始接口对齐的字段
    def _table_cols(table_name):
        return {r["name"] for r in cursor.execute("PRAGMA table_info(%s)" % table_name).fetchall()}

    # bloggers / videos（v6.1.0 增加主页扩展字段：following_count / mix_count / ip_label / verify_info / avatar_url，以及 videos.is_top / mix_name）
    b_cols = _table_cols("bloggers")
    for col, ddl in [
        ("user_uid", "TEXT"), ("source", "TEXT"), ("fetched_at", "TEXT"),
        ("following_count", "INTEGER DEFAULT 0"), ("mix_count", "INTEGER DEFAULT 0"),
        ("ip_label", "TEXT"), ("verify_info", "TEXT"), ("avatar_url", "TEXT"),
    ]:
        if col not in b_cols:
            cursor.execute("ALTER TABLE bloggers ADD COLUMN %s %s" % (col, ddl))
    cursor.execute("UPDATE bloggers SET fetched_at = COALESCE(fetched_at, updated_at, created_at), source = COALESCE(source, 'opencli')")

    v_cols = _table_cols("videos")
    for col, ddl in [
        ("author_uid", "TEXT"), ("source", "TEXT"), ("fetched_at", "TEXT"),
        ("is_top", "INTEGER DEFAULT 0"), ("mix_name", "TEXT"),
    ]:
        if col not in v_cols:
            cursor.execute("ALTER TABLE videos ADD COLUMN %s %s" % (col, ddl))
    cursor.execute("UPDATE videos SET fetched_at = COALESCE(fetched_at, updated_at, created_at), source = COALESCE(source, 'opencli')")

    # video_comments：补列 + 把旧 ServiceHub 存在 sec_user_id 里的数字 uid 拆回 user_uid
    c_cols = _table_cols("video_comments")
    add_user_uid_c = "user_uid" not in c_cols
    for col, ddl in [
        ("root_cid", "TEXT"), ("level", "INTEGER DEFAULT 1"), ("reply_id", "TEXT DEFAULT '0'"),
        ("reply_to_reply_id", "TEXT DEFAULT '0'"), ("user_uid", "TEXT"), ("source", "TEXT"), ("fetched_at", "TEXT"),
    ]:
        if col not in c_cols:
            cursor.execute("ALTER TABLE video_comments ADD COLUMN %s %s" % (col, ddl))
    if add_user_uid_c:
        cursor.execute("UPDATE video_comments SET user_uid = sec_user_id, sec_user_id = NULL, source = COALESCE(source, 'servicehub') WHERE sec_user_id IS NOT NULL AND sec_user_id <> '' AND sec_user_id NOT LIKE 'MS4w%'")
        print("[*] 数据库迁移：video_comments 补齐 user_uid 列并完成 sec_user_id / user_uid 拆分")
    cursor.execute("UPDATE video_comments SET level = COALESCE(level, 1), reply_id = COALESCE(NULLIF(reply_id, ''), '0'), reply_to_reply_id = COALESCE(NULLIF(reply_to_reply_id, ''), '0'), fetched_at = COALESCE(fetched_at, updated_at, created_at)")
    cursor.execute("UPDATE video_comments SET source = 'opencli' WHERE source IS NULL AND sec_user_id LIKE 'MS4w%'")
    cursor.execute("UPDATE video_comments SET source = 'unknown' WHERE source IS NULL")

    # video_comment_replies：补列 + 拆 user_uid
    r_cols = _table_cols("video_comment_replies")
    add_user_uid_r = "user_uid" not in r_cols
    for col, ddl in [
        ("level", "INTEGER DEFAULT 2"), ("reply_id", "TEXT DEFAULT '0'"), ("reply_comment_total", "INTEGER DEFAULT 0"),
        ("user_uid", "TEXT"), ("source", "TEXT"), ("fetched_at", "TEXT"),
    ]:
        if col not in r_cols:
            cursor.execute("ALTER TABLE video_comment_replies ADD COLUMN %s %s" % (col, ddl))
    if add_user_uid_r:
        cursor.execute("UPDATE video_comment_replies SET user_uid = sec_user_id, sec_user_id = NULL, source = COALESCE(source, 'servicehub') WHERE sec_user_id IS NOT NULL AND sec_user_id <> '' AND sec_user_id NOT LIKE 'MS4w%'")
        print("[*] 数据库迁移：video_comment_replies 补齐 user_uid 列并完成 sec_user_id / user_uid 拆分")
    cursor.execute("UPDATE video_comment_replies SET level = COALESCE(level, 2), reply_id = CASE WHEN COALESCE(reply_id, '') IN ('', '0') AND COALESCE(root_cid, '') <> '' THEN root_cid ELSE reply_id END, reply_to_reply_id = COALESCE(NULLIF(reply_to_reply_id, ''), '0'), fetched_at = COALESCE(fetched_at, updated_at, created_at)")
    cursor.execute("UPDATE video_comment_replies SET source = 'opencli' WHERE source IS NULL AND sec_user_id LIKE 'MS4w%'")
    cursor.execute("UPDATE video_comment_replies SET source = 'unknown' WHERE source IS NULL")

    # 对齐后的检索索引
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_comments_aweme_digg ON video_comments(aweme_id, digg_count DESC);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_comments_aweme_time ON video_comments(aweme_id, create_time);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_comments_user_uid ON video_comments(user_uid);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_comments_sec_uid ON video_comments(sec_user_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_replies_aweme_root ON video_comment_replies(aweme_id, root_cid);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_replies_user_uid ON video_comment_replies(user_uid);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_replies_sec_uid ON video_comment_replies(sec_user_id);")

    # 统一评论视图：主评 + 楼中楼同一字段口径（供跨源查询、后续与 ServiceHub 对齐）
    cursor.execute("DROP VIEW IF EXISTS v_comments_all;")
    cursor.execute("""
    CREATE VIEW v_comments_all AS
    SELECT cid, aweme_id, NULL AS root_cid, COALESCE(level, 1) AS level,
           COALESCE(reply_id, '0') AS reply_id, COALESCE(reply_to_reply_id, '0') AS reply_to_reply_id,
           sec_user_id, user_uid, nickname, text, digg_count,
           COALESCE(reply_comment_total, 0) AS reply_comment_total, ip_label, create_time,
           source, fetched_at, created_at, updated_at
    FROM video_comments
    UNION ALL
    SELECT cid, aweme_id, root_cid, COALESCE(level, 2) AS level,
           COALESCE(reply_id, '0') AS reply_id, COALESCE(reply_to_reply_id, '0') AS reply_to_reply_id,
           sec_user_id, user_uid, nickname, text, digg_count,
           COALESCE(reply_comment_total, 0) AS reply_comment_total, ip_label, create_time,
           source, fetched_at, created_at, updated_at
    FROM video_comment_replies;
    """)
    conn.commit()

def extract_clean_url(text: str) -> str:
    """从分享文本中提取真实 URL，如包含 http/https"""
    match = re.search(r"https?://[^\s]+", text)
    if match:
        url = match.group(0).rstrip("，。！？；、“”‘’'\"")
        return url
    return text.strip()

def sanitize_filename(name: str, max_len: int = 35) -> str:
    """清理 Windows 文件名非法字符"""
    cleaned = re.sub(r'[\\/*?:"<>|\r\n\t]', "_", name).strip()
    cleaned = re.sub(r'\s+', " ", cleaned)
    if len(cleaned) > max_len:
        cleaned = cleaned[:max_len].rstrip("._ ")
    return cleaned or "无标题"

def format_duration(seconds: int) -> str:
    m, s = divmod(seconds, 60)
    return f"{m:02d}:{s:02d}"

def _ms_to_clock(ms) -> str:
    """毫秒时间戳转 MM:SS（超过 1 小时转 H:MM:SS）"""
    try:
        total = int(ms or 0) / 1000
    except (TypeError, ValueError):
        return "00:00"
    h = int(total // 3600)
    m = int((total % 3600) // 60)
    s = int(total % 60)
    return f"{h}:{m:02d}:{s:02d}" if h > 0 else f"{m:02d}:{s:02d}"

def extract_tags_and_title(desc: str):
    tags = re.findall(r'#([^\s#]+)', desc)
    # 纯净标题剔除 #标签
    clean_title = re.sub(r'#[^\s#]+', '', desc).strip()
    return tags, clean_title

def run_douyin_tool(tool_script: Path, args: list) -> dict:
    cmd = [sys.executable, str(tool_script)] + args
    res = subprocess.run(cmd, capture_output=True, text=encoding_safe(), check=False)
    if res.returncode != 0:
        try:
            return json.loads(res.stdout)
        except Exception:
            return {"status": "error", "returncode": res.returncode, "stderr": res.stderr}
    try:
        return json.loads(res.stdout)
    except Exception as e:
        return {"status": "error", "raw_output": res.stdout, "err": str(e)}

def encoding_safe():
    return "utf-8"

def _fallback_blocked_error(context: str, reason: str) -> dict:
    """OpenCLI 失败时不再自动回退 ServiceHub：返回明确错误，等待用户同意后显式切换。

    背景：自动回退会把 OpenCLI 的真实故障（风控、接口变动、扩展未连接等）掩盖成
    “抓取成功但数据来自别处”，因此本智能体规定任何跨通道回退都必须先征得用户同意。
    """
    return {
        "success": False,
        "error": (
            f"OpenCLI {context}失败：{reason}。已停止，未自动回退 ServiceHub；"
            "如确认改走 ServiceHub，请先征得用户同意后加 --provider servicehub 重试。"
        ),
        "opencli_error": reason,
        "fallback_blocked": True,
    }

def _resolve_prime_url(conn, aweme_id: str, original_input: str) -> str:
    """确定用于 ServiceHub 建档/取音轨的链接：用户原始分享链接 > 库内 share_url > 官方规范链接"""
    if original_input and "http" in original_input:
        return original_input
    try:
        row = conn.execute("SELECT share_url FROM videos WHERE aweme_id = ?", (aweme_id,)).fetchone()
        if row and row["share_url"]:
            return row["share_url"]
    except Exception:
        pass
    if aweme_id and aweme_id.isdigit():
        return f"https://www.douyin.com/video/{aweme_id}"
    return ""


def _prime_servicehub_index(tool_script: Path, share_url: str) -> dict:
    """按分享链接调用 ServiceHub 建档接口，把视频推入其索引，供后续 ASR 提取使用"""
    return run_douyin_tool(tool_script, ["video", "--url", share_url, "--type", "update"])

def generate_video_markdown(video_data: dict, md_path: Path):
    """生成或重写视频 Markdown 档案"""
    tags = video_data.get("tags", [])
    if isinstance(tags, str):
        try:
            tags = json.loads(tags)
        except Exception:
            tags = [t.strip() for t in tags.split(",") if t.strip()]

    desc = video_data.get("title_desc") or ""
    clean_title = video_data.get("clean_title") or desc[:30]
    duration_sec = video_data.get("duration_seconds", 0)
    duration_str = format_duration(duration_sec)
    
    digg = video_data.get("digg_count", 0)
    collect = video_data.get("collect_count", 0)
    comment = video_data.get("comment_count", 0)
    share = video_data.get("share_count", 0)
    save_rate = video_data.get("save_rate", 0.0)
    save_rate_pct = f"{save_rate * 100:.1f}%"

    has_transcript = bool(video_data.get("has_transcript"))
    trans_arr = video_data.get("transcript_arr") or ""
    trans_ori = video_data.get("transcript_ori") or ""
    trans_segments = []
    raw_segments = video_data.get("transcript_segments") or ""
    if isinstance(raw_segments, str) and raw_segments.strip():
        try:
            trans_segments = json.loads(raw_segments)
        except Exception:
            trans_segments = []
    elif isinstance(raw_segments, list):
        trans_segments = raw_segments

    tags_yaml = json.dumps(tags, ensure_ascii=False)

    lines = [
        "---",
        f'aweme_id: "{video_data.get("aweme_id")}"',
        f'nickname: "{video_data.get("nickname")}"',
        f'publish_date: "{video_data.get("publish_date")}"',
        f'duration: "{duration_str}"',
        f'duration_seconds: {duration_sec}',
        f'digg_count: {digg}',
        f'collect_count: {collect}',
        f'comment_count: {comment}',
        f'share_count: {share}',
        f'save_rate: {save_rate:.4f}',
        f'has_transcript: {"true" if has_transcript else "false"}',
        f'tags: {tags_yaml}',
        f'share_url: "{video_data.get("share_url") or ""}"',
        "---",
        "",
        f"# 视频档案：{clean_title}",
        "",
        "## 📊 互动数据看板",
        f"- **点赞数**：{digg:,}",
        f"- **收藏数**：{collect:,}（藏赞比：{save_rate_pct}）",
        f"- **评论数**：{comment:,}",
        f"- **分享/转发**：{share:,}",
        f"- **视频时长**：{duration_str}（{duration_sec} 秒）",
        f"- **发布时间**：{video_data.get('publish_date')}",
        "",
        "## 📝 视频描述与话题",
        f"> {desc}",
        f"> 话题：{' '.join(['#' + t for t in tags]) if tags else '无标签'}",
        "",
        "## 🎙️ 口播转录文案",
        ""
    ]

    if has_transcript and (trans_arr or trans_ori):
        lines.extend([
            "> [!NOTE] 状态说明",
            "> 本视频已完成原声转录与 AI 标点语义规整。",
            "",
            "### 规整稿 (整理版)",
            trans_arr if trans_arr else "（规整稿暂无，请参考原始稿）",
            ""
        ])

        if trans_segments:
            lines.extend([
                "### 逐句时间轴 (ASR 句级时间戳)",
                "> 用于定位开场 Hook、金句与 CTA 的秒级位置。",
                ""
            ])
            for seg in trans_segments:
                if not isinstance(seg, dict):
                    continue
                begin = seg.get("begin_time") or seg.get("start_time") or 0
                end = seg.get("end_time") or seg.get("begin_time") or seg.get("start_time") or 0
                lines.append(f"- `[{_ms_to_clock(begin)} → {_ms_to_clock(end)}]` {seg.get('text', '')}".rstrip())
            lines.append("")

        lines.extend([
            "### 原始逐字稿 (ASR 原声)",
            "<details>",
            "<summary>展开查看原始逐字稿</summary>",
            "",
            trans_ori if trans_ori else "无",
            "",
            "</details>",
            ""
        ])
    else:
        lines.extend([
            "> ⏳ **暂未提取转录文案**。",
            f"> 若需转录该视频口播，可执行指令：`python douyin_benchmark_collector.py transcribe --id {video_data.get('aweme_id')}`",
            ""
        ])

    lines.extend([
        "## 🔗 资源与链接",
        f"- [抖音官方分享链接]({video_data.get('share_url') or '#'})",
        f"- [无水印视频播放直链]({video_data.get('play_url') or '#'})",
        f"- [封面图片预览]({video_data.get('cover_url') or '#'})",
        ""
    ])

    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text("\n".join(lines), encoding="utf-8")

def generate_blogger_profile_markdown(blogger_info: dict, videos: list, md_path: Path):
    """生成纯客观账号主页档案：{博主昵称}_账号主页档案.md（不带时间戳，重采覆盖刷新；不含统计分析）"""
    nickname = blogger_info.get("nickname") or "未命名博主"
    sec_uid = blogger_info.get("sec_user_id") or ""
    unique_id = blogger_info.get("unique_id") or "-"
    user_uid = blogger_info.get("user_uid") or "-"
    followers = int(blogger_info.get("follower_count") or 0)
    following = int(blogger_info.get("following_count") or 0)
    total_fav = int(blogger_info.get("total_favorited") or 0)
    aweme_count = int(blogger_info.get("aweme_count") or 0)
    mix_count = int(blogger_info.get("mix_count") or 0)
    ip_label = blogger_info.get("ip_label") or "-"
    verify_info = blogger_info.get("verify_info") or "-"
    avatar_url = blogger_info.get("avatar_url") or ""
    signature = (blogger_info.get("signature") or "（无简介）").strip()
    home_url = blogger_info.get("home_url") or (f"https://www.douyin.com/user/{sec_uid}" if sec_uid else "")
    source = blogger_info.get("source") or "opencli"
    fetched_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    sample_n = len(videos)
    dates = sorted([str(v.get("publish_date") or "")[:10] for v in videos if v.get("publish_date")])
    date_span = f"{dates[0]} ~ {dates[-1]}" if dates else "-"

    pinned = [v for v in videos if v.get("is_top")]

    lines = [
        f"# 账号主页档案：{nickname}",
        "",
        f"> **数据通道**：`{source}` ｜ **更新时间**：`{fetched_at}` ｜ **已采样本**：{sample_n} 条（{date_span}）",
        f"> **主页链接**：[{home_url}]({home_url})",
        "",
        "## 一、 账号基础信息",
        "",
        f"- **昵称**：{nickname}",
        f"- **抖音号**：`{unique_id}`",
        f"- **粉丝数**：{followers:,}",
        f"- **关注数**：{following:,}",
        f"- **总获赞**：{total_fav:,}",
        f"- **作品总数**：{aweme_count:,}",
        f"- **合集数**：{mix_count}",
        f"- **IP 属地**：{ip_label}",
        f"- **认证信息**：{verify_info}",
        f"- **数字 UID**：`{user_uid}`",
        f"- **`sec_uid`**：`{sec_uid}`",
        f"- **头像**：{'[查看头像](' + avatar_url + ')' if avatar_url else '-'}",
        "- **个人简介**：",
        "",
        "```text",
        signature,
        "```",
        "",
        "## 二、 样本作品明细（按发布日期倒序）",
        "",
        "| 发布日期 | 时长 | 标题 / 链接 | 话题 | 点赞 | 收藏 | 评论 | 转发 | 合集 |",
        "| :---: | :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for v in sorted(videos, key=lambda x: str(x.get("publish_date") or ""), reverse=True):
        d_str = str(v.get("publish_date") or "")[:10]
        dur_str = format_duration(int(v.get("duration_seconds") or 0))
        lk = int(v.get("digg_count") or 0)
        cl = int(v.get("collect_count") or 0)
        cm = int(v.get("comment_count") or 0)
        sh = int(v.get("share_count") or 0)
        mix_str = (v.get("mix_name") or "-").replace("|", "｜")
        raw_tags = v.get("tags") or []
        if isinstance(raw_tags, str):
            try:
                raw_tags = json.loads(raw_tags)
            except Exception:
                raw_tags = []
        tags_str = (" ".join(f"#{t}" for t in raw_tags) if raw_tags else "-").replace("|", "｜")
        ttl = (v.get("clean_title") or v.get("title_desc") or "").replace("|", "｜").replace("\n", " ")[:40]
        url = v.get("share_url") or ""
        lines.append(f"| {d_str} | {dur_str} | [{ttl}]({url}) | {tags_str} | {lk:,} | {cl:,} | {cm:,} | {sh:,} | {mix_str} |")

    lines.append("")
    if pinned:
        pin_desc = "、".join(
            f"`{str(pv.get('publish_date') or '')[:10]}` [{(pv.get('clean_title') or pv.get('title_desc') or '')[:35]}]({pv.get('share_url') or ''})"
            for pv in pinned
        )
        lines.append(f"> **置顶说明**：当前样本中置顶作品为：{pin_desc}。")
    else:
        lines.append("> **置顶说明**：当前样本中无置顶作品。")
    lines.append("")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text("\n".join(lines), encoding="utf-8")


def process_blogger_task(url_or_text: str, turns: int = 1, mode: str = "update", config: dict = None, data_provider: str = "opencli", limit: int = None) -> dict:
    """采集博主资料与作品列表。data_provider 默认 opencli；仅用户明确同意后才可传 servicehub。"""
    if config is None:
        config = load_config()
    if data_provider not in ("opencli", "servicehub"):
        return {"success": False, "error": f"不支持的数据通道: {data_provider}（仅支持 opencli / servicehub）"}

    workspace_dir = Path(config["workspace_dir"])
    db_path = Path(config["database_path"])
    tool_script = Path(config["servicehub_skill_path"])

    clean_url = extract_clean_url(url_or_text)
    conn = get_db_connection(db_path)
    init_db(conn)

    opencli_success = False
    opencli_error = None
    raw_videos = []
    if not HAS_OPENCLI_FETCHER and data_provider != "servicehub":
        conn.close()
        return _fallback_blocked_error("抓取博主", "未检测到 OpenCLI 技能调度模块（skill-douyin-opencli-fetcher）")
    if HAS_OPENCLI_FETCHER and data_provider != "servicehub":
        try:
            print(f"[*] 🚀 正在尝试通过 OpenCLI 规范复用引擎获取博主作品: {clean_url} ...")
            target_info = parse_douyin_target(clean_url)
            sec_uid = target_info.get("id") if target_info.get("type") == "blogger" else clean_url
            if not sec_uid.startswith("MS4wLjAB"):
                m = re.search(r"MS4wLjABAAAA[A-Za-z0-9_-]+", clean_url)
                if m:
                    sec_uid = m.group(0)

            if not (sec_uid and sec_uid.startswith("MS4wLjAB")):
                opencli_error = "未能从输入中解析出博主 sec_uid"
            else:
                fetch_limit = int(limit) if limit else max(30, turns * 20)
                profile_info = {}
                try:
                    profile_info = DouyinDispatcher.blogger_profile(sec_uid) or {}
                    print(f"[*] ✅ [OpenCLI] 主页资料获取成功: 【{profile_info.get('nickname', '')}】 (粉丝: {int(profile_info.get('follower_count') or 0):,}, 作品总数: {int(profile_info.get('aweme_count') or 0)})")
                except Exception as pe:
                    print(f"[*] ⚠️ OpenCLI 主页资料抓取失败（继续抓作品列表）: {pe}")

                videos_data = DouyinDispatcher.blogger_videos(sec_uid, limit=fetch_limit, with_comments=False)
                if not videos_data:
                    opencli_error = "OpenCLI 返回空作品列表"
                if videos_data:
                    opencli_success = True
                    first_v = videos_data[0]
                    nickname = profile_info.get("nickname") or first_v.get("author") or first_v.get("author_nickname") or "未命名博主"
                    follower_count = int(profile_info.get("follower_count") or first_v.get("author_followers") or 0)
                    following_count = int(profile_info.get("following_count") or 0)
                    total_favorited = int(profile_info.get("total_favorited") or 0)
                    aweme_count = int(profile_info.get("aweme_count") or len(videos_data))
                    mix_count = int(profile_info.get("mix_count") or 0)
                    unique_id = str(profile_info.get("unique_id") or "")
                    user_uid = str(profile_info.get("uid") or first_v.get("author_uid") or "")
                    signature = str(profile_info.get("signature") or "")
                    ip_label = str(profile_info.get("ip_location") or "")
                    verify_info = str(profile_info.get("enterprise_verify_reason") or profile_info.get("custom_verify") or "")
                    avatar_url = str(profile_info.get("avatar_url") or "")
                    sec_user_id = profile_info.get("sec_uid") or sec_uid
                    fetched_ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    blogger_info = {
                        "sec_user_id": sec_user_id,
                        "user_uid": user_uid,
                        "nickname": nickname,
                        "unique_id": unique_id,
                        "follower_count": follower_count,
                        "following_count": following_count,
                        "total_favorited": total_favorited,
                        "aweme_count": aweme_count,
                        "mix_count": mix_count,
                        "signature": signature,
                        "ip_label": ip_label,
                        "verify_info": verify_info,
                        "avatar_url": avatar_url,
                        "home_url": profile_info.get("home_url") or f"https://www.douyin.com/user/{sec_user_id}",
                        "source": "opencli",
                        "fetched_at": fetched_ts,
                    }

                    cursor = conn.cursor()
                    cursor.execute("""
                    INSERT INTO bloggers (
                        sec_user_id, user_uid, nickname, unique_id, follower_count,
                        following_count, total_favorited, aweme_count, mix_count,
                        signature, ip_label, verify_info, avatar_url, home_url,
                        source, fetched_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'opencli', ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(sec_user_id) DO UPDATE SET
                        user_uid=COALESCE(NULLIF(excluded.user_uid, ''), bloggers.user_uid),
                        nickname=excluded.nickname,
                        unique_id=COALESCE(NULLIF(excluded.unique_id, ''), bloggers.unique_id),
                        follower_count=CASE WHEN excluded.follower_count > 0 THEN excluded.follower_count ELSE bloggers.follower_count END,
                        following_count=CASE WHEN excluded.following_count > 0 THEN excluded.following_count ELSE bloggers.following_count END,
                        total_favorited=CASE WHEN excluded.total_favorited > 0 THEN excluded.total_favorited ELSE bloggers.total_favorited END,
                        aweme_count=CASE WHEN excluded.aweme_count > 0 THEN excluded.aweme_count ELSE bloggers.aweme_count END,
                        mix_count=CASE WHEN excluded.mix_count > 0 THEN excluded.mix_count ELSE bloggers.mix_count END,
                        signature=COALESCE(NULLIF(excluded.signature, ''), bloggers.signature),
                        ip_label=COALESCE(NULLIF(excluded.ip_label, ''), bloggers.ip_label),
                        verify_info=COALESCE(NULLIF(excluded.verify_info, ''), bloggers.verify_info),
                        avatar_url=COALESCE(NULLIF(excluded.avatar_url, ''), bloggers.avatar_url),
                        home_url=excluded.home_url,
                        source='opencli',
                        fetched_at=excluded.fetched_at,
                        updated_at=CURRENT_TIMESTAMP;
                    """, (
                        sec_user_id, user_uid, nickname, unique_id, follower_count,
                        following_count, total_favorited, aweme_count, mix_count,
                        signature, ip_label, verify_info, avatar_url, blogger_info["home_url"],
                        fetched_ts,
                    ))
                    conn.commit()

                    creators_root = workspace_dir
                    creators_root.mkdir(parents=True, exist_ok=True)
                    safe_nickname = sanitize_filename(nickname, max_len=50)
                    blogger_dir = creators_root / safe_nickname
                    blogger_dir.mkdir(parents=True, exist_ok=True)

                    print(f"[*] ✅ [OpenCLI] 博主建档成功: 【{nickname}】 (粉丝: {follower_count:,}, 作品总数: {aweme_count}, 本次抓取: {len(videos_data)})")
                    print(f"[*] 📂 本地归档目录: {blogger_dir.resolve()}")

                    for it in videos_data:
                        raw_videos.append({
                            "aweme_id": it.get("aweme_id"),
                            "desc": it.get("title") or it.get("desc") or "",
                            "create_time": it.get("create_time", 0),
                            "conv_create_time": (it.get("publish_date") or "")[:10].replace("-", ""),
                            "duration": it.get("duration_seconds", 0) * 1000,
                            "digg_count": it.get("likes", 0),
                            "collect_count": it.get("collects", 0),
                            "comment_count": it.get("comments", 0),
                            "share_count": it.get("shares", 0),
                            "share_url": it.get("url", ""),
                            "play_addr": it.get("play_url", ""),
                            "cover": it.get("cover_url", ""),
                            "is_top": 1 if it.get("is_top") else 0,
                            "mix_name": it.get("mix_name") or "",
                        })
        except Exception as e:
            opencli_error = str(e)
            print(f"[*] ⚠️ OpenCLI 抓取博主异常: {e}")

    if not opencli_success and data_provider != "servicehub":
        conn.close()
        return _fallback_blocked_error("抓取博主", opencli_error or "OpenCLI 未返回作品数据")
    if not opencli_success:
        print(f"[*] 🚀 [用户已同意] 正在通过 ServiceHub API 获取博主资料: {clean_url} ...")
        blogger_res = run_douyin_tool(tool_script, ["blogger", "--url", clean_url])

        blogger_info = blogger_res.get("blogger")
        if not blogger_info:
            conn.close()
            return {"success": False, "error": "获取博主资料失败", "raw": blogger_res}

        sec_user_id = blogger_info.get("sec_user_id") or blogger_info.get("sec_uid")
        nickname = blogger_info.get("nickname") or "未命名博主"
        unique_id = blogger_info.get("unique_id", "")
        follower_count = blogger_info.get("follower_count", 0)
        total_favorited = blogger_info.get("total_favorited", 0)
        aweme_count = blogger_info.get("aweme_count", 0)
        signature = blogger_info.get("signature", "")

        # 更新博主信息入库
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO bloggers (sec_user_id, nickname, unique_id, follower_count, total_favorited, aweme_count, signature, home_url, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(sec_user_id) DO UPDATE SET
            nickname=excluded.nickname,
            unique_id=excluded.unique_id,
            follower_count=excluded.follower_count,
            total_favorited=excluded.total_favorited,
            aweme_count=excluded.aweme_count,
            signature=excluded.signature,
            home_url=excluded.home_url,
            updated_at=CURRENT_TIMESTAMP;
        """, (sec_user_id, nickname, unique_id, follower_count, total_favorited, aweme_count, signature, clean_url))
        conn.commit()

        # 在抖音博主根目录下创建对应博主专属子文件夹
        creators_root = workspace_dir
        creators_root.mkdir(parents=True, exist_ok=True)
        safe_nickname = sanitize_filename(nickname, max_len=50)
        blogger_dir = creators_root / safe_nickname
        blogger_dir.mkdir(parents=True, exist_ok=True)

        print(f"[*] ✅ 博主建档成功: 【{nickname}】 (粉丝: {follower_count:,}, 作品总数: {aweme_count})")
        print(f"[*] 📂 本地归档目录: {blogger_dir.resolve()}")

        # 抓取博主作品列表
        print(f"[*] 正在拉取作品列表 (模式: {mode}, 深度: {turns} 页) ...")
        video_res = run_douyin_tool(tool_script, [
            "video", "--url", clean_url,
            "--url-type", "homepage",
            "--type", mode,
            "--turns", str(turns)
        ])

        raw_videos = video_res.get("videos", [])
    if not raw_videos and mode == "update":
        print("[*] ⚠️ update 模式暂无新数据或触发限流，尝试回退至 extract 缓存模式拉取作品...")
        fallback_res = run_douyin_tool(tool_script, [
            "video", "--url", clean_url,
            "--url-type", "homepage",
            "--type", "extract",
            "--turns", str(turns)
        ])
        raw_videos = fallback_res.get("videos", [])

    if not raw_videos:
        conn.close()
        return {
            "success": True,
            "blogger": blogger_info,
            "videos_count": 0,
            "message": "博主信息获取成功，但未拉取到作品数据。"
        }

    saved_count = 0
    high_engagement = []
    archived_records = []

    for v in raw_videos:
        aweme_id = str(v.get("aweme_id"))
        desc = v.get("desc") or ""
        tags, clean_title = extract_tags_and_title(desc)
        safe_title = sanitize_filename(clean_title or desc or "视频档案", max_len=30)
        
        # 处理时间
        create_time = v.get("create_time", 0)
        conv_date = v.get("conv_create_time") or ""
        if not conv_date and create_time:
            conv_date = datetime.datetime.fromtimestamp(create_time).strftime("%Y%m%d")
        if not conv_date:
            conv_date = datetime.datetime.now().strftime("%Y%m%d")

        publish_date_fmt = v.get("publish_date_full") or (
            f"{conv_date[:4]}-{conv_date[4:6]}-{conv_date[6:8]}" if len(conv_date) == 8 else conv_date
        )

        # 处理时长 (毫秒转秒)
        dur_raw = v.get("duration", 0)
        dur_sec = dur_raw // 1000 if dur_raw > 1000 else dur_raw

        digg = v.get("digg_count", 0)
        collect = v.get("collect_count", 0)
        comment = v.get("comment_count", 0)
        share = v.get("share_count", 0)
        save_rate = round(collect / digg, 4) if digg > 0 else 0.0

        # 文件名规范：<博主名>_<YYYYMMDD>_<aweme_id>_<标题摘要>.md
        md_filename = f"{safe_nickname}_{conv_date}_{aweme_id}_{safe_title}.md"
        md_file_path = blogger_dir / md_filename

        # 查询数据库中是否已有该视频的历史转录文本
        cursor.execute("SELECT has_transcript, transcript_ori, transcript_arr, transcript_sum, transcript_segments FROM videos WHERE aweme_id = ?", (aweme_id,))
        existing_row = cursor.fetchone()
        has_transcript = 0
        trans_ori = None
        trans_arr = None
        trans_sum = None
        trans_segments = None
        if existing_row:
            has_transcript = existing_row["has_transcript"]
            trans_ori = existing_row["transcript_ori"]
            trans_arr = existing_row["transcript_arr"]
            trans_sum = existing_row["transcript_sum"]
            trans_segments = existing_row["transcript_segments"]

        # 组装视频数据字典
        video_record = {
            "aweme_id": aweme_id,
            "sec_user_id": sec_user_id,
            "nickname": nickname,
            "title_desc": desc,
            "clean_title": clean_title,
            "tags": tags,
            "publish_date": publish_date_fmt,
            "publish_timestamp": create_time,
            "duration_seconds": dur_sec,
            "digg_count": digg,
            "collect_count": collect,
            "comment_count": comment,
            "share_count": share,
            "save_rate": save_rate,
            "share_url": v.get("share_url", ""),
            "play_url": v.get("play_addr", ""),
            "cover_url": v.get("cover", ""),
            "has_transcript": has_transcript,
            "transcript_ori": trans_ori,
            "transcript_arr": trans_arr,
            "transcript_sum": trans_sum,
            "transcript_segments": trans_segments or "",
            "is_top": int(v.get("is_top") or 0),
            "mix_name": v.get("mix_name") or "",
            "md_file_path": str(md_file_path.resolve())
        }

        # 生成 Markdown 文件
        generate_video_markdown(video_record, md_file_path)
        archived_records.append(video_record)

        # 写入数据库
        cursor.execute("""
        INSERT INTO videos (
            aweme_id, sec_user_id, nickname, title_desc, tags, publish_date,
            publish_timestamp, duration_seconds, digg_count, collect_count,
            comment_count, share_count, save_rate, share_url, play_url, cover_url,
            has_transcript, transcript_ori, transcript_arr, transcript_sum,
            is_top, mix_name, md_file_path, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(aweme_id) DO UPDATE SET
            digg_count=excluded.digg_count,
            collect_count=excluded.collect_count,
            comment_count=excluded.comment_count,
            share_count=excluded.share_count,
            save_rate=excluded.save_rate,
            is_top=excluded.is_top,
            mix_name=COALESCE(NULLIF(excluded.mix_name, ''), videos.mix_name),
            md_file_path=excluded.md_file_path,
            updated_at=CURRENT_TIMESTAMP;
        """, (
            aweme_id, sec_user_id, nickname, desc, json.dumps(tags, ensure_ascii=False),
            publish_date_fmt, create_time, dur_sec, digg, collect, comment, share,
            save_rate, v.get("share_url", ""), v.get("play_addr", ""), v.get("cover", ""),
            has_transcript, trans_ori, trans_arr, trans_sum,
            int(v.get("is_top") or 0), v.get("mix_name") or "", str(md_file_path.resolve())
        ))

        saved_count += 1
        if digg >= 100 or save_rate >= 0.4:
            high_engagement.append({
                "aweme_id": aweme_id,
                "title": clean_title[:30],
                "digg": digg,
                "collect": collect,
                "save_rate": save_rate
            })

    conn.commit()
    conn.close()

    # 生成纯数据账号主页档案：{博主昵称}_账号主页档案.md（不带时间戳，覆盖刷新）
    profile_md_path = blogger_dir / f"{safe_nickname}_账号主页档案.md"
    if "blogger_info" not in locals() or not isinstance(blogger_info, dict):
        blogger_info = {
            "sec_user_id": sec_user_id,
            "nickname": nickname,
            "unique_id": unique_id,
            "follower_count": follower_count,
            "total_favorited": total_favorited,
            "aweme_count": aweme_count,
            "signature": signature,
            "home_url": clean_url,
            "source": data_provider,
        }
    generate_blogger_profile_markdown(blogger_info, archived_records, profile_md_path)

    high_engagement.sort(key=lambda x: x["digg"], reverse=True)

    return {
        "success": True,
        "blogger": {
            "nickname": nickname,
            "sec_user_id": sec_user_id,
            "unique_id": unique_id,
            "follower_count": follower_count,
            "total_favorited": total_favorited,
            "aweme_count": aweme_count,
        },
        "blogger_dir": str(blogger_dir.resolve()),
        "profile_md_path": str(profile_md_path.resolve()),
        "saved_count": saved_count,
        "high_engagement_top": high_engagement[:5]
    }

def process_single_video_task(url_or_text: str, mode: str = "update", config: dict = None, data_provider: str = "opencli") -> dict:
    """采集单视频建档。data_provider 默认 opencli；仅用户明确同意后才可传 servicehub。"""
    if config is None:
        config = load_config()
    if data_provider not in ("opencli", "servicehub"):
        return {"success": False, "error": f"不支持的数据通道: {data_provider}（仅支持 opencli / servicehub）"}

    workspace_dir = Path(config["workspace_dir"])
    db_path = Path(config["database_path"])
    tool_script = Path(config["servicehub_skill_path"])

    clean_url = extract_clean_url(url_or_text)
    conn = get_db_connection(db_path)
    init_db(conn)

    videos = []
    fetched_source = ""
    opencli_error = None
    if not HAS_OPENCLI_FETCHER and data_provider != "servicehub":
        conn.close()
        return _fallback_blocked_error("提取单视频", "未检测到 OpenCLI 技能调度模块（skill-douyin-opencli-fetcher）")
    if HAS_OPENCLI_FETCHER and data_provider != "servicehub":
        try:
            print(f"[*] 🚀 正在通过 OpenCLI 规范复用引擎获取单条视频数据: {clean_url} ...")
            target_info = parse_douyin_target(clean_url)
            v_id_or_url = target_info.get("id") or target_info.get("url") or clean_url
            detail = DouyinDispatcher.video_detail(v_id_or_url)
            if not (detail and (detail.get("title") or detail.get("desc") or detail.get("author"))):
                opencli_error = "OpenCLI 未返回视频数据"
            if detail and (detail.get("title") or detail.get("desc") or detail.get("author")):
                aweme_id = str(detail.get("aweme_id") or "")
                desc = detail.get("desc") or detail.get("title") or ""
                nickname = detail.get("author") or "单个归档博主"
                stats = detail.get("stats") or {}
                dur_raw = detail.get("duration_seconds") or detail.get("duration") or 0
                dur_sec = int(dur_raw) if str(dur_raw).isdigit() else 0
                pub_time_str = str(detail.get("publish_time") or "")
                parsed_ts = int(detail.get("create_time") or 0)
                if not parsed_ts and pub_time_str:
                    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
                        try:
                            parsed_ts = int(datetime.datetime.strptime(pub_time_str[:19], fmt).timestamp())
                            break
                        except Exception:
                            pass

                videos = [{
                    "aweme_id": aweme_id,
                    "desc": desc,
                    "nickname": nickname,
                    "sec_uid": detail.get("sec_uid") or "",
                    "author_user_id": detail.get("author_uid") or "",
                    "create_time": parsed_ts or int(time.time()),
                    "conv_create_time": pub_time_str[:10].replace("-", ""),
                    "publish_date_full": pub_time_str,
                    "duration": dur_sec * 1000,
                    "digg_count": stats.get("likes", 0),
                    "collect_count": stats.get("collects", 0),
                    "comment_count": stats.get("comments", 0),
                    "share_count": stats.get("shares", 0),
                    "share_url": detail.get("url") or detail.get("share_url") or clean_url,
                    "play_addr": detail.get("video_url") or "",
                    "cover": detail.get("cover_url") or ""
                }]
                fetched_source = "opencli"
        except Exception as e:
            opencli_error = str(e)
            print(f"[*] ⚠️ OpenCLI 提取单视频异常: {e}")

    if not videos and data_provider != "servicehub":
        conn.close()
        return _fallback_blocked_error("提取单视频", opencli_error or "OpenCLI 未返回视频数据")
    if not videos:
        print(f"[*] 🚀 [用户已同意] 正在通过 ServiceHub API 获取单条视频数据: {clean_url} ...")
        res = run_douyin_tool(tool_script, ["video", "--url", clean_url, "--url-type", "videourl", "--type", mode])
        videos = res.get("videos", [])
        if not videos:
            conn.close()
            return {"success": False, "error": "未能提取到视频数据", "raw": res}
        fetched_source = "servicehub"

    v = videos[0]
    aweme_id = str(v.get("aweme_id"))
    nickname = v.get("nickname") or "单个归档博主"
    sec_user_id = v.get("sec_uid") or v.get("author_user_id") or "unknown_sec_uid"
    safe_nickname = sanitize_filename(nickname, max_len=50)

    # 归档至对应博主子文件夹（抖音博主根目录下直接以博主名建夹）
    creators_root = workspace_dir
    creators_root.mkdir(parents=True, exist_ok=True)
    blogger_dir = creators_root / safe_nickname
    blogger_dir.mkdir(parents=True, exist_ok=True)

    desc = v.get("desc") or ""
    tags, clean_title = extract_tags_and_title(desc)
    safe_title = sanitize_filename(clean_title or desc or "视频档案", max_len=30)

    create_time = v.get("create_time", 0)
    conv_date = v.get("conv_create_time") or ""
    if not conv_date and create_time:
        conv_date = datetime.datetime.fromtimestamp(create_time).strftime("%Y%m%d")
    if not conv_date:
        conv_date = datetime.datetime.now().strftime("%Y%m%d")

    publish_date_fmt = v.get("publish_date_full") or (
        f"{conv_date[:4]}-{conv_date[4:6]}-{conv_date[6:8]}" if len(conv_date) == 8 else conv_date
    )

    dur_raw = v.get("duration", 0)
    dur_sec = dur_raw // 1000 if dur_raw > 1000 else dur_raw

    digg = v.get("digg_count", 0)
    collect = v.get("collect_count", 0)
    comment = v.get("comment_count", 0)
    share = v.get("share_count", 0)
    save_rate = round(collect / digg, 4) if digg > 0 else 0.0

    md_filename = f"{safe_nickname}_{conv_date}_{aweme_id}_{safe_title}.md"
    md_file_path = blogger_dir / md_filename

    cursor = conn.cursor()
    # 确保博主存在（user_uid 只在原值为空时补写，保留已有人工/历史数据）
    author_uid_val = str(v.get("author_user_id") or v.get("author_uid") or v.get("user_uid") or "")
    cursor.execute("""
    INSERT INTO bloggers (sec_user_id, nickname, user_uid, source, fetched_at, updated_at)
    VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
    ON CONFLICT(sec_user_id) DO UPDATE SET
        nickname=excluded.nickname,
        user_uid=CASE WHEN COALESCE(bloggers.user_uid, '') = '' THEN excluded.user_uid ELSE bloggers.user_uid END,
        source=COALESCE(NULLIF(excluded.source, ''), bloggers.source),
        fetched_at=CURRENT_TIMESTAMP,
        updated_at=CURRENT_TIMESTAMP;
    """, (sec_user_id, nickname, author_uid_val, fetched_source))

    # 查询已有文案
    cursor.execute("SELECT has_transcript, transcript_ori, transcript_arr, transcript_sum, transcript_segments FROM videos WHERE aweme_id = ?", (aweme_id,))
    existing_row = cursor.fetchone()
    has_transcript = existing_row["has_transcript"] if existing_row else 0
    trans_ori = existing_row["transcript_ori"] if existing_row else None
    trans_arr = existing_row["transcript_arr"] if existing_row else None
    trans_sum = existing_row["transcript_sum"] if existing_row else None
    trans_segments = existing_row["transcript_segments"] if existing_row else None

    video_record = {
        "aweme_id": aweme_id,
        "sec_user_id": sec_user_id,
        "nickname": nickname,
        "title_desc": desc,
        "clean_title": clean_title,
        "tags": tags,
        "publish_date": publish_date_fmt,
        "publish_timestamp": create_time,
        "duration_seconds": dur_sec,
        "digg_count": digg,
        "collect_count": collect,
        "comment_count": comment,
        "share_count": share,
        "save_rate": save_rate,
        "share_url": v.get("share_url", ""),
        "play_url": v.get("play_addr", ""),
        "cover_url": v.get("cover", ""),
        "has_transcript": has_transcript,
        "transcript_ori": trans_ori,
        "transcript_arr": trans_arr,
        "transcript_sum": trans_sum,
        "transcript_segments": trans_segments or "",
        "md_file_path": str(md_file_path.resolve())
    }

    generate_video_markdown(video_record, md_file_path)

    cursor.execute("""
    INSERT INTO videos (
        aweme_id, sec_user_id, nickname, title_desc, tags, publish_date,
        publish_timestamp, duration_seconds, digg_count, collect_count,
        comment_count, share_count, save_rate, share_url, play_url, cover_url,
        has_transcript, transcript_ori, transcript_arr, transcript_sum,
        md_file_path, author_uid, source, fetched_at, updated_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
    ON CONFLICT(aweme_id) DO UPDATE SET
        digg_count=excluded.digg_count,
        collect_count=excluded.collect_count,
        comment_count=excluded.comment_count,
        share_count=excluded.share_count,
        save_rate=excluded.save_rate,
        play_url=CASE WHEN excluded.play_url != '' THEN excluded.play_url ELSE videos.play_url END,
        md_file_path=excluded.md_file_path,
        author_uid=CASE WHEN COALESCE(videos.author_uid, '') = '' THEN excluded.author_uid ELSE videos.author_uid END,
        source=COALESCE(NULLIF(excluded.source, ''), videos.source),
        fetched_at=CURRENT_TIMESTAMP,
        updated_at=CURRENT_TIMESTAMP;
    """, (
        aweme_id, sec_user_id, nickname, desc, json.dumps(tags, ensure_ascii=False),
        publish_date_fmt, create_time, dur_sec, digg, collect, comment, share,
        save_rate, v.get("share_url", ""), v.get("play_addr", ""), v.get("cover", ""),
        has_transcript, trans_ori, trans_arr, trans_sum, str(md_file_path.resolve()),
        author_uid_val, fetched_source
    ))
    conn.commit()
    conn.close()

    return {
        "success": True,
        "video": video_record,
        "md_file_path": str(md_file_path.resolve())
    }


def download_douyin_video_via_skill(id_or_url: str, output_dir: str = None, config: dict = None) -> dict:
    """调度 skill-video-download 将抖音无水印视频按对标档案前缀下载至对应博主目录"""
    if config is None:
        config = load_config()

    dl_script = Path(
        config.get("video_download_skill_path")
        or config.get("douyin", {}).get("video_download_skill_path")
        or DEFAULT_VIDEO_DOWNLOAD_SCRIPT
    )
    if not dl_script.exists():
        return {"success": False, "error": f"未找到视频下载技能脚本: {dl_script}"}

    target_dir = output_dir
    if not target_dir:
        # 优先从本地库查找归属博主目录；未归档则先采集归档再确定博主目录
        clean_target = extract_clean_url(id_or_url)
        aweme_id = None
        if clean_target.isdigit() and 15 <= len(clean_target) <= 25:
            aweme_id = clean_target
        elif HAS_OPENCLI_FETCHER:
            try:
                parsed = parse_douyin_target(clean_target)
                if parsed.get("type") == "video" and parsed.get("id"):
                    aweme_id = parsed["id"]
            except Exception:
                pass

        db_path = Path(config.get("database_path") or DEFAULT_DB_PATH)
        if aweme_id and db_path.exists():
            conn = get_db_connection(db_path)
            row = conn.execute("SELECT nickname, md_file_path FROM videos WHERE aweme_id = ?", (aweme_id,)).fetchone()
            conn.close()
            if row and row["md_file_path"]:
                target_dir = str(Path(row["md_file_path"]).parent)
            elif row and row["nickname"]:
                workspace_dir = Path(config.get("workspace_dir") or DEFAULT_WORKSPACE_DIR)
                target_dir = str(workspace_dir / sanitize_filename(row["nickname"], max_len=50))

        if not target_dir:
            res = process_single_video_task(id_or_url, mode="update", config=config)
            if not res.get("success"):
                return res
            target_dir = str(Path(res["md_file_path"]).parent)

    cmd = [
        sys.executable,
        str(dl_script),
        extract_clean_url(id_or_url),
        "-o", str(target_dir),
        "--filename-style", "benchmark",
        "--json",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        return {
            "success": False,
            "error": (proc.stderr or proc.stdout or f"exit={proc.returncode}").strip(),
        }
    try:
        return json.loads(proc.stdout)
    except Exception:
        return {"success": True, "raw_output": proc.stdout.strip(), "output_dir": str(target_dir)}

def process_transcribe_task(aweme_id_or_url: str, config: dict = None, with_arr: bool = False) -> dict:
    if config is None:
        config = load_config()

    db_path = Path(config["database_path"])
    tool_script = Path(config["servicehub_skill_path"])
    # 独立 ASR 技能脚本（走 ServiceHub 付费轮转 ASR，不依赖其视频索引）
    asr_script = Path(config["asr_skill_path"])

    clean_input = extract_clean_url(aweme_id_or_url)
    conn = get_db_connection(db_path)
    init_db(conn)
    cursor = conn.cursor()

    aweme_id = clean_input
    if "http" in clean_input or len(clean_input) < 15:
        # 尝试从库里查
        cursor.execute("SELECT aweme_id FROM videos WHERE share_url LIKE ? OR aweme_id = ?", (f"%{clean_input}%", clean_input))
        row = cursor.fetchone()
        if row:
            aweme_id = row["aweme_id"]
        else:
            # 如果是链接且库里没有，先抓取单条视频
            print(f"[*] 视频尚未入库，正在先获取视频元数据: {clean_input} ...")
            sub_res = process_single_video_task(clean_input, mode="update", config=config)
            if not sub_res.get("success"):
                conn.close()
                return sub_res
            aweme_id = sub_res["video"]["aweme_id"]

    print(f"[*] 🎙️ 开始提取视频转录文案 (aweme_id: {aweme_id}) ...")

    # 步骤一：提取原始 ASR 逐字稿
    # 主通道：skill-media-asr-transcriber（独立 ASR 技能）
    #   该技能走 ServiceHub 付费轮转 ASR（/api/asr/paid-rotation），以媒体直链为入参，
    #   **不依赖 ServiceHub 的视频索引**，因此本智能体的 OpenCLI 取数链路
    #   （不在 ServiceHub 服务器侧建档）也能直接产出口播文案与逐句时间戳。
    text_ori = ""
    segments = []
    asr_source = ""
    share_for_asr = _resolve_prime_url(conn, aweme_id, clean_input)
    if share_for_asr:
        print("[*] 正在调用 skill-media-asr-transcriber 提取原始逐字稿 (ori) ...")
        res_asr = run_douyin_tool(
            asr_script,
            [share_for_asr, "--format", "sentence_timestamps"],
        )
        if res_asr.get("success"):
            text_ori = res_asr.get("transcribed_text") or ""
            segments = res_asr.get("transcript_segments") or []
            asr_source = res_asr.get("media_source", "paid-rotation")
            print(
                f"[*] ✅ ASR 完成：{len(text_ori)} 字 / {len(segments)} 句"
                f"（取链方式：{asr_source}）"
            )
        else:
            print(f"[*] ⚠️ ASR 技能未产出结果: {res_asr.get('error')} / {res_asr.get('message')}")

    # 兜底通道：ServiceHub 抖音文案接口 text --ids（依赖索引，需先建档）
    if not text_ori:
        print("[*] ⚠️ ASR 技能通道未产出结果，回退至 ServiceHub 文案通道 ...")
        res_ori = run_douyin_tool(tool_script, ["text", "--ids", aweme_id, "--type", "ori"])
        ori_results = res_ori.get("data", {}).get("results", [])
        if not ori_results or not ori_results[0].get("success"):
            if share_for_asr:
                print("[*] ⚠️ ServiceHub 尚未索引该视频，正在用分享链接预热建档后重试 ...")
                _prime_servicehub_index(tool_script, share_for_asr)
                res_ori = run_douyin_tool(tool_script, ["text", "--ids", aweme_id, "--type", "ori"])
                ori_results = res_ori.get("data", {}).get("results", [])
        if not ori_results or not ori_results[0].get("success"):
            conn.close()
            return {"success": False, "error": "获取原始文案失败", "raw": res_ori}
        text_ori = ori_results[0].get("video_text_ori", "")
        asr_source = "text--ids"

    # 步骤二：可选产出 AI 标点语义规整稿 (arr)
    # 该能力属 ServiceHub 抖音文案接口（LLM 加工），需在 ServiceHub 服务器侧建档，
    # 与本智能体的 OpenCLI 主链路不同，因此默认不执行，仅在显式 --with-arr 时开启。
    text_arr = ""
    if with_arr:
        print("[*] 正在请求 AI 标点语义规整稿 (arr，走 ServiceHub 文案接口) ...")
        res_arr = run_douyin_tool(tool_script, ["text", "--ids", aweme_id, "--type", "arr"])
        arr_results = res_arr.get("data", {}).get("results", [])
        if arr_results and arr_results[0].get("success"):
            text_arr = arr_results[0].get("video_text_arr", "")
        if not text_arr and share_for_asr:
            # arr 通道同样依赖索引；若为空则建档后重试一次
            _prime_servicehub_index(tool_script, share_for_asr)
            res_arr = run_douyin_tool(tool_script, ["text", "--ids", aweme_id, "--type", "arr"])
            arr_results = res_arr.get("data", {}).get("results", [])
            if arr_results and arr_results[0].get("success"):
                text_arr = arr_results[0].get("video_text_arr", "")
    else:
        print("[*] 跳过 AI 规整稿 (arr)。如需产出请加 --with-arr（该通道需 ServiceHub 侧建档）")

    # 步骤三：回填数据库
    cursor.execute("""
    UPDATE videos SET
        has_transcript = 1,
        transcript_ori = ?,
        transcript_arr = ?,
        transcript_segments = ?,
        updated_at = CURRENT_TIMESTAMP
    WHERE aweme_id = ?;
    """, (text_ori, text_arr, json.dumps(segments, ensure_ascii=False) if segments else None, aweme_id))
    conn.commit()

    # 步骤四：回填并重写 Markdown 档案
    cursor.execute("SELECT * FROM videos WHERE aweme_id = ?", (aweme_id,))
    v_row = cursor.fetchone()
    if v_row and v_row["md_file_path"]:
        md_path = Path(v_row["md_file_path"])
        video_record = dict(v_row)
        video_record["has_transcript"] = 1
        video_record["transcript_ori"] = text_ori
        video_record["transcript_arr"] = text_arr
        video_record["transcript_segments"] = json.dumps(segments, ensure_ascii=False) if segments else ""
        video_record["clean_title"] = extract_tags_and_title(v_row["title_desc"] or "")[1]
        generate_video_markdown(video_record, md_path)
        print(f"[*] ✅ Markdown 档案已更新文案: {md_path.resolve()}")

    conn.close()

    return {
        "success": True,
        "aweme_id": aweme_id,
        "asr_source": asr_source,
        "segment_count": len(segments),
        "transcript_arr": text_arr,
        "transcript_ori_preview": text_ori[:100] + "..." if len(text_ori) > 100 else text_ori,
        "md_file_path": v_row["md_file_path"] if v_row else ""
    }

def list_stored_videos(blogger: str = None, sort: str = "digg", limit: int = 15, config: dict = None) -> list:
    if config is None:
        config = load_config()

    db_path = Path(config["database_path"])
    conn = get_db_connection(db_path)
    init_db(conn)
    cursor = conn.cursor()

    order_clause = "digg_count DESC"
    if sort == "collect":
        order_clause = "collect_count DESC"
    elif sort == "save_rate":
        order_clause = "save_rate DESC"
    elif sort == "date":
        order_clause = "publish_date DESC"

    query = f"SELECT aweme_id, nickname, title_desc, publish_date, duration_seconds, digg_count, collect_count, save_rate, has_transcript, md_file_path FROM videos"
    params = []
    if blogger:
        query += " WHERE nickname LIKE ?"
        params.append(f"%{blogger}%")

    query += f" ORDER BY {order_clause} LIMIT ?"
    params.append(limit)

    cursor.execute(query, params)
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

def parse_comment_item(item: dict, default_aweme_id: str = "") -> dict:
    user_info = item.get("user") or {}
    sec_user_id = item.get("sec_user_id") or user_info.get("sec_uid") or ""
    user_uid = str(item.get("user_uid") or user_info.get("uid") or "")
    nickname = item.get("user_nickname") or user_info.get("nickname") or item.get("nickname") or ""
    return {
        "cid": str(item.get("cid") or ""),
        "aweme_id": str(item.get("aweme_id") or default_aweme_id),
        "root_cid": None,
        "level": int(item.get("level") or 1),
        "reply_id": str(item.get("reply_id") or "0"),
        "reply_to_reply_id": str(item.get("reply_to_reply_id") or "0"),
        "sec_user_id": str(sec_user_id),
        "user_uid": user_uid,
        "nickname": str(nickname),
        "text": str(item.get("text") or ""),
        "digg_count": int(item.get("digg_count") or 0),
        "reply_comment_total": int(item.get("reply_comment_total") or 0),
        "ip_label": str(item.get("ip_label") or ""),
        "create_time": int(item.get("create_time") or 0)
    }

def parse_reply_item(item: dict, root_cid: str, default_aweme_id: str = "") -> dict:
    user_info = item.get("user") or {}
    sec_user_id = item.get("sec_user_id") or user_info.get("sec_uid") or ""
    user_uid = str(item.get("user_uid") or user_info.get("uid") or "")
    nickname = item.get("user_nickname") or user_info.get("nickname") or item.get("nickname") or ""
    resolved_root = str(item.get("root_cid") or root_cid or "")
    return {
        "cid": str(item.get("cid") or ""),
        "root_cid": resolved_root,
        "aweme_id": str(item.get("aweme_id") or default_aweme_id),
        "level": int(item.get("level") or 2),
        "reply_id": str(item.get("reply_id") or resolved_root or "0"),
        "reply_to_reply_id": str(item.get("reply_to_reply_id") or "0"),
        "sec_user_id": str(sec_user_id),
        "user_uid": user_uid,
        "nickname": str(nickname),
        "text": str(item.get("text") or ""),
        "digg_count": int(item.get("digg_count") or 0),
        "reply_comment_total": int(item.get("reply_comment_total") or 0),
        "ip_label": str(item.get("ip_label") or ""),
        "create_time": int(item.get("create_time") or 0)
    }

def save_comments_to_db(conn: sqlite3.Connection, comments: list, source: str = ""):
    cursor = conn.cursor()
    for c in comments:
        if not c.get("cid"):
            continue
        cursor.execute("""
        INSERT INTO video_comments (
            cid, aweme_id, root_cid, level, reply_id, reply_to_reply_id, sec_user_id, user_uid,
            nickname, text, digg_count, reply_comment_total, ip_label, create_time, source, fetched_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        ON CONFLICT(cid) DO UPDATE SET
            digg_count = excluded.digg_count,
            reply_comment_total = excluded.reply_comment_total,
            ip_label = excluded.ip_label,
            source = COALESCE(NULLIF(excluded.source, ''), video_comments.source),
            fetched_at = COALESCE(excluded.fetched_at, video_comments.fetched_at),
            user_uid = CASE WHEN COALESCE(video_comments.user_uid, '') = '' THEN excluded.user_uid ELSE video_comments.user_uid END,
            sec_user_id = CASE WHEN COALESCE(video_comments.sec_user_id, '') = '' THEN excluded.sec_user_id ELSE video_comments.sec_user_id END,
            updated_at = CURRENT_TIMESTAMP
        """, (
            c["cid"], c.get("aweme_id", ""), c.get("root_cid"), int(c.get("level") or 1),
            str(c.get("reply_id") or "0"), str(c.get("reply_to_reply_id") or "0"),
            c.get("sec_user_id", ""), c.get("user_uid", ""),
            c.get("nickname", ""), c.get("text", ""), int(c.get("digg_count") or 0),
            int(c.get("reply_comment_total") or 0), c.get("ip_label", ""),
            int(c.get("create_time") or 0), source or None
        ))
    conn.commit()

def save_replies_to_db(conn: sqlite3.Connection, replies: list, source: str = ""):
    cursor = conn.cursor()
    for r in replies:
        if not r.get("cid"):
            continue
        cursor.execute("""
        INSERT INTO video_comment_replies (
            cid, root_cid, aweme_id, level, reply_id, reply_to_reply_id, sec_user_id, user_uid,
            nickname, text, digg_count, reply_comment_total, ip_label, create_time, source, fetched_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        ON CONFLICT(cid) DO UPDATE SET
            digg_count = excluded.digg_count,
            reply_comment_total = excluded.reply_comment_total,
            ip_label = excluded.ip_label,
            source = COALESCE(NULLIF(excluded.source, ''), video_comment_replies.source),
            fetched_at = COALESCE(excluded.fetched_at, video_comment_replies.fetched_at),
            user_uid = CASE WHEN COALESCE(video_comment_replies.user_uid, '') = '' THEN excluded.user_uid ELSE video_comment_replies.user_uid END,
            sec_user_id = CASE WHEN COALESCE(video_comment_replies.sec_user_id, '') = '' THEN excluded.sec_user_id ELSE video_comment_replies.sec_user_id END,
            updated_at = CURRENT_TIMESTAMP
        """, (
            r["cid"], r.get("root_cid", ""), r.get("aweme_id", ""), int(r.get("level") or 2),
            str(r.get("reply_id") or r.get("root_cid") or "0"), str(r.get("reply_to_reply_id") or "0"),
            r.get("sec_user_id", ""), r.get("user_uid", ""),
            r.get("nickname", ""), r.get("text", ""), int(r.get("digg_count") or 0),
            int(r.get("reply_comment_total") or 0), r.get("ip_label", ""),
            int(r.get("create_time") or 0), source or None
        ))
    conn.commit()

def _comments_provider(config: dict) -> str:
    return str((config or {}).get("comments_provider") or "opencli").strip().lower()

def _extract_aweme_id_hint(text) -> str:
    m = re.search(r'(\d{15,25})', str(text or ''))
    return m.group(1) if m else ''

def process_comments_task_opencli(aweme_id: str, turns: int = 1, count: int = 20, config: dict = None, cursor: str = "0") -> dict:
    if config is None:
        config = load_config()
    tool_script = Path(config.get("opencli_skill_path") or DEFAULT_OPENCLI_FETCHER)
    args = ["comments", str(aweme_id), "--cursor", str(cursor), "--count", str(count), "--turns", str(turns), "-f", "json"]
    return run_douyin_tool(tool_script, args)

def process_comment_replies_batch_opencli(aweme_id: str, cids, count: int = 20, max_pages: int = 3, config: dict = None) -> dict:
    if config is None:
        config = load_config()
    tool_script = Path(config.get("opencli_skill_path") or DEFAULT_OPENCLI_FETCHER)
    if isinstance(cids, (list, tuple)):
        cids_str = ",".join(str(x).strip() for x in cids if str(x).strip())
    else:
        cids_str = str(cids or '').strip()
    args = ["comment-replies", str(aweme_id), "--cids", cids_str, "--count", str(count), "--max-pages", str(max_pages), "-f", "json"]
    return run_douyin_tool(tool_script, args)

def process_comments_task(id_or_url: str, turns: int = 1, count: int = 20, mode: str = "update", config: dict = None, cursor: str = "0") -> dict:
    if config is None:
        config = load_config()
    if _comments_provider(config) == "servicehub":
        tool_script = Path(config["servicehub_skill_path"])
        clean_input = extract_clean_url(id_or_url)
        args = ["comment", "--type", mode, "--turns", str(turns), "--count", str(count), "--cursor", str(cursor)]
        if "http" in clean_input:
            args.extend(["--url", clean_input])
        else:
            args.extend(["--id", clean_input])
        return run_douyin_tool(tool_script, args)
    # OpenCLI 通道（默认）：通过 skill-douyin-opencli-fetcher 的 comments 命令抓取主评论
    clean_input = extract_clean_url(str(id_or_url or ''))
    aweme_id = _extract_aweme_id_hint(clean_input)
    if not aweme_id:
        res = process_single_video_task(clean_input, mode="update", config=config)
        aweme_id = ((res.get("video") or {}).get("aweme_id") if isinstance(res, dict) else None) or _extract_aweme_id_hint(clean_input)
        if not aweme_id and isinstance(res, dict) and res.get("fallback_blocked"):
            return {"status": "error", "message": res.get("error"), "opencli_error": res.get("opencli_error"), "fallback_blocked": True}
    if not aweme_id:
        return {"status": "error", "message": "OpenCLI 评论抓取需要 aweme_id 或可解析的视频链接"}
    return process_comments_task_opencli(aweme_id, turns=turns, count=count, config=config, cursor=cursor)

def process_comment_reply_task(comment_id: str, id_or_url: str = None, turns: int = 1, count: int = 20, mode: str = "update", config: dict = None, cursor: str = "0") -> dict:
    if config is None:
        config = load_config()
    if _comments_provider(config) == "servicehub":
        tool_script = Path(config["servicehub_skill_path"])
        args = ["comment-reply", "--cid", str(comment_id), "--type", mode, "--turns", str(turns), "--count", str(count), "--cursor", str(cursor)]
        if id_or_url:
            clean_input = extract_clean_url(id_or_url)
            if "http" in clean_input:
                args.extend(["--url", clean_input])
            else:
                args.extend(["--id", clean_input])
        return run_douyin_tool(tool_script, args)
    # OpenCLI 通道（默认）：单根评论走批量接口，max_pages 沿用 turns 语义
    aweme_id = _extract_aweme_id_hint(id_or_url)
    if not aweme_id:
        return {"status": "error", "message": "OpenCLI 楼中楼抓取需要 aweme_id"}
    res = process_comment_replies_batch_opencli(aweme_id, [str(comment_id)], count=count, max_pages=turns, config=config)
    if isinstance(res, dict) and res.get("status") == "error":
        return {"status": "error", "comments": [], "roots": [], "stderr": res.get("stderr"), "message": res.get("message")}
    return {"status": "ok", "comments": res.get("replies") or [], "roots": res.get("roots") or []}

def collect_video_comments_pipeline(
    id_or_url: str = None,
    max_turns: int = 10,
    min_digg: int = 10,
    min_replies: int = 3,
    max_reply_turns: int = 3,
    mode: str = "update",
    config: dict = None
) -> dict:
    """
    单视频高价值评论与楼中楼动态自适应采集流水线：
    1. 用户指定视频，或自动选定库中未采集且评论数最高的 TOP 1 视频；
    2. 主评论按 cursor 断点续翻（v4.6.0，评论通道默认 OpenCLI）：首次 cursor="0"，每次请求只取 1 页（turns=1），读取响应 next_cursor 续翻下一页，不重拉前面页；最高 max_turns 页（默认 10 页）或 has_more=false 停止；不再以“本页无≥10赞”提前熔断（网页评论为综合排序，低赞页后仍可能出现高赞），min_digg 仅用于 valuable 统计；
    3. 筛选已入库且 reply_comment_total >= min_replies 的高争议主评；OpenCLI 通道一次批量抓取全部主评的楼中楼（每楼自动翻页最多 max_reply_turns 页）；ServiceHub 通道保留逐楼抓取；
    4. 全量落库至 SQLite (video_comments / video_comment_replies)；
    5. 返回汇总报告并给出下一条候选视频。
    """
    if config is None:
        config = load_config()
    source_label = "servicehub" if _comments_provider(config) == "servicehub" else "opencli"
    db_path = Path(config["database_path"])
    conn = get_db_connection(db_path)
    init_db(conn)

    cursor = conn.cursor()
    target_video = None

    if id_or_url:
        clean_input = extract_clean_url(id_or_url)
        cursor.execute("SELECT * FROM videos WHERE aweme_id = ? OR share_url LIKE ?", (clean_input, f"%{clean_input}%"))
        row = cursor.fetchone()
        if row:
            target_video = dict(row)
        else:
            video_fetch_res = process_single_video_task(clean_input, mode=mode, config=config)
            if video_fetch_res.get("success") and video_fetch_res.get("video"):
                target_video = video_fetch_res["video"]
            else:
                conn.close()
                return {
                    "status": "error",
                    "message": video_fetch_res.get("error") or "采集评论前解析视频信息失败",
                    "opencli_error": video_fetch_res.get("opencli_error"),
                    "fallback_blocked": video_fetch_res.get("fallback_blocked", False),
                }
    else:
        # 查找未采集过评论且 comment_count 最高的视频
        cursor.execute("""
            SELECT * FROM videos
            WHERE aweme_id NOT IN (SELECT DISTINCT aweme_id FROM video_comments)
            ORDER BY comment_count DESC
            LIMIT 1
        """)
        row = cursor.fetchone()
        if not row:
            # 若所有视频都已采集过，则默认选评论数最多的视频
            cursor.execute("SELECT * FROM videos ORDER BY comment_count DESC LIMIT 1")
            row = cursor.fetchone()
        if not row:
            conn.close()
            return {"status": "error", "message": "数据库中无可用视频，请先采集博主主页或视频！"}
        target_video = dict(row)

    aweme_id = target_video["aweme_id"]

    # 阶段一：按 cursor 断点续翻抓取一级主评论（每次只取 1 页，不重拉前面页）
    seen_cids = set()
    turns_used = 0
    new_comments_by_turn = {}
    page_cursor = "0"
    stop_reason = ""
    cursor_trace = []
    primary_fetch_error = None

    for turn in range(1, max_turns + 1):
        turns_used = turn
        req_cursor = page_cursor
        resp = process_comments_task(aweme_id, turns=1, count=20, mode=mode, config=config, cursor=page_cursor)
        if isinstance(resp, dict) and resp.get("status") == "error":
            primary_fetch_error = str(resp.get("stderr") or resp.get("message") or resp)[:300]
        raw_comments = resp.get("comments") or []
        if not raw_comments and mode == "update" and _comments_provider(config) == "servicehub":
            fallback = process_comments_task(aweme_id, turns=1, count=20, mode="extract", config=config, cursor=page_cursor)
            raw_comments = fallback.get("comments") or []
            if raw_comments:
                resp = fallback

        new_in_this_turn = []
        for item in raw_comments:
            parsed = parse_comment_item(item, default_aweme_id=aweme_id)
            if parsed["cid"] and parsed["cid"] not in seen_cids:
                seen_cids.add(parsed["cid"])
                new_in_this_turn.append(parsed)

        new_comments_by_turn[turn] = len(new_in_this_turn)

        next_cursor = resp.get("next_cursor")
        has_more = resp.get("has_more")
        trace = {
            "turn": turn,
            "request_cursor": req_cursor,
            "next_cursor": next_cursor,
            "has_more": has_more,
            "returned_total": len(raw_comments),
            "new_comments": len(new_in_this_turn),
            "stop": None,
        }
        cursor_trace.append(trace)

        if new_in_this_turn:
            save_comments_to_db(conn, new_in_this_turn, source=source_label)
        else:
            # 已经没有新评论，到底了；若本次请求本身报错则单独标记，避免掩盖故障
            stop_reason = "fetch_error" if (isinstance(resp, dict) and resp.get("status") == "error") else "no_new_comments"
            trace["stop"] = stop_reason
            break

        # 注：min_digg 仅用于 valuable 统计，不再作为“本页无≥10赞即熔断”的停止条件
        # （抖音网页评论接口为综合排序，低赞页之后仍可能出现高赞评论）

        # 用响应 next_cursor 断点续翻下一页；无更多页 / 游标缺失 / 游标不再前进则停止
        if has_more is False or not next_cursor or str(next_cursor) == str(page_cursor):
            stop_reason = "no_more_pages"
            trace["stop"] = stop_reason
            break
        page_cursor = str(next_cursor)
    else:
        stop_reason = "max_turns_reached"
        if cursor_trace:
            cursor_trace[-1]["stop"] = stop_reason

    # 阶段二：根据 reply_comment_total >= min_replies 穿透抓取二级回复
    cursor.execute("""
        SELECT cid, text, digg_count, reply_comment_total, nickname
        FROM video_comments
        WHERE aweme_id = ? AND reply_comment_total >= ?
        ORDER BY reply_comment_total DESC
    """, (aweme_id, min_replies))
    qualifying_roots = [dict(r) for r in cursor.fetchall()]

    replies_collected_count = 0
    sub_replies_stats = []
    reply_collection_error = None

    if _comments_provider(config) != "servicehub":
        # OpenCLI 通道：一次批量抓取全部高回复主评的楼中楼（每楼自动翻页，最多 max_reply_turns 页）
        if qualifying_roots:
            qualifying_cids = [r["cid"] for r in qualifying_roots]
            batch_resp = process_comment_replies_batch_opencli(
                aweme_id, qualifying_cids, count=20, max_pages=max_reply_turns, config=config
            )
            if batch_resp.get("status") == "error":
                reply_collection_error = str(batch_resp.get("stderr") or batch_resp.get("message") or batch_resp)[:300]
            elif batch_resp.get("errors"):
                reply_collection_error = "; ".join(
                    f"{e.get('root_cid')}: {e.get('error')}" for e in batch_resp.get("errors")
                )[:300]
            raw_replies = batch_resp.get("replies") or []
            parsed_replies = [
                parse_reply_item(item, root_cid=str(item.get("root_cid") or ""), default_aweme_id=aweme_id)
                for item in raw_replies
            ]
            if parsed_replies:
                save_replies_to_db(conn, parsed_replies, source=source_label)
                replies_collected_count = len(parsed_replies)
            root_stats = {str(s.get("root_cid")): s for s in (batch_resp.get("roots") or [])}
            for root in qualifying_roots:
                root_cid = root["cid"]
                st = root_stats.get(str(root_cid)) or {}
                rep_total = root.get("reply_comment_total") or 0
                if rep_total <= 20:
                    reply_turns = 1
                else:
                    reply_turns = min(max_reply_turns, (rep_total + 19) // 20)
                sub_replies_stats.append({
                    "root_cid": root_cid,
                    "root_text": root["text"],
                    "root_digg": root["digg_count"],
                    "root_replies_total": rep_total,
                    "reply_turns": st.get("pages", reply_turns),
                    "fetched_replies": st.get("count", 0)
                })
    else:
        for root in qualifying_roots:
            root_cid = root["cid"]
            rep_total = root.get("reply_comment_total") or 0
            if rep_total <= 20:
                reply_turns = 1
            else:
                # 回复数大于 20 条，自动向后翻页，最多翻 3 页 (max_reply_turns)
                reply_turns = min(max_reply_turns, (rep_total + 19) // 20)

            rep_resp = process_comment_reply_task(root_cid, id_or_url=aweme_id, turns=reply_turns, count=20, mode=mode, config=config)
            raw_replies = rep_resp.get("comments") or []
            if not raw_replies and mode == "update":
                rep_fallback = process_comment_reply_task(root_cid, id_or_url=aweme_id, turns=reply_turns, count=20, mode="extract", config=config)
                raw_replies = rep_fallback.get("comments") or []

            parsed_replies = [parse_reply_item(item, root_cid=root_cid, default_aweme_id=aweme_id) for item in raw_replies]
            if parsed_replies:
                save_replies_to_db(conn, parsed_replies, source=source_label)
                replies_collected_count += len(parsed_replies)
                sub_replies_stats.append({
                    "root_cid": root_cid,
                    "root_text": root["text"],
                    "root_digg": root["digg_count"],
                    "root_replies_total": rep_total,
                    "reply_turns": reply_turns,
                    "fetched_replies": len(parsed_replies)
                })

    # 统计数据
    total_comments_in_db = cursor.execute("SELECT COUNT(*) FROM video_comments WHERE aweme_id = ?", (aweme_id,)).fetchone()[0]
    valuable_comments_in_db = cursor.execute("SELECT COUNT(*) FROM video_comments WHERE aweme_id = ? AND digg_count >= ?", (aweme_id, min_digg)).fetchone()[0]
    total_replies_in_db = cursor.execute("SELECT COUNT(*) FROM video_comment_replies WHERE aweme_id = ?", (aweme_id,)).fetchone()[0]

    # TOP 5 高赞主评
    cursor.execute("""
        SELECT cid, nickname, text, digg_count, reply_comment_total, ip_label
        FROM video_comments
        WHERE aweme_id = ?
        ORDER BY digg_count DESC
        LIMIT 5
    """, (aweme_id,))
    top_primary_comments = [dict(r) for r in cursor.fetchall()]

    # 下一条未采集的候选视频
    cursor.execute("""
        SELECT aweme_id, nickname, title_desc, comment_count, digg_count
        FROM videos
        WHERE aweme_id NOT IN (SELECT DISTINCT aweme_id FROM video_comments)
        ORDER BY comment_count DESC
        LIMIT 1
    """)
    next_cand = cursor.fetchone()
    next_candidate = dict(next_cand) if next_cand else None

    conn.close()

    return {
        "status": "success",
        "video": {
            "aweme_id": target_video.get("aweme_id"),
            "nickname": target_video.get("nickname"),
            "title_desc": target_video.get("title_desc"),
            "comment_count": target_video.get("comment_count"),
            "digg_count": target_video.get("digg_count")
        },
        "collection_summary": {
            "turns_used": turns_used,
            "max_turns_limit": max_turns,
            "min_digg_threshold": min_digg,
            "min_replies_threshold": min_replies,
            "turns_detail": new_comments_by_turn,
            "stop_reason": stop_reason,
            "cursor_mode": "incremental_next_cursor",
            "comments_provider": _comments_provider(config),
            "cursor_trace": cursor_trace,
            "total_primary_comments_stored": total_comments_in_db,
            "valuable_primary_comments_stored": valuable_comments_in_db,
            "qualifying_roots_count": len(qualifying_roots),
            "total_sub_replies_stored": total_replies_in_db,
            "sub_replies_error": reply_collection_error,
            "primary_fetch_error": primary_fetch_error
        },
        "top_primary_comments": top_primary_comments,
        "qualifying_roots_with_replies": sub_replies_stats,
        "next_candidate_video": next_candidate
    }

def classify_comment_level2(text: str) -> tuple:
    t = (text or "").strip()
    if not t:
        return ("情绪", "感性宣泄：扎心焦虑与共情叹息")
    
    # 1. 需求 / 疑问求助
    if any(w in t.lower() for w in ['opc是啥', '什么是opc', 'opc到底是啥', 'opc', '0pc是啥', '0pc', 'prd是brd', 'brd']):
        return ("需求", "概念释义：OPC/一人公司/术语求知")
    if any(re.search(p, t, re.IGNORECASE) for p in [r'(@豆包|总结一下|帮我总结|提取文案)']):
        return ("需求", "工具功能：AI总结/文案提取求助")
    if any(w in t for w in ['数据标注', '标注可以吗', '测试岗', '求带', '求人带', '怎么学', '怎么做副业', '怎么联系', '找什么工作']):
        return ("需求", "职业出路：转行转型与求教指路")
    if any(w in t for w in ['为什么用ai', '为什么用AI', '怎么花的完', '有人能给我解答', '解答一下', '怎么可能', '为什么']):
        if '?' in t or '？' in t:
            return ("需求", "逻辑困惑：职场反常识因果求答")
    if ('?' in t or '？' in t) and any(w in t for w in ['请问', '怎么', '如何', '什么', '啥', '可以吗', '行吗', '能不能', '求']):
        return ("需求", "职业出路：转行转型与求教指路")

    # 2. 事实 / 亲身经历
    if any(w in t for w in ['部门第一个用ai', '部门第一个用AI', '各种宣讲', 'skill共享平台', '科创板', '工作流都被监控', '裁了一半人', '裁掉']):
        return ("事实", "实操遭遇：首推AI/搭建系统遭优化")
    if any(w in t for w in ['我37', '失业2个月', '36刚入职', '20，我一个同事25', '天津找工作', '29岁都不要了', '二十六七', '我20', '我25']):
        return ("事实", "求职遭遇：极端年龄卡点与失业现状")
    if any(w in t for w in ['大三的时候疯狂学 java', '大三的时候', '学 java', '做图', '开品', '第一天入职椅子都没坐下', '医疗数据标注']):
        return ("事实", "行业切面：基层程序员/转岗经历")
    if any(w in t for w in ['我们公司', '我司', '我身边', '我朋友', '我同事', '我之前遇到']) and any(w in t for w in ['被裁', '离职', '入职', '招人', '换了', '干了']):
        return ("事实", "行业切面：身边职场真实案例")

    # 3. 情绪 / 态度感叹
    if any(w in t for w in ['灭霸', '种地', '混子，一点不焦虑', '混子', '躺平', '干没了']):
        return ("情绪", "黑色幽默：逃避现实与搞笑自嘲")
    if re.match(r'^@\S+(\s+@\S+)*(\s*(丸拉|来看|快看|绝了|哈哈|呜呜))?$', t) or (t.startswith('@') and len(t) <= 15):
        return ("情绪", "社交互动：艾特好友与围观抱团")
    if any(w in t for w in ['太真实了', '扎心', '心酸', '我快被斩杀了', '太难了', '哭笑', '笑死', '哈哈哈', '真实', '悲哀', '难受']):
        return ("情绪", "感性宣泄：扎心焦虑与共情叹息")

    # 4. 观点 / 认知判断
    if any(w in t for w in ['裁不裁你看的是当下的重要性', '当下重要性', '偷偷用', '自己用', 'token', '提升自己', '方便你裁员', '自掘坟墓', '自己挖坑']):
        return ("观点", "职场博弈：AI自保法则与偷偷自用")
    if any(w in t for w in ['斩杀线', '应届毕业', '应届生', '女孩子斩杀线', '28岁', '已婚未育', '33岁', '35岁', '前移', '年龄']):
        return ("观点", "淘汰机制：年龄斩杀线与女性/应届生危机")
    if any(w in t for w in ['服务类', '客服', '转人工', '实体', '人性化', '有温度', '手艺', '厨师', '美甲', '修脚']):
        return ("观点", "替代边界：服务温度与情感不可替代性")
    if any(w in t for w in ['铁人三项', '外卖', '网约车', '快递', '供需失衡', '机器人', '底线', '蓄水池', '兜底', '无人驾驶']):
        return ("观点", "底层退路：铁人三项饱和与兜底就业承压")
    if any(w in t for w in ['商鞅', '变法', '推进社会', '前仆后继', '代价', '大一统', '历史', '存钱', '消费', '经济周期', '利益']):
        return ("观点", "历史周期：技术变革代价与宏观社会博弈")

    if '?' in t or '？' in t:
        return ("需求", "职业出路：转行转型与求教指路")
    if len(t) <= 8:
        return ("情绪", "感性宣泄：扎心焦虑与共情叹息")
    return ("观点", "职场博弈：AI自保法则与偷偷自用")

def analyze_video_comments_pipeline(id_or_url: str = None, config: dict = None) -> dict:
    """
    单视频评论二级细分归纳与双口径统计分析流水线：
    1. 锁定目标视频；
    2. 加载该视频在库中的所有一级主评与二级楼中楼回复；
    3. 执行信息归纳 (二级细分主题打标) 并回填数据库；
    4. 计算双口径分布 (条数占比 vs 1+点赞加权声量占比)；
    5. 生成原汁原味高赞榜 Top 10 与高回复争议榜 Top 10 (含代表性子回复)；
    6. 自动在对应博主子文件夹下生成评论分析自动底稿（{博主名}_{YYYYMMDD}_{aweme_id}_评论深度分析报告_自动底稿.md，YYYYMMDD 取视频发布日期）。
    """
    if config is None:
        config = load_config()
    db_path = Path(config["database_path"])
    workspace_dir = Path(config["workspace_dir"])
    conn = get_db_connection(db_path)
    init_db(conn)

    cursor = conn.cursor()
    target_video = None

    if id_or_url:
        clean_input = extract_clean_url(id_or_url)
        cursor.execute("SELECT * FROM videos WHERE aweme_id = ? OR share_url LIKE ?", (clean_input, f"%{clean_input}%"))
        row = cursor.fetchone()
        if row:
            target_video = dict(row)
        else:
            target_video = {"aweme_id": clean_input, "nickname": "指定视频", "title_desc": "手动指定视频", "publish_date": "", "digg_count": 0, "comment_count": 0, "collect_count": 0, "share_count": 0, "save_rate": 0.0}
    else:
        cursor.execute("""
            SELECT v.* FROM videos v
            JOIN video_comments c ON v.aweme_id = c.aweme_id
            GROUP BY v.aweme_id
            ORDER BY COUNT(c.cid) DESC
            LIMIT 1
        """)
        row = cursor.fetchone()
        if not row:
            conn.close()
            return {"status": "error", "message": "数据库中尚无已采集评论的视频，请先执行 collect-comments！"}
        target_video = dict(row)

    aweme_id = target_video["aweme_id"]

    try:
        cursor.execute("ALTER TABLE video_comments ADD COLUMN category TEXT")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE video_comment_replies ADD COLUMN category TEXT")
    except Exception:
        pass

    c_rows = conn.execute("SELECT cid, text, digg_count, reply_comment_total, nickname, ip_label FROM video_comments WHERE aweme_id = ?", (aweme_id,)).fetchall()
    r_rows = conn.execute("SELECT cid, root_cid, text, digg_count, nickname, ip_label FROM video_comment_replies WHERE aweme_id = ?", (aweme_id,)).fetchall()

    if not c_rows and not r_rows:
        conn.close()
        return {"status": "error", "message": f"视频 {aweme_id} 尚未入库评论，请先采集评论！"}

    all_items = []
    for r in c_rows:
        l1, l2 = classify_comment_level2(r['text'])
        cursor.execute("UPDATE video_comments SET category = ? WHERE cid = ?", (l1, r['cid']))
        all_items.append({
            "cid": r['cid'],
            "level": "一级主评",
            "l1": l1,
            "l2": l2,
            "text": r['text'],
            "digg_count": r['digg_count'] or 0,
            "reply_count": r['reply_comment_total'] or 0,
            "nickname": r['nickname'],
            "ip_label": r['ip_label'],
            "weight": 1 + (r['digg_count'] or 0)
        })

    for r in r_rows:
        l1, l2 = classify_comment_level2(r['text'])
        cursor.execute("UPDATE video_comment_replies SET category = ? WHERE cid = ?", (l1, r['cid']))
        all_items.append({
            "cid": r['cid'],
            "root_cid": r['root_cid'],
            "level": "二级回复",
            "l1": l1,
            "l2": l2,
            "text": r['text'],
            "digg_count": r['digg_count'] or 0,
            "reply_count": 0,
            "nickname": r['nickname'],
            "ip_label": r['ip_label'],
            "weight": 1 + (r['digg_count'] or 0)
        })
    conn.commit()

    total_count = len(all_items)
    total_weight = sum(it['weight'] for it in all_items)

    # 基于二级归纳主题的统计
    l2_stats = {}
    for it in all_items:
        k = (it['l1'], it['l2'])
        if k not in l2_stats:
            l2_stats[k] = {"count": 0, "weight": 0}
        l2_stats[k]["count"] += 1
        l2_stats[k]["weight"] += it['weight']

    sorted_l2 = sorted(l2_stats.items(), key=lambda x: x[1]['weight'], reverse=True)

    level2_distribution = []
    for (l1, l2), s in sorted_l2:
        level2_distribution.append({
            "category_level1": l1,
            "topic_level2": l2,
            "count": s['count'],
            "count_pct": round((s['count'] / total_count) * 100, 1) if total_count else 0,
            "weight": s['weight'],
            "weight_pct": round((s['weight'] / total_weight) * 100, 1) if total_weight else 0
        })

    top_endorsed = sorted(all_items, key=lambda x: x['weight'], reverse=True)[:10]

    root_items = [it for it in all_items if it['level'] == "一级主评" and it['reply_count'] >= 3]
    top_disputed = sorted(root_items, key=lambda x: x['reply_count'], reverse=True)[:10]
    for item in top_disputed:
        sub_reps = conn.execute("""
            SELECT nickname, text, digg_count, ip_label
            FROM video_comment_replies
            WHERE root_cid = ?
            ORDER BY digg_count DESC
            LIMIT 2
        """, (item['cid'],)).fetchall()
        item['featured_replies'] = [dict(sr) for sr in sub_reps]

    conn.close()

    # 自动生成评论分析底稿（放入对应博主子文件夹，日期取视频发布日期；文件名带“_自动底稿”，避免覆盖正式报告）
    blogger_name = target_video.get("nickname") or "博主"
    safe_blogger = sanitize_filename(blogger_name, max_len=50)
    reports_dir = workspace_dir / safe_blogger
    reports_dir.mkdir(parents=True, exist_ok=True)
    pub_date = str(target_video.get("publish_date") or "")[:10].replace("-", "")
    if len(pub_date) != 8:
        pub_date = datetime.datetime.now().strftime("%Y%m%d")
    md_filename = f"{safe_blogger}_{pub_date}_{aweme_id}_评论深度分析报告_自动底稿.md"
    md_filepath = reports_dir / md_filename

    md_lines = []
    md_lines.append(f"# 📊 抖音视频评论深度分析报告")
    md_lines.append("")
    md_lines.append(f"> **生成时间**：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ｜ **分析引擎**：`agent-marketing-frontoffice` v4.0.0")
    md_lines.append("")
    md_lines.append("---")
    md_lines.append("")
    md_lines.append("## 一、 视频元数据与样本大盘")
    md_lines.append("")
    md_lines.append("| 指标项 | 元数据信息 | 指标项 | 元数据信息 |")
    md_lines.append("| :--- | :--- | :--- | :--- |")
    md_lines.append(f"| **视频标题** | {target_video.get('title_desc', '')[:40]}... | **博主昵称** | {blogger_name} |")
    md_lines.append(f"| **视频 ID** | `{aweme_id}` | **发布日期** | {target_video.get('publish_date', '')} |")
    md_lines.append(f"| **官方播放点赞** | {target_video.get('digg_count', 0):,} 赞 | **官方总评论数** | {target_video.get('comment_count', 0):,} 条 |")
    md_lines.append(f"| **官方收藏转发** | {target_video.get('collect_count', 0):,} 藏 ｜ {target_video.get('share_count', 0):,} 转 | **藏赞比** | {target_video.get('save_rate', 0.0):.2%} |")
    md_lines.append(f"| **分析评论样本** | **{total_count} 条**（{len(c_rows)} 条主评 + {len(r_rows)} 条楼中楼回复） | **认同声量总池** | **{total_weight:,}**（含点赞复议权重） |")
    md_lines.append("")
    md_lines.append("---")
    md_lines.append("")
    md_lines.append("## 二、 二级细分归纳主题与双口径统计大盘")
    md_lines.append("")
    md_lines.append("| 序号 | 一级大类 | 二级归纳细分主题 | 主动条数 | 条数占比 | 认同加权声量 | 声量占比 |")
    md_lines.append("| :---: | :---: | :--- | :---: | :---: | :---: | :---: |")
    for idx, item in enumerate(level2_distribution, 1):
        md_lines.append(f"| {idx} | **{item['category_level1']}** | {item['topic_level2']} | {item['count']} 条 | {item['count_pct']}% | {item['weight']:,} | {item['weight_pct']}% |")
    md_lines.append("")
    md_lines.append("---")
    md_lines.append("")
    md_lines.append("## 三、 原汁原味高赞共鸣榜 Top 10")
    md_lines.append("")
    md_lines.append("| 排名 | 评论层级 | 细分主题 | 点赞数 (认同权重) | 评论者 (IP) | 原汁原味评论原文 |")
    md_lines.append("| :---: | :---: | :--- | :---: | :--- | :--- |")
    for idx, it in enumerate(top_endorsed, 1):
        md_lines.append(f"| **{idx}** | {it['level']} | {it['l2'][:12]} | {it['digg_count']:,} ({it['weight']:,}) | {it['nickname']} ({it['ip_label']}) | *“{it['text']}”* |")
    md_lines.append("")
    md_lines.append("---")
    md_lines.append("")
    md_lines.append("## 四、 原汁原味高回复争议榜 Top 10（含楼中楼高赞交锋）")
    md_lines.append("")
    for idx, it in enumerate(top_disputed, 1):
        md_lines.append(f"### {idx}. 【{it['l2']}】")
        md_lines.append(f"* **根评论原文**：**{it['nickname']}** ({it['ip_label']}) ｜ 获赞 **{it['digg_count']:,}** ｜ 回复 **{it['reply_count']:,}** 条")
        md_lines.append(f"  > *“{it['text']}”*")
        for s_idx, sr in enumerate(it.get('featured_replies', []), 1):
            md_lines.append(f"  * ↳ **交锋子回复 {s_idx}**：**{sr['nickname']}** ({sr['ip_label']}) ｜ 获赞 **{sr['digg_count']:,}**")
            md_lines.append(f"    *“{sr['text']}”*")
        md_lines.append("")

    md_filepath.write_text("\n".join(md_lines), encoding="utf-8")

    return {
        "status": "success",
        "video": {
            "aweme_id": target_video.get("aweme_id"),
            "nickname": target_video.get("nickname"),
            "title_desc": target_video.get("title_desc")
        },
        "sample_overview": {
            "primary_comments_count": len(c_rows),
            "replies_count": len(r_rows),
            "total_corpus_count": total_count,
            "total_weighted_volume": total_weight
        },
        "level2_distribution": level2_distribution,
        "top_endorsed_comments": top_endorsed,
        "top_disputed_threads": top_disputed,
        "report_markdown_path": str(md_filepath)
    }

def main():
    parser = argparse.ArgumentParser(description="营销前台智能体 - 抖音博主数据采集与归档引擎")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # 1. blogger 命令
    p_blogger = subparsers.add_parser("blogger", help="采集博主主页资料与视频列表")
    p_blogger.add_argument("url", help="博主主页分享链接或文本")
    p_blogger.add_argument("--turns", type=int, default=1, help="翻页次数 (默认1页)")
    p_blogger.add_argument("--limit", type=int, default=30, help="OpenCLI 模式下获取最近作品数 (默认30，最大100)")
    p_blogger.add_argument("--type", choices=["update", "extract"], default="update", help="采集模式 (默认update更新模式)")
    p_blogger.add_argument("--provider", choices=["opencli", "servicehub"], default="opencli",
                           help="数据通道（默认 opencli；OpenCLI 失败不自动回退，改走 servicehub 需先征得用户同意）")

    # 2. video 命令
    p_video = subparsers.add_parser("video", help="采集单个视频数据")
    p_video.add_argument("url", help="视频分享链接或文本")
    p_video.add_argument("--type", choices=["update", "extract"], default="update", help="采集模式 (默认update更新模式)")
    p_video.add_argument("--download", action="store_true", help="采集归档同时调用 skill-video-download 下载无水印原片到博主目录")
    p_video.add_argument("--provider", choices=["opencli", "servicehub"], default="opencli",
                         help="数据通道（默认 opencli；OpenCLI 失败不自动回退，改走 servicehub 需先征得用户同意）")

    # 2.5 download 命令
    p_dl = subparsers.add_parser("download", help="调度 skill-video-download 下载抖音无水印视频到博主归档目录")
    p_dl.add_argument("id_or_url", help="视频 aweme_id、分享口令或网页链接")
    p_dl.add_argument("-o", "--output-dir", default=None, help="自定义输出目录（默认与同视频 .md 档案同目录）")

    # 3. transcribe 命令
    p_trans = subparsers.add_parser("transcribe", help="转录指定视频的口播文案")
    p_trans.add_argument("id_or_url", help="视频 aweme_id 或 分享链接")
    p_trans.add_argument(
        "--with-arr",
        action="store_true",
        help="额外产出 AI 标点语义规整稿(arr)。注意：该能力走 ServiceHub 抖音文案接口，"
             "需在 ServiceHub 服务器侧建档，属可选加项，默认不执行。",
    )

    # 4. comment 命令 (一级主评论单次查询)
    p_comment = subparsers.add_parser("comment", help="抓取视频评论 (一级主评论单次查询)")
    p_comment.add_argument("id_or_url", help="视频 aweme_id 或 分享链接")
    p_comment.add_argument("--turns", type=int, default=1, help="单次请求最大翻页次数 (默认1页)")
    p_comment.add_argument("--count", type=int, default=20, help="每页条数 (默认20条)")
    p_comment.add_argument("--cursor", default="0", help="评论分页游标 (默认0；续翻传上次响应 next_cursor)")
    p_comment.add_argument("--type", choices=["update", "extract"], default="update", help="采集模式 (默认update)")
    p_comment.add_argument("--provider", choices=["opencli", "servicehub"], default=None,
                           help="评论通道（默认跟随配置 comments_provider=opencli；改走 servicehub 需先征得用户同意）")

    # 5. reply 命令 (二级楼中楼回复单次查询)
    p_reply = subparsers.add_parser("reply", help="抓取根评论的二级楼中楼子回复单次查询")
    p_reply.add_argument("comment_id", help="根评论 ID (cid)")
    p_reply.add_argument("--video", dest="video_id", help="关联视频 aweme_id 或 分享链接 (可选)")
    p_reply.add_argument("--turns", type=int, default=1, help="单次请求最大翻页次数 (默认1页)")
    p_reply.add_argument("--count", type=int, default=20, help="每页条数 (默认20条)")
    p_reply.add_argument("--cursor", default="0", help="回复分页游标 (默认0；续翻传上次响应 next_cursor)")
    p_reply.add_argument("--type", choices=["update", "extract"], default="update", help="采集模式 (默认update)")
    p_reply.add_argument("--provider", choices=["opencli", "servicehub"], default=None,
                         help="评论通道（默认跟随配置 comments_provider=opencli；改走 servicehub 需先征得用户同意）")

    # 6. collect-comments 命令 (单视频高价值评论与楼中楼动态自适应采集落库)
    p_cc = subparsers.add_parser("collect-comments", help="动态自适应采集单视频评论与楼中楼并持久化到数据库")
    p_cc.add_argument("--id", dest="id_or_url", default=None, help="目标视频 aweme_id 或分享链接 (不填则自动选取未采集且评论数最高视频)")
    p_cc.add_argument("--max-turns", type=int, default=10, help="主评论最大抓取页数上限 (默认10页，按 cursor 逐页续翻)")
    p_cc.add_argument("--min-digg", type=int, default=10, help="主评论价值点赞阈值 (默认10赞；仅用于 valuable 统计，不作提前停止条件)")
    p_cc.add_argument("--min-replies", type=int, default=3, help="抓取二级回复的子回复数阈值 (默认3条回复)")
    p_cc.add_argument("--max-reply-turns", type=int, default=3, help="高互动主评二级回复最大翻页上限 (默认3页)")
    p_cc.add_argument("--type", choices=["update", "extract"], default="update", help="采集模式 (默认update)")
    p_cc.add_argument("--provider", choices=["opencli", "servicehub"], default=None,
                      help="评论通道（默认跟随配置 comments_provider=opencli；改走 servicehub 需先征得用户同意）")

    # 7. analyze-comments 命令 (单视频评论四分类与双口径统计分析)
    p_ac = subparsers.add_parser("analyze-comments", help="对单视频评论进行四分类(事实/观点/情绪/需求)与双口径加权分析")
    p_ac.add_argument("--id", dest="id_or_url", default=None, help="目标视频 aweme_id 或分享链接 (不填则自动选取评论最多的视频)")

    # 8. list 命令
    p_list = subparsers.add_parser("list", help="查询已归档的视频列表")
    p_list.add_argument("--blogger", help="按博主名过滤")
    p_list.add_argument("--sort", choices=["digg", "collect", "save_rate", "date"], default="digg", help="排序方式")
    p_list.add_argument("--limit", type=int, default=15, help="返回条数")

    args = parser.parse_args()

    def _comments_config_with_provider(provider):
        """评论类子命令的通道覆盖：仅在用户显式加 --provider servicehub 时才改走 ServiceHub。"""
        cfg = load_config()
        if provider in ("opencli", "servicehub"):
            cfg["comments_provider"] = provider
        return cfg

    if args.command == "blogger":
        res = process_blogger_task(args.url, turns=args.turns, mode=args.type, data_provider=args.provider, limit=args.limit)
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.command == "video":
        res = process_single_video_task(args.url, mode=args.type, data_provider=args.provider)
        if args.download and res.get("success"):
            dl_target = res.get("video", {}).get("aweme_id") or args.url
            dl_dir = str(Path(res["md_file_path"]).parent) if res.get("md_file_path") else None
            res["download"] = download_douyin_video_via_skill(dl_target, output_dir=dl_dir)
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.command == "download":
        res = download_douyin_video_via_skill(args.id_or_url, output_dir=args.output_dir)
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.command == "transcribe":
        res = process_transcribe_task(args.id_or_url, with_arr=args.with_arr)
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.command == "comment":
        res = process_comments_task(args.id_or_url, turns=args.turns, count=args.count, mode=args.type,
                                    config=_comments_config_with_provider(args.provider), cursor=args.cursor)
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.command == "reply":
        res = process_comment_reply_task(args.comment_id, id_or_url=args.video_id, turns=args.turns, count=args.count,
                                         mode=args.type, config=_comments_config_with_provider(args.provider), cursor=args.cursor)
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.command == "collect-comments":
        res = collect_video_comments_pipeline(
            id_or_url=args.id_or_url,
            max_turns=args.max_turns,
            min_digg=args.min_digg,
            min_replies=args.min_replies,
            max_reply_turns=args.max_reply_turns,
            mode=args.type,
            config=_comments_config_with_provider(args.provider),
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.command == "analyze-comments":
        res = analyze_video_comments_pipeline(id_or_url=args.id_or_url)
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.command == "list":
        rows = list_stored_videos(blogger=args.blogger, sort=args.sort, limit=args.limit)
        print(json.dumps(rows, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()

