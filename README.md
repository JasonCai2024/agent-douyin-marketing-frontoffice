# 抖音营销前台智能体 (agent-douyin-marketing-frontoffice)

> **自包含、可独立分发的纯抖音前沿情报智能体**（v6.3.1）：职责按 **三组共 10 项** 清晰拆分——**数据获取 5 项**（账号主页数据 / 单视频数据 / 视频评论数据 / 视频文案 ASR / 订阅[关注账号订阅与关键词订阅]）、**分析解读 4 项**（账号分析 / 内容解读 / 创作者视角拆解 / 评论分析）、**资产管理 1 项**（研究归档与待办备忘）。其中**仅「视频文案获取（ASR）」消耗积分，其余底层数据全走免费 OpenCLI**。

> [!NOTE]
> **v6.0.0 架构重构（2026-12-26）**：原“营销前台智能体 (`agent-marketing-frontoffice`)”正式更名为 **抖音营销前台智能体 (`agent-douyin-marketing-frontoffice`)**，并拆分为三个完全自包含、可单独分享的平台包：
> - 抖音（本包）：`agent-douyin-marketing-frontoffice`（免费 OpenCLI）
> - 小红书：[`agent-xhs-marketing-frontoffice`](file:///E:/BaiduSyncdisk/WorkSpace/ForAgent/SKILLS-自媒体/agent-xhs-marketing-frontoffice/AGENT.md)（免费 OpenCLI，框架已建）
> - 微信视频号：[`agent-wechat-video-marketing-frontoffice`](file:///E:/BaiduSyncdisk/WorkSpace/ForAgent/SKILLS-自媒体/agent-wechat-video-marketing-frontoffice/AGENT.md)（ServiceHub 计费，框架已建）

## 工作空间
- **抖音目录**：`E:\BaiduSyncdisk\WorkSpace\社交媒体\营销解析\抖音博主\`（按博主昵称建子文件夹，同视频档案/解读/拆解/评论报告统一前缀 `{博主名}_{YYYYMMDD}_{aweme_id}_…`）
- **本地数据库**：`douyin_benchmarks.db`（`bloggers / videos / video_comments / video_comment_replies` 四表 + 统一视图 `v_comments_all`）
- **研究归档**：跨视频专题存入 `营销解析\已研究内容\`；衍生线索存入 `营销解析\待研究话题\`

## 包结构
```text
agent-douyin-marketing-frontoffice/
├── AGENT.md                  # 智能体定义总纲
├── README.md                 # 使用说明
├── CHANGELOG.md              # 版本日志
├── configs/config.json       # 纯抖音路径与通道配置
├── knowledge/01 ~ 10         # 10 份纯抖音方法论与 SOP
├── templates/                # 6 份标准报告模板（含已定稿账号档案与账号分析报告模板）
└── scripts/
    └── douyin_benchmark_collector.py
```

## 常用指令
```bash
# 采集抖音博主主页资料 + 最近 30 条作品建档（生成纯客观《账号主页档案》，不带时间戳；分析报告按 SOP 05 v2.0 产出）
python scripts/douyin_benchmark_collector.py blogger "<主页链接>" --limit 30
python scripts/douyin_benchmark_collector.py video "<视频链接>"

# 口播转录（ori + 逐句时间戳；加 --with-arr 额外取 AI 规整稿）
python scripts/douyin_benchmark_collector.py transcribe "<aweme_id 或 视频链接>"
python scripts/douyin_benchmark_collector.py transcribe "<aweme_id 或 视频链接>" --with-arr

# 评论采集（默认 OpenCLI，失败不自动回退 ServiceHub）与辅助底稿
python scripts/douyin_benchmark_collector.py collect-comments --id "<aweme_id>"
python scripts/douyin_benchmark_collector.py analyze-comments --id "<aweme_id>"
```
