# Grad & PhD Radar · 美研与读博导师/项目情报站

面向中国计算机方向本科生申请海外硕士（MS / MEng / SM）与博士（PhD）的情报站：
**可核验的官方入口 + 结构化偏好匹配 + 本机私密笔记**，并且支持零安装的公网只读展示。

- **纯 Python 标准库**后端（`http.server` + `sqlite3` + `urllib.request` + `xml.etree.ElementTree`）
- **纯静态零 CDN** 前端（HTML / CSS / JS，无第三方依赖、无外链字体或脚本）
- **不编造数据**：论文、引用数、h-index 全部实时来自 OpenAlex；最新论文来自 arXiv；
  导师风评不抓取、不生成，只提供核验入口

---

## 公网在线版（零安装只读展示）

GitHub Pages 上的在线版由公开静态快照驱动，**不携带任何私人笔记**：

- 可用：院校 / 项目筛选、五维权重匹配器、双校 SVG 雷达对比、快速筛选预设、
  多校项目横向对比抽屉、申研准备检查清单、套磁邮件骨架生成、说明与反馈弹窗
- 个人收藏与清单保存在你的浏览器 `localStorage`
- 不可用（需要后端）：实时 OpenAlex 学者检索、arXiv 抓取、SQLite 导师库与笔记；
  这些按钮会给出友好提示，而不是报错

本地完整版跑起来后，同一个前端会自动探测 `/api/bootstrap` 并启用全部功能。

---

## 本地 2 步启动与反馈渠道

1. 启动服务：`C:\msys64\ucrt64\bin\python.exe server.py`
2. 浏览器打开 <http://127.0.0.1:8096>，顶栏 `? 说明 & 反馈` 按钮可随时查看 30 秒上手与联系方式

反馈与探讨：

- GitHub Issues：<https://github.com/2687386380-afk/phd-radar/issues>
- 邮箱交流：<mailto:2687386380@qq.com>（`2687386380@qq.com`，弹窗内可一键复制）
- 作者主页：<https://zhuoyixie.com>

---

## 特性对照

| 能力 | CSRankings | OpenAlex | Notion 申研模板 | 本工具 |
| --- | --- | --- | --- | --- |
| 院校 / 项目官方入口 | — | — | 手工录入 | 17 所院校 / 38 个项目 |
| 实时学术指标 | — | ✅ | — | ✅（OpenAlex 实时 + 本地缓存） |
| 不含排名的偏好匹配 | — | — | 手工打分 | ✅ 五维结构匹配 + 双校雷达 |
| 可保存的筛选组合 | — | — | 手工建表 | ✅ 预设 + 收藏 + 对比抽屉 |
| 申请流程管理 | — | — | 手工字段 | ✅ 阶段化准备清单 |
| 私人笔记 | — | — | ✅（云端） | ✅（仅本机 SQLite） |
| 零安装分享 | 公开但无个人数据 | 公开但无个人数据 | 需授权 | ✅ 公网只读展示版 |

对标细节、痛点分析与差异化定位见 [`docs/COMPETITIVE_AUDIT.md`](docs/COMPETITIVE_AUDIT.md)。

---

## 启动

```bash
C:\msys64\ucrt64\bin\python.exe server.py
# 然后浏览器访问 http://127.0.0.1:8096
```

可选参数：

```bash
python server.py --port 8096 --host 127.0.0.1 --db ./radar.sqlite3 --quiet
```

可选环境变量：

| 变量 | 作用 |
| --- | --- |
| `RADAR_DB` | SQLite 文件路径（默认 `./radar.sqlite3`） |
| `RADAR_HOST` / `RADAR_PORT` | 监听地址与端口 |
| `RADAR_CONTACT_EMAIL` | 填入后 OpenAlex 请求带 `mailto`，进入 polite pool |
| `RADAR_OPENALEX_API_KEY` | OpenAlex 免费 API key，可显著提高配额（不填也能用） |

