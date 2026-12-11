/* Grad & PhD Radar front end.
 *
 * Rules enforced here:
 *  - no innerHTML / outerHTML / insertAdjacentHTML anywhere: every node is built
 *    with document.createElement + textContent, so upstream text can never be
 *    parsed as markup;
 *  - every href coming from an API goes through safeUrl(), which only accepts
 *    http(s);
 *  - no third-party scripts, styles or fonts.
 */

'use strict';

const I18N = {
  zh: {
    theme_toggle: '切换主题',
    lang_toggle: 'EN / 中文',
    export_md: '导出 Markdown',
    tab_schools: '院校与项目',
    tab_faculty: '导师雷达',
    tab_arxiv: 'arXiv 前沿',
    tab_mine: '我的申请',
    schools_title: '院校与项目矩阵',
    schools_desc: '17 所目标院校的官方招生入口、CS/AI 系主页与学制标签。链接均为官方公开页面，请以官网为准。',
    filter_track: '方向',
    filter_degree: '学位',
    filter_region: '地区',
    filter_search: '关键词',
    filter_bookmarked: '只看收藏',
    filter_reset: '重置筛选',
    faculty_title: '导师实时学术雷达',
    faculty_desc: '输入导师英文名，实时从 OpenAlex 拉取机构、论文数、引用数、h-index、代表作与高频合作者。所有数字均为实时抓取，不含任何本地编造数据。',
    faculty_name_label: '导师英文名',
    faculty_institution_label: '机构提示（可选，用于消歧）',
    faculty_search: '实时查询',
    faculty_refresh: '强制刷新',
    arxiv_title: '前沿方向论文追踪',
    arxiv_desc: '按方向实时拉取 arXiv 最新提交论文，可一键收藏到申请阅读清单。',
    arxiv_feed_label: '方向',
    arxiv_refresh: '拉取最新',
    mine_title: '我的申请清单',
    mine_desc: '目标导师库、风评笔记、代表论文笔记、阅读清单与收藏项目，全部保存在本机 SQLite。',
    mine_refresh: '刷新',
    mine_targets: '目标导师',
    mine_reading: '阅读清单',
    mine_programs: '收藏项目',
    footer_title: '数据来源与局限',
    footer_disclaimer: '本工具不提供任何编造的论文、引用数、导师风评或录取数据。学术指标来自 OpenAlex 实时抓取，可能与学者本人主页或 Google Scholar 存在差异，请以官方页面为准。',
    all_option: '全部',
    programs_shown: '显示 {n} 个项目 / {s} 所院校',
    link_department: '系主页',
    link_admissions: '招生',
    link_lab: '实验室',
    link_extra: '更多',
    research_oriented: '偏研究',
    internship_friendly: '适合实习',
    bookmark: '收藏',
    bookmarked: '已收藏',
    no_programs_match: '没有符合筛选条件的项目。',
    examples: '示例学者（真实公开学者，仅作检索入口）',
    examples_more: '更多 +{n}',
    examples_less: '收起',
    loading: '正在实时抓取…',
    search_failed: '查询失败：',
    live_fetched: '实时抓取于',
    add_target: '加入我的目标导师库',
    in_targets: '已在目标导师库',
    metric_works: '论文数',
    metric_citations: '总引用',
    metric_h: 'h-index',
    metric_i10: 'i10-index',
    topics: '研究主题（OpenAlex）',
    yearly: '年度引用（OpenAlex）',
    top_cited: '高引代表作',
    latest: '最新论文',
    coauthors: '高频合作者',
    shared_works: '共同论文',
    candidates: '同名候选（点击切换）',
    verify_links: '风评自助核验入口（本站不抓取登录墙内容，也不生成风评文本）',
    add_reading: '收藏到阅读清单',
    write_note: '写论文笔记',
    save_note: '保存笔记',
    cancel: '取消',
    note_placeholder: '写下你的判断，并尽量附上来源链接。',
    no_papers: '暂无论文数据。',
    no_coauthors: '暂无合作者数据。',
    arxiv_published: '提交于',
    arxiv_categories: '分类',
    arxiv_show_abstract: '展开摘要',
    arxiv_hide_abstract: '收起摘要',
    no_arxiv: '该方向暂无论文数据。',
    priority: '意向优先级',
    status: '套磁状态',
    review_note: '个人风评笔记（仅本机保存）',
    review_source: '风评来源链接',
    save: '保存',
    delete: '删除',
    paper_notes: '代表论文笔记',
    add_paper_note: '添加论文笔记',
    paper_title: '论文标题',
    paper_url: '论文链接',
    no_targets: '还没有目标导师。到「导师雷达」查询后点击「加入我的目标导师库」。',
    no_reading: '阅读清单为空。',
    no_program_bookmarks: '还没有收藏项目。',
    no_paper_notes: '暂无论文笔记。',
    saved: '已保存',
    deleted: '已删除',
    added: '已添加',
    stats_line: '导师 {t} · 论文 {r} · 项目 {p}',
    open_link: '打开',
    confirm_delete: '确定删除？',
    institution_unknown: '机构未知',
    metrics_line: 'OpenAlex 指标（抓取于 {t}）',
    fit_toggle: '我的选校权重调节器',
    fit_hint: '拖动滑块，院校卡片按你的偏好实时重排。匹配分只由本站已收录的结构标签（学制、学位、偏研究 / 适合实习、方向标签、地区）计算，不含任何排名、录取率或学术指标。',
    fit_formula: '匹配分 = Σ(权重 × 维度分) ÷ Σ权重；地区滑块居中表示不考虑地区。',
    fit_reset: '重置权重',
    fit_score: '匹配分',
    fit_rank: '第 {n} 名',
    fit_top: '当前最匹配：{name} · {score}',
    fit_compare_add: '加入对比',
    fit_compare_hint: '在院校卡片上勾选任意 2 所，生成五维雷达叠加对比图。',
    fit_compare_title: '双校五维雷达对比',
    fit_compare_need: '已选 {n}/2 所',
    constellation_title: '合作网络星群（点击任意节点，直接跳转该合作者的 OpenAlex 档案）',
    constellation_caption: '中心节点为当前导师；节点大小、连线粗细与圈内数字均为 OpenAlex 实时返回的共同论文数。绿色节点表示与当前导师同机构。',
    constellation_jump: '已跳转到',
    constellation_same: '同机构',
    age_just_now: '刚刚',
    age_minutes: '{n} 分钟前',
    age_hours: '{n} 小时前',
    age_days: '{n} 天前',
    cache_age: '数据缓存于 {age}',
    force_refresh: '强制刷新',
    forcing_refresh: '正在强制刷新（跳过本地缓存）…',
    refresh_done_live: '已强制刷新 · 实时抓取于 {t}',
    refresh_still_cached: '上游未返回新数据，仍显示本地缓存',
    trail_title: '探索路径',
    trail_hint: '点击任一节点即可回到那一步',
    draft_open: '生成套磁草稿骨架',
    draft_title: '套磁草稿骨架 · 论文阅读提纲',
    draft_close: '关闭',
    draft_warning: '所有方括号内容都是占位符，必须由你本人如实填写。本工具不会生成、也不会猜测你的论文、GPA 或科研经历；导师姓名、机构与论文标题只取自你本机保存的真实数据。',
    draft_email_title: '套磁邮件骨架（英文）',
    draft_outline_title: '论文阅读提纲（基于你保存的真实论文标题）',
    draft_copy: '一键复制',
    draft_copied: '已复制到剪贴板',
    draft_copy_failed: '复制失败，请手动选中文字复制',
    draft_no_papers: '这位导师还没有保存任何论文笔记，先在导师卡片里添加真实论文标题，再回来生成提纲。',
    backup_export: '导出 JSON 备份',
    backup_import: '导入 JSON 恢复',
    restore_done: '已恢复：导师 {t} · 论文笔记 {n} · 阅读清单 {r} · 收藏项目 {p}',
    restore_failed: '恢复失败：',
    help_open: '? 说明 & 反馈',
    help_title: '使用说明 & 反馈',
    help_close: '关闭',
    help_quickstart_title: '30 秒上手',
    help_step_fit: '按五维权重匹配目标院校，勾选 2 所生成双校雷达对比。',
    help_step_live: '实时查询 OpenAlex / arXiv 的学者真实发表指标。',
    help_step_constellation: '点击合作者星群节点，顺藤摸瓜遍历整个实验室。',
    help_step_notes: '记录风评与论文笔记，导出零编造套磁骨架，支持 JSON 一键备份恢复。',
    help_oss_title: '开源与定位',
    help_oss_body: '需求定义与验收由 Zhuoyi Xie 主导，多 Agent 协作构建；拒绝编造论文、引用与风评，所有笔记只存本地 SQLite。',
    help_feedback_title: '反馈与探讨',
    help_copy_email: '一键复制',
    mode_static_title: '公网只读展示版',
    mode_static_body: '当前页面由公开静态快照驱动：院校筛选、五维权重匹配、双校雷达对比、套磁骨架与准备清单全部可用，个人收藏与清单保存在本机浏览器。实时 OpenAlex 学者检索、arXiv 抓取与 SQLite 笔记需要克隆到本地运行 python server.py。',
    static_live_hint: '当前为公网只读展示版：克隆到本地运行 python server.py 即可启用实时 OpenAlex 学者检索、arXiv 抓取与 SQLite 笔记。',
    static_verify_title: '风评自助核验入口（按你输入的姓名生成，本站不抓取登录墙内容，也不生成风评文本）',
    preset_label: '快速筛选预设',
    preset_hint_default: '点一个预设即可同时套用项目筛选与匹配权重，再点一次取消。预设只读本站已收录的结构标签，不含任何排名。',
    drawer_title: '多校项目横向对比',
    drawer_collapse: '收起',
    drawer_expand: '展开',
    drawer_clear: '清空对比',
    drawer_add: '加入项目对比',
    drawer_added: '已加入项目对比',
    drawer_full: '对比最多 4 个项目，请先移除一个。',
    drawer_row_school: '院校',
    drawer_row_degree: '学位',
    drawer_row_duration: '学制',
    drawer_row_flags: '结构标签',
    drawer_row_tracks: '方向',
    drawer_row_fit: '所在院校匹配分',
    drawer_row_link: '官方页面',
    prep_title: '申研准备检查清单',
    prep_reset: '重置清单',
    prep_hint: '勾选状态只保存在本机浏览器（localStorage），不会上传到任何服务器。',
    prep_progress: '已完成 {done} / {total}',
    faculty_draft: '生成套磁草稿骨架',
    mine_static_note: '当前为公网只读展示版：目标导师库、风评笔记、论文笔记与阅读清单保存在本机 SQLite，需要克隆到本地运行 python server.py 才能使用；项目收藏与准备清单已改为保存在本机浏览器。',
  },
  en: {
    theme_toggle: 'Theme',
    lang_toggle: 'EN / 中文',
    export_md: 'Export Markdown',
    tab_schools: 'Schools',
    tab_faculty: 'Faculty radar',
    tab_arxiv: 'arXiv feed',
    tab_mine: 'My application',
    schools_title: 'Schools & programs',
    schools_desc: 'Official admissions and CS/AI department entry points for 17 target schools. Always confirm on the official page.',
    filter_track: 'Track',
    filter_degree: 'Degree',
    filter_region: 'Region',
    filter_search: 'Keyword',
    filter_bookmarked: 'Bookmarked only',
    filter_reset: 'Reset',
    faculty_title: 'Faculty live radar',
    faculty_desc: 'Type a scholar name to pull institution, works, citations, h-index, key papers and frequent co-authors live from OpenAlex. Nothing is invented locally.',
    faculty_name_label: 'Scholar name',
    faculty_institution_label: 'Institution hint (optional, disambiguation)',
    faculty_search: 'Search live',
    faculty_refresh: 'Force refresh',
    arxiv_title: 'Frontier paper feed',
    arxiv_desc: 'Pull the newest arXiv submissions per track and bookmark them into your reading list.',
    arxiv_feed_label: 'Track',
    arxiv_refresh: 'Fetch latest',
    mine_title: 'My application',
    mine_desc: 'Target advisors, review notes, paper notes, reading list and bookmarked programs, all stored in a local SQLite file.',
    mine_refresh: 'Refresh',
    mine_targets: 'Target advisors',
    mine_reading: 'Reading list',
    mine_programs: 'Bookmarked programs',
    footer_title: 'Data sources and limits',
    footer_disclaimer: 'This tool never invents papers, citation counts, advisor reviews or admission data. Metrics come live from OpenAlex and may differ from a scholar\'s own page or Google Scholar.',
    all_option: 'All',
    programs_shown: '{n} programs / {s} schools',
    link_department: 'Department',
    link_admissions: 'Admissions',
    link_lab: 'Lab',
    link_extra: 'More',
    research_oriented: 'Research-heavy',
    internship_friendly: 'Internship-friendly',
    bookmark: 'Bookmark',
    bookmarked: 'Bookmarked',
    no_programs_match: 'No program matches these filters.',
    examples: 'Example scholars (real, public; search entry points only)',
    examples_more: 'More +{n}',
    examples_less: 'Fewer',
    loading: 'Fetching live data…',
    search_failed: 'Lookup failed: ',
    live_fetched: 'Fetched live at',
    add_target: 'Add to my target advisors',
    in_targets: 'Already in my targets',
    metric_works: 'Works',
    metric_citations: 'Citations',
    metric_h: 'h-index',
    metric_i10: 'i10-index',
    topics: 'Topics (OpenAlex)',
    yearly: 'Citations per year (OpenAlex)',
    top_cited: 'Most cited',
    latest: 'Latest papers',
    coauthors: 'Frequent co-authors',
    shared_works: 'shared works',
    candidates: 'Same-name candidates (click to switch)',
    verify_links: 'Self-verification links (we never scrape login walls or write reviews)',
    add_reading: 'Add to reading list',
    write_note: 'Write paper note',
    save_note: 'Save note',
    cancel: 'Cancel',
    note_placeholder: 'Write your own judgement and attach a source link when possible.',
    no_papers: 'No paper data.',
    no_coauthors: 'No co-author data.',
    arxiv_published: 'Submitted',
    arxiv_categories: 'Categories',
    arxiv_show_abstract: 'Show abstract',
    arxiv_hide_abstract: 'Hide abstract',
    no_arxiv: 'No papers for this track.',
    priority: 'Priority',
    status: 'Outreach status',
    review_note: 'My review note (stored locally only)',
    review_source: 'Review source link',
    save: 'Save',
    delete: 'Delete',
    paper_notes: 'Paper notes',
    add_paper_note: 'Add paper note',
    paper_title: 'Paper title',
    paper_url: 'Paper link',
    no_targets: 'No target advisors yet. Look one up in "Faculty radar" and add it.',
    no_reading: 'The reading list is empty.',
    no_program_bookmarks: 'No bookmarked programs yet.',
    no_paper_notes: 'No paper notes yet.',
    saved: 'Saved',
    deleted: 'Deleted',
    added: 'Added',
    stats_line: 'advisors {t} · papers {r} · programs {p}',
    open_link: 'Open',
    confirm_delete: 'Delete this?',
    institution_unknown: 'Unknown institution',
    metrics_line: 'OpenAlex metrics (fetched {t})',
    fit_toggle: 'My school-fit weights',
    fit_hint: 'Drag a slider and the school cards re-rank live. The score is computed only from the structural labels already curated here (length, degree, research / internship flags, track tags, region) — never from rankings, admission data or academic metrics.',
    fit_formula: 'Fit score = Σ(weight × axis value) ÷ Σ(weight); a centred region slider ignores region.',
    fit_reset: 'Reset weights',
    fit_score: 'Fit score',
    fit_rank: 'Rank {n}',
    fit_top: 'Best match: {name} · {score}',
    fit_compare_add: 'Compare',
    fit_compare_hint: 'Tick any 2 school cards to overlay their five-axis radar.',
    fit_compare_title: 'Two-school five-axis radar',
    fit_compare_need: '{n}/2 selected',
    constellation_title: 'Co-author constellation (click any node to open that co-author on OpenAlex)',
    constellation_caption: 'The centre node is the current scholar; node size, link width and the number inside each node are the shared-work counts returned live by OpenAlex. Green nodes share the scholar\'s institution.',
    constellation_jump: 'Jumped to',
    constellation_same: 'Same institution',
    age_just_now: 'just now',
    age_minutes: '{n} min ago',
    age_hours: '{n} h ago',
    age_days: '{n} d ago',
    cache_age: 'Data cached {age}',
    force_refresh: 'Force refresh',
    forcing_refresh: 'Force-refreshing (bypassing the local cache)…',
    refresh_done_live: 'Force-refreshed · fetched live at {t}',
    refresh_still_cached: 'Upstream returned nothing new; still showing the local cache',
    trail_title: 'Exploration trail',
    trail_hint: 'Click any step to walk back to it',
    draft_open: 'Draft outreach skeleton',
    draft_title: 'Outreach draft skeleton · reading outline',
    draft_close: 'Close',
    draft_warning: 'Every bracketed item is a placeholder that only you may fill in, honestly. This tool never generates or guesses your papers, GPA or research experience; the advisor name, institution and paper titles come only from the real data saved on this machine.',
    draft_email_title: 'Outreach email skeleton (English)',
    draft_outline_title: 'Paper reading outline (from the real titles you saved)',
    draft_copy: 'Copy',
    draft_copied: 'Copied to clipboard',
    draft_copy_failed: 'Copy failed — select the text and copy it manually',
    draft_no_papers: 'No paper note is saved for this advisor yet. Add real paper titles on the advisor card first, then generate the outline.',
    backup_export: 'Export JSON backup',
    backup_import: 'Import JSON restore',
    restore_done: 'Restored: advisors {t} · paper notes {n} · reading {r} · programs {p}',
    restore_failed: 'Restore failed: ',
    help_open: '? Help & feedback',
    help_title: 'Help & feedback',
    help_close: 'Close',
    help_quickstart_title: '30-second start',
    help_step_fit: 'Rank target schools with the five weight sliders, then tick 2 schools for the two-school radar.',
    help_step_live: 'Look up real publication metrics live from OpenAlex / arXiv.',
    help_step_constellation: 'Click a co-author node in the constellation to walk through a whole lab.',
    help_step_notes: 'Keep review and paper notes, export a zero-fabrication outreach skeleton, and back up everything as JSON in one click.',
    help_oss_title: 'Open source & positioning',
    help_oss_body: 'Requirements and acceptance are led by Zhuoyi Xie and built by multiple agents in collaboration; no paper, citation or review is ever fabricated, and every note stays in the local SQLite file.',
    help_feedback_title: 'Feedback & discussion',
    help_copy_email: 'Copy',
    mode_static_title: 'Public read-only showcase',
    mode_static_body: 'This page runs from a public static snapshot: school filters, the five-axis matcher, the two-school radar, the outreach skeleton and the prep checklist all work, and your bookmarks and checklist stay in this browser. Live OpenAlex lookups, arXiv fetching and SQLite notes need a local clone running python server.py.',
    static_live_hint: 'This is the public read-only showcase: clone the repository and run python server.py to enable live OpenAlex scholar lookup, arXiv fetching and SQLite notes.',
    static_verify_title: 'Self-verification links (built from the name you typed; we never scrape login walls or write reviews)',
    preset_label: 'Quick filter presets',
    preset_hint_default: 'Pick a preset to apply a program filter and the matcher weights at once; pick it again to undo. Presets only read the structural labels curated here and never contain a ranking.',
    drawer_title: 'Side-by-side program comparison',
    drawer_collapse: 'Collapse',
    drawer_expand: 'Expand',
    drawer_clear: 'Clear comparison',
    drawer_add: 'Compare program',
    drawer_added: 'Program compared',
    drawer_full: 'Up to 4 programs can be compared at once; remove one first.',
    drawer_row_school: 'School',
    drawer_row_degree: 'Degree',
    drawer_row_duration: 'Length',
    drawer_row_flags: 'Structural labels',
    drawer_row_tracks: 'Tracks',
    drawer_row_fit: 'School fit score',
    drawer_row_link: 'Official page',
    prep_title: 'Application prep checklist',
    prep_reset: 'Reset checklist',
    prep_hint: 'Ticks are kept in this browser (localStorage) and are never uploaded.',
    prep_progress: '{done} / {total} done',
    faculty_draft: 'Draft outreach skeleton',
    mine_static_note: 'This is the public read-only showcase: target advisors, review notes, paper notes and the reading list live in a local SQLite file, so clone the repository and run python server.py to use them; program bookmarks and the prep checklist are kept in this browser instead.',
  },
};

