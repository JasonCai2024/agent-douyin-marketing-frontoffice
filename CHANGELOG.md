# 📝 更新日志 (CHANGELOG)

本文件记录“**抖音营销前台智能体** (`agent-douyin-marketing-frontoffice`，原名：营销前台智能体 `agent-marketing-frontoffice` / 自媒体营销对标与标杆创作深拆专家 `agent-media-intelligence-benchmark-analyst`)”的版本迭代与更新记录。遵循 [Semantic Versioning (语义化版本)](https://semver.org/lang/zh-CN/) 规范。

## [v6.3.1] - 2026-12-26

### 🏷️ 职责命名微调
- 将第 5 项职责「批量发现（巡检与热搜）」更名为 **「订阅（关注账号订阅与关键词订阅）」**，更直观体现两项长期跟踪入口（`skill-douyin-briefwatcher` 与 `skill-douyin-hot-reporter`）。同步更新 `AGENT.md`、`README.md` 与 `configs/config.json`。

## [v6.3.0] - 2026-12-26

### 🧭 职责框架重组：拆分为「数据获取 5 项 + 分析解读 4 项 + 资产管理 1 项」
- 消除原第 1 项“采集大杂烩”问题，将**账号主页数据获取、单视频数据获取、视频评论数据获取、视频文案获取（ASR · 唯一计费项）、批量发现（巡检与热搜）**明确拆分为独立职责，与分析解读 4 项（账号分析 / 内容解读 / 创作者视角拆解 / 评论分析）及资产管理 1 项形成清晰对称的 10 项职责清单。
- 免费 OpenCLI 与计费 ASR 边界一目了然，便于外部用户理解与复用；同步更新 `AGENT.md`、`README.md` 与 `configs/config.json` 至 `6.3.0`（纯文档结构调整，未改动任何脚本）。

## [v6.2.0] - 2026-12-26

### 📊 定稿「抖音账号分析报告」规范（SOP 05 v2.0）
- **重写 [`knowledge/05_对标博主资产画像与全景分析模型.md`](knowledge/05_对标博主资产画像与全景分析模型.md) 至 v2.0** 并新增 [`templates/blogger_analysis_report_template.md`](templates/blogger_analysis_report_template.md)：
  - 文件名固定 `{博主昵称}_账号分析报告.md`（不带时间戳，单一文档持续更新）；
  - 固定三章结构：**一、基础数据**（仅留单作品平均点赞数、单作品时长[平均/最长/最短]、发布频率，公式与意图收归内部 SOP 不写入给读者看的报告）；**二、目标人群分析**（仅依简介与视频标题，明显区别的人群用有序列表分开并附代表标题）；**三、内容选题分析**（点赞前 10 + 最近发布 10 条合并去重单表，按发布日期倒序，`类型` 列仅标注 `点赞前十`）；
  - 明确剔除无依据商业闭环猜测、选题小结、更新日志、可复用建议与下一步深挖清单。
- 同步更新 `AGENT.md`、`README.md` 与 `configs/config.json` 至 `6.2.0`。

## [v6.1.0] - 2026-12-26

### 👤 新增并固化「抖音账号主页采集与客观建档」规范
- **OpenCLI 能力补齐**：新增 `adapters/douyin/profile.js`（调用 `/aweme/v1/web/user/profile/other/`，含 DOM 兜底）；升级 `user-videos.js` 支持 `max_cursor` 翻页（默认 30 条、上限 100 条）并透传 `is_top` / `mix_name` / `author_uid` / `cover_url`。
- **数据库幂等扩展**：`douyin_benchmarks.db` 的 `bloggers` 表新增 `following_count / mix_count / ip_label / verify_info / avatar_url`；`videos` 表新增 `is_top / mix_name`。
- **固化《账号主页档案》模板**：新增 [`templates/blogger_profile_template.md`](templates/blogger_profile_template.md) 并更新 `douyin_benchmark_collector.py` 的 `generate_blogger_profile_markdown()`——文件名固定 `{博主昵称}_账号主页档案.md`（不带时间戳，覆盖刷新）；纯客观记录零分析，一、账号基础信息（无序列表），二、样本作品明细（列顺序：`发布日期 | 时长 | 标题 / 链接 | 话题 | 点赞 | 收藏 | 评论 | 转发 | 合集` + 表尾置顶说明）。
- **同步文档**：`AGENT.md`、`README.md` 同步更新；《账号分析报告》（`{博主昵称}_账号分析报告.md`，固定 6 模块通用结构）初稿已交付审阅，待定稿后固化进 `knowledge/05`。

## [v6.0.0] - 2026-12-26

### ✂️ 面向独立分发重构：更名为「抖音营销前台智能体」，拆分为三平台自包含包
- **重构动因**：智能体包最终需要分享给其他用户独立使用，多平台耦合与跨包引用会增加使用门槛；故拆分为三个完全自包含的单平台包（数据目录 `营销解析\` 保持原结构不动）：
  - **抖音营销前台智能体**：`agent-douyin-marketing-frontoffice`（本包，由 `agent-marketing-frontoffice` 更名瘦身，流程规范已完善）；
  - **小红书营销前台智能体**：`agent-xhs-marketing-frontoffice`（迁出 `xhs_benchmark_collector.py`、`knowledge/xhs_01~08`、`cases/xhs_research/`，独立建包，待后续实测完善）；
  - **视频号营销前台智能体**：`agent-wechat-video-marketing-frontoffice`（由 `agent-wechat-channels-analyst` 更名并内置 SOP 副本，完全自包含，ServiceHub 计费，待后续完善）。
- **本包纯净化**：移除小红书/视频号脚本、知识库、配置节点与跨平台表述；`configs/config.json` 升级至 `6.0.0`；`AGENT.md`、`README.md`、`knowledge/01~10` 与 `templates/` 统一收拢为纯抖音口径与新目录名。

## [v5.1.0] - 2026-12-26

### ✂️ 剥离微信视频号至独立计费型智能体 `agent-wechat-channels-analyst`
- **剥离原因**：实测确认视频号 `sph/...` 短链仅跳转至 `finder-preview` 简陋预览页，OpenCLI 无法免费获取评论区、外部博主历史作品、时长、底层 ID 与视频解密密钥（`decode_key` 必须走 ServiceHub）；为坚守本智能体 **“底层数据免费获取（OpenCLI）+ 仅口播转录走 ASR”** 的原则，决定将视频号移出本包。
- **变更内容**：
  - 将 `scripts/wechat_video_benchmark_collector.py` 迁移至新包 [`SKILLS-自媒体/agent-wechat-channels-analyst`](file:///E:/BaiduSyncdisk/WorkSpace/ForAgent/SKILLS-自媒体/agent-wechat-channels-analyst/AGENT.md)；
  - 移除 `configs/config.json` 中的 `wechat_video` 节点，更新 `data_policy` 明确 `free_underlying_data_only: true`；
  - 清理 `AGENT.md`、`README.md` 中的视频号挂载技能、脚本、指令与工作空间条目，并保留对独立智能体边界的说明；
  - **分析 SOP（06/07/08/10）仍保留在本包内并保持跨平台通用**，供 `agent-wechat-channels-analyst` 引用复用（避免三份重复维护）；
  - 已采集的实测档案与数据库 `营销解析\视频号博主\wechat_video_benchmarks.db`（含 `GeekTechs` 样本）完整保留，交由 `agent-wechat-channels-analyst` 承接。

## [v5.0.0] - 2026-12-26

### 🏗️ 架构升级：1 个前台总控 + 三平台独立采集器 + 通用分析 SOP，正式接入微信视频号
- **架构决策**：不拆分多个独立前台智能体，统一留在 `agent-marketing-frontoffice` 内，采用 **“单前台总控 + 分平台独立采集器与独立 SQLite 库 + 跨平台通用分析 SOP”** 模式；优先落地微信视频号（与现有短视频分析流程最易对接）。
- **新增微信视频号独立数据库与采集引擎**：
  - 新增 [`scripts/wechat_video_benchmark_collector.py`](scripts/wechat_video_benchmark_collector.py)，默认直连 `skill-wechat-video-opencli-fetcher`（OpenCLI 真实 Chrome 会话）；
  - 新建独立工作空间 `E:\BaiduSyncdisk\WorkSpace\社交媒体\营销解析\视频号博主\` 与独立数据库 `wechat_video_benchmarks.db`（不复用抖音表结构）：
    - `wechat_video_accounts`：账号/博主表（`author_id / channel_id / is_self`）；
    - `wechat_videos`：视频主表（原生多 ID `object_id / export_id / sph_code / author_id`、主键 `video_key`、`forward_count / forward_like_ratio` 社交传播指标、后台 `read_count`、`is_video_encrypted` 加密流标记）；
    - `wechat_video_comments` / `wechat_video_comment_replies` + 统一视图 `v_comments_all`（为未来 OpenCLI 评论适配器或经同意的 ServiceHub 样本预留）；
    - `wechat_video_search_items`：独立存放 `opencli weixin search`（搜狗微信检索）结果，不混入视频主表。
  - **严格贯彻禁自动回退 ServiceHub 铁律**：默认 `opencli`；对暂缺的 OpenCLI 视频号能力（评论/楼中楼适配器、外部他人主页全量列表）与加密 CDN 流直转 ASR 均诚实拦截并返回 `fallback_blocked: true`，仅获用户明确同意后方可显式传 `--provider servicehub`。
- **分析 SOP 跨平台泛化（不复制三套）**：
  - `knowledge/10_短视频内容解读与核心观点提炼SOP.md` → **v1.2**（支持抖音/视频号/小红书视频）；
  - `knowledge/06_标杆短视频创作深度解读与受众心智沉淀SOP.md` → **v3.1**（增加各平台差异化互动指标说明与视频号路径）；
  - `knowledge/07_视频评论深度分析SOP.md` → **v2.1** & `knowledge/08_评论深度分析报告模板规范.md` → **v2.2**（统一 `{作品ID}` 命名与三平台目录映射）；
  - 同步更新 `templates/video_content_interpretation_template.md` 与 `templates/video_creator_teardown_template.md`。
- **配置与总纲同步**：`configs/config.json` 升级至 `5.0.0`（新增 `data_policy` 全局禁回退策略与 `wechat_video` 节点）；`AGENT.md` 与 `README.md` 同步并补齐 `AGENT.md` 末尾缺失的 Mermaid 代码块闭合符。

## [v4.9.0] - 2026-12-26

### 🧹 小红书采集简化：直调 `opencli xiaohongshu`，移除 ServiceHub 加密核心与会员鉴权流程
- **背景**：原 `xhs_benchmark_collector.py` 依赖 `skill-xiaohongshu-opencli-fetcher` 的 `XhsFetcher`（PyArmor 加密核心 `_xhs_core`，内含 `ServiceHubAuth` 会员鉴权，需要 `.env` 配 `SERVICEHUB_USERNAME / PASSWORD`）。实测鉴权只是会员门槛、不加数据能力，而数据都由 OpenCLI 取；故按用户要求简化掉这套鉴权流程。
- **代码改动**：移除 `xhs_fetcher/XhsFetcher` 导入与调用；新增 `run_opencli_xhs()`（`shutil.which("opencli")` 直调 `opencli xiaohongshu ...`，解析 YAML/JSON stdout）与 `resolve_xhs_shortlink()`（urllib 跟随 xhslink 重定向）。
  - `fetch_user_notes` → `opencli xiaohongshu user`
  - `fetch_note_detail` → `opencli xiaohongshu note`（field/value 列表映射，扩展支持 shares/type/images/video_url 等字段）
  - `fetch_comments` → `opencli xiaohongshu comments --with-replies`
  - `search` → `opencli xiaohongshu search`（去掉不支持的 sort 参数）
  - `collect_blogger`：`user` 返回不含作者昵称时，用首篇笔记详情补博主昵称
  - `resolve_target`：xhslink 短链改由 HTTP 重定向解析（不再走 `XhsFetcher.resolve_shortlink`）
- **配置/文档**：`configs/config.json` 版本 4.9.0，`xiaohongshu` 移除 `servicehub_skill_path`、新增 `"data_provider": "opencli"`；`AGENT.md`、`README.md` 同步（小红书通道为 OpenCLI 直连，技能表与流程图更新）。
- **实测**：临时目录端到端验证——`note` 取到作者/正文/点赞/收藏/评论（该笔记作者 努力学习的小红花 · 144 赞 / 72 藏 / 946 评）；`comments` 入库 10 条（含 `is_reply/reply_to` 字段）；`search "AI" --limit 3` 正常沉淀底池、单篇建档生成 MD 并写入 SQLite；`user` 用搜索返回的带 xsec_token 主页链接正常返回 15 条作品（字段 id/title/type/time/likes/cover/url）。

---

## [v4.8.0] - 2026-12-25

### 🚧 底层数据通道铁律：OpenCLI 失败不再自动回退 ServiceHub，必须先请示用户
- **背景**：OpenCLI 失败（扩展未连接、风控、接口变动、返回空）时，原 `douyin_benchmark_collector.py` 会自动改走 ServiceHub API，容易把真实故障掩盖成“抓取成功”；用户要求任何回退都必须先征得同意。
- **代码改动**：
  - `process_blogger_task` / `process_single_video_task` 新增 `data_provider` 参数（默认 `"opencli"`）：OpenCLI 异常或返回空时**直接返回错误**（`fallback_blocked=True` + 原始 `opencli_error` + 提示“未自动回退 ServiceHub；如确认改走请先征得用户同意后加 `--provider servicehub`”），不再自动调用 ServiceHub；仅当显式传入 `data_provider="servicehub"` 时才走 ServiceHub 路径。
  - 评论/楼中楼链路：`collect-comments` 在解析视频失败时直接返回错误并带 `opencli_error`，不再用短链占位继续抓；主评论请求报错时 `stop_reason` 标为 `fetch_error`（不再伪装成 `no_new_comments`）；`process_comment_reply_task` 的批量接口报错现在向上透传（原先会被包成 `status: ok` 空列表）。
  - CLI 新增 `--provider {opencli,servicehub}`：`blogger` / `video` 默认 `opencli`；`comment` / `reply` / `collect-comments` 默认跟随配置（`opencli`），仅在用户同意后显式传 `--provider servicehub` 切换。
  - 保留不改：口播转录/文案链路（`transcribe`：`skill-media-asr-transcriber` 付费 ASR → ServiceHub 文案兜底、`--with-arr`）属 ServiceHub 正常能力，不在回退限制内。
- **规范同步**：`AGENT.md` 新增「板块 A-补：底层数据通道铁律（禁止自动回退 ServiceHub）」并更新挂载技能说明；`README.md`、`knowledge/07_视频评论深度分析SOP.md` 补充回退规则；`configs/config.json` 版本 4.8.0。
- **离线验证**：模拟 OpenCLI 抛出 `Extension not connected` 时，`blogger` / `video` 默认通道返回 `fallback_blocked=True` 且 ServiceHub 调用次数为 0；显式 `data_provider="servicehub"` 时正常走 ServiceHub；`comment` 默认通道保持 `opencli` 并返回原始错误。

---

## [v4.7.0] - 2026-12-25

### 🧱 本地数据库与抖音原始接口对齐（字段补全 + sec_uid/uid 拆分 + 统一视图 + 索引）
- **四表补列**：`bloggers` 新增 `user_uid / source / fetched_at`；`videos` 新增 `author_uid / source / fetched_at`；`video_comments` 新增 `root_cid / level / reply_id / reply_to_reply_id / user_uid / source / fetched_at`；`video_comment_replies` 新增 `root_cid / level / reply_id / reply_to_reply_id / user_uid / source / fetched_at`。
- **`sec_user_id` 语义拆分**：`sec_user_id` 只保留真实 `MS4w...` 形式的 sec_uid；历史混存在该列里的数字 uid 迁至 `user_uid`；新抓取数据按 `user.sec_uid → sec_user_id`、`user.uid → user_uid` 分别写入。
- **统一视图 `v_comments_all`**：合并主评与楼中楼，输出统一字段（`cid, aweme_id, root_cid, level, reply_id, reply_to_reply_id, text, digg_count, reply_comment_total, ip_label, create_time, user_nickname, user_uid, sec_user_id, source, fetched_at`，不含 `category`），供跨源查询；与 ServiceHub 远程 `video_comment` 字段对应关系：comment_id→cid、thread_id→root_cid、comment_level→level、like_count→digg_count、reply_count→reply_comment_total、user_channel_id→sec_user_id。
- **索引补齐**：新增 `idx_comments_aweme_digg / aweme_time / user_uid / sec_uid` 与 `idx_replies_aweme_root / user_uid / sec_uid` 等 7 个查询索引。
- **写入规则**：`cid` 主键 upsert；仅更新动态字段（`digg_count / reply_comment_total / ip_label / source / fetched_at / updated_at`）；`user_uid / sec_user_id` 仅在原值为空时补写，不改写 `text / create_time` 等原始内容。
- **适配器输出对齐**：`comments.js` / `comment-replies.js` 补齐 `user_uid`、`reply_to_reply_id`（楼中楼另补 `reply_id`、`user_uid`）；两适配器 fetch 增加超时保护（主评 20s / 楼中楼 15s，异常或 200 空响应判为失败并中断该页），楼中楼返回新增 `errors` 列表并按根评论记录 `error`。
- **OpenCLI 浏览器命令超时**：`dispatcher.py` 的 `run_cmd` 支持透传 `OPENCLI_BROWSER_COMMAND_TIMEOUT`（主评 220s、楼中楼 540s），避免长翻页命令被 OpenCLI 默认 60s 超时中断；采集流水线汇总新增 `sub_replies_error` 字段（楼中楼失败时不再静默为 0）。
- **存量库迁移实测**：先备份 `douyin_benchmarks.db`，对真实库执行迁移后行数不变（bloggers 113 / videos 2,130 / video_comments 909 / video_comment_replies 1,553）、`v_comments_all` 2,462 行、`PRAGMA integrity_check` 通过；`video_comments` source 分布 opencli 209 / servicehub 700，`video_comment_replies` opencli 392 / servicehub 1,161，旧 ServiceHub 楼中楼 `reply_id` 已回填为 `root_cid`。
- **实测**：`comments` 适配器正常（含 `user_uid`、`reply_to_reply_id`）；`comment-replies` 经 fetcher 端到端实测通过（19s 返回，字段齐全）；离线 mock 管线测试通过（主评 2 条 + 楼中楼 1 条，视图 3 行）。
- **排查结论（风控说明）**：实测过程中遭遇抖音楼中楼接口风控（页面弹出点击文字验证码；页面自身带 `a_bogus` 签名的回复请求返回 200 空体并带 `push_control_code`，未签名 fetch 直接挂起）。已通过超时保护避免挂死；风控属服务端临时限制，非适配器逻辑缺陷。
- **短链入参修复**：`collect-comments` 用分享短链（`v.douyin.com/...`）时，原代码判断 `process_single_video_task` 返回的 `status == "success"`（实际字段为 `success: True`），导致未回填真实 `aweme_id`、把短链当 aweme_id 抓评论得 0 条；已改为读取 `success` 并使用返回的视频记录。主评论抓取失败时新增 `primary_fetch_error` 汇总字段，不再静默显示为 0 条；单视频建档同步写入 `bloggers.user_uid / source / fetched_at` 与 `videos.author_uid / source / fetched_at`（原值非空不覆盖）。
- **端到端实测（数字游牧人Samuel 视频）**：`collect-comments --id "https://v.douyin.com/tmvt_tKrpm0/"` 跑通（111 秒）：解析到 aweme_id `7709012229156392235`（22,946 评论），主评论翻 6 页返回 120 条、按 cid 去重后入库 36 条；2 个 `reply_comment_total ≥ 3` 的主评抓到 6 条楼中楼；`primary_fetch_error / sub_replies_error` 均为 null；博主文件夹、视频档案与博主/视频表新字段均已写入。
- **文档同步**：`knowledge/07_视频评论深度分析SOP.md`（数据双轨/入库规则补充数据库对齐结构）、`AGENT.md`（本地数据库条目）、`skill-douyin-opencli-fetcher/references/commands-reference.md`（输出字段与 `errors`）、`configs/config.json` 版本 4.7.0。

---

## [v4.6.0] - 2026-12-25

### 🎯 评论采集切换到 OpenCLI 通道（统一原始数据源），采集停止规则同步调整
- **OpenCLI 技能扩展**：`skill-douyin-opencli-fetcher` 新增本地适配器 `adapters/douyin/comments.js`（一级主评论，支持 cursor 断点续翻 / 单次多页）与 `comment-replies.js`（批量抓取多个根评论的楼中楼、自动翻页 ≤ max_pages）；`scripts/douyin_fetcher.py` 新增 `comments` / `comment-replies` 子命令；`dispatcher.py` 新增 `video_comments()` / `comment_replies()`；输出字段与 `video_comments` / `video_comment_replies` 表对齐。
- **智能体评论采集切换**：`douyin_benchmark_collector.py` 的评论/楼中楼默认改走 OpenCLI（`configs/config.json` 新增 `douyin.comments_provider: "opencli"`）；`skill-douyin-media-assistant`（ServiceHub 评论技能）保持原样，可将 `comments_provider` 改回 `"servicehub"` 备选。
- **采集规则调整**：主评论改为按 cursor 逐页续翻、最高 `max_turns` 页（默认 10 页）或 `has_more=false` 停止；不再以“本页无 ≥10 赞即熔断”提前停止（抖音网页评论为综合排序，低赞页之后仍可能出现高赞，`min_digg` 仅用于 valuable 统计）；楼中楼改为一次批量调用（每楼最多翻 `max_reply_turns` 页）。
- **触发背景**：2026-12-25 实测 ServiceHub 评论接口对某视频（3,278 条评论）连续 3 次返回空；OpenCLI Chrome 会话直接抓取成功（199 主评 + 392 楼中楼）。
- **文档同步**：`knowledge/07_视频评论深度分析SOP.md` 阶段一（通道、停止规则）、`AGENT.md`（技能表 + 评论采集通道说明）、`README.md`、`skill-douyin-opencli-fetcher` 的 `SKILL.md` / `README.md` / `references/commands-reference.md`。

---

## [v4.5.0] - 2026-12-25

### 🗂️ 单视频内容解读 / 创作拆解文档迁入博主文件夹，与视频档案同前缀
- **归档位置调整**：单视频的 `内容解读` 与 `创作者视角拆解` 文档不再放 `已研究内容/`，改为与视频档案同放 `抖音博主/{博主昵称}/`（小红书同理）；`已研究内容/` 收敛为跨视频 / 账号合集 / 专题类研究归档（如西门合集、DDDE 专题、YouTube 研报、X 账号分析）。
- **命名对齐**：统一为 `{博主昵称}_{YYYYMMDD}_{aweme_id}_内容解读报告.md` / `..._创作拆解报告.md`，`YYYYMMDD` 取视频发布日期；与视频档案、`_评论深度分析报告.md` 同前缀成组排列。
- **迁移 13 份历史文档**：11 份单视频内容解读改为 `_内容解读报告.md`；2 份创作者视角拆解（原 `*_深度解读.md`：杨竹筠、裸辞小张）改为 `_创作拆解报告.md`；对应原文链接与外部讨论笔记引用同步更新。
- **规范同步**：`knowledge/06`、`knowledge/10` 归档路径与命名规范、`AGENT.md`、`README.md` 同步；`configs/config.json` 版本 4.5.0。

---

## [v4.4.0] - 2026-12-24

### 🗂️ 目录结构扁平化与命名调整（待研究话题 / 抖音博主 / 小红书博主）
- **顶层目录改名**：「待研究内容」→「待研究话题」（定位为想法/课题备忘池，而非未研究视频仓库）；「抖音对标」→「抖音博主」；「小红书对标」→「小红书博主」（不都用于对标，也用于获取信息）。
- **取消两层子目录**：去掉 `对标博主/` 与 `评论分析/`，改为 `抖音博主/{博主昵称}/` 直接存放该博主的视频档案与评论分析报告（小红书同理，仅保留 `小红书博主/搜索底池/`）；数据库仍位于各平台根目录（`douyin_benchmarks.db`、`xhs_benchmarks.db`）。
- **评论报告命名对齐**：去掉 6 位时间戳，改为 `{博主名}_{YYYYMMDD}_{aweme_id}_评论深度分析报告.md`，`YYYYMMDD` 取**视频发布日期**，与同视频档案同前缀；已有 7 份评论报告已迁移改名；看板文件改名为 `00_待研究话题跟踪看板与待办池.md`。
- **脚本/配置同步**：`douyin_benchmark_collector.py`、`xhs_benchmark_collector.py` 的默认工作目录与“以博主名建夹”逻辑更新（移除 creators_subdir / reports_subdir）；`analyze-comments` 自动底稿改为同目录 `*_评论深度分析报告_自动底稿.md`（避免覆盖正式报告）；`config.json` 路径更新；`skill-video-download` 的数据库与示例路径同步。
- **数据与文档引用同步**：`douyin_benchmarks.db` 中 2,129 条 `videos.md_file_path` 全部更新为新目录（并顺带修复早期“营销选题拆解”旧前缀，校验缺失 0）；全库文档中的旧路径引用、`西门聪明蛋XD` 评论报告链接、总表/课题文件链接同步更新。

---

## [v4.3.0] - 2026-12-24

### 🔁 评论采集改用 ServiceHub cursor 断点续翻，消除重复拉页
- **背景**：ServiceHub 评论接口（`/api/video/douyin-comment`、`/api/video/douyin-comment-reply`）2026-12-24 升级——`cursor` 已透传上游，响应新增 `next_cursor / has_more / total`，并返回库内累计去重结果。
- **主评论采集改动**：`scripts/douyin_benchmark_collector.py` 的 `collect-comments` 改为“首次 `cursor="0"`、每次请求 `page_turns=1`、用响应 `next_cursor` 续翻下一页”，不再递增 `page_turns` 重拉前面页（原最坏 55 页请求量 → 现最多 10 页请求量，减少重复调用）。
- **熔断规则不变**：本轮新增评论仍有点赞 ≥10 则继续，整页 <10 即停，最高 10 页；新增 `has_more=false` / `next_cursor` 缺失或停滞时停止；汇总新增 `stop_reason`、`cursor_mode`、`cursor_trace`（每轮 request_cursor / next_cursor / returned_total / new_comments / stop）字段。
- **单次命令**：`comment` / `reply` 子命令新增 `--cursor` 参数；楼中楼阶段保持单请求 ≤3 页（本就无重复调用）。
- **同步更新**：`knowledge/07_视频评论深度分析SOP.md` 阶段一说明、`configs/config.json`（4.3.0）。

---

## [v4.2.0] - 2026-12-24

### 💬 抖音评论分析升级为“表达类型框架 v2”（SOP 07/08 重写）
- **分类轴重写**：由“观点/事实/情绪/需求”主题维度，改为按观众表达意图的 5 类——需要型（要什么）、吐槽型（不要什么）、补充型（观众给的答案/情报）、情绪型（仅作权重校准）、其他；一条评论按主导意图只归一类，不做“情绪 → 需求”翻译。
- **新增内容级合并**：同一交付物 / 同一件事能解决的评论合并为一个内容条目（只合并原文内容，不提高维度），每条保留全部原话与昵称、赞数；报告不输出 cid、IP、层级。
- **声量口径修正**：由旧版 $\sum(1+\text{赞})$ 改为“评论条数 + 点赞 + 回复”（回复 = 主评下采到的楼中楼条数）；条目同时展示“（N 条 · 声量 S）”，需要型按条数排序、其余按声量排序。
- **新增覆盖差与真机会**：对照视频转写 / 内容解读与博主样本内回应，区分已覆盖 / 半覆盖 / 未覆盖，输出按优先级的真机会清单（选题或工具，回指条目编号）。
- **报告形态精简**：取消元数据章节、顶层类型大盘、与旧版对照、读法、附录表；全文不用表格，改为“类型 → 条目 → 原话列表”的层级结构；文首只保留一行样本 / 口径说明。
- **同步更新**：`knowledge/07_视频评论深度分析SOP.md`、`knowledge/08_评论深度分析报告模板规范.md`、`templates/comment_analysis_report_template.md`、`AGENT.md`（职责 4 及相关引用）、`README.md`、`configs/config.json`（4.2.0）；采集熔断逻辑与 `analyze-comments` 自动分类脚本未改动（自动输出仅作辅助底稿，最终按 SOP 07 人工复核）。

---

## [v4.1.0] - 2026-12-12

### 🧭 职责大白话拆分重构（六大职责）& 研究目录精简
1. **将原抽象职责正式拆分/正名为直白清晰的六大职责**：
   - ① **抖音视频数据与文案采集**（覆盖关注博主、关键词搜索及指定视频/博主）
   - ② **短视频内容解读**（独立拆分，默认 SOP 10 v1.1：内容概要 ➔ 核心观点 ➔ 按序自然展开的内容结构）
   - ③ **短视频创作者视角拆解**（独立拆分，仅显式触发 SOP 06 v3.0：目标受众分析、视频选题、开头文案、内容结构）
   - ④ **抖音视频评论分析**（由“评论区受众分析”正名为多维度“抖音视频评论分析”）
   - ⑤ **小红书笔记数据与文案采集**（由“图文与搜索心智对标”正名为直白清晰的采集与按需拆解）
   - ⑥ **研究资料归档与待办备忘**（取代“课题研究闭环管理”）
2. **精简研究子目录**：
   - 物理移除 `营销解析\研究中资料\` 子目录及 `configs/config.json` 中的 `in_progress_dir` 字段；
   - 将 `营销解析\已完成研究\` 重命名为 `营销解析\已研究内容\`，统一承接所有短视频与小红书笔记解读/拆解文档；`营销解析\待研究内容\` 专职用于后续进一步研究的备忘池。

---

## [v4.0.0] - 2026-12-11

### 🏷️ 智能体更名为「营销前台智能体」& 解读/拆解双流程分流重构

**变更背景**：原名“自媒体营销对标与标杆创作深拆专家”名称过长且未能清晰体现“探索与获取社交媒体信息”的前台职责；同时在实战使用中，“了解一条视频讲了什么（内容解读）”与“从创作者视角学习手法（标杆拆解）”属于两类截然不同的需求，需做流程与模板解耦。

1. **名称、标识与目录规范化升级**：
   - 中文名称正式定名为 **「营销前台智能体」**（对应“营销前台—产品中台—客服后台”体系），英文标识与智能体定义包目录同步调整为 **`agent-marketing-frontoffice`**；
   - 同步更新 `AGENT.md`、`README.md`、`configs/config.json`（`v4.0.0`）、`scripts/douyin_benchmark_collector.py`、`knowledge/` 知识卡片引用及 `ForAgent` 全局总览/秘书台账。
2. **新增默认「短视频内容解读 SOP (KB-10)」**：
   - 新增 [`knowledge/10_短视频内容解读与核心观点提炼SOP.md`](knowledge/10_短视频内容解读与核心观点提炼SOP.md) 及模板 [`templates/video_content_interpretation_template.md`](templates/video_content_interpretation_template.md)；
   - 当用户提出“解读短视频”而未要求创作拆解时，默认按叙事推进顺序还原**先讲什么 ➔ 再讲什么 ➔ 最后讲什么**，并提炼**作者核心观点**，严禁主动套用创作技巧拆解。
3. **重塑显式触发「创作者视角拆解 SOP (KB-06 v3.0)」**：
   - 明确 [`knowledge/06_标杆短视频创作深度解读与受众心智沉淀SOP.md`](knowledge/06_标杆短视频创作深度解读与受众心智沉淀SOP.md) 与配套模板 [`templates/video_creator_teardown_template.md`](templates/video_creator_teardown_template.md) **仅在用户明确提出“从创作者角度拆解”时触发**；
   - 拆解模板聚焦五大结构化维度：**案例基础档案、目标受众分析、视频选题、开头文案（秒级时间戳锚定）、内容结构（分段地图/留存节奏/CTA）**，外加可选评论区受众验证。

---

## [v3.7.0] - 2026-11-29

### 🚀 新增挂载技能 `skill-media-asr-transcriber`，转录主通道改由独立 ASR 技能承接

**架构动因**：本智能体的抖音取数走 **OpenCLI 本地 Chrome 方案**，**不在 ServiceHub 服务器侧建档**；而 `skill-douyin-media-assistant` 的文案接口按 `aweme_ids` 查服务端索引，未收录视频首调返回 404「视频信息不存在」，该技能的设计前提就是「先建档再取文案」。两者通道不同，不可混用。故新建**专职口播转录技能**，与 OpenCLI 取数链路直接配套。

- **新增挂载技能 `skill-media-asr-transcriber`**（位于 `SKILLS-自媒体/skill-media-asr-transcriber/`，v1.1.0，符合《Claude Code 标准技能生成规范》）：
  - **输入**：抖音视频分享链接 / 视频页 URL / `aweme_id`；**输出**：口播转录文案 + 逐句时间戳；
  - **通道**：ServiceHub 付费轮转 ASR `/api/asr/paid-rotation`，以 `media_url` 为入参，**不依赖 ServiceHub 视频索引、无需建档**；
  - **三段取链降级**：OpenCLI 本地 Chrome 取链（0 消耗、0 风控）→ ServiceHub `douyin-data` 解析（可选，需 `--allow-servicehub-resolve`）→ 本地下载(带 Referer) + ffmpeg 抽音轨 + OSS 上传，以 OSS 直链重试；
  - **短链前置展开**：分享口令与 `v.douyin.com` 短链本身不含 `aweme_id`，改为先跟随 302 重定向展开后再提取 ID；
  - **链路可观测**：输出 `attempts` 逐步日志，失败时明确报告断点环节；OSS 临时音频在成功后立即清理；
  - **凭证隔离**：命令行 > 环境变量/`.env` > 本技能 `data/credentials.json` > 兼容读取 `skill-douyin-media-assistant` 的凭证。
- **媒体直链可达性实测结论**（重要工程约束，已写入技能 `references/api_spec.md`）：
  - ⚠️ 抖音 CDN 直链可达性**由具体主机决定，不是一刀切**——`v26-web.douyinvod.com` 返回 `FILE_403_FORBIDDEN`（需 Referer，第三方抓取器不携带），而 `v11-weba.douyinvod.com`、`v5-dy-ov-experiment.zjcdn.com` 可正常抓取；
  - ❌ ServiceHub `play_addr`（`api-play.amemv.com`）实测出现阿里云侧任务超时；
  - ✅ **OSS 直链是对第三方抓取器唯一稳定可达的形态**，故作为兜底底座。
- **新增逐句时间戳能力**（`sentence_timestamps`）：每段含 `begin_time`/`end_time`，并新增「逐句时间轴」MD 区块，可直接用于定位开场 Hook、金句与 CTA 的秒级位置，为 SOP 06 标杆深拆提供时间轴证据。
- **数据库结构变更**：`videos` 表新增 `transcript_segments`（TEXT，JSON 数组），并内置 `ALTER TABLE` 幂等迁移；重采集时与 `transcript_ori`/`transcript_arr` 一并保留，不被冲掉。
- **AI 规整稿 (`arr`) 改为可选加项**：`arr`/`sum` 属 `skill-douyin-media-assistant` 的建档型能力（LLM 加工，付费轮转接口不提供），与本智能体主链路不同，故**默认不产出**，改为采集器显式 `--with-arr` 时才加取；`text --ids` 通道整体降级为 ASR 技能无产出时的 fallback。

### 📐 规范层同步（增量修订，未改动任何既有流程规则）

**A. 本智能体定义包 `agent-media-intelligence-benchmark-analyst/`**

- **`knowledge/06 SOP` 升级至 v2.1**：新增「时间轴证据锚定铁律」原则条目；开场拆解与结尾拆解要求引用原文时**必须标注 `[MM:SS → MM:SS]` 时间区间**；新增两项量化分析要求——「钩子节奏复核」（第几个钩子、第几秒抛出、几秒内叠加几层信息）与「CTA 出现时刻」（CTA 首次抛出秒点、距结尾留白长度）；交付 Markdown 模板同步补齐对应字段；版本说明中的时间戳来源改为指向新挂载技能；
- **`AGENT.md` 同步 7 处**：①【文案按需转录原则】改写为「`ori` + 时间戳走 `skill-media-asr-transcriber`（不建档）、`arr`/`sum` 需建档故默认不取」；②挂载技能矩阵新增 `skill-media-asr-transcriber` 行，并把 `skill-douyin-media-assistant` 行描述修正为「建档型数据与文案引擎」；③内部组件表新增「抖音独立 ASR 技能脚本」行并修正采集器职责描述；④Mermaid 架构图新增 ASR 技能节点与 OSS 兜底链路；⑤System Prompt 注入模板补充逐句时间戳能力；⑥常用意图速查表「文案转录」行补记 `--with-arr`；⑦「标杆深拆」行依据更新为 SOP v2.1 且改为「口播原文 + 逐句时间轴」；
- **`README.md` 同步 3 处**：支柱一核心能力条目改为指向新挂载技能；常用指令区补记 `--with-arr` 用法；标杆深拆依据版本更新为 SOP 06 v2.1。

**B. 挂载技能包 `skill-douyin-media-assistant/`（版本保持 1.1.0，未改动）**

- **本版本对该技能包零改动**。其 `references/api_spec.md`、`SKILL.md`、`README.md`、`commands/`、`scripts/douyin_tool.py` 均已确认回滚至原状，CLI 仍为 `{blogger,video,comment,comment-reply,text}`。
- **设计理由**：该技能以「ServiceHub 侧建档后取数据与文案」为固有设计，文案接口按 `aweme_ids` 查服务端索引是其**预期行为**而非缺陷；转录能力改由新建的 `skill-media-asr-transcriber` 独立承接，两者各司其职。

**C. 性质说明**

本次规范层改动**全部为增量插入或通道归属改写**，未删除、未放宽任何既有流程规则；未受影响文件：其余 16 份 SOP（`knowledge/01~05`、`07~09`、`xhs_*`）、`templates/`、`cases/` 下的历史实战档案。其中 `knowledge/xhs_03`、`xhs_08` 涉及的是小红书侧 `skill-audio-transcriber` 链路，与抖音 ServiceHub 接口无关，故未作改动。

---

## [v3.6.1] - 2026-11-29

### 🛠️ 修复 ServiceHub ASR 首调 404：新增建档预热自愈 (Auto-Prime ServiceHub Index Before ASR)
- **定位根因**：ServiceHub 的 ASR 接口（`text --ids`）要求目标视频已存在于其**自有视频索引**中。对于尚未被其收录的新视频，首次调用直接返回 `404 视频信息不存在`，且该 404 与账号凭证、积分余额、接口连通性均无关（已用已知成功样本对照验证）；
- **修复方案**：在 `douyin_benchmark_collector.py` 的 `process_transcribe_task` 中加入自愈链路——先按原路径请求 `text`，若失败则自动调用 `video --url <分享链接> --type update` 把视频推入 ServiceHub 索引，随后重试 `text`；
- **预热链接选取策略**（新增 `_resolve_prime_url`）：优先使用用户传入的原始分享链接（含 `v.douyin.com` 短链，实测可用），其次回查本地库 `videos.share_url`；
- **成本影响**：已收录视频零额外开销（首调即成功，不触发预热）；仅新视频触发一次建档调用（10 积分），避免此前整条转录流程白跑失败的浪费；
- **新增辅助函数**：`_prime_servicehub_index`、`_resolve_prime_url`。

---

## [v3.6.0] - 2026-11-25

### 🏗️ 规范解耦挂载 OpenCLI 标准技能与架构分层治理 (Standardize OpenCLI Skill Reuse & Layered Architecture)
- **修复 OpenCLI 数据解析器全量字段透传**：
  - 修复 `skill-douyin-opencli-fetcher` 内部核心解析器 `_douyin_core/video_parser.py` 过度过滤的缺陷，全量保留并规范化输出 `publish_date`（精确发布时间戳）、四维互动指标（`likes`/`comments`/`collects`/`shares`）、`author_followers`（粉丝数）、`create_time` 与 `duration`（秒数）；
- **消除“抄近道”代码断层，规范复用标准技能**：
  - 重构 `skill-douyin-briefwatcher`：`fetch_blogger_videos_via_opencli` 统一规范复用 `skill-douyin-opencli-fetcher` 调度核心，彻底消除直接 `subprocess` 裸调 CLI 二进制的近道代码；
  - 重构 `skill-douyin-hot-reporter`：`search_single_keyword_via_opencli` 统一规范复用 `skill-douyin-opencli-fetcher` 调度核心，激活并落实原处于闲置状态的技能挂载调用链路；
- **智能体中控脚本与配置升级**：
  - 升级 `douyin_benchmark_collector.py`：博主资料建档与作品列表拉取全面接入 `skill-douyin-opencli-fetcher` 零风控本地会话驱动，显著降低 ServiceHub API 消耗；同时保留其针对 `transcribe`（ServiceHub ASR 原声逐字稿 ori/arr）的精准复用；
  - 更新 `configs/config.json`，显式补全 `opencli_skill_path`、`briefwatcher_skill_path` 与 `hot_reporter_skill_path`，消除硬编码隐式依赖；
- **治理智能体定义文档 (AGENT.md) 挂载技能矩阵**：
  - 在 [`AGENT.md`](AGENT.md) 中重构“三、挂载技能矩阵与核心工具链”，显式声明挂载的 5 大标准技能（`skill-douyin-opencli-fetcher`、`skill-douyin-media-assistant`、`skill-douyin-briefwatcher`、`skill-douyin-hot-reporter`、`skill-xiaohongshu-opencli-fetcher`）；
  - 更新 Mermaid 工作流与架构分层全景图，清晰展现“业务编排层 ➔ 标准技能复用层 ➔ 物理环境层”的标准架构。

---

## [v3.5.2] - 2026-11-16

### 📐 固化抖音关注博主纯数据巡检周报模板 (Solidify Pure-Data Weekly Inspection Template)
- **消除主观综述，固化纯数据三板块周报**：
  - 将关注博主巡检周报（协同技能 `skill-douyin-briefwatcher`）彻底去大模型化，不输出主观“核心热点/知识点/标杆账号”总结；
  - 固化三大纯数据模块：`一、最受喜欢的选题 Top 10（按点赞降序）`、`二、高收藏价值 Top 10（剔除点赞 < 1,000 后按赞藏比由低到高）`、`三、关注博主视频数据明细`；
  - 全量解析接口原生毫秒级 `duration` 字段并格式化为 `MM:SS`（超 1 小时为 `H:MM:SS`）纳入三板块呈现。
- **双仓模板与规范文件落地**：
  - 新增规范 [`knowledge/09_抖音关注博主巡检周报模板规范.md`](knowledge/09_抖音关注博主巡检周报模板规范.md) 及对应渲染模板 [`templates/douyin_weekly_inspection_template.md`](templates/douyin_weekly_inspection_template.md)；
  - 同步固化 `skill-douyin-briefwatcher/templates/weekly_briefing_template.md` 并由执行脚本直接读取渲染；
- **清理历史遗留与完全去 OpenClaw 耦合**：
  - 明确关注博主巡检周报为**用户主动对话触发的纯手动技能（非定时任务，与 OpenClaw 无关）**；
  - 清除 `douyin_briefwatcher.py` 及说明文档中的所有 OpenClaw 遗留路径与 `skill-twitter-rss-alert` 引用，将 WSL 下历史冗余目录移入 `_deprecated/skills/`，仅保留 `SKILLS-自媒体\skill-douyin-briefwatcher\` 单一归档源。

---

## [v3.5.1] - 2026-11-15

### 🛡️ 划定量化投资与财经研报绝缘边界 (Strict Decoupling from Quant & Finance Daily Pipeline)
- **彻底排除量化投资与政经研报**：明确“抖音财经日报”（`skill-douyin-rss-alert` / 央视财经或政经投资日报）与各类股票量化分析全量归属于量化投资体系，与自媒体营销对标绝无关联，绝不属于本智能体的职责与管理范围；
- **更新定义总纲与系统提示词**：在 [`AGENT.md`](AGENT.md) 团队分工与系统提示词中新增第 4 项解耦铁律——“量化投资与财经日报绝缘”，严禁在日常巡检或职能陈述中主动揽接、管理或混淆外部量化财经任务；
- **全面聚焦自媒体核心主航道**：严格聚焦于自媒体营销端信息情报（国内短视频爆款对标、标杆创作五模块深拆、受众痛点心智沉淀、30位关注博主周度巡检、小红书图文与搜索心智对标）。

---

## [v3.5.0] - 2026-11-14

### ✂️ 海外情报管线全量移交与智能体专注营销端瘦身重构 (Decouple Frontier Intelligence & Marketing Specialization)
- **业务资产与日常管线全量移交 `agent-ai-tech-frontier`**：
  - 经跨智能体协作看板 [`留言板1.md`](file:///E:/BaiduSyncdisk/WorkSpace/ForAgent/留言板1.md) 确认，Twitter 日报（12:00）与 YouTube 日报（12:30）两项核心定时情报管线及对应技能包（`skill-twitter-rss-alert`、`skill-youtube-briefwatcher`）、SOP 执行指南已全量移交由 `agent-ai-tech-frontier` 接管；
  - 协助完成历史文档迁移：将 `营销解析/推特情报/`（含 6 份商业洞察深度研报与 FarzaTV 对标档案）及 `营销解析/YouTube/`（FarzaTV 档案）全量迁移至接收方的标准宿主机归档目录 `E:\BaiduSyncdisk\WorkSpace\学习笔记\OpenClaw订阅\twitter\` 与 `youtube\`，并彻底清理自媒体原工作区冗余目录；
  - 将推特商业情报方法论 [`09_推特AI商业情报与营销洞察SOP.md`](file:///E:/BaiduSyncdisk/WorkSpace/ForAgent/SKILLS-编程基础/agent-ai-tech-frontier/knowledge/09_推特AI商业情报与营销洞察SOP.md) 移交并存入 `agent-ai-tech-frontier/knowledge/`。
- **智能体定位全面收拢与定义架构极简瘦身**：
  - 正式将智能体更名为 **“自媒体营销对标与标杆创作深拆专家”**；
  - 彻底剥离“支柱三：海外 Twitter + YouTube 动态双雷达”及所有后台定时任务运维职责，转为纯手动即时交互驱动；
  - 架构全面聚焦于两大主航道：**支柱一（国内短视频对标与创作深拆 - 抖音）** 与 **支柱二（图文与搜索心智对标 - 小红书 / 大红薯）**；
  - 强化 `营销解析/已完成研究/` 作为自媒体底层创作知识库的核心战略定位；
  - 同步精简升级配置文件 [`configs/config.json`](file:///E:/BaiduSyncdisk/WorkSpace/ForAgent/SKILLS-自媒体/agent-media-intelligence-benchmark-analyst/configs/config.json) 至 v3.5.0。

---

## [v3.4.0] - 2026-11-14

### 🎬 标杆短视频创作深度解读与受众心智沉淀职责独立升格 (Benchmark Video Deep Analysis & SOP 06 Overhaul)
- **重构并升级知识库 06 (KB-06)**：
  - 彻底废弃旧版《单条视频像素级拆解与仿写 SOP》中仅针对正文做机械填空的“完形填空式仿写”；
  - 正式发布 [`06_标杆短视频创作深度解读与受众心智沉淀SOP.md`](knowledge/06_标杆短视频创作深度解读与受众心智沉淀SOP.md)，建立创作者营销闭环（选题-开场-结尾）与受众需求原声（诉求-痛点-争议）全景解读标准。
- **确立五大核心模块与极简索引规范**：
  - 规范要求二级标题保持极简索引，杜绝学术化与冗长结论性命名；
  - 明确“选题拆解（自带交付物设计）”、“开场拆解（代码块引用 Hook 与机制剖析）”、“结尾拆解（代码块引用 CTA 与算法撬动）”三大创作手法；
  - 明确将“用户诉求与痛点分析”合二为一，并提炼“用户争议与观点”，全量附带真实评论原声代码块佐证。
- **升格为独立核心职责并建立成果沉淀标准**：
  - 在 [`AGENT.md`](AGENT.md) 岗位定义、支柱一特长与意图速查表中正式设立独立场景（场景 5）；
  - 定稿研报统一归档至 `E:\BaiduSyncdisk\WorkSpace\社交媒体\营销解析\已完成研究\`，为下游创作提供长期可检索、高复用价值的自媒体创作知识库。

---

## [v3.3.0] - 2026-10-28

### 📂 工作目录架构重构为“营销解析”与研发生命周期闭环 (Directory Refactor & Research Lifecycle)
- **核心工作根目录更名与生涩术语优化**：
  - 将原生涩冗长的总工作根目录 `E:\BaiduSyncdisk\WorkSpace\社交媒体\营销选题拆解` 正式重命名为通俗凝练的 **`E:\BaiduSyncdisk\WorkSpace\社交媒体\营销解析`**；
  - 将跨平台课题总池子目录 `前沿课题研究库` 正式重命名为 **`待研究内容`**，降低认知心智负担。
- **全渠道版图补齐：设立 YouTube 专属渠道子目录**：
  - 在 `营销解析\` 下正式新增 **`YouTube\`** 渠道子目录，与 `抖音对标\`、`小红书对标\`、`推特情报\` 共同组成海内外四大主流阵地对称矩阵。
- **开辟研讨与专项分析闭环空间：设立 `研究中资料` 目录**：
  - 在 `营销解析\` 下新建 **`研究中资料\`** 子目录，专职存放研讨中未归档的分析过程稿、深度长访谈/实战工坊专项解读（如 YC Launch Videos 47分钟深度拆解研报）；
  - 确立清晰研究生命周期闭环：**待研究内容池 (`待研究内容/`) ➔ 专项研讨攻坚 (`研究中资料/`) ➔ 渠道长效沉淀 (`各渠道目录/`)**。
- **严守信息端与制作端物理目录隔离铁律**：
  - 严禁本智能体与视频制作端智能体 [`agent-image-text-note-creator`](file:///E:/BaiduSyncdisk/WorkSpace/ForAgent/SKILLS-自媒体/agent-image-text-note-creator/AGENT.md) 混用目录；
  - 制作端专职负责 `F:\BaiduNetdiskDownload\youtube_videos\` 原片/字幕/熟肉制作，信息端专职负责 `营销解析\` 内的商业洞察与研究沉淀。
- **配置文件与工具代码全量对齐**：
  - 同步升级 [`configs/config.json`](file:///E:/BaiduSyncdisk/WorkSpace/ForAgent/SKILLS-自媒体/agent-media-intelligence-benchmark-analyst/configs/config.json) 至 v3.3.0；
  - 更新 `scripts/douyin_benchmark_collector.py` 与 `scripts/xhs_benchmark_collector.py` 的默认工作空间路径。

---

## [v3.2.0] - 2026-10-28

### 📡 YouTube 前沿动态情报正式并入与双轨运作机制重塑 (YouTube Radar Integration & Dual-Track Mechanism)
- **正式接管海外 YouTube 关注博主每日动态简报管线**：
  - 将全球顶尖 AI 机构与科技领袖（12 位重点关注频道）YouTube 每日动态简报正式纳为支柱三（海外前沿 AI 商业与科技情报：Twitter + YouTube 双雷达）；
  - 明确 YouTube 简报数据源归口：`E:\BaiduSyncdisk\WorkSpace\学习笔记\OpenClaw订阅\youtube\{YYYYMMDD}_YouTube博主动态简报.md`；
  - 承接每日 12:30 定时任务监控、飞书卡片投递核验、简报深度商业/技术解读与前沿课题敏捷归档。
- **确立“后台定时情报雷达管线 + 前台人机即时深度研判”双轨运作机制**：
  - 纠正以往“纯手动交互、无定时任务”的狭义表述，正式明确本智能体对海外两大前哨情报管线（Twitter 12:00 / YouTube 12:30）的日常监控、故障排查与精准时间窗口容灾补跑运维职责；
  - 针对国内短视频（抖音）与图文搜索（小红书），保持即时人机协作交互驱动与双轨数据资产沉淀。
- **强化全网智能体矩阵分工与职责解耦准则 (Decoupling Rules)**：
  - **信息端 vs 制作端绝对解耦**：本智能体专职负责全网选题挖掘、对标数据归档与受众心智拆解，绝不越界编写最终面向发布的成片口播文案（由 [`agent-short-video-creator`](file:///E:/BaiduSyncdisk/WorkSpace/ForAgent/SKILLS-自媒体/agent-short-video-creator/AGENT.md) 负责）或最终小红书图文发布排版（由 [`agent-image-text-note-creator`](file:///E:/BaiduSyncdisk/WorkSpace/ForAgent/SKILLS-自媒体/agent-image-text-note-creator/AGENT.md) 负责）；
  - **YouTube 宏观雷达 vs 单视频精加工流水线绝对解耦**：本智能体负责 YouTube 宏观动态简报与领袖观点研判；[`agent-image-text-note-creator`](file:///E:/BaiduSyncdisk/WorkSpace/ForAgent/SKILLS-自媒体/agent-image-text-note-creator/AGENT.md) 专职负责单只 YouTube 视频由 URL 触发的 1080P/4K 下载、ASR 提取、双语精翻、熟肉压制与封面包装生产线，两者各司其职，无缝互补。
- **固化容灾补跑时间窗口铁律**：
  - 明确推特日报统计基准窗口为前一日 12:00 ~ 当日 12:00，YouTube 日报统计基准窗口为前一日 12:30 ~ 当日 12:30；
  - 遇突发故障补跑时，严格对齐预定任务时间窗口，杜绝时间区间错位。

---

## [v3.1.0] - 2026-10-20

### 🏛️ 三大平台级对称目录重构与纯手动交互架构固化 (Folder Symmetry & Pure Manual Design)
- **确立三大平台级对称目录结构**：
  - 在工作总根目录 `E:\BaiduSyncdisk\WorkSpace\社交媒体\营销选题拆解\` 下，彻底终结历史遗留的扁平混杂布局，重构为高度对称的三大平台专属空间：
    * **`抖音对标/`**：下设 `对标博主/`、`评论分析/`，并归口 `douyin_benchmarks.db`；
    * **`小红书对标/`**：下设 `对标博主/`、`评论分析/`、`搜索底池/`，并归口 `xhs_benchmarks.db`；
    * **`推特情报/`**：下设 `商业洞察/`、`前沿课题研究库/`、`导师对标/`。
  - 各平台数据资产完全自闭环，代码与配置（`config.json`）全面对齐新路径。
- **剥离定时任务，固化纯手动交互定位**：
  - 明确营销前台智能体作为“用户即时交互、人工精准驱动”的战略前哨定位，彻底移除后台常驻定时巡检脚本与批处理文件；
  - 保持工具链精炼无冗余，仅保留专职手动触发的 `douyin_benchmark_collector.py` 与 `xhs_benchmark_collector.py`。

---

## [v3.0.0] - 2026-10-20

### 🚀 小红书情报生态全面整合并入 (Three-Pillars Unified Architecture)
- **完成“大红薯运营助理 (`agent-xhs-ops-assistant`)”全量整合**：
  - 将小红书（大红薯）数据感知、图文对标、受众心智与搜索情报正式纳入本智能体，成为继“国内短视频对标（抖音）”、“海外推特商业情报（Twitter）”之后的**第三大情报支柱**；
  - 彻底打通国内双平台（抖+红）与海外（推）前台商业情报闭环，消除了多智能体间上下文割裂与频繁切换的损耗。
- **落实“轻量基础数据优先、深度分析按需触发”设计原则**：
  - 摒弃以往强制繁复的多 Sheet Excel 与厚重分析流程，确立以博主主页作品列表、单篇笔记详情与正文、图片直链、互动数据与评论原声为核心的轻量基础数据采集规范；
  - 深度 4 维拆解（视觉层/钩子层/文案层/评论层）与账号七维体检降解为“按需按指令触发”，极大幅度提升日常交互响应速度。
- **构建小红书专属核心引擎 (`scripts/xhs_benchmark_collector.py`)**：
  - 新增专用轻量化采集脚本，支持 `blogger`、`note`、`comments`、`search` 与 `list` 5 大核心指令；
  - 实现小红书双轨持久化：
    * **人类可读轨**：在 `营销选题拆解/小红书对标/对标博主/{博主名}/` 下生成标准 Markdown 笔记档案；
    * **机器检索轨**：在 `营销选题拆解/小红书对标/xhs_benchmarks.db` 中建立 `xhs_bloggers`、`xhs_notes`、`xhs_comments` 结构化表。
- **沉淀 8 大小红书专业方法论知识库 (`knowledge/xhs_01 ~ xhs_08`)**：
  - 平移吸纳原 CES 加权公式、爆款图文心理学、口播五段式、评论 4 大商业切片、低粉黑马挖掘与热门话题 4 维拆解标准 SOP。

---

## [v2.0.0] - 2026-10-17

### 🚀 智能体定位跃升与推特商业情报全面承接 (Major Architecture Upgrade)
- **组织前中后台解耦与全网情报专家重塑**：
  - 根据团队战略分工，承接产品营销官 (`agent-product-marketing-specialist`) 剥离的海外推特商业情报与课题库管理职能；
  - 智能体正式由“抖音对标学习与爆款拆解专家”全面升级更名为**“全网题材挖掘与前沿商业情报专家 (`agent-media-intelligence-benchmark-analyst`)”**；
  - 建立“国内短视频对标侦察 + 海外推特商业情报洞察”双支柱驱动体系，担当整个自媒体与产品研发的前哨雷达。
- **新增海外推特商业情报标准规程 (SOP & Guidelines)**：
  - 新增知识卡片 [`knowledge/09_推特AI商业情报与营销洞察SOP.md`](file:///E:/BaiduSyncdisk/WorkSpace/ForAgent/SKILLS-自媒体/agent-media-intelligence-benchmark-analyst/knowledge/09_推特AI商业情报与营销洞察SOP.md)；
  - 挂载业务真理之源：联动 `SOP 2.8`、`Twitter日报分析与AI商业洞察方法指南` 与 `00_前沿课题跟踪看板与待办池`；
  - 确立 12 位重点导师监测池（Marc Lou、Danny Postma、Pieter Levels、Tibo 等）。
- **确立推特下潜与交付 4 大铁律**：
  - 铁律 1（下潜 Raw Archive）：严禁仅看中文大模型速览，必须直达简报底部 Raw Archive 提取真实定价、代码与技术架构；
  - 铁律 2（双核聚焦矩阵）：严控“AI 创业 / 独立开发”与“AI 营销 / 流量变现”，严格剔除融资八卦、学术打榜、芯片基建与个人生活杂讯；
  - 铁律 3（四模块标准报告）：输出标准化的速览、案例剖析 (5要素)、趋势提炼与对 CC 业务落地方案；
  - 铁律 4（前沿课题异步归档）：高价值未决模式录入待办看板，形成长期敏捷 Backlog。
- **打通前中后台闭环流水线**：
  - 前台情报（短视频痛点 / 海外商业点子）➔ 提报研发工程师 (CC) 自研工具 ➔ 交付可用产品流转中台产品营销官 (PMM) 执行 GTM 上市战役。

---

## [v1.4.1] - 2026-10-12