> OpenAlex 无 key 时会与其他用户共享一个很小的每日免费额度。若查询频繁返回 403/429，
> 到 <https://openalex.org/settings/api> 申请免费 key 并设置 `RADAR_OPENALEX_API_KEY`。

---

## 公网展示版如何发布

```bash
python scripts/export_snapshot.py        # 生成 static/data/snapshot.json
```

- 只读取 `radar_data.py`（官方公开入口、结构标签、真实学者姓名）与 `radar_fit.py`（结构标签 → 维度分）
- **从不打开 `radar.sqlite3`**：导师风评、论文笔记、阅读清单与收藏在结构上无法进入导出文件
- 导出前会对 payload 做一次隐私自检，出现任何私人字段名即拒绝导出
- `.github/workflows/deploy-pages.yml` 在 `push` 到 `main` 或手动触发时，先跑全量离线测试、
  重新导出快照，再把 `static/` 发布到 GitHub Pages

---

## 运行测试

```bash
C:\msys64\ucrt64\bin\python.exe -m unittest discover -s tests -v
```

测试完全离线：OpenAlex / arXiv 响应通过注入的 `fetch_text` 提供，HTTP 测试绑定临时端口，
不访问外网。覆盖范围包括：数据红线、SQLite 与备份、路由与安全头、前端契约、
**静态快照隐私隔离**、**前端静态降级契约**、**预设与清单**、**workflow 契约**、**深浅主题对比度**。

---

## 核心功能

1. **院校与项目矩阵**：17 所目标院校（Stanford、CMU、MIT、UC Berkeley、Harvard、Princeton、
   Cornell 含 Cornell Tech、UCLA、UPenn、Columbia、UChicago、Northwestern、Duke、JHU、UW、
   UIUC、ETH Zurich）的官方招生入口、CS/AI 系主页、学制标签（如 `2-year MS` / `1-year MEng` / `PhD`）、
   偏研究 / 适合实习标签与备注。支持按方向、学位、地区、关键词筛选与收藏。
   CMU 按系所招生的特例、Cornell 2 年 MS 与 1 年 MEng 的区分均已单独标注。
   - **快速筛选预设**：`1.5–2 年 · 有实习空间` / `PhD · 科研导向` / `AI + Systems 双方向`，
     一次点击同时套用项目筛选与匹配权重，再点一次还原。
   - **多校项目横向对比抽屉**：最多 4 个项目并排比较结构标签、方向、匹配分与官方链接。
2. **导师实时学术雷达**：输入任意导师英文名（或点击内置真实学者示例），后端实时调用
   OpenAlex 拉取所属机构、论文数、总引用、h-index、i10-index、年度引用、高引代表作、
   最新论文、高频合作者与研究主题，并缓存在本地 SQLite（支持强制刷新）。
   同名学者会列出候选供手动切换；可填「机构提示」辅助消歧。
   支持「加入我的目标导师库」，维护意向优先级（S/A/B）、套磁状态、个人风评笔记与来源链接、代表论文笔记。
   - **合作网络星群图（纯 SVG）**：详情卡片内把 OpenAlex 实时返回的高频合作者画成放射状星群，
     节点大小 / 连线粗细 / 圈内数字 = 共同论文数，绿色节点表示与当前导师同机构；
     **点击任意合作者节点（或键盘 Enter）即直接拉取该合作者的 OpenAlex 档案**，
     可顺藤摸瓜遍历整个实验室或学派。节点与连线全部由 `createElementNS` 生成。
   - **套磁草稿骨架**：导师卡片或检索栏一键生成英文套磁骨架与论文阅读提纲，
     导师姓名、机构与论文标题只取自本机保存的真实数据，其余全部是待你如实填写的方括号占位符。