const state = {
  lang: 'zh',
  theme: 'light',
  mode: 'live',
  boot: null,
  filters: { track: '', degree: '', region: '', q: '', bookmarked: false },
  preset: '',
  presetWeights: null,
  programBookmarks: new Set(),
  comparePrograms: [],
  prep: {},
  profile: null,
  arxiv: null,
  targets: [],
  reading: [],
  bookmarks: [],
  showAllExamples: false,
  compare: [],
  trail: [],
  profileNote: '',
  arxivNote: '',
  draftTrigger: null,
  helpTrigger: null,
};

const BOOKMARK_STORE_KEY = 'radar-program-bookmarks';
const COMPARE_STORE_KEY = 'radar-compare-programs';
const PREP_STORE_KEY = 'radar-prep-checklist';
const COMPARE_LIMIT = 4;

// ------------------------------------------------------------------ helpers

function byId(id) {
  return document.getElementById(id);
}

function t(key, vars) {
  const dict = I18N[state.lang] || I18N.zh;
  let text = dict[key];
  if (text === undefined) text = I18N.zh[key];
  if (text === undefined) text = key;
  if (vars) {
    for (const [name, value] of Object.entries(vars)) {
      text = text.split('{' + name + '}').join(String(value));
    }
  }
  return text;
}

function label(obj) {
  if (!obj) return '';
  return state.lang === 'zh' ? obj.name_zh || obj.name_en : obj.name_en || obj.name_zh;
}

function note(obj) {
  if (!obj) return '';
  return state.lang === 'zh' ? obj.note_zh || obj.note_en : obj.note_en || obj.note_zh;
}

function hintText(obj) {
  if (!obj) return '';
  return state.lang === 'zh' ? obj.hint_zh || obj.hint_en : obj.hint_en || obj.hint_zh;
}

// ------------------------------------------------------------- local storage

function readStore(key, fallback) {
  try {
    const raw = window.localStorage.getItem(key);
    if (!raw) return fallback;
    const parsed = JSON.parse(raw);
    return parsed === null || parsed === undefined ? fallback : parsed;
  } catch (err) {
    return fallback;
  }
}

function writeStore(key, value) {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch (err) {
    /* storage may be unavailable (private mode, quota) */
  }
}

// The public GitHub Pages build has no backend: the same UI runs from the
// exported snapshot and every personal list falls back to localStorage.
function isStatic() {
  return state.mode === 'static';
}

function liveOnlyHint() {
  return t('static_live_hint');
}

function showLiveOnly(node) {
  if (node) {
    showStatus(node, liveOnlyHint(), false);
    return;
  }
  toast(liveOnlyHint());
}

function safeUrl(url) {
  if (typeof url !== 'string') return '';
  const value = url.trim();
  return /^https?:\/\//i.test(value) ? value : '';
}