3. **选校匹配器（院校与项目矩阵顶部，可折叠）**：5 个滑块——偏爱 2 年制留实习空间 /
   偏爱 PhD 科研导向 / AI & ML 覆盖 / Systems & Infra 覆盖 / 地区偏好（北美 ↔ 欧洲）。
   匹配分 = Σ(权重 × 维度分) ÷ Σ权重，**维度分完全由本站已有的结构标签计算**
   （`length_years`、学位、`research_oriented` / `internship_friendly`、方向标签、地区），
   拖动滑块即实时重排 17 所院校；地区滑块居中表示不考虑地区。
   勾选任意 2 所院校即可生成**纯 SVG 五维雷达叠加对比图**与数值对照表。
4. **前沿方向论文追踪**：Multi-Agent / ML Systems / AI4Science / LLM Reasoning 四个方向
   一键拉取 arXiv 最新提交，可收藏到申请阅读清单。
5. **我的申请清单**：目标导师、阅读清单、收藏项目三栏管理，**申研准备检查清单**（4 阶段 13 项，
   勾选状态存 `localStorage`），一键导出 Markdown（`GET /api/export.md`，可直接粘贴到 Notion），
   并可一键导出 / 导入**完整 JSON 备份**（`GET /api/backup.json` / `POST /api/backup/restore`，
   换设备或防丢失用；恢复为幂等 upsert，绝不静默丢数据）。
6. **界面**：Pop Editorial 风格（奶油底 + 钴蓝 / 柠檬黄 / 薄荷绿点缀、粗线卡片、硬阴影微交互），
   支持深浅主题切换、中英界面标签、响应式布局。

---

## 数据真实性设计（红线）

| 数据 | 来源 | 说明 |
| --- | --- | --- |
| 院校 / 项目入口 | 官方公开页面（人工整理） | 仅含公开链接与结构性事实，**不含**排名、录取率、招生数据 |
| 选校匹配维度分 | 由上述结构标签实时计算（`radar_fit.py`） | 只读 `length_years` / 学位 / 偏研究 / 适合实习 / 方向标签 / 地区；权重由用户滑块给出，**不内置任何排名或分数** |
| 学者指标、论文、合作者、主题 | **OpenAlex API**（实时） | `https://api.openalex.org/authors`、`/works` |
| 最新论文 | **arXiv API**（实时） | `https://export.arxiv.org/api/query` |
| 导师风评 | **用户提供** | 本站不抓取登录墙内容、不生成风评文本；仅提供 Google Scholar / DBLP / CSRankings / Semantic Scholar / 公开搜索直达链接，风评笔记与来源链接由用户自己录入并只存本机 |
| 公网展示版数据 | `scripts/export_snapshot.py` | 只导出 `radar_data.py` 的公开内容；导出前做隐私自检，拒绝任何私人字段 |

实现上的保证：

- `radar_data.py` 中**没有任何**引用数、h-index、风评文本或录取数据（测试 `test_no_metrics_or_reviews_are_hardcoded` 强制校验）。
- `radar_fit.py` 只做「结构标签 → 0~1 维度分」的纯函数换算，不含任何硬编码权重、分数或排名
  （测试 `TestSchoolFitAxes` 强制校验）。
- 上游不可达时抛出 `SourceError` 并返回 HTTP 502，**绝不**回退到编造数据（测试 `TestUpstreamFailure`）。
- 所有来自 API 的链接都经过 `clean_url()` / `safeUrl()` 过滤，仅接受 `http(s)`，
  `javascript:` / `data:` 一律丢弃。
- 前端不使用 `innerHTML` / `outerHTML` / `insertAdjacentHTML`，所有文本走 `textContent`，
  两张 SVG 图全部由 `createElementNS` 逐节点构建（测试 `test_no_innerhtml_usage`、
  `test_svg_is_built_with_create_element_ns_only` 强制校验）；服务端下发严格 CSP（`default-src 'self'`）。
- 快照导出脚本不 import `sqlite3` / `radar_db`，也不打开数据库文件
  （测试 `TestSnapshotPrivacy` 强制校验）。

### 已知局限

- **OpenAlex 的学者消歧并不完美**：同名学者会被合并或拆散，`last_known_institutions`
  可能包含误归属机构。因此界面同时展示候选列表与全部机构，建议用「机构提示」或点击候选手动确认。
- **h-index / 引用数与 Google Scholar 不一致属正常现象**，两者收录范围与算法不同。
- 收录院校与项目为人工整理的公开入口，**学制、政策每年可能变化**，务必以链接到的官方页面为准。
- 收录链接做过可达性抽查（80 条中 72 条直接返回 200，其余为本机网络限制下的 403 / TLS 失败），
  重点页面已人工复核；但链接可能随官网改版失效。
- arXiv 的 `cat:` + `abs:` 查询反映的是提交分类与摘要关键词，不等于严格的「方向」划分。
- 公网展示版的快照与本地数据同源，但**不随你的本地笔记变化**；它只是公开数据的只读副本。

---

## 目录结构

```
phd-radar/
├── server.py            # HTTP 服务（路由、静态文件、安全头）
├── radar_sources.py     # OpenAlex / arXiv 客户端与解析（fetcher 可注入，便于离线测试）
├── radar_db.py          # SQLite 持久化与 Markdown 导出
├── radar_data.py        # 院校 / 项目 / 示例学者 / arXiv 方向 / 预设 / 清单（仅公开内容）
├── radar_fit.py         # 结构标签 → 选校匹配维度分（纯函数，无硬编码权重）
├── scripts/
│   └── export_snapshot.py   # 导出公网只读快照（永不触碰 SQLite）
├── docs/
│   └── COMPETITIVE_AUDIT.md # 竞品对标、痛点分析与差异化定位
├── .github/workflows/
│   └── deploy-pages.yml     # 测试 → 导出快照 → 发布 GitHub Pages
├── static/
│   ├── index.html       # 单页结构（无内联脚本与样式）
│   ├── styles.css       # Pop Editorial 样式 + 深浅主题
│   ├── app.js           # 纯 DOM API 渲染，零 innerHTML，双模式
│   └── data/snapshot.json  # 由 export_snapshot.py 生成
├── tests/
│   └── test_phd_radar.py
└── README.md
```

## API 一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查 |
| GET | `/api/bootstrap` | 院校、方向、状态、示例学者、arXiv 方向、数据来源、选校匹配维度分（`fit`）、预设（`quick_presets`）、准备清单（`prep_checklist`） |
| GET | `/api/faculty?name=&institution=&author_id=&refresh=0\|1` | 实时学者档案（带本地缓存） |
| GET | `/api/arxiv?feed=&refresh=0\|1` | 实时 arXiv 最新论文（带本地缓存） |
| GET / POST | `/api/targets` | 目标导师库 |
| PATCH / DELETE | `/api/targets/{id}` | 更新优先级 / 状态 / 风评笔记，删除 |
| POST | `/api/targets/{id}/papers` | 新增或更新代表论文笔记 |
| DELETE | `/api/paper-notes/{id}` | 删除论文笔记 |
| GET / POST | `/api/reading` | 阅读清单 |
| PATCH / DELETE | `/api/reading/{id}` | 备注 / 删除 |
| GET / POST | `/api/programs/bookmarks` | 收藏项目 |
| DELETE | `/api/programs/bookmarks/{program_id}` | 取消收藏 |
| GET | `/api/export.md` | 导出 Markdown |
| GET | `/api/backup.json` | 导出带版本号的完整 JSON 备份（目标导师、风评与论文笔记、阅读清单、收藏项目） |
| POST | `/api/backup/restore` | 严格校验 schema / 字段 / URL 白名单后幂等 upsert 恢复；非法 JSON、未知字段、`javascript:` 链接、未知项目一律 400 且不写入任何数据 |

所有用户数据保存在本地 `radar.sqlite3`，不会上传到任何服务器；公网展示版只包含 `radar_data.py` 的公开内容。