function el(tag, props, ...children) {
  const node = document.createElement(tag);
  if (props) {
    for (const [key, value] of Object.entries(props)) {
      if (value === null || value === undefined || value === false) continue;
      if (key === 'class') node.className = value;
      else if (key === 'text') node.textContent = String(value);
      else if (key === 'dataset') Object.assign(node.dataset, value);
      else if (key === 'href') node.setAttribute('href', safeUrl(value) || '#');
      else if (key.startsWith('on') && typeof value === 'function') {
        node.addEventListener(key.slice(2).toLowerCase(), value);
      } else if (['value', 'checked', 'disabled', 'selected', 'hidden', 'type', 'placeholder'].includes(key)) {
        node[key] = value;
      } else node.setAttribute(key, String(value));
    }
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

function clear(node) {
  while (node.firstChild) node.removeChild(node.firstChild);
  return node;
}

// Every SVG node in this app is built through createElementNS, never through
// markup strings, so upstream text can never be parsed as SVG/HTML.
const SVG_NS = 'http://www.w3.org/2000/svg';

function svgEl(tag, attrs, ...children) {
  const node = document.createElementNS(SVG_NS, tag);
  if (attrs) {
    for (const [key, value] of Object.entries(attrs)) {
      if (value === null || value === undefined || value === false) continue;
      if (key === 'text') node.textContent = String(value);
      else if (key.startsWith('on') && typeof value === 'function') {
        node.addEventListener(key.slice(2).toLowerCase(), value);
      } else node.setAttribute(key, String(value));
    }
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

function shortText(value, limit) {
  const text = String(value === null || value === undefined ? '' : value);
  const max = limit || 18;
  return text.length > max ? text.slice(0, max - 1) + '…' : text;
}

function initials(name) {
  const parts = String(name || '').split(/\s+/).filter(Boolean);
  if (!parts.length) return '?';
  return parts.slice(0, 2).map((part) => part[0].toUpperCase()).join('');
}

function link(url, text, extraClass) {
  const href = safeUrl(url);
  if (!href) return el('span', { class: 'chip' }, text);
  return el(
    'a',
    { class: 'chip chip--button ' + (extraClass || ''), href, target: '_blank', rel: 'noopener noreferrer' },
    text
  );
}

function toast(message, isError) {
  const host = byId('toast-host');
  if (!host) return;
  const node = el('div', { class: 'toast' + (isError ? ' toast--error' : ''), text: message });
  host.append(node);
  window.setTimeout(() => node.remove(), 3600);
}

async function api(path, options) {
  const opts = options || {};
  const init = { method: opts.method || 'GET', headers: {} };
  if (opts.rawBody !== undefined) {
    init.headers['Content-Type'] = 'application/json';
    init.body = opts.rawBody;
  } else if (opts.body !== undefined) {
    init.headers['Content-Type'] = 'application/json';
    init.body = JSON.stringify(opts.body);
  }
  const response = await fetch(path, init);
  const text = await response.text();
  let payload = {};
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch (err) {
      payload = { error: text.slice(0, 200) };
    }
  }
  if (!response.ok) throw new Error(payload.error || 'HTTP ' + response.status);
  return payload;
}

function showStatus(node, message, isError) {
  if (!node) return;
  node.hidden = false;
  node.className = 'status' + (isError ? ' status--error' : '');
  node.textContent = message;
}

function hideStatus(node) {
  if (node) node.hidden = true;
}

// ---------------------------------------------------------------- freshness

function formatAge(iso) {
  const parsed = Date.parse(iso || '');
  if (!Number.isFinite(parsed)) return '';
  const minutes = Math.max(0, Math.round((Date.now() - parsed) / 60000));
  if (minutes < 1) return t('age_just_now');
  if (minutes < 60) return t('age_minutes', { n: minutes });
  const hours = Math.round(minutes / 60);
  if (hours < 24) return t('age_hours', { n: hours });
  return t('age_days', { n: Math.round(hours / 24) });
}

// Shows where the payload came from ("cached N minutes ago" vs a live fetch)
// next to a one-click force refresh, plus the note of the last forced refresh.
function renderFreshness(payload, note, onForceRefresh) {
  const stamp = payload.cached_at || payload.fetched_at || '';
  const age = formatAge(stamp);
  const text = payload.cached
    ? t('cache_age', { age: age || stamp })
    : t('live_fetched') + ' ' + stamp + (age ? ' · ' + age : '');
  return el('div', { class: 'freshness' },
    el('span', { class: 'chip ' + (payload.cached ? 'chip--lemon' : 'chip--mint') }, text),
    el('button', {
      type: 'button',
      class: 'btn btn--small',
      onclick: onForceRefresh,
    }, t('force_refresh')),
    note ? el('span', { class: 'paper__meta' }, note) : null
  );
}

// ------------------------------------------------------------------ chrome

function applyTheme() {
  document.documentElement.setAttribute('data-theme', state.theme);
  try {
    window.localStorage.setItem('radar-theme', state.theme);
  } catch (err) {
    /* storage may be unavailable */
  }
}

function applyLang() {
  document.documentElement.setAttribute('lang', state.lang === 'zh' ? 'zh-CN' : 'en');
  for (const node of document.querySelectorAll('[data-i18n]')) {
    node.textContent = t(node.dataset.i18n);
  }
  try {
    window.localStorage.setItem('radar-lang', state.lang);
  } catch (err) {
    /* storage may be unavailable */
  }
  if (state.boot) {
    renderFilterOptions();
    renderFitPanel();
    renderPresetBar();
    renderSchools();
    renderCompareDrawer();
    renderExamples();
    renderArxivFeeds();
    renderFooter();
    if (state.profile) renderProfile(state.profile);
    if (state.arxiv) renderArxiv(state.arxiv);
    renderMine();
    if (!byId('help-modal').hidden) renderHelpBody();
  }
}

function activateTab(name) {
  for (const tab of document.querySelectorAll('.tab')) {
    const active = tab.dataset.tab === name;
    tab.setAttribute('aria-selected', active ? 'true' : 'false');
  }
  for (const panel of document.querySelectorAll('.panel')) {
    panel.classList.toggle('is-active', panel.id === 'panel-' + name);
  }
  if (name === 'arxiv' && !state.arxiv) loadArxiv(false);
}

// ----------------------------------------------------------------- schools

function renderFilterOptions() {
  const boot = state.boot;
  const fill = (id, items, allLabel) => {
    const select = byId(id);
    const current = select.value;
    clear(select);
    select.append(el('option', { value: '' }, allLabel));
    for (const item of items) {
      select.append(el('option', { value: item.id }, label(item)));
    }
    select.value = current;
  };
  fill('filter-track', boot.tracks, t('all_option'));
  fill('filter-degree', boot.degrees, t('all_option'));
  fill('filter-region', boot.regions, t('all_option'));
}

function presetById(presetId) {
  return ((state.boot && state.boot.quick_presets) || []).find((item) => item.id === presetId) || null;
}

function activePreset() {
  return state.preset ? presetById(state.preset) : null;
}

// A preset filter only reads labels that already live on a program: the degree,
// the track tags and the two coarse structural flags.
function presetMatches(program, filter) {
  if (!filter) return true;
  if (filter.degrees && !filter.degrees.includes(program.degree)) return false;
  if (filter.internship_friendly === true && !program.internship_friendly) return false;
  if (filter.research_oriented === true && !program.research_oriented) return false;
  if (filter.tracks_all && !filter.tracks_all.every((id) => (program.tracks || []).includes(id))) return false;
  return true;
}

function programMatches(school, program) {
  const f = state.filters;
  const preset = activePreset();
  if (preset && !presetMatches(program, preset.program_filter)) return false;
  if (f.track && !program.tracks.includes(f.track)) return false;
  if (f.degree && program.degree !== f.degree) return false;
  if (f.region && school.region !== f.region) return false;
  if (f.bookmarked && !state.programBookmarks.has(program.id)) return false;
  if (f.q) {
    const haystack = [
      school.name, school.name_zh, school.short, school.city, school.department,
      program.title, program.duration_label, program.note_en, program.note_zh,
      ...(school.notes_en || []), ...(school.notes_zh || []),
    ].join(' ').toLowerCase();
    if (!haystack.includes(f.q.toLowerCase())) return false;
  }
  return true;
}

function trackName(trackId) {
  const track = (state.boot.tracks || []).find((item) => item.id === trackId);
  return track ? label(track) : trackId;
}

function fitAxes() {
  return (state.boot && state.boot.fit && state.boot.fit.axes) || [];
}

function fitAxesFor(school) {
  const map = (state.boot && state.boot.fit && state.boot.fit.axes_by_school) || {};
  return map[school.id] || {};
}

function axisLabel(axis) {
  return state.lang === 'zh' ? axis.short_zh || axis.label_zh : axis.short_en || axis.label_en;
}

function axisHint(axis) {
  return state.lang === 'zh' ? axis.hint_zh || axis.hint_en : axis.hint_en || axis.hint_zh;
}

function fitWeight(axisId) {
  const input = byId('fit-' + axisId);
  const value = input ? Number(input.value) : 50;
  return Number.isFinite(value) ? value : 50;
}

// Fit score = Σ(weight × axis value) ÷ Σ(weight). The region slider is a
// direction: centred means "ignore region", and the further it moves the more
// weight the preferred side carries.
function fitScore(school) {
  const axes = fitAxes();
  const values = fitAxesFor(school);
  let weighted = 0;
  let total = 0;
  for (const axis of axes) {
    const raw = Number(values[axis.id] || 0);
    const slider = fitWeight(axis.id);
    if (axis.id === 'region') {
      const weight = Math.abs(slider - 50) / 50;
      if (weight === 0) continue;
      const prefersEurope = slider > 50;
      weighted += weight * ((raw >= 0.5) === prefersEurope ? 1 : 0);
      total += weight;
      continue;
    }
    const weight = slider / 100;
    weighted += weight * raw;
    total += weight;
  }
  return total > 0 ? Math.round((weighted / total) * 100) : 0;
}

function rankedSchools() {
  return state.boot.schools
    .map((school, index) => ({ school, index, score: fitScore(school) }))
    .sort((a, b) => b.score - a.score || a.index - b.index);
}

function toggleCompare(schoolId, checked) {
  if (checked) {
    if (state.compare.length >= 2 || state.compare.includes(schoolId)) return;
    state.compare = state.compare.concat(schoolId);
  } else {
    state.compare = state.compare.filter((id) => id !== schoolId);
  }
  renderSchools();
  renderCompare();
}

function renderFitRow(school) {
  const values = fitAxesFor(school);
  return el('div', { class: 'fit-row' },
    fitAxes().map((axis) => el('span', {
      class: 'chip chip--tiny',
      title: axisHint(axis),
    }, axisLabel(axis) + ' ' + Math.round(Number(values[axis.id] || 0) * 100)))
  );
}

function renderCompareToggle(school, disabled) {
  const selected = state.compare.includes(school.id);
  return el('label', { class: 'checkbox', for: 'compare-' + school.id },
    el('input', {
      type: 'checkbox',
      id: 'compare-' + school.id,
      checked: selected,
      disabled,
      onchange: (event) => toggleCompare(school.id, event.target.checked),
    }),
    el('span', null, t('fit_compare_add'))
  );
}

function renderSchools() {
  const host = byId('schools-list');
  clear(host);
  let programCount = 0;
  let schoolCount = 0;

  const ranked = rankedSchools();
  const compareFull = state.compare.length >= 2;

  ranked.forEach((entry, rank) => {
    const school = entry.school;
    const programs = school.programs.filter((program) => programMatches(school, program));
    if (!programs.length) return;
    schoolCount += 1;
    programCount += programs.length;

    const notes = state.lang === 'zh' ? school.notes_zh : school.notes_en;
    const links = el('div', { class: 'school__links' });
    const linkLabels = {
      department: t('link_department'),
      admissions: t('link_admissions'),
      lab: t('link_lab'),
      extra: t('link_extra'),
    };
    for (const [key, url] of Object.entries(school.links || {})) {
      links.append(link(url, linkLabels[key] || key, 'chip--mint'));
    }

    const card = el('article', { class: 'card card--lift' },
      el('div', { class: 'school__head' },
        el('div', null,
          el('h3', { class: 'school__name' }, school.name),
          el('div', { class: 'school__meta' },
            (state.lang === 'zh' ? school.name_zh : '') + ' · ' + school.city + ' · ' + school.department),
          renderFitRow(school)
        ),
        el('div', { class: 'school__badges' },
          el('span', { class: 'chip chip--cobalt' }, school.short),
          el('span', { class: 'chip chip--lemon' }, t('fit_rank', { n: rank + 1 })),
          el('span', { class: 'chip chip--mint' }, t('fit_score') + ' ' + entry.score)
        )
      ),
      notes && notes.length
        ? el('ul', { class: 'school__notes' }, notes.map((item) => el('li', null, item)))
        : null,
      links,
      renderCompareToggle(school, compareFull && !state.compare.includes(school.id)),
      programs.map((program) => renderProgram(program))
    );
    host.append(card);
  });

  if (!schoolCount) {
    host.append(el('div', { class: 'empty' }, t('no_programs_match')));
  }
  byId('schools-count').textContent = t('programs_shown', { n: programCount, s: schoolCount });

  const summary = byId('fit-summary');
  if (summary && ranked.length) {
    summary.textContent = t('fit_top', { name: ranked[0].school.short, score: ranked[0].score });
  }
}

function renderProgram(program) {
  const bookmarked = state.programBookmarks.has(program.id);
  const comparing = state.comparePrograms.includes(program.id);
  const meta = el('div', { class: 'program__meta' },
    el('span', { class: 'chip chip--lemon' }, program.degree),
    el('span', { class: 'chip' }, program.duration_label),
    program.research_oriented ? el('span', { class: 'chip chip--mint' }, t('research_oriented')) : null,
    program.internship_friendly ? el('span', { class: 'chip' }, t('internship_friendly')) : null,
    program.tracks.map((trackId) => el('span', { class: 'chip' }, trackName(trackId)))
  );

  return el('div', { class: 'program' },
    el('div', { class: 'row' },
      el('span', { class: 'program__title' }, program.title),
      link(program.url, t('open_link')),
      el('button', {
        type: 'button',
        class: 'btn btn--small ' + (bookmarked ? 'btn--lemon' : ''),
        onclick: () => toggleProgramBookmark(program.id, bookmarked),
      }, bookmarked ? t('bookmarked') : t('bookmark')),
      el('button', {
        type: 'button',
        class: 'btn btn--small ' + (comparing ? 'btn--mint' : ''),
        'aria-pressed': comparing ? 'true' : 'false',
        onclick: () => toggleCompareProgram(program.id),
      }, comparing ? t('drawer_added') : t('drawer_add'))
    ),
    note(program) ? el('p', { class: 'program__note' }, note(program)) : null,
    meta
  );
}

async function toggleProgramBookmark(programId, isBookmarked) {
  if (isStatic()) {
    if (isBookmarked) state.programBookmarks.delete(programId);
    else state.programBookmarks.add(programId);
    persistStaticBookmarks();
    toast(isBookmarked ? t('deleted') : t('added'));
    renderSchools();
    renderMine();
    return;
  }
  try {
    if (isBookmarked) {
      await api('/api/programs/bookmarks/' + encodeURIComponent(programId), { method: 'DELETE' });
      state.programBookmarks.delete(programId);
      toast(t('deleted'));
    } else {
      await api('/api/programs/bookmarks', { method: 'POST', body: { program_id: programId } });
      state.programBookmarks.add(programId);
      toast(t('added'));
    }
  } catch (err) {
    toast(String(err.message || err), true);
  }
  await loadBookmarks();
  renderSchools();
  renderMine();
}

// ------------------------------------------------------------ school fit

function updateFitValues() {
  for (const axis of fitAxes()) {
    const input = byId('fit-' + axis.id);
    const output = byId('fit-value-' + axis.id);
    if (input && output) output.textContent = input.value;
  }
}

function renderFitPanel() {
  for (const axis of fitAxes()) {
    const labelNode = byId('fit-label-' + axis.id);
    if (labelNode) {
      labelNode.textContent = state.lang === 'zh'
        ? axis.label_zh || axis.label_en
        : axis.label_en || axis.label_zh;
    }
    const hintNode = byId('fit-hint-' + axis.id);
    if (hintNode) hintNode.textContent = axisHint(axis);
  }
  updateFitValues();
  renderCompare();
}

function bindFitControls() {
  const toggle = byId('fit-toggle');
  const body = byId('fit-body');
  if (toggle && body) {
    toggle.addEventListener('click', () => {
      const willOpen = body.hidden;
      body.hidden = !willOpen;
      toggle.setAttribute('aria-expanded', willOpen ? 'true' : 'false');
    });
  }

  const onWeightChange = () => {
    updateFitValues();
    renderSchools();
    renderCompare();
  };

  for (const axis of fitAxes()) {
    const input = byId('fit-' + axis.id);
    if (input) input.addEventListener('input', onWeightChange);
  }

  const reset = byId('fit-reset');
  if (reset) {
    reset.addEventListener('click', () => {
      for (const axis of fitAxes()) {
        const input = byId('fit-' + axis.id);
        if (input) input.value = '50';
      }
      onWeightChange();
    });
  }
}

// ------------------------------------------------------------ quick presets

function captureWeights() {
  const values = {};
  for (const axis of fitAxes()) {
    const input = byId('fit-' + axis.id);
    values[axis.id] = input ? Number(input.value) : 50;
  }
  return values;
}

function applyWeights(values) {
  for (const axis of fitAxes()) {
    const input = byId('fit-' + axis.id);
    if (!input) continue;
    const value = values && values[axis.id] !== undefined ? values[axis.id] : 50;
    input.value = String(value);
  }
}

function selectPreset(presetId) {
  if (state.preset === presetId) {
    clearPreset();
    return;
  }
  if (!state.preset) state.presetWeights = captureWeights();
  state.preset = presetId;
  applyWeights(presetById(presetId) ? presetById(presetId).weights : null);
  updateFitValues();
  renderPresetBar();
  renderSchools();
  renderCompare();
}

function clearPreset() {
  if (!state.preset) return;
  state.preset = '';
  applyWeights(state.presetWeights);
  state.presetWeights = null;
  updateFitValues();
  renderPresetBar();
  renderSchools();
  renderCompare();
}

function renderPresetBar() {
  const host = byId('preset-items');
  if (!host || !state.boot) return;
  clear(host);
  for (const preset of state.boot.quick_presets || []) {
    const active = state.preset === preset.id;
    host.append(el('button', {
      type: 'button',
      class: 'chip chip--button' + (active ? ' chip--cobalt' : ''),
      'aria-pressed': active ? 'true' : 'false',
      onclick: () => selectPreset(preset.id),
    }, label(preset)));
  }
  const hint = byId('preset-hint');
  if (hint) hint.textContent = activePreset() ? hintText(activePreset()) : t('preset_hint_default');
}

// -------------------------------------------------- program comparison drawer

function toggleCompareProgram(programId) {
  if (state.comparePrograms.includes(programId)) {
    state.comparePrograms = state.comparePrograms.filter((id) => id !== programId);
  } else if (state.comparePrograms.length >= COMPARE_LIMIT) {
    toast(t('drawer_full'), true);
    return;
  } else {
    state.comparePrograms = state.comparePrograms.concat([programId]);
  }
  writeStore(COMPARE_STORE_KEY, state.comparePrograms);
  renderSchools();
  renderCompareDrawer();
}

function renderCompareDrawer() {
  const drawer = byId('compare-drawer');
  const body = byId('compare-body');
  if (!drawer || !body || !state.boot) return;
  const index = programIndex();
  const entries = state.comparePrograms.map((id) => index.get(id)).filter(Boolean);
  const toggle = byId('compare-toggle');
  if (!entries.length) {
    drawer.hidden = true;
    clear(body);
    return;
  }
  drawer.hidden = false;
  byId('compare-count').textContent = entries.length + ' / ' + COMPARE_LIMIT;
  if (toggle) toggle.textContent = body.hidden ? t('drawer_expand') : t('drawer_collapse');

  const head = el('tr', null,
    el('th', { scope: 'col' }, ''),
    entries.map((entry) => el('th', { scope: 'col' },
      el('div', { class: 'drawer__col-head' },
        el('span', null, entry.program.title),
        el('button', {
          type: 'button',
          class: 'btn btn--small btn--danger',
          onclick: () => toggleCompareProgram(entry.program.id),
        }, t('delete')))))
  );

  const rows = [
    [t('drawer_row_school'), (entry) => entry.school.short],
    [t('drawer_row_degree'), (entry) => entry.program.degree],
    [t('drawer_row_duration'), (entry) => entry.program.duration_label],
    [t('drawer_row_flags'), (entry) => [
      entry.program.research_oriented ? t('research_oriented') : '',
      entry.program.internship_friendly ? t('internship_friendly') : '',
    ].filter(Boolean).join(' · ') || '—'],
    [t('drawer_row_tracks'), (entry) => (entry.program.tracks || []).map(trackName).join(' · ')],
    [t('drawer_row_fit'), (entry) => t('fit_score') + ' ' + fitScore(entry.school)],
    [t('drawer_row_link'), (entry) => link(entry.program.url, t('open_link'))],
  ];

  clear(body);
  body.append(el('table', { class: 'compare-table' },
    el('thead', null, head),
    el('tbody', null, rows.map(([rowLabel, read]) => el('tr', null,
      el('th', { scope: 'row' }, rowLabel),
      entries.map((entry) => el('td', null, read(entry))))))
  ));
}

function bindCompareDrawer() {
  const toggle = byId('compare-toggle');
  const body = byId('compare-body');
  if (toggle && body) {
    toggle.addEventListener('click', () => {
      const willOpen = body.hidden;
      body.hidden = !willOpen;
      toggle.setAttribute('aria-expanded', willOpen ? 'true' : 'false');
      toggle.textContent = willOpen ? t('drawer_collapse') : t('drawer_expand');
    });
  }
  const clearButton = byId('compare-clear');
  if (clearButton) {
    clearButton.addEventListener('click', () => {
      state.comparePrograms = [];
      writeStore(COMPARE_STORE_KEY, state.comparePrograms);
      renderSchools();
      renderCompareDrawer();
    });
  }
}

// ------------------------------------------------------------- prep checklist

function itemText(item) {
  if (!item) return '';
  return state.lang === 'zh' ? item.text_zh || item.text_en : item.text_en || item.text_zh;
}

function prepItems() {
  const items = [];
  for (const phase of (state.boot && state.boot.prep_checklist) || []) {
    for (const item of phase.items || []) items.push(item);
  }
  return items;
}

function updatePrepProgress() {
  const node = byId('prep-progress');
  if (!node) return;
  const items = prepItems();
  node.textContent = t('prep_progress', {
    done: items.filter((item) => state.prep[item.id]).length,
    total: items.length,
  });
}

function setPrepItem(itemId, checked) {
  if (checked) state.prep[itemId] = true;
  else delete state.prep[itemId];
  writeStore(PREP_STORE_KEY, state.prep);
  updatePrepProgress();
}

function renderChecklist() {
  const host = byId('prep-checklist');
  if (!host || !state.boot) return;
  clear(host);
  for (const phase of state.boot.prep_checklist || []) {
    const list = el('ul', { class: 'checklist' });
    for (const item of phase.items || []) {
      const checked = Boolean(state.prep[item.id]);
      const row = el('li', { class: 'checklist__item' + (checked ? ' is-done' : '') });
      const box = el('input', {
        type: 'checkbox',
        id: 'prep-' + item.id,
        checked,
        onchange: (event) => {
          setPrepItem(item.id, event.target.checked);
          row.classList.toggle('is-done', event.target.checked);
        },
      });
      row.append(el('label', { class: 'checkbox', for: 'prep-' + item.id },
        box, el('span', null, itemText(item))));
      list.append(row);
    }
    host.append(el('section', { class: 'checklist__phase' },
      el('h4', { class: 'subhead' }, label(phase)),
      list));
  }
  updatePrepProgress();
}

function resetChecklist() {
  state.prep = {};
  writeStore(PREP_STORE_KEY, state.prep);
  renderChecklist();
}

function renderCompare() {
  const host = byId('fit-compare');
  if (!host || !state.boot) return;
  clear(host);
  const schools = state.compare
    .map((id) => state.boot.schools.find((school) => school.id === id))
    .filter(Boolean);

  host.append(el('h4', { class: 'subhead' }, t('fit_compare_title')));
  if (schools.length < 2) {
    host.append(el('p', { class: 'paper__meta' },
      t('fit_compare_need', { n: schools.length }) + ' · ' + t('fit_compare_hint')));
    return;
  }
  host.append(el('div', { class: 'fit__compare-grid' },
    renderRadarSvg(schools),
    renderCompareTable(schools)
  ));
}

function renderCompareTable(schools) {
  const axes = fitAxes();
  const head = el('tr', null,
    el('th', { scope: 'col' }, ''),
    schools.map((school) => el('th', { scope: 'col' }, school.short))
  );
  const rows = axes.map((axis) => el('tr', null,
    el('th', { scope: 'row' }, axisLabel(axis)),
    schools.map((school) => el('td', null,
      String(Math.round(Number(fitAxesFor(school)[axis.id] || 0) * 100))))
  ));
  return el('div', { class: 'fit-table-wrap' },
    el('table', { class: 'fit-table' }, el('thead', null, head), el('tbody', null, rows)),
    el('p', { class: 'paper__meta' },
      schools.map((school) => school.short + ' · ' + t('fit_score') + ' ' + fitScore(school)).join('  |  '))
  );
}

function renderRadarSvg(schools) {
  const axes = fitAxes();
  const size = 440;
  const cx = size / 2;
  const cy = size / 2 - 4;
  const radius = 128;
  const fmt = (value) => value.toFixed(1);

  const polar = (index, scale) => {
    const angle = -Math.PI / 2 + (index * 2 * Math.PI) / axes.length;
    return {
      x: cx + Math.cos(angle) * radius * scale,
      y: cy + Math.sin(angle) * radius * scale,
      cos: Math.cos(angle),
    };
  };
  const clamped = (value) => Math.max(0, Math.min(1, Number(value) || 0));

  const svg = svgEl('svg', {
    class: 'radar',
    viewBox: '0 0 ' + size + ' ' + size,
    role: 'img',
    'aria-label': t('fit_compare_title'),
  });

  for (const level of [0.25, 0.5, 0.75, 1]) {
    svg.append(svgEl('polygon', {
      class: 'radar__ring',
      points: axes.map((axis, index) => {
        const p = polar(index, level);
        return fmt(p.x) + ',' + fmt(p.y);
      }).join(' '),
    }));
  }

  axes.forEach((axis, index) => {
    const tip = polar(index, 1);
    svg.append(svgEl('line', {
      class: 'radar__axis', x1: fmt(cx), y1: fmt(cy), x2: fmt(tip.x), y2: fmt(tip.y),
    }));
    const labelPoint = polar(index, 1.22);
    svg.append(svgEl('text', {
      class: 'radar__label',
      x: fmt(labelPoint.x),
      y: fmt(labelPoint.y + 4),
      'text-anchor': labelPoint.cos > 0.25 ? 'start' : (labelPoint.cos < -0.25 ? 'end' : 'middle'),
      text: axisLabel(axis),
    }));
  });

  schools.forEach((school, position) => {
    const suffix = position === 0 ? 'a' : 'b';
    const values = axes.map((axis) => clamped(fitAxesFor(school)[axis.id]));
    svg.append(svgEl('polygon', {
      class: 'radar__poly radar__poly--' + suffix,
      points: values.map((value, index) => {
        const p = polar(index, value);
        return fmt(p.x) + ',' + fmt(p.y);
      }).join(' '),
    }));
    values.forEach((value, index) => {
      const p = polar(index, value);
      svg.append(svgEl('circle', {
        class: 'radar__dot radar__dot--' + suffix,
        cx: fmt(p.x), cy: fmt(p.y), r: 4,
      }, svgEl('title', {
        text: school.short + ' · ' + axisLabel(axes[index]) + ' ' + Math.round(value * 100),
      })));
    });
  });

  return svg;
}

// ----------------------------------------------------------------- faculty

const EXAMPLE_LIMIT = 18;

function renderExamples() {
  const host = byId('faculty-examples');
  clear(host);
  host.append(el('span', { class: 'chip chip--lemon' }, t('examples')));

  const seen = new Set();
  const unique = [];
  for (const scholar of state.boot.example_scholars) {
    if (seen.has(scholar.name)) continue;
    seen.add(scholar.name);
    unique.push(scholar);
  }
  const visible = state.showAllExamples ? unique : unique.slice(0, EXAMPLE_LIMIT);

  for (const scholar of visible) {
    host.append(el('button', {
      type: 'button',
      class: 'chip chip--button',
      onclick: () => {
        byId('faculty-name').value = scholar.name;
        byId('faculty-institution').value = scholar.institution || '';
        runFacultySearch(false);
      },
    }, scholar.name));
  }

  if (unique.length > EXAMPLE_LIMIT) {
    host.append(el('button', {
      type: 'button',
      class: 'chip chip--button chip--cobalt',
      onclick: () => {
        state.showAllExamples = !state.showAllExamples;
        renderExamples();
      },
    }, state.showAllExamples
      ? t('examples_less')
      : t('examples_more', { n: unique.length - EXAMPLE_LIMIT })));
  }
}

// In the public read-only build there is no backend to query, so the lookup
// degrades to the self-verification links built from the typed name instead of
// failing with an error.
function staticVerifyLinks(name, institution) {
  const links = [];
  for (const template of (state.boot && state.boot.verify_link_templates) || []) {
    let url = template.url || '';
    if (url.includes('{name}')) {
      const query = institution ? name + ' ' + institution : name;
      url = url.replace('{name}', encodeURIComponent(query)).replace('{institution}', '');
    }
    const href = safeUrl(url);
    if (!href) continue;
    links.push({ label_en: template.label_en, label_zh: template.label_zh, url: href });
  }
  return links;
}

function renderStaticVerify(name, institution) {
  const host = clear(byId('faculty-verify'));
  if (!name) return;
  host.append(el('h4', { class: 'subhead' }, t('static_verify_title')));
  host.append(el('div', { class: 'row' }, staticVerifyLinks(name, institution).map((item) =>
    link(item.url, state.lang === 'zh' ? item.label_zh : item.label_en, 'chip--mint')
  )));
}

async function loadProfile(url, trailMode, force) {
  if (isStatic()) {
    byId('faculty-result').replaceChildren();
    showLiveOnly(byId('faculty-status'));
    return;
  }
  const status = byId('faculty-status');
  showStatus(status, force ? t('forcing_refresh') : t('loading'), false);
  byId('faculty-result').replaceChildren();
  try {
    const profile = await api(url);
    hideStatus(status);
    state.profile = profile;
    state.profileNote = force
      ? (profile.cached ? t('refresh_still_cached') : t('refresh_done_live', { t: profile.fetched_at || '' }))
      : '';
    applyTrail(profile, trailMode);
    renderProfile(profile);
  } catch (err) {
    state.profile = null;
    state.profileNote = '';
    showStatus(status, t('search_failed') + String(err.message || err), true);
  }
}

function nameSearchUrl(name, institution, force) {
  const params = new URLSearchParams({ name, refresh: force ? '1' : '0' });
  if (institution) params.set('institution', institution);
  return '/api/faculty?' + params.toString();
}

async function runFacultySearch(force) {
  const name = byId('faculty-name').value.trim();
  const institution = byId('faculty-institution').value.trim();
  if (!name) {
    showStatus(byId('faculty-status'), t('faculty_name_label'), true);
    return;
  }
  if (isStatic()) {
    byId('faculty-result').replaceChildren();
    showStatus(byId('faculty-status'), liveOnlyHint(), false);
    renderStaticVerify(name, institution);
    return;
  }
  await loadProfile(nameSearchUrl(name, institution, force), 'reset', force);
}

async function refreshProfileById(authorId, name, institution) {
  if (name) byId('faculty-name').value = name;
  if (institution !== undefined) byId('faculty-institution').value = institution || '';
  await loadProfile('/api/faculty?author_id=' + encodeURIComponent(authorId), 'reset', false);
}

// One-click force refresh of whatever is on screen, keeping the exploration
// trail intact.
function forceRefreshProfile() {
  const author = (state.profile && state.profile.author) || {};
  if (author.id) {
    loadProfile('/api/faculty?author_id=' + encodeURIComponent(author.id) + '&refresh=1', 'keep', true);
    return;
  }
  const name = byId('faculty-name').value.trim();
  if (!name) {
    showStatus(byId('faculty-status'), t('faculty_name_label'), true);
    return;
  }
  loadProfile(nameSearchUrl(name, byId('faculty-institution').value.trim(), true), 'keep', true);
}

// ---------------------------------------------------------- exploration trail

function trailEntry(author) {
  return {
    id: (author && author.id) || '',
    name: (author && author.display_name) || '',
    institution: (author && author.institution) || '',
  };
}

function applyTrail(profile, mode) {
  const entry = trailEntry((profile && profile.author) || {});
  if (mode === 'push') {
    const last = state.trail[state.trail.length - 1];
    if (!last || last.id !== entry.id) state.trail = state.trail.concat([entry]);
    return;
  }
  if (mode === 'keep') {
    if (!state.trail.length) state.trail = [entry];
    return;
  }
  state.trail = [entry];
}

function jumpToTrail(index) {
  const entry = state.trail[index];
  if (!entry) return;
  state.trail = state.trail.slice(0, index + 1);
  byId('faculty-name').value = entry.name;
  byId('faculty-institution').value = entry.institution || '';
  if (entry.id) {
    loadProfile('/api/faculty?author_id=' + encodeURIComponent(entry.id), 'keep', false);
    return;
  }
  loadProfile(nameSearchUrl(entry.name, entry.institution, false), 'keep', false);
}

function renderTrail() {
  if (state.trail.length < 2) return null;
  const items = [];
  state.trail.forEach((entry, index) => {
    if (index) items.push(el('span', { class: 'trail__sep', 'aria-hidden': 'true' }, '→'));
    const name = entry.name || t('institution_unknown');
    items.push(index === state.trail.length - 1
      ? el('span', { class: 'chip chip--cobalt', 'aria-current': 'true' }, name)
      : el('button', {
          type: 'button',
          class: 'chip chip--button',
          title: t('trail_hint'),
          onclick: () => jumpToTrail(index),
        }, name));
  });
  return el('nav', { class: 'trail', 'aria-label': t('trail_title') },
    el('span', { class: 'trail__label' }, t('trail_title')),
    el('div', { class: 'trail__items' }, items)
  );
}

// One click on a co-author node opens that co-author's own live OpenAlex
// profile, so a lab or a school of thought can be walked node by node.
function openCoauthor(coauthor) {
  if (!coauthor) return;
  const name = coauthor.display_name || '';
  if (coauthor.id) {
    toast(t('constellation_jump') + ' ' + name);
    byId('faculty-name').value = name;
    byId('faculty-institution').value = coauthor.institution || '';
    loadProfile('/api/faculty?author_id=' + encodeURIComponent(coauthor.id), 'push', false);
    return;
  }
  if (!name) return;
  byId('faculty-name').value = name;
  byId('faculty-institution').value = coauthor.institution || '';
  toast(t('constellation_jump') + ' ' + name);
  loadProfile(nameSearchUrl(name, coauthor.institution || '', false), 'push', false);
}

function targetForAuthor(authorId) {
  return state.targets.find((item) => item.author_id === authorId) || null;
}

function renderProfile(profile) {
  const host = clear(byId('faculty-result'));
  const author = profile.author || {};
  const target = targetForAuthor(author.id);

  const head = el('div', { class: 'profile__head' },
    el('div', null,
      el('h3', { class: 'profile__name' }, author.display_name || ''),
      el('div', { class: 'profile__inst' },
        author.institution || t('institution_unknown'),
        author.institutions && author.institutions.length > 1
          ? ' · ' + author.institutions.slice(1).map((i) => i.name).join(' · ')
          : null
      ),
      renderFreshness(profile, state.profileNote, forceRefreshProfile)
    ),
    el('div', { class: 'row' },
      author.openalex_url ? link(author.openalex_url, 'OpenAlex', 'chip--cobalt') : null,
      author.orcid ? link(author.orcid, 'ORCID') : null,
      target
        ? el('span', { class: 'chip chip--mint' }, t('in_targets'))
        : el('button', {
            type: 'button',
            class: 'btn btn--primary btn--small',
            onclick: () => addTarget(profile),
          }, t('add_target'))
    )
  );

  const metrics = el('div', { class: 'metrics' },
    metric(t('metric_works'), author.works_count),
    metric(t('metric_citations'), author.cited_by_count),
    metric(t('metric_h'), author.h_index),
    metric(t('metric_i10'), author.i10_index)
  );

  const topics = author.topics && author.topics.length
    ? el('div', null,
        el('h4', { class: 'subhead' }, t('topics')),
        el('div', { class: 'row' }, author.topics.map((topic) => el('span', { class: 'chip' }, topic.name)))
      )
    : null;

  const yearly = renderSparkline(author.counts_by_year || []);

  const candidates = profile.candidates && profile.candidates.length > 1
    ? el('div', null,
        el('h4', { class: 'subhead' }, t('candidates')),
        el('div', { class: 'row' }, profile.candidates.map((candidate) =>
          el('button', {
            type: 'button',
            class: 'chip chip--button' + (candidate.id === author.id ? ' chip--cobalt' : ''),
            onclick: () => refreshProfileById(candidate.id, candidate.display_name, candidate.institution),
          },
          candidate.display_name + ' · ' +
          (candidate.institutions && candidate.institutions.length
            ? candidate.institutions.join(' / ')
            : t('institution_unknown')) +
          ' · h ' + candidate.h_index)
        ))
      )
    : null;

  const verify = el('div', null,
    el('h4', { class: 'subhead' }, t('verify_links')),
    el('div', { class: 'row' }, (profile.verify_links || []).map((item) =>
      link(item.url, state.lang === 'zh' ? item.label_zh : item.label_en, 'chip--mint')
    ))
  );

  const topCited = renderWorks(profile.top_cited || [], target);
  const latest = renderWorks(profile.latest || [], target);

  const coauthorList = profile.coauthors || [];
  const coauthors = el('div', null,
    el('h4', { class: 'subhead' }, t('coauthors')),
    coauthorList.length
      ? el('div', null,
          renderTrail(),
          renderConstellation(profile),
          el('p', { class: 'paper__meta' }, t('constellation_caption')),
          el('div', { class: 'row' }, coauthorList.map((coauthor) =>
            el('button', {
              type: 'button',
              class: 'chip chip--button',
              onclick: () => openCoauthor(coauthor),
            },
            coauthor.display_name +
            (coauthor.institution ? ' · ' + coauthor.institution : '') +
            ' · ' + coauthor.shared_works + ' ' + t('shared_works'))
          ))
        )
      : el('div', { class: 'empty' }, t('no_coauthors'))
  );

  host.append(el('article', { class: 'card' },
    head,
    metrics,
    topics,
    yearly,
    candidates,
    el('h4', { class: 'subhead' }, t('top_cited')),
    topCited,
    el('h4', { class: 'subhead' }, t('latest')),
    latest,
    coauthors,
    verify
  ));
}

function layoutConstellation(nodes, box) {
  const count = nodes.length;
  const placed = nodes.map((node, index) => {
    const angle = -Math.PI / 2 + (index * 2 * Math.PI) / Math.max(count, 1);
    const ax = box.cx + Math.cos(angle) * box.rx;
    const ay = box.cy + Math.sin(angle) * box.ry;
    return { node, x: ax, y: ay, ax, ay };
  });

  // Deterministic relaxation: pull every node back to its radial anchor while
  // pushing overlapping pairs apart, so labels never collide.
  for (let step = 0; step < 80; step += 1) {
    for (const item of placed) {
      item.x += (item.ax - item.x) * 0.08;
      item.y += (item.ay - item.y) * 0.08;
    }
    for (let i = 0; i < placed.length; i += 1) {
      for (let j = i + 1; j < placed.length; j += 1) {
        const a = placed[i];
        const b = placed[j];
        const dx = b.x - a.x;
        const dy = b.y - a.y;
        const distance = Math.hypot(dx, dy) || 0.001;
        const minimum = a.node.r + b.node.r + 26;
        if (distance >= minimum) continue;
        const push = (minimum - distance) / 2;
        const ux = dx / distance;
        const uy = dy / distance;
        a.x -= ux * push;
        a.y -= uy * push;
        b.x += ux * push;
        b.y += uy * push;
      }
    }
    for (const item of placed) {
      item.x = Math.min(box.maxX - item.node.r, Math.max(box.minX + item.node.r, item.x));
      item.y = Math.min(box.maxY - item.node.r, Math.max(box.minY + item.node.r, item.y));
    }
  }
  return placed;
}

function renderConstellation(profile) {
  const author = profile.author || {};
  const coauthors = profile.coauthors || [];
  if (!coauthors.length) return null;

  const box = {
    width: 720, height: 430, cx: 360, cy: 196, rx: 252, ry: 118,
    minX: 18, maxX: 702, minY: 18, maxY: 372,
  };
  const maxShared = Math.max(...coauthors.map((item) => Number(item.shared_works) || 0), 1);
  const nodes = coauthors.map((coauthor) => {
    const ratio = (Number(coauthor.shared_works) || 0) / maxShared;
    return { coauthor, ratio, r: 12 + 20 * ratio };
  });
  const placed = layoutConstellation(nodes, box);
  const fmt = (value) => value.toFixed(1);

  const svg = svgEl('svg', {
    class: 'constellation',
    viewBox: '0 0 ' + box.width + ' ' + box.height,
    role: 'group',
    'aria-label': t('constellation_title'),
  });
  svg.append(svgEl('title', { text: t('constellation_title') }));

  const tip = el('div', { class: 'constellation__tip', hidden: true });
  const linkEls = [];

  const setActive = (index, item) => {
    svg.classList.add('has-active');
    linkEls.forEach((node, other) => node.classList.toggle('is-active', other === index));
    const coauthor = item.node.coauthor;
    tip.textContent = coauthor.display_name +
      (coauthor.institution ? ' · ' + coauthor.institution : '') +
      ' · ' + (Number(coauthor.shared_works) || 0) + ' ' + t('shared_works');
    tip.style.left = ((item.x / box.width) * 100).toFixed(2) + '%';
    tip.style.top = ((item.y / box.height) * 100).toFixed(2) + '%';
    tip.hidden = false;
  };
  const clearActive = () => {
    svg.classList.remove('has-active');
    for (const node of linkEls) node.classList.remove('is-active');
    tip.hidden = true;
  };

  const links = svgEl('g', { class: 'constellation__links' });
  for (const item of placed) {
    const line = svgEl('line', {
      class: 'constellation__link',
      x1: fmt(box.cx), y1: fmt(box.cy),
      x2: fmt(item.x), y2: fmt(item.y),
      'stroke-width': (1.5 + 5 * item.node.ratio).toFixed(2),
    });
    linkEls.push(line);
    links.append(line);
  }
  svg.append(links);

  svg.append(svgEl('g', { class: 'constellation__center' },
    svgEl('circle', {
      class: 'constellation__circle constellation__circle--center',
      cx: fmt(box.cx), cy: fmt(box.cy), r: 34,
    }),
    svgEl('text', {
      class: 'constellation__initial',
      x: fmt(box.cx), y: fmt(box.cy + 6),
      'text-anchor': 'middle',
      text: initials(author.display_name),
    }),
    svgEl('title', { text: author.display_name || '' })
  ));

  const nodeLayer = svgEl('g', { class: 'constellation__nodes' });
  placed.forEach((item, index) => {
    const coauthor = item.node.coauthor;
    const sameInstitution = Boolean(coauthor.institution) && coauthor.institution === author.institution;
    const shared = Number(coauthor.shared_works) || 0;
    nodeLayer.append(svgEl('g', {
      class: 'constellation__node' + (sameInstitution ? ' constellation__node--same' : ''),
      role: 'button',
      tabindex: '0',
      'data-author-id': coauthor.id || '',
      'aria-label': coauthor.display_name + ' · ' + shared + ' ' + t('shared_works'),
      onclick: () => openCoauthor(coauthor),
      onkeydown: (event) => {
        if (event.key !== 'Enter' && event.key !== ' ') return;
        event.preventDefault();
        openCoauthor(coauthor);
      },
      onmouseenter: () => setActive(index, item),
      onmouseleave: clearActive,
      onfocus: () => setActive(index, item),
      onblur: clearActive,
    },
      svgEl('circle', {
        class: 'constellation__circle',
        cx: fmt(item.x), cy: fmt(item.y), r: item.node.r.toFixed(1),
      }),
      svgEl('text', {
        class: 'constellation__count',
        x: fmt(item.x), y: fmt(item.y + 4),
        'text-anchor': 'middle',
        text: String(shared),
      }),
      svgEl('text', {
        class: 'constellation__label',
        x: fmt(item.x), y: fmt(item.y + item.node.r + 14),
        'text-anchor': 'middle',
        text: shortText(coauthor.display_name, 18),
      }),
      svgEl('title', {
        text: coauthor.display_name +
          (coauthor.institution ? ' · ' + coauthor.institution : '') +
          (sameInstitution ? ' · ' + t('constellation_same') : '') +
          ' · ' + shared + ' ' + t('shared_works'),
      })
    ));
  });
  svg.append(nodeLayer);

  return el('div', { class: 'constellation__stage' }, svg, tip);
}

function metric(labelText, value) {
  return el('div', { class: 'metric' },
    el('div', { class: 'metric__value' }, String(value === undefined || value === null ? 0 : value)),
    el('div', { class: 'metric__label' }, labelText)
  );
}

function renderSparkline(rows) {
  if (!rows.length) return null;
  const max = Math.max(...rows.map((row) => row.cited_by_count), 1);
  const bars = el('div', { class: 'spark' });
  for (const row of rows) {
    const bar = el('div', { class: 'spark__bar', title: row.year + ': ' + row.cited_by_count });
    bar.style.height = Math.max(4, Math.round((row.cited_by_count / max) * 100)) + '%';
    bars.append(bar);
  }
  const first = rows[0].year;
  const last = rows[rows.length - 1].year;
  return el('div', null,
    el('h4', { class: 'subhead' }, t('yearly')),
    bars,
    el('div', { class: 'spark__label' }, first + ' – ' + last)
  );
}

function renderWorks(works, target) {
  if (!works.length) return el('div', { class: 'empty' }, t('no_papers'));
  return el('div', { class: 'stack' }, works.map((work) => {
    const meta = [(work.authors || []).slice(0, 4).join(', '), work.year, work.venue]
      .filter(Boolean).join(' · ');
    const actions = el('div', { class: 'paper__actions' },
      work.url ? link(work.url, t('open_link')) : null,
      work.pdf_url ? link(work.pdf_url, 'PDF') : null,
      work.doi ? link(work.doi, 'DOI') : null,
      el('button', {
        type: 'button',
        class: 'btn btn--small btn--mint',
        onclick: () => addReading(work, 'openalex'),
      }, t('add_reading')),
      target ? el('button', {
        type: 'button',
        class: 'btn btn--small',
        onclick: (event) => openNoteEditor(event.currentTarget, target, work),
      }, t('write_note')) : null
    );
    return el('div', { class: 'paper' },
      el('div', { class: 'paper__title' }, work.title),
      el('div', { class: 'paper__meta' }, meta + ' · ' + work.cited_by_count + ' cites'),
      actions
    );
  }));
}

function openNoteEditor(button, target, work) {
  const host = button.parentElement;
  if (host.querySelector('.inline-note')) return;
  const textarea = el('textarea', { placeholder: t('note_placeholder') });
  const editor = el('div', { class: 'inline-note' },
    textarea,
    el('div', { class: 'row' },
      el('button', {
        type: 'button',
        class: 'btn btn--small btn--primary',
        onclick: async () => {
          try {
            await api('/api/targets/' + target.id + '/papers', {
              method: 'POST',
              body: {
                paper_key: work.key || work.url || work.title,
                paper_title: work.title,
                paper_url: work.url,
                note: textarea.value,
              },
            });
            toast(t('saved'));
            editor.remove();
            await loadTargets();
            renderMine();
          } catch (err) {
            toast(String(err.message || err), true);
          }
        },
      }, t('save_note')),
      el('button', {
        type: 'button',
        class: 'btn btn--small btn--ghost',
        onclick: () => editor.remove(),
      }, t('cancel'))
    )
  );
  host.append(editor);
  textarea.focus();
}

async function addTarget(profile) {
  const author = profile.author || {};
  try {
    await api('/api/targets', {
      method: 'POST',
      body: {
        author: {
          id: author.id,
          display_name: author.display_name,
          institution: author.institution,
          openalex_url: author.openalex_url,
          works_count: author.works_count,
          cited_by_count: author.cited_by_count,
          h_index: author.h_index,
          fetched_at: profile.fetched_at,
        },
        priority: 'A',
        status: 'not_contacted',
      },
    });
    toast(t('added'));
    await loadTargets();
    renderProfile(profile);
    renderMine();
  } catch (err) {
    toast(String(err.message || err), true);
  }
}

// ------------------------------------------------------------------- arxiv

function renderArxivFeeds() {
  const select = byId('arxiv-feed');
  const current = select.value;
  clear(select);
  for (const feed of state.boot.arxiv_feeds) {
    select.append(el('option', { value: feed.id }, label(feed)));
  }
  if (current) select.value = current;
}

async function loadArxiv(force) {
  if (isStatic()) {
    state.arxiv = null;
    state.arxivNote = '';
    clear(byId('arxiv-list'));
    showLiveOnly(byId('arxiv-status'));
    return;
  }
  const feedId = byId('arxiv-feed').value || state.boot.arxiv_feeds[0].id;
  const status = byId('arxiv-status');
  showStatus(status, force ? t('forcing_refresh') : t('loading'), false);
  try {
    const payload = await api('/api/arxiv?feed=' + encodeURIComponent(feedId) + '&refresh=' + (force ? '1' : '0'));
    hideStatus(status);
    state.arxiv = payload;
    state.arxivNote = force
      ? (payload.cached ? t('refresh_still_cached') : t('refresh_done_live', { t: payload.fetched_at || '' }))
      : '';
    renderArxiv(payload);
  } catch (err) {
    state.arxiv = null;
    state.arxivNote = '';
    clear(byId('arxiv-list'));
    showStatus(status, t('search_failed') + String(err.message || err), true);
  }
}

function renderArxiv(payload) {
  const host = clear(byId('arxiv-list'));
  host.append(renderFreshness(payload, state.arxivNote, () => loadArxiv(true)));
  const papers = payload.papers || [];
  if (!papers.length) {
    host.append(el('div', { class: 'empty' }, t('no_arxiv')));
    return;
  }
  host.append(el('div', { class: 'paper__meta' }, 'query: ' + payload.query));
  for (const paper of papers) {
    const abstract = el('p', { class: 'paper__meta', hidden: true }, paper.summary || '');
    const toggle = el('button', {
      type: 'button',
      class: 'btn btn--small btn--ghost',
      onclick: () => {
        abstract.hidden = !abstract.hidden;
        toggle.textContent = abstract.hidden ? t('arxiv_show_abstract') : t('arxiv_hide_abstract');
      },
    }, t('arxiv_show_abstract'));

    host.append(el('article', { class: 'card' },
      el('div', { class: 'paper__title' }, paper.title),
      el('div', { class: 'paper__meta' },
        (paper.authors || []).slice(0, 6).join(', ') + ' · ' + t('arxiv_published') + ' ' + paper.published),
      el('div', { class: 'program__meta' },
        (paper.categories || []).slice(0, 6).map((category) => el('span', { class: 'chip' }, category))
      ),
      abstract,
      el('div', { class: 'paper__actions' },
        link(paper.url, t('open_link')),
        paper.pdf_url ? link(paper.pdf_url, 'PDF') : null,
        toggle,
        el('button', {
          type: 'button',
          class: 'btn btn--small btn--mint',
          onclick: () => addReading(paper, 'arxiv'),
        }, t('add_reading'))
      )
    ));
  }
}

async function addReading(paper, source) {
  try {
    await api('/api/reading', {
      method: 'POST',
      body: {
        paper: {
          key: paper.key,
          title: paper.title,
          authors: paper.authors || [],
          year: paper.year || paper.published || '',
          venue: paper.venue || (paper.categories || []).join(', '),
          url: paper.url,
          source,
        },
      },
    });
    toast(t('added'));
    await loadReading();
    renderMine();
  } catch (err) {
    toast(String(err.message || err), true);
  }
}

// ------------------------------------------------------- outreach skeleton

const MAX_DRAFT_PAPERS = 3;

function targetPaperTitles(target) {
  return (((target && target.paper_notes) || [])
    .map((item) => (item.paper_title || '').trim())
    .filter(Boolean));
}

function advisorSalutation(name) {
  const parts = String(name || '').trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return '[ADVISOR_NAME_HERE]';
  return 'Professor ' + parts[parts.length - 1];
}

// Only real, locally saved facts go in: the advisor name, the institution and
// the paper titles the user actually collected. Every personal claim stays a
// bracketed placeholder for the user to fill in honestly.
function buildOutreachDraft(target) {
  const name = ((target && target.display_name) || '').trim() || '[ADVISOR_NAME_HERE]';
  const institution = ((target && target.institution) || '').trim() || '[ADVISOR_INSTITUTION_HERE]';
  const papers = targetPaperTitles(target).slice(0, MAX_DRAFT_PAPERS);
  const lines = [
    'Subject: Prospective graduate applicant — [YOUR_RESEARCH_TOPIC_HERE]',
    '',
    'Dear ' + advisorSalutation(name) + ',',
    '',
    'I am [YOUR_NAME_HERE], currently [YOUR_CURRENT_STATUS_HERE] at [YOUR_UNIVERSITY_HERE]. I am writing to ask whether you expect to take on new graduate students in [ENTRY_TERM_HERE].',
    '',
  ];
  if (papers.length) {
    lines.push('I have been reading your work at ' + institution + ', in particular:');
    for (const title of papers) lines.push('  - "' + title + '"');
    lines.push('');
    lines.push('What I took away from these papers: [YOUR_SPECIFIC_TAKEAWAY_HERE]');
  } else {
    lines.push('I have been reading your work at ' + institution + ': [PAPER_TITLE_YOU_ACTUALLY_READ_HERE]');
    lines.push('What I took away from it: [YOUR_SPECIFIC_TAKEAWAY_HERE]');
  }
  lines.push('');
  lines.push('My background: [YOUR_BACKGROUND_HERE]');
  lines.push('My research experience: [YOUR_RESEARCH_EXPERIENCE_HERE]');
  lines.push('My publications or projects: [YOUR_PUBLICATIONS_HERE]');
  lines.push('Why your group specifically: [WHY_THIS_GROUP_HERE]');
  lines.push('');
  lines.push('I have attached my CV and transcript. Please let me know if anything else would be useful.');
  lines.push('');
  lines.push('Thank you for your time.');
  lines.push('');
  lines.push('Best regards,');
  lines.push('[YOUR_NAME_HERE]');
  lines.push('[YOUR_EMAIL_HERE]');
  return lines.join('\n');
}

function buildReadingOutline(target) {
  const papers = targetPaperTitles(target).slice(0, MAX_DRAFT_PAPERS);
  if (!papers.length) return t('draft_no_papers');
  const lines = [];
  papers.forEach((title, index) => {
    lines.push((index + 1) + '. "' + title + '"');
    lines.push('   - Problem it targets: [WHAT_PROBLEM_HERE]');
    lines.push('   - Core idea and method: [HOW_IT_WORKS_HERE]');
    lines.push('   - Evidence and evaluation: [WHAT_THEY_MEASURED_HERE]');
    lines.push('   - Limits and open questions: [LIMITS_HERE]');
    lines.push('   - How it connects to my interests: [MY_CONNECTION_HERE]');
    lines.push('   - A question I could ask the advisor: [MY_QUESTION_HERE]');
    lines.push('');
  });
  lines.push('Every bracketed item is a placeholder: fill it in from the paper itself.');
  return lines.join('\n');
}

function openDraftModal(target, trigger) {
  state.draftTrigger = trigger || null;
  byId('draft-modal-title').textContent =
    t('draft_title') + ' · ' + (((target && target.display_name) || '').trim() || t('institution_unknown'));
  const email = byId('draft-email');
  email.value = buildOutreachDraft(target);
  byId('draft-outline').value = buildReadingOutline(target);
  byId('draft-modal').hidden = false;
  email.focus();
  email.setSelectionRange(0, 0);
  email.scrollTop = 0;
}

function closeDraftModal() {
  const modal = byId('draft-modal');
  if (!modal || modal.hidden) return false;
  modal.hidden = true;
  const trigger = state.draftTrigger;
  state.draftTrigger = null;
  if (trigger && typeof trigger.focus === 'function') trigger.focus();
  return true;
}

async function copyText(text) {
  if (navigator.clipboard && navigator.clipboard.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch (err) {
      /* fall through to the selection-based path */
    }
  }
  const helper = el('textarea', { value: text, 'aria-hidden': 'true' });
  helper.style.position = 'fixed';
  helper.style.top = '-1000px';
  helper.style.opacity = '0';
  document.body.append(helper);
  helper.select();
  let copied = false;
  try {
    copied = document.execCommand('copy');
  } catch (err) {
    copied = false;
  }
  helper.remove();
  return copied;
}

async function copyDraft(fieldId) {
  const field = byId(fieldId);
  if (!field) return;
  const copied = await copyText(field.value);
  toast(copied ? t('draft_copied') : t('draft_copy_failed'), !copied);
}

// ---------------------------------------------------------- help & feedback

const EMAIL_PATTERN = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/;

// safeUrl() only accepts http(s), so a mailto href is set here after the
// address itself has been validated.
function mailLink(address, text) {
  if (!EMAIL_PATTERN.test(address)) return el('span', { class: 'chip' }, text);
  const node = el('a', {
    class: 'chip chip--button chip--mint',
    target: '_blank',
    rel: 'noopener noreferrer',
  }, text);
  node.setAttribute('href', 'mailto:' + address);
  return node;
}

function renderHelpContact(item) {
  const text = state.lang === 'zh' ? item.label_zh || item.label_en : item.label_en || item.label_zh;
  const url = String(item.url || '');
  const row = el('li', { class: 'help__contact' },
    el('span', { class: 'help__contact-label' }, text));

  if (url.startsWith('mailto:')) {
    const address = url.slice('mailto:'.length);
    if (!EMAIL_PATTERN.test(address)) return row;
    row.append(
      mailLink(address, address),
      el('button', {
        type: 'button',
        class: 'btn btn--small btn--mint',
        onclick: async () => {
          const copied = await copyText(address);
          toast(copied ? t('draft_copied') : t('draft_copy_failed'), !copied);
        },
      }, t('help_copy_email'))
    );
    return row;
  }

  if (safeUrl(url)) row.append(link(url, url));
  return row;
}

function renderHelpBody() {
  const host = clear(byId('help-body'));
  host.append(
    el('h4', { class: 'subhead' }, t('help_quickstart_title')),
    el('ol', { class: 'help__steps' },
      ['help_step_fit', 'help_step_live', 'help_step_constellation', 'help_step_notes']
        .map((key) => el('li', null, t(key)))),
    el('h4', { class: 'subhead' }, t('help_oss_title')),
    el('p', { class: 'help__text' }, t('help_oss_body')),
    el('h4', { class: 'subhead' }, t('help_feedback_title')),
    el('ul', { class: 'help__contacts' },
      ((state.boot && state.boot.feedback) || []).map(renderHelpContact))
  );
}

function openHelpModal(trigger) {
  state.helpTrigger = trigger || null;
  renderHelpBody();
  byId('help-modal').hidden = false;
  byId('help-close').focus();
}

function closeHelpModal() {
  const modal = byId('help-modal');
  if (!modal || modal.hidden) return false;
  modal.hidden = true;
  const trigger = state.helpTrigger;
  state.helpTrigger = null;
  if (trigger && typeof trigger.focus === 'function') trigger.focus();
  return true;
}

// -------------------------------------------------------------------- mine

function persistStaticBookmarks() {
  const ids = Array.from(state.programBookmarks);
  writeStore(BOOKMARK_STORE_KEY, ids);
  state.bookmarks = ids.map((programId) => ({ program_id: programId, note: '' }));
}

async function loadTargets() {
  if (isStatic()) {
    state.targets = [];
    return;
  }
  const payload = await api('/api/targets');
  state.targets = payload.targets || [];
}

async function loadReading() {
  if (isStatic()) {
    state.reading = [];
    return;
  }
  const payload = await api('/api/reading');
  state.reading = payload.reading || [];
}

async function loadBookmarks() {
  if (isStatic()) {
    const stored = readStore(BOOKMARK_STORE_KEY, []);
    state.programBookmarks = new Set(Array.isArray(stored) ? stored.filter((id) => typeof id === 'string') : []);
    persistStaticBookmarks();
    return;
  }
  const payload = await api('/api/programs/bookmarks');
  state.bookmarks = payload.bookmarks || [];
  state.programBookmarks = new Set(state.bookmarks.map((item) => item.program_id));
}

function programIndex() {
  const index = new Map();
  for (const school of state.boot.schools) {
    for (const program of school.programs) {
      index.set(program.id, { school, program });
    }
  }
  return index;
}

function renderMine() {
  if (!state.boot) return;
  const staticNote = byId('mine-static-note');
  if (staticNote) staticNote.hidden = !isStatic();
  byId('mine-stats').textContent = t('stats_line', {
    t: state.targets.length,
    r: state.reading.length,
    p: state.bookmarks.length,
  });
  renderChecklist();
  renderTargets();
  renderReadingList();
  renderProgramBookmarks();
}

function renderTargets() {
  const host = clear(byId('mine-targets'));
  if (!state.targets.length) {
    host.append(el('div', { class: 'empty' }, t('no_targets')));
    return;
  }
  for (const target of state.targets) {
    const prioritySelect = el('select', { id: 'priority-' + target.id },
      state.boot.priorities.map((priority) =>
        el('option', { value: priority, selected: priority === target.priority }, priority)));
    const statusSelect = el('select', { id: 'status-' + target.id },
      state.boot.statuses.map((status) =>
        el('option', { value: status.id, selected: status.id === target.status }, label(status))));
    const reviewNote = el('textarea', { id: 'note-' + target.id, placeholder: t('note_placeholder') });
    reviewNote.value = target.review_note || '';
    const reviewSource = el('input', { id: 'source-' + target.id, type: 'url', placeholder: 'https://' });
    reviewSource.value = target.review_source_url || '';

    const notesHost = el('div', null,
      (target.paper_notes || []).length
        ? target.paper_notes.map((paperNote) => el('div', { class: 'note-item' },
            el('div', { class: 'paper__title' }, paperNote.paper_title || paperNote.paper_key),
            paperNote.paper_url ? link(paperNote.paper_url, t('open_link')) : null,
            el('div', { class: 'paper__meta' }, paperNote.note || ''),
            el('button', {
              type: 'button',
              class: 'btn btn--small btn--danger',
              onclick: async () => {
                try {
                  await api('/api/paper-notes/' + paperNote.id, { method: 'DELETE' });
                  toast(t('deleted'));
                  await loadTargets();
                  renderMine();
                } catch (err) {
                  toast(String(err.message || err), true);
                }
              },
            }, t('delete'))
          ))
        : el('div', { class: 'paper__meta' }, t('no_paper_notes'))
    );

    const paperTitle = el('input', { type: 'text', placeholder: t('paper_title') });
    const paperUrl = el('input', { type: 'url', placeholder: t('paper_url') });
    const paperNote = el('textarea', { placeholder: t('note_placeholder') });

    host.append(el('article', { class: 'card' },
      el('div', { class: 'target__head' },
        el('div', null,
          el('h4', { class: 'profile__name' }, target.display_name),
          el('div', { class: 'profile__inst' }, target.institution || t('institution_unknown')),
          el('div', { class: 'paper__meta' },
            t('metrics_line', { t: target.metrics_fetched_at || '-' }) + ' · ' +
            'works ' + target.works_count + ' · cites ' + target.cited_by_count + ' · h ' + target.h_index)
        ),
        el('div', { class: 'row' },
          target.profile_url ? link(target.profile_url, 'OpenAlex', 'chip--cobalt') : null,
          el('button', {
            type: 'button',
            class: 'btn btn--small btn--lemon',
            onclick: (event) => openDraftModal(target, event.currentTarget),
          }, t('draft_open')),
          el('button', {
            type: 'button',
            class: 'btn btn--small btn--danger',
            onclick: async () => {
              if (!window.confirm(t('confirm_delete'))) return;
              try {
                await api('/api/targets/' + target.id, { method: 'DELETE' });
                toast(t('deleted'));
                await loadTargets();
                renderMine();
                if (state.profile) renderProfile(state.profile);
              } catch (err) {
                toast(String(err.message || err), true);
              }
            },
          }, t('delete'))
        )
      ),
      el('div', { class: 'filters' },
        el('div', { class: 'field' },
          el('label', { for: 'priority-' + target.id }, t('priority')), prioritySelect),
        el('div', { class: 'field' },
          el('label', { for: 'status-' + target.id }, t('status')), statusSelect),
        el('div', { class: 'field' },
          el('label', { for: 'source-' + target.id }, t('review_source')), reviewSource)
      ),
      el('div', { class: 'field' },
        el('label', { for: 'note-' + target.id }, t('review_note')), reviewNote),
      el('div', { class: 'row' },
        el('button', {
          type: 'button',
          class: 'btn btn--primary btn--small',
          onclick: async () => {
            try {
              await api('/api/targets/' + target.id, {
                method: 'PATCH',
                body: {
                  priority: prioritySelect.value,
                  status: statusSelect.value,
                  review_note: reviewNote.value,
                  review_source_url: reviewSource.value,
                },
              });
              toast(t('saved'));
              await loadTargets();
              renderMine();
            } catch (err) {
              toast(String(err.message || err), true);
            }
          },
        }, t('save'))
      ),
      el('h4', { class: 'subhead' }, t('paper_notes')),
      notesHost,
      el('div', { class: 'inline-note' },
        paperTitle,
        paperUrl,
        paperNote,
        el('button', {
          type: 'button',
          class: 'btn btn--small btn--mint',
          onclick: async () => {
            try {
              await api('/api/targets/' + target.id + '/papers', {
                method: 'POST',
                body: {
                  paper_key: paperUrl.value.trim() || paperTitle.value.trim(),
                  paper_title: paperTitle.value,
                  paper_url: paperUrl.value,
                  note: paperNote.value,
                },
              });
              toast(t('saved'));
              await loadTargets();
              renderMine();
            } catch (err) {
              toast(String(err.message || err), true);
            }
          },
        }, t('add_paper_note'))
      )
    ));
  }
}

function renderReadingList() {
  const host = clear(byId('mine-reading'));
  if (!state.reading.length) {
    host.append(el('div', { class: 'empty' }, t('no_reading')));
    return;
  }
  for (const item of state.reading) {
    const noteInput = el('input', { type: 'text', placeholder: t('note_placeholder') });
    noteInput.value = item.note || '';
    host.append(el('article', { class: 'card' },
      el('div', { class: 'paper__title' }, item.title),
      el('div', { class: 'paper__meta' },
        [item.authors, item.year, item.venue].filter(Boolean).join(' · ')),
      el('div', { class: 'paper__actions' },
        item.url ? link(item.url, t('open_link')) : null,
        el('span', { class: 'chip' }, item.source)
      ),
      el('div', { class: 'row' },
        noteInput,
        el('button', {
          type: 'button',
          class: 'btn btn--small btn--primary',
          onclick: async () => {
            try {
              await api('/api/reading/' + item.id, { method: 'PATCH', body: { note: noteInput.value } });
              toast(t('saved'));
              await loadReading();
              renderMine();
            } catch (err) {
              toast(String(err.message || err), true);
            }
          },
        }, t('save')),
        el('button', {
          type: 'button',
          class: 'btn btn--small btn--danger',
          onclick: async () => {
            try {
              await api('/api/reading/' + item.id, { method: 'DELETE' });
              toast(t('deleted'));
              await loadReading();
              renderMine();
            } catch (err) {
              toast(String(err.message || err), true);
            }
          },
        }, t('delete'))
      )
    ));
  }
}

function renderProgramBookmarks() {
  const host = clear(byId('mine-programs'));
  if (!state.bookmarks.length) {
    host.append(el('div', { class: 'empty' }, t('no_program_bookmarks')));
    return;
  }
  const index = programIndex();
  for (const bookmark of state.bookmarks) {
    const entry = index.get(bookmark.program_id);
    if (!entry) continue;
    const { school, program } = entry;
    host.append(el('article', { class: 'card' },
      el('div', { class: 'paper__title' }, school.name + ' — ' + program.title),
      el('div', { class: 'paper__meta' }, program.degree + ' · ' + program.duration_label),
      note(program) ? el('p', { class: 'program__note' }, note(program)) : null,
      el('div', { class: 'paper__actions' },
        link(program.url, t('open_link')),
        el('button', {
          type: 'button',
          class: 'btn btn--small btn--danger',
          onclick: () => toggleProgramBookmark(program.id, true),
        }, t('delete'))
      )
    ));
  }
}

// The file is posted verbatim so the server stays the single validator: a
// malformed or hostile backup is rejected there, never parsed here.
async function restoreBackupFromFile(input) {
  const file = input.files && input.files[0];
  input.value = '';
  if (!file) return;
  if (isStatic()) {
    showLiveOnly(null);
    return;
  }
  try {
    const result = await api('/api/backup/restore', { method: 'POST', rawBody: await file.text() });
    await Promise.all([loadTargets(), loadReading(), loadBookmarks()]);
    renderSchools();
    renderMine();
    if (state.profile) renderProfile(state.profile);
    const counts = result.restored || {};
    toast(t('restore_done', {
      t: counts.targets || 0,
      n: counts.paper_notes || 0,
      r: counts.reading || 0,
      p: counts.program_bookmarks || 0,
    }));
  } catch (err) {
    toast(t('restore_failed') + String(err.message || err), true);
  }
}

function renderFooter() {
  const host = clear(byId('footer-sources'));
  for (const source of state.boot.data_sources) {
    const text = state.lang === 'zh' ? source.note_zh : source.note_en;
    const item = el('li', null, source.name + ' — ' + text);
    if (source.url) item.append(' ', link(source.url, source.url));
    host.append(item);
  }
}

// -------------------------------------------------------------------- init

function isTypingTarget(node) {
  if (!node) return false;
  const tag = node.tagName;
  return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || node.isContentEditable === true;
}

function activePanelName() {
  const panel = document.querySelector('.panel.is-active');
  return panel ? panel.id.replace('panel-', '') : 'schools';
}

function focusSearch() {
  const node = byId(activePanelName() === 'faculty' ? 'faculty-name' : 'filter-search');
  if (!node) return false;
  node.focus();
  if (typeof node.select === 'function') node.select();
  return true;
}

function hasActiveFilters() {
  const f = state.filters;
  return Boolean(f.track || f.degree || f.region || f.q || f.bookmarked || state.preset);
}

function clearSchoolFilters() {
  state.filters = { track: '', degree: '', region: '', q: '', bookmarked: false };
  byId('filter-track').value = '';
  byId('filter-degree').value = '';
  byId('filter-region').value = '';
  byId('filter-search').value = '';
  byId('filter-bookmarked').checked = false;
  clearPreset();
  renderSchools();
}

function onGlobalKeydown(event) {
  if (event.key === 'Escape') {
    if (closeHelpModal() || closeDraftModal()) {
      event.preventDefault();
      return;
    }
    if (hasActiveFilters()) {
      clearSchoolFilters();
      event.preventDefault();
    }
    return;
  }
  if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey && !isTypingTarget(event.target)) {
    if (focusSearch()) event.preventDefault();
  }
}

// Live backend first; on a pure static host (GitHub Pages) the same UI falls
// back to the exported public snapshot instead of failing.
async function loadBootstrap() {
  try {
    return { boot: await api('/api/bootstrap'), mode: 'live' };
  } catch (err) {
    const response = await fetch('./data/snapshot.json');
    if (!response.ok) throw new Error('HTTP ' + response.status);
    return { boot: await response.json(), mode: 'static' };
  }
}

function applyMode() {
  const banner = byId('mode-banner');
  if (banner) banner.hidden = !isStatic();
}

async function init() {
  try {
    const savedTheme = window.localStorage.getItem('radar-theme');
    if (savedTheme === 'dark' || savedTheme === 'light') state.theme = savedTheme;
    const savedLang = window.localStorage.getItem('radar-lang');
    if (savedLang === 'zh' || savedLang === 'en') state.lang = savedLang;
  } catch (err) {
    /* ignore storage errors */
  }
  applyTheme();

  byId('theme-toggle').addEventListener('click', () => {
    state.theme = state.theme === 'light' ? 'dark' : 'light';
    applyTheme();
  });
  byId('lang-toggle').addEventListener('click', () => {
    state.lang = state.lang === 'zh' ? 'en' : 'zh';
    applyLang();
  });
  for (const tab of document.querySelectorAll('.tab')) {
    tab.addEventListener('click', () => activateTab(tab.dataset.tab));
  }

  byId('faculty-search-btn').addEventListener('click', () => runFacultySearch(false));
  byId('faculty-refresh-btn').addEventListener('click', () => runFacultySearch(true));
  byId('faculty-name').addEventListener('keydown', (event) => {
    if (event.key === 'Enter') runFacultySearch(false);
  });
  byId('faculty-draft-btn').addEventListener('click', (event) => {
    openDraftModal({
      display_name: byId('faculty-name').value.trim(),
      institution: byId('faculty-institution').value.trim(),
      paper_notes: [],
    }, event.currentTarget);
  });
  byId('arxiv-refresh-btn').addEventListener('click', () => loadArxiv(true));
  byId('arxiv-feed').addEventListener('change', () => loadArxiv(false));
  byId('mine-refresh-btn').addEventListener('click', async () => {
    await Promise.all([loadTargets(), loadReading(), loadBookmarks()]);
    renderMine();
    renderSchools();
  });
  byId('mine-export-btn').addEventListener('click', () => {
    if (isStatic()) {
      showLiveOnly(null);
      return;
    }
    window.location.href = '/api/export.md';
  });
  byId('mine-backup-btn').addEventListener('click', () => {
    if (isStatic()) {
      showLiveOnly(null);
      return;
    }
    window.location.href = '/api/backup.json';
  });
  byId('mine-restore-btn').addEventListener('click', () => byId('backup-file').click());
  byId('backup-file').addEventListener('change', (event) => restoreBackupFromFile(event.target));
  byId('export-link').addEventListener('click', (event) => {
    if (!isStatic()) return;
    event.preventDefault();
    showLiveOnly(null);
  });
  byId('prep-reset').addEventListener('click', resetChecklist);
  bindCompareDrawer();

  const bindFilter = (id, key, isCheckbox) => {
    byId(id).addEventListener('input', (event) => {
      state.filters[key] = isCheckbox ? event.target.checked : event.target.value;
      renderSchools();
    });
  };
  bindFilter('filter-track', 'track', false);
  bindFilter('filter-degree', 'degree', false);
  bindFilter('filter-region', 'region', false);
  bindFilter('filter-search', 'q', false);
  bindFilter('filter-bookmarked', 'bookmarked', true);
  byId('filter-reset').addEventListener('click', clearSchoolFilters);

  document.addEventListener('keydown', onGlobalKeydown);
  byId('draft-close').addEventListener('click', closeDraftModal);
  byId('draft-copy-email').addEventListener('click', () => copyDraft('draft-email'));
  byId('draft-copy-outline').addEventListener('click', () => copyDraft('draft-outline'));
  byId('draft-modal').addEventListener('click', (event) => {
    if (event.target === byId('draft-modal')) closeDraftModal();
  });

  byId('help-open').addEventListener('click', (event) => openHelpModal(event.currentTarget));
  byId('help-close').addEventListener('click', closeHelpModal);
  byId('help-modal').addEventListener('click', (event) => {
    if (event.target === byId('help-modal')) closeHelpModal();
  });

  try {
    const loaded = await loadBootstrap();
    state.boot = loaded.boot;
    state.mode = loaded.mode;
  } catch (err) {
    showStatus(byId('faculty-status'), String(err.message || err), true);
    return;
  }
  const storedCompare = readStore(COMPARE_STORE_KEY, []);
  state.comparePrograms = Array.isArray(storedCompare)
    ? storedCompare.filter((id) => typeof id === 'string')
    : [];
  const storedPrep = readStore(PREP_STORE_KEY, {});
  state.prep = storedPrep && typeof storedPrep === 'object' && !Array.isArray(storedPrep) ? storedPrep : {};

  byId('app-title').textContent = state.boot.app.name;
  byId('app-subtitle').textContent = state.lang === 'zh' ? state.boot.app.name_zh : state.boot.app.name;

  applyMode();
  applyLang();
  bindFitControls();
  await Promise.all([loadTargets(), loadReading(), loadBookmarks()]);
  renderSchools();
  renderMine();
}

document.addEventListener('DOMContentLoaded', init);
