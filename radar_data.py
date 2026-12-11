"""Curated, verifiable static data for Grad & PhD Radar.

Red line: this module contains ONLY public entry points (official department /
admissions URLs), structural facts about programs, and the names of real,
publicly known scholars used as *search entry points*.

It contains NO citation counts, NO h-index values, NO advisor reviews and NO
admission statistics.  Every academic metric shown in the UI is fetched live
from OpenAlex; every paper comes from arXiv or OpenAlex.
"""

from __future__ import annotations

APP_NAME = "Grad & PhD Radar"
APP_NAME_ZH = "美研与读博导师/项目情报站"
APP_VERSION = "1.0.0"

# --------------------------------------------------------------------------
# Directions (tracks)
# --------------------------------------------------------------------------

TRACKS = [
    {
        "id": "ai-ml",
        "name_en": "AI / Machine Learning",
        "name_zh": "AI / 机器学习",
        "blurb_en": "Foundation models, representation learning, optimization, evaluation.",
        "blurb_zh": "基础模型、表征学习、优化与评测。",
        "csrankings_areas": [
            "Artificial Intelligence",
            "Machine Learning",
            "Natural Language Processing",
            "Computer Vision",
        ],
    },
    {
        "id": "ml-systems",
        "name_en": "ML Systems & Infra",
        "name_zh": "ML 系统与基础设施",
        "blurb_en": "Training/inference systems, compilers, accelerators, distributed infra.",
        "blurb_zh": "训练/推理系统、编译器、加速器与分布式基础设施。",
        "csrankings_areas": [
            "Operating Systems",
            "Computer Architecture",
            "Networking",
            "Databases",
        ],
    },
    {
        "id": "agents-se",
        "name_en": "Multi-Agent & Software Engineering",
        "name_zh": "多智能体与软件工程",
        "blurb_en": "Agent orchestration, code generation, program analysis, developer tools.",
        "blurb_zh": "智能体编排、代码生成、程序分析与开发者工具。",
        "csrankings_areas": [
            "Software Engineering",
            "Programming Languages",
            "Artificial Intelligence",
        ],
    },
    {
        "id": "ai4science",
        "name_en": "AI for Science",
        "name_zh": "AI for Science",
        "blurb_en": "Biology, chemistry, materials, climate and scientific discovery with ML.",
        "blurb_zh": "用机器学习推进生物、化学、材料、气候与科学发现。",
        "csrankings_areas": [
            "Computational Biology",
            "Machine Learning",
            "Artificial Intelligence",
        ],
    },
    {
        "id": "quant-cse",
        "name_en": "Quant / Computational Science & Engineering",
        "name_zh": "量化 / 计算科学与工程",
        "blurb_en": "Numerical methods, scientific computing, optimization, simulation at scale.",
        "blurb_zh": "数值方法、科学计算、大规模优化与仿真。",
        "csrankings_areas": [
            "Theory",
            "Computational Biology",
            "Computer Architecture",
        ],
    },
]

TRACK_IDS = [t["id"] for t in TRACKS]

REGIONS = [
    {"id": "us-west", "name_en": "US West", "name_zh": "美国西部"},
    {"id": "us-east", "name_en": "US East", "name_zh": "美国东部"},
    {"id": "us-midwest", "name_en": "US Midwest", "name_zh": "美国中西部"},
    {"id": "europe", "name_en": "Europe", "name_zh": "欧洲"},
]

DEGREES = [
    {"id": "MS", "name_en": "Master's (MS / SM)", "name_zh": "硕士（MS / SM）"},
    {"id": "PhD", "name_en": "PhD", "name_zh": "博士（PhD）"},
    {"id": "MEng", "name_en": "MEng", "name_zh": "工程硕士（MEng）"},
]

PRIORITIES = ["S", "A", "B"]

STATUSES = [
    {"id": "not_contacted", "name_en": "Not contacted", "name_zh": "未联系"},
    {"id": "read_papers", "name_en": "Papers read", "name_zh": "已读论文"},
    {"id": "emailed", "name_en": "Email sent", "name_zh": "已发邮件"},
    {"id": "interviewed", "name_en": "Interviewed", "name_zh": "已面试"},
]

STATUS_IDS = [s["id"] for s in STATUSES]

# --------------------------------------------------------------------------
# Schools & programs
# --------------------------------------------------------------------------
# `research_oriented` / `internship_friendly` are coarse, editorial labels based
# on publicly documented program structure.  They are NOT official verdicts and
# must always be read together with the linked official page.

SCHOOLS = [
    {
        "id": "stanford",
        "name": "Stanford University",
        "name_zh": "斯坦福大学",
        "short": "Stanford",
        "city": "Stanford, CA",
        "country": "US",
        "region": "us-west",
        "department": "Department of Computer Science",
        "links": {
            "department": "https://www.cs.stanford.edu/",
            "admissions": "https://www.cs.stanford.edu/admissions",
            "lab": "https://ai.stanford.edu/",
            "extra": "https://hai.stanford.edu/",
        },
        "notes_en": [
            "CS is a single department covering AI, systems, theory and HCI.",
            "Stanford AI Lab (SAIL) and HAI are the main AI hubs.",
        ],
        "notes_zh": [
            "计算机系为单一系所，覆盖 AI、系统、理论与 HCI。",
            "Stanford AI Lab（SAIL）与 HAI 是主要 AI 阵地。",
        ],
        "programs": [
            {
                "id": "stanford-ms-cs",
                "title": "MS in Computer Science",
                "degree": "MS",
                "duration_label": "2-year MS",
                "length_years": 2,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://www.cs.stanford.edu/admissions/masters-admissions",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Specializations are chosen via program sheets; MS can be research-heavy.",
                "note_zh": "通过 program sheet 选择专精方向，可走偏研究路线。",
            },
            {
                "id": "stanford-phd-cs",
                "title": "PhD in Computer Science",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://www.cs.stanford.edu/admissions/phd-admissions",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Fully funded research doctorate; first-year rotation program exists.",
                "note_zh": "全额资助研究型博士，设有第一年轮转项目。",
            },
        ],
    },
    {
        "id": "cmu",
        "name": "Carnegie Mellon University",
        "name_zh": "卡内基梅隆大学",
        "short": "CMU",
        "city": "Pittsburgh, PA",
        "country": "US",
        "region": "us-east",
        "department": "School of Computer Science (SCS)",
        "links": {
            "department": "https://www.cs.cmu.edu/",
            "admissions": "https://www.cs.cmu.edu/education/graduate-admissions",
            "lab": "https://www.cs.cmu.edu/",
            "extra": "https://www.cs.cmu.edu/education/masters/index",
        },
        "notes_en": [
            "Special case: CMU admits by department/program (CSD, MLD, LTI, RI, HCII, INI ...), not by one CS department.",
            "Program length and requirements differ per unit; check the specific program page.",
        ],
        "notes_zh": [
            "特例：CMU 按系/项目招生（CSD、MLD、LTI、RI、HCII、INI 等），不是单一 CS 系。",
            "各项目学制与要求不同，请以具体项目页为准。",
        ],
        "programs": [
            {
                "id": "cmu-ms-scs",
                "title": "SCS Master's Programs",
                "degree": "MS",
                "duration_label": "1.5–2 year MS (varies by program)",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://www.cs.cmu.edu/education/masters/index",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Program-specific: e.g. CS (CSD), ML (MLD), Robotics (RI), LTI, HCII, INI.",
                "note_zh": "按项目区分：如 CSD 的 CS、MLD 的 ML、RI 的 Robotics、LTI、HCII、INI 等。",
            },
            {
                "id": "cmu-phd-scs",
                "title": "SCS Doctoral Programs",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://www.cs.cmu.edu/education/phd/index",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Admitted through the specific department; advisor fit matters early.",
                "note_zh": "由具体系所招生，导师匹配在早期就很关键。",
            },
        ],
    },
    {
        "id": "mit",
        "name": "Massachusetts Institute of Technology",
        "name_zh": "麻省理工学院",
        "short": "MIT",
        "city": "Cambridge, MA",
        "country": "US",
        "region": "us-east",
        "department": "EECS (Electrical Engineering & Computer Science)",
        "links": {
            "department": "https://www.eecs.mit.edu/",
            "admissions": "https://www.eecs.mit.edu/academics/graduate-programs/admission-process/",
            "lab": "https://www.csail.mit.edu/",
            "extra": "https://www.eecs.mit.edu/academics/graduate-programs/",
        },
        "notes_en": [
            "Graduate degrees are SM (master's) and PhD; there is no coursework-only CS master's.",
            "CSAIL is the main CS research lab.",
        ],
        "notes_zh": [
            "研究生学位为 SM（硕士）与 PhD，没有纯授课型 CS 硕士。",
            "CSAIL 是主要计算机研究实验室。",
        ],
        "programs": [
            {
                "id": "mit-sm-eecs",
                "title": "SM in EECS",
                "degree": "MS",
                "duration_label": "SM (research master's)",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://www.eecs.mit.edu/academics/graduate-programs/",
                "research_oriented": True,
                "internship_friendly": False,
                "note_en": "Awarded degree is SM, not MS; strongly research-oriented.",
                "note_zh": "授予学位为 SM 而非 MS，研究导向很强。",
            },
            {
                "id": "mit-phd-eecs",
                "title": "PhD in EECS",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://www.eecs.mit.edu/academics/graduate-programs/degree-programs/",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Admission is by area; advisor matching is central.",
                "note_zh": "按方向招生，导师匹配是核心。",
            },
        ],
    },
    {
        "id": "berkeley",
        "name": "University of California, Berkeley",
        "name_zh": "加州大学伯克利分校",
        "short": "UC Berkeley",
        "city": "Berkeley, CA",
        "country": "US",
        "region": "us-west",
        "department": "EECS",
        "links": {
            "department": "https://eecs.berkeley.edu/",
            "admissions": "https://eecs.berkeley.edu/academics/graduate/research-programs/admissions/",
            "lab": "https://bair.berkeley.edu/",
            "extra": "https://eecs.berkeley.edu/academics/graduate/research-programs/admissions/",
        },
        "notes_en": [
            "CS is housed in EECS; graduate research programs are M.S. and Ph.D.",
            "BAIR is the main AI research hub.",
        ],
        "notes_zh": [
            "CS 隶属 EECS，研究生研究型项目为 M.S. 与 Ph.D.。",
            "BAIR 是主要 AI 研究机构。",
        ],
        "programs": [
            {
                "id": "berkeley-ms-eecs",
                "title": "M.S. in EECS (research program)",
                "degree": "MS",
                "duration_label": "MS (research preparation)",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://eecs.berkeley.edu/academics/graduate/research-programs/admissions/",
                "research_oriented": True,
                "internship_friendly": False,
                "note_en": "Officially described as preparation for a PhD; not a terminal professional MS.",
                "note_zh": "官方定位为读博准备，非职业导向的终端硕士。",
            },
            {
                "id": "berkeley-phd-eecs",
                "title": "Ph.D. in EECS",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://eecs.berkeley.edu/academics/graduate/research-programs/admissions/",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Applications list potential faculty advisors.",
                "note_zh": "申请时需填写意向导师。",
            },
        ],
    },
    {
        "id": "harvard",
        "name": "Harvard University",
        "name_zh": "哈佛大学",
        "short": "Harvard",
        "city": "Cambridge, MA",
        "country": "US",
        "region": "us-east",
        "department": "John A. Paulson School of Engineering and Applied Sciences (SEAS)",
        "links": {
            "department": "https://seas.harvard.edu/computer-science",
            "admissions": "https://seas.harvard.edu/computer-science/graduate-programs/how-apply",
            "lab": "https://seas.harvard.edu/computer-science",
            "extra": "https://seas.harvard.edu/masters-data-science",
        },
        "notes_en": [
            "CS PhD is administered by SEAS; separate master's programs exist in Data Science and CSE.",
        ],
        "notes_zh": [
            "CS 博士由 SEAS 管理；另有 Data Science 与 CSE 硕士项目。",
        ],
        "programs": [
            {
                "id": "harvard-phd-cs",
                "title": "PhD in Computer Science",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://seas.harvard.edu/computer-science/graduate-program",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Research doctorate with SEAS faculty.",
                "note_zh": "由 SEAS 导师指导的研究型博士。",
            },
            {
                "id": "harvard-ms-ds",
                "title": "Master's in Data Science",
                "degree": "MS",
                "duration_label": "Master's (Data Science)",
                "length_years": None,
                "tracks": ["ai-ml", "quant-cse"],
                "url": "https://seas.harvard.edu/masters-data-science",
                "research_oriented": False,
                "internship_friendly": True,
                "note_en": "Separate from the CS PhD track; check SEAS master's pages.",
                "note_zh": "独立于 CS 博士项目，请查看 SEAS 硕士页面。",
            },
            {
                "id": "harvard-ms-cse",
                "title": "Master's in Computational Science and Engineering",
                "degree": "MS",
                "duration_label": "Master's (CSE)",
                "length_years": None,
                "tracks": ["quant-cse", "ai4science"],
                "url": "https://seas.harvard.edu/masters-computational-science-and-engineering",
                "research_oriented": False,
                "internship_friendly": True,
                "note_en": "Computational science focus; strong fit for AI4Science / Quant.",
                "note_zh": "计算科学方向，适合 AI4Science / 量化路线。",
            },
        ],
    },
    {
        "id": "princeton",
        "name": "Princeton University",
        "name_zh": "普林斯顿大学",
        "short": "Princeton",
        "city": "Princeton, NJ",
        "country": "US",
        "region": "us-east",
        "department": "Department of Computer Science",
        "links": {
            "department": "https://www.cs.princeton.edu/",
            "admissions": "https://www.cs.princeton.edu/grad/admissions_requirements",
            "lab": "https://pli.princeton.edu/",
            "extra": "https://www.cs.princeton.edu/grad/graduate-program",
        },
        "notes_en": [
            "The graduate program is PhD-centred; confirm on the official page whether a standalone master's is open to external applicants.",
        ],
        "notes_zh": [
            "研究生项目以博士为主；是否面向校外申请者开设独立硕士，请以官网为准。",
        ],
        "programs": [
            {
                "id": "princeton-phd-cs",
                "title": "PhD in Computer Science",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://www.cs.princeton.edu/grad/graduate-program",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Admissions requirements are listed on the graduate admissions page.",
                "note_zh": "招生要求见研究生招生页面。",
            },
        ],
    },
    {
        "id": "cornell",
        "name": "Cornell University",
        "name_zh": "康奈尔大学",
        "short": "Cornell",
        "city": "Ithaca, NY",
        "country": "US",
        "region": "us-east",
        "department": "Department of Computer Science (Bowers CIS) + Cornell Tech",
        "links": {
            "department": "https://www.cs.cornell.edu/",
            "admissions": "https://gradschool.cornell.edu/admissions/",
            "lab": "https://tech.cornell.edu/",
            "extra": "https://www.cs.cornell.edu/phd-computer-science",
        },
        "notes_en": [
            "Cornell separates the 2-year MS in CS (Ithaca) from the 1-year MEng in CS.",
            "Cornell Tech (NYC) runs its own MEng programs and PhD studies.",
        ],
        "notes_zh": [
            "Cornell 区分 2 年制 MS（Ithaca 校区）与 1 年制 MEng。",
            "Cornell Tech（纽约）另有 MEng 项目与博士项目。",
        ],
        "programs": [
            {
                "id": "cornell-ms-cs",
                "title": "MS in Computer Science (Ithaca)",
                "degree": "MS",
                "duration_label": "2-year MS",
                "length_years": 2,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://www.cs.cornell.edu/master-science-computer-science",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Research-oriented 2-year master's; distinct from the 1-year MEng.",
                "note_zh": "研究型 2 年硕士，与 1 年制 MEng 不同。",
            },
            {
                "id": "cornell-meng-cs",
                "title": "MEng in Computer Science (Ithaca)",
                "degree": "MEng",
                "duration_label": "1-year MEng",
                "length_years": 1,
                "tracks": ["ai-ml", "ml-systems", "agents-se"],
                "url": "https://www.cs.cornell.edu/masters-engineering-computer-science",
                "research_oriented": False,
                "internship_friendly": True,
                "note_en": "One-year professional master's; project-based.",
                "note_zh": "一年制职业硕士，以项目实践为主。",
            },
            {
                "id": "cornell-phd-cs",
                "title": "PhD in Computer Science",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://www.cs.cornell.edu/phd-computer-science",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Application instructions on the PhD 'How to Apply' page.",
                "note_zh": "申请细则见 PhD 项目 How to Apply 页面。",
            },
            {
                "id": "cornell-tech-meng-cs",
                "title": "MEng in Computer Science (Cornell Tech, NYC)",
                "degree": "MEng",
                "duration_label": "MEng (Cornell Tech)",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se"],
                "url": "https://tech.cornell.edu/programs/masters-programs/master-in-computer-science/",
                "research_oriented": False,
                "internship_friendly": True,
                "note_en": "NYC-based, studio/project driven; separate admission from Ithaca.",
                "note_zh": "纽约校区，项目制；与 Ithaca 校区分开招生。",
            },
            {
                "id": "cornell-tech-phd",
                "title": "PhD Studies (Cornell Tech)",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se"],
                "url": "https://tech.cornell.edu/programs/phd/",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Cornell Tech PhD students are advised by Cornell Tech faculty.",
                "note_zh": "由 Cornell Tech 导师指导的博士项目。",
            },
        ],
    },
    {
        "id": "ucla",
        "name": "University of California, Los Angeles",
        "name_zh": "加州大学洛杉矶分校",
        "short": "UCLA",
        "city": "Los Angeles, CA",
        "country": "US",
        "region": "us-west",
        "department": "Department of Computer Science (Samueli School)",
        "links": {
            "department": "https://www.cs.ucla.edu/",
            "admissions": "https://www.cs.ucla.edu/graduate-admissions/",
            "lab": "https://www.cs.ucla.edu/",
            "extra": "https://www.cs.ucla.edu/graduate-admission-frequently-asked-questions/",
        },
        "notes_en": [
            "CS offers both MS and PhD; the graduate admissions page and FAQ carry the current requirements.",
            "The CS department's MS is a 2-year program; the 1-year MEng belongs to the Samueli School, not to CS, and you may apply to only one of them.",
        ],
        "notes_zh": [
            "CS 提供 MS 与 PhD；最新要求以研究生招生页与 FAQ 为准。",
            "CS 系的 MS 为 2 年制；1 年制 MEng 属于 Samueli 工程学院而非 CS 系，两者只能申请其一。",
        ],
        "programs": [
            {
                "id": "ucla-ms-cs",
                "title": "MS in Computer Science",
                "degree": "MS",
                "duration_label": "2-year MS",
                "length_years": 2,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://www.cs.ucla.edu/graduate-admissions/",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Check the FAQ for current GRE/TOEFL policy.",
                "note_zh": "GRE/TOEFL 政策请查看 FAQ。",
            },
            {
                "id": "ucla-phd-cs",
                "title": "PhD in Computer Science",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://www.cs.ucla.edu/graduate-admissions/",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Advisor contact is recommended before applying.",
                "note_zh": "建议申请前联系意向导师。",
            },
        ],
    },
    {
        "id": "upenn",
        "name": "University of Pennsylvania",
        "name_zh": "宾夕法尼亚大学",
        "short": "UPenn",
        "city": "Philadelphia, PA",
        "country": "US",
        "region": "us-east",
        "department": "Department of Computer and Information Science (CIS)",
        "links": {
            "department": "https://www.cis.upenn.edu/",
            "admissions": "https://gradadm.engineering.upenn.edu/how-to-apply/",
            "lab": "https://www.cis.upenn.edu/",
            "extra": "https://www.cis.upenn.edu/masters/",
        },
        "notes_en": [
            "CIS offers several master's programs and a doctoral program; applications go through Penn Engineering.",
        ],
        "notes_zh": [
            "CIS 开设多个硕士项目与博士项目；申请通过 Penn Engineering 提交。",
        ],
        "programs": [
            {
                "id": "upenn-ms-cis",
                "title": "Master's Programs (CIS)",
                "degree": "MS",
                "duration_label": "MS",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "quant-cse"],
                "url": "https://www.cis.upenn.edu/masters/",
                "research_oriented": False,
                "internship_friendly": True,
                "note_en": "Multiple master's tracks; see the CIS master's page for the current list.",
                "note_zh": "多个硕士方向，见 CIS 硕士页面。",
            },
            {
                "id": "upenn-phd-cis",
                "title": "PhD in Computer and Information Science",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://www.cis.upenn.edu/doctoral/",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Research doctorate; advisor fit is decisive.",
                "note_zh": "研究型博士，导师匹配至关重要。",
            },
        ],
    },
    {
        "id": "columbia",
        "name": "Columbia University",
        "name_zh": "哥伦比亚大学",
        "short": "Columbia",
        "city": "New York, NY",
        "country": "US",
        "region": "us-east",
        "department": "Department of Computer Science (Fu Foundation School of Engineering)",
        "links": {
            "department": "https://www.cs.columbia.edu/",
            "admissions": "https://www.cs.columbia.edu/education/admissions8/",
            "lab": "https://www.cs.columbia.edu/",
            "extra": "https://www.cs.columbia.edu/2026/meet-the-faculty-seeking-phd-students/",
        },
        "notes_en": [
            "The department publishes a 'faculty seeking PhD students' page — a good starting point for advisor discovery.",
        ],
        "notes_zh": [
            "系里公开了「招募博士生的导师」页面，是发现潜在导师的好入口。",
        ],
        "programs": [
            {
                "id": "columbia-ms-cs",
                "title": "MS in Computer Science",
                "degree": "MS",
                "duration_label": "MS",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "quant-cse"],
                "url": "https://www.cs.columbia.edu/education/ms/",
                "research_oriented": False,
                "internship_friendly": True,
                "note_en": "Coursework-oriented master's with tracks; check current track list.",
                "note_zh": "授课型硕士，设有多个方向，见官网。",
            },
            {
                "id": "columbia-phd-cs",
                "title": "PhD in Computer Science",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://www.cs.columbia.edu/education/phd/",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "See the 'faculty seeking PhD students' page for recruiting advisors.",
                "note_zh": "招募导师名单见「faculty seeking PhD students」页面。",
            },
        ],
    },
    {
        "id": "uchicago",
        "name": "University of Chicago",
        "name_zh": "芝加哥大学",
        "short": "UChicago",
        "city": "Chicago, IL",
        "country": "US",
        "region": "us-midwest",
        "department": "Department of Computer Science",
        "links": {
            "department": "https://cs.uchicago.edu/",
            "admissions": "https://cs.uchicago.edu/academics/admission/",
            "lab": "https://cs.uchicago.edu/",
            "extra": "https://masters.cs.uchicago.edu/",
        },
        "notes_en": [
            "Master's programs (e.g. MPCS) and PhD programs are separate admission channels.",
        ],
        "notes_zh": [
            "硕士项目（如 MPCS）与博士项目为不同申请通道。",
        ],
        "programs": [
            {
                "id": "uchicago-ms-cs",
                "title": "Master's Programs in Computer Science",
                "degree": "MS",
                "duration_label": "Master's (MPCS and others)",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "quant-cse"],
                "url": "https://cs.uchicago.edu/academics/masters/",
                "research_oriented": False,
                "internship_friendly": True,
                "note_en": "MPCS is the flagship professional master's; see masters.cs.uchicago.edu.",
                "note_zh": "MPCS 是主要职业硕士项目，见 masters.cs.uchicago.edu。",
            },
            {
                "id": "uchicago-phd-cs",
                "title": "PhD in Computer Science",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://cs.uchicago.edu/academics/phd/",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Research doctorate with a strong theory/systems/AI mix.",
                "note_zh": "研究型博士，理论/系统/AI 并重。",
            },
        ],
    },
    {
        "id": "northwestern",
        "name": "Northwestern University",
        "name_zh": "西北大学",
        "short": "Northwestern",
        "city": "Evanston, IL",
        "country": "US",
        "region": "us-midwest",
        "department": "Department of Computer Science (McCormick)",
        "links": {
            "department": "https://www.mccormick.northwestern.edu/computer-science/",
            "admissions": "https://www.mccormick.northwestern.edu/computer-science/academics/graduate/admissions/index.html",
            "lab": "https://www.mccormick.northwestern.edu/computer-science/",
            "extra": "https://www.mccormick.northwestern.edu/computer-science/academics/graduate/index.html",
        },
        "notes_en": [
            "MS and PhD are separate programs under McCormick's CS department.",
        ],
        "notes_zh": [
            "MS 与 PhD 为 McCormick 计算机系下的独立项目。",
        ],
        "programs": [
            {
                "id": "northwestern-ms-cs",
                "title": "MS in Computer Science",
                "degree": "MS",
                "duration_label": "MS",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se"],
                "url": "https://www.mccormick.northwestern.edu/computer-science/academics/graduate/masters/index.html",
                "research_oriented": False,
                "internship_friendly": True,
                "note_en": "Coursework master's; curriculum page lists the requirements.",
                "note_zh": "授课型硕士，要求见课程页面。",
            },
            {
                "id": "northwestern-phd-cs",
                "title": "PhD in Computer Science",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science"],
                "url": "https://www.mccormick.northwestern.edu/computer-science/academics/graduate/phd/index.html",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Research doctorate; see admissions FAQ for details.",
                "note_zh": "研究型博士，细节见招生 FAQ。",
            },
        ],
    },
    {
        "id": "duke",
        "name": "Duke University",
        "name_zh": "杜克大学",
        "short": "Duke",
        "city": "Durham, NC",
        "country": "US",
        "region": "us-east",
        "department": "Department of Computer Science (Pratt School of Engineering)",
        "links": {
            "department": "https://cs.duke.edu/",
            "admissions": "https://gradschool.duke.edu/admissions/application-instructions",
            "lab": "https://cs.duke.edu/",
            "extra": "https://cs.duke.edu/graduate",
        },
        "notes_en": [
            "Master's and PhD programs are listed separately under the graduate section.",
        ],
        "notes_zh": [
            "硕士与博士项目在研究生板块中分别列出。",
        ],
        "programs": [
            {
                "id": "duke-ms-cs",
                "title": "Master's Programs in Computer Science",
                "degree": "MS",
                "duration_label": "MS",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science"],
                "url": "https://cs.duke.edu/graduate/ms",
                "research_oriented": False,
                "internship_friendly": True,
                "note_en": "See the master's page for available programs.",
                "note_zh": "可选项目见硕士页面。",
            },
            {
                "id": "duke-phd-cs",
                "title": "PhD in Computer Science",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://cs.duke.edu/graduate/phd",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Research doctorate; applications go through Duke Graduate School.",
                "note_zh": "研究型博士，通过杜克研究生院申请。",
            },
        ],
    },
    {
        "id": "jhu",
        "name": "Johns Hopkins University",
        "name_zh": "约翰斯·霍普金斯大学",
        "short": "JHU",
        "city": "Baltimore, MD",
        "country": "US",
        "region": "us-east",
        "department": "Department of Computer Science (Whiting School of Engineering)",
        "links": {
            "department": "https://www.cs.jhu.edu/",
            "admissions": "https://engineering.jhu.edu/admissions/",
            "lab": "https://www.cs.jhu.edu/",
            "extra": "https://www.cs.jhu.edu/academic-programs/graduate-studies/",
        },
        "notes_en": [
            "Graduate studies include MSE programs (CS, AI, Security Informatics) and a PhD.",
        ],
        "notes_zh": [
            "研究生项目包括 MSE（CS、AI、安全信息学）与 PhD。",
        ],
        "programs": [
            {
                "id": "jhu-ms-cs",
                "title": "MSE in Computer Science",
                "degree": "MS",
                "duration_label": "MSE",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se"],
                "url": "https://www.cs.jhu.edu/academic-programs/graduate-studies/masters-computer-science/",
                "research_oriented": False,
                "internship_friendly": True,
                "note_en": "Degree awarded is MSE.",
                "note_zh": "授予学位为 MSE。",
            },
            {
                "id": "jhu-ms-ai",
                "title": "MSE in Artificial Intelligence",
                "degree": "MS",
                "duration_label": "MSE (AI)",
                "length_years": None,
                "tracks": ["ai-ml", "ai4science"],
                "url": "https://www.cs.jhu.edu/academic-programs/graduate-studies/masters-artificial-intelligence/",
                "research_oriented": False,
                "internship_friendly": True,
                "note_en": "Dedicated AI master's program.",
                "note_zh": "独立的 AI 硕士项目。",
            },
            {
                "id": "jhu-phd-cs",
                "title": "PhD in Computer Science",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://www.cs.jhu.edu/academic-programs/graduate-studies/",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Research doctorate; strong AI4Science and medical-AI ties.",
                "note_zh": "研究型博士，AI4Science 与医疗 AI 资源丰富。",
            },
        ],
    },
    {
        "id": "uw",
        "name": "University of Washington",
        "name_zh": "华盛顿大学",
        "short": "UW",
        "city": "Seattle, WA",
        "country": "US",
        "region": "us-west",
        "department": "Paul G. Allen School of Computer Science & Engineering",
        "links": {
            "department": "https://www.cs.washington.edu/",
            "admissions": "https://www.cs.washington.edu/academics/future-students",
            "lab": "https://nlp.cs.washington.edu/",
            "extra": "https://www.cs.washington.edu/academics/graduate/",
        },
        "notes_en": [
            "The Allen School runs a full-time PhD and a Professional Master's Program (PMP).",
        ],
        "notes_zh": [
            "Allen School 开设全日制 PhD 与职业硕士项目（PMP）。",
        ],
        "programs": [
            {
                "id": "uw-pmp",
                "title": "Professional Master's Program (PMP)",
                "degree": "MS",
                "duration_label": "Professional MS",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se"],
                "url": "https://www.cs.washington.edu/academics/graduate/pmp/",
                "research_oriented": False,
                "internship_friendly": True,
                "note_en": "Part-time / professional master's aimed at working engineers.",
                "note_zh": "面向在职工程师的职业硕士项目。",
            },
            {
                "id": "uw-phd-cs",
                "title": "PhD in Computer Science & Engineering",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://www.cs.washington.edu/academics/graduate/phd-program/",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Full-time research doctorate; NLP and systems are notable groups.",
                "note_zh": "全日制研究型博士，NLP 与系统方向实力突出。",
            },
        ],
    },
    {
        "id": "uiuc",
        "name": "University of Illinois Urbana-Champaign",
        "name_zh": "伊利诺伊大学厄巴纳-香槟分校",
        "short": "UIUC",
        "city": "Urbana, IL",
        "country": "US",
        "region": "us-midwest",
        "department": "Siebel School of Computing and Data Science",
        "links": {
            "department": "https://siebelschool.illinois.edu/",
            "admissions": "https://siebelschool.illinois.edu/admissions/graduate",
            "lab": "https://siebelschool.illinois.edu/",
            "extra": "https://siebelschool.illinois.edu/admissions/graduate/degree-program-options",
        },
        "notes_en": [
            "CS is now part of the Siebel School of Computing and Data Science.",
        ],
        "notes_zh": [
            "计算机方向现隶属 Siebel School of Computing and Data Science。",
        ],
        "programs": [
            {
                "id": "uiuc-ms-cs",
                "title": "MS in Computer Science",
                "degree": "MS",
                "duration_label": "MS",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://siebelschool.illinois.edu/admissions/graduate/degree-program-options",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Degree options are listed on the graduate admissions page.",
                "note_zh": "学位选项见研究生招生页面。",
            },
            {
                "id": "uiuc-phd-cs",
                "title": "PhD in Computer Science",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://siebelschool.illinois.edu/admissions/graduate",
                "research_oriented": True,
                "internship_friendly": True,
                "note_en": "Apply through the University of Illinois Graduate College.",
                "note_zh": "通过伊利诺伊大学研究生院申请。",
            },
        ],
    },
    {
        "id": "ethz",
        "name": "ETH Zurich",
        "name_zh": "苏黎世联邦理工学院",
        "short": "ETH Zurich",
        "city": "Zurich",
        "country": "CH",
        "region": "europe",
        "department": "Department of Computer Science (D-INFK)",
        "links": {
            "department": "https://inf.ethz.ch/",
            "admissions": "https://ethz.ch/en/studies/master/application.html",
            "lab": "https://inf.ethz.ch/",
            "extra": "https://inf.ethz.ch/doctorate.html",
        },
        "notes_en": [
            "Master's programmes are 120 credits (typically 2 years); doctoral studies run through D-INFK.",
            "Teaching language at master's level is English.",
        ],
        "notes_zh": [
            "硕士项目为 120 学分（通常 2 年）；博士由 D-INFK 组织。",
            "硕士阶段授课语言为英语。",
        ],
        "programs": [
            {
                "id": "ethz-ms-cs",
                "title": "MSc in Computer Science",
                "degree": "MS",
                "duration_label": "2-year MSc (120 credits)",
                "length_years": 2,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://inf.ethz.ch/studies/master.html",
                "research_oriented": True,
                "internship_friendly": False,
                "note_en": "Application is centralised via ETH Zurich; see the application page.",
                "note_zh": "通过 ETH Zurich 统一申请，见申请页面。",
            },
            {
                "id": "ethz-phd-cs",
                "title": "Doctoral Studies in Computer Science",
                "degree": "PhD",
                "duration_label": "PhD",
                "length_years": None,
                "tracks": ["ai-ml", "ml-systems", "agents-se", "ai4science", "quant-cse"],
                "url": "https://inf.ethz.ch/doctorate.html",
                "research_oriented": True,
                "internship_friendly": False,
                "note_en": "Doctoral positions are usually tied to a specific research group.",
                "note_zh": "博士岗位通常与具体课题组绑定。",
            },
        ],
    },
]

SCHOOL_IDS = [s["id"] for s in SCHOOLS]

# --------------------------------------------------------------------------
# Example scholars (real, publicly known faculty) — search entry points only.
# The `tracks` tags are editorial hints, NOT official data.
# --------------------------------------------------------------------------

EXAMPLE_SCHOLARS = [
    {"name": "Fei-Fei Li", "institution": "Stanford University", "tracks": ["ai-ml"]},
    {"name": "Andrew Ng", "institution": "Stanford University", "tracks": ["ai-ml"]},
    {"name": "Jure Leskovec", "institution": "Stanford University", "tracks": ["ai-ml"]},
    {"name": "Percy Liang", "institution": "Stanford University", "tracks": ["ai-ml", "agents-se"]},
    {"name": "Chelsea Finn", "institution": "Stanford University", "tracks": ["ai-ml"]},
    {"name": "Chris Ré", "institution": "Stanford University", "tracks": ["ml-systems", "ai-ml"]},
    {"name": "Shuran Song", "institution": "Stanford University", "tracks": ["ai-ml"]},
    {"name": "Emma Brunskill", "institution": "Stanford University", "tracks": ["ai-ml"]},
    {"name": "Jitendra Malik", "institution": "University of California, Berkeley", "tracks": ["ai-ml"]},
    {"name": "Michael I. Jordan", "institution": "University of California, Berkeley", "tracks": ["ai-ml", "quant-cse"]},
    {"name": "Dawn Song", "institution": "University of California, Berkeley", "tracks": ["ai-ml", "agents-se"]},
    {"name": "Ion Stoica", "institution": "University of California, Berkeley", "tracks": ["ml-systems"]},
    {"name": "Sergey Levine", "institution": "University of California, Berkeley", "tracks": ["ai-ml"]},
    {"name": "Joseph Gonzalez", "institution": "University of California, Berkeley", "tracks": ["ml-systems", "ai-ml"]},
    {"name": "Kaiming He", "institution": "Massachusetts Institute of Technology", "tracks": ["ai-ml"]},
    {"name": "Song Han", "institution": "Massachusetts Institute of Technology", "tracks": ["ml-systems", "ai-ml"]},
    {"name": "Zico Kolter", "institution": "Carnegie Mellon University", "tracks": ["ai-ml", "ml-systems"]},
    {"name": "Graham Neubig", "institution": "Carnegie Mellon University", "tracks": ["ai-ml", "agents-se"]},
    {"name": "Tianqi Chen", "institution": "Carnegie Mellon University", "tracks": ["ml-systems"]},
    {"name": "David P. Woodruff", "institution": "Carnegie Mellon University", "tracks": ["quant-cse"]},
    {"name": "Danqi Chen", "institution": "Princeton University", "tracks": ["ai-ml"]},
    {"name": "Tri Dao", "institution": "Princeton University", "tracks": ["ml-systems", "ai-ml"]},
    {"name": "Sanjeev Arora", "institution": "Princeton University", "tracks": ["ai-ml", "quant-cse"]},
    {"name": "Thorsten Joachims", "institution": "Cornell University", "tracks": ["ai-ml"]},
    {"name": "Lorenzo Alvisi", "institution": "Cornell University", "tracks": ["ml-systems"]},
    {"name": "Zhihao Jia", "institution": "Cornell University", "tracks": ["ml-systems", "ai-ml"]},
    {"name": "Yejin Choi", "institution": "University of Washington", "tracks": ["ai-ml"]},
    {"name": "Luke Zettlemoyer", "institution": "University of Washington", "tracks": ["ai-ml"]},
    {"name": "Tim Althoff", "institution": "University of Washington", "tracks": ["ai-ml"]},
    {"name": "Sasa Misailovic", "institution": "University of Illinois Urbana-Champaign", "tracks": ["agents-se"]},
    {"name": "Klara Nahrstedt", "institution": "University of Illinois Urbana-Champaign", "tracks": ["ml-systems"]},
    {"name": "Andreas Krause", "institution": "ETH Zurich", "tracks": ["ai-ml"]},
    {"name": "Torsten Hoefler", "institution": "ETH Zurich", "tracks": ["ml-systems", "quant-cse"]},
    {"name": "Ce Zhang", "institution": "ETH Zurich", "tracks": ["ml-systems", "ai-ml"]},
    {"name": "David Cox", "institution": "Harvard University", "tracks": ["ai-ml", "ai4science"]},
    {"name": "Finale Doshi-Velez", "institution": "Harvard University", "tracks": ["ai-ml", "ai4science"]},
    {"name": "Michael Kearns", "institution": "University of Pennsylvania", "tracks": ["ai-ml", "quant-cse"]},
    {"name": "George Pappas", "institution": "University of Pennsylvania", "tracks": ["ai-ml", "ml-systems"]},
    {"name": "Mayur Naik", "institution": "University of Pennsylvania", "tracks": ["agents-se"]},
    {"name": "David Blei", "institution": "Columbia University", "tracks": ["ai-ml"]},
    {"name": "Jeannette Wing", "institution": "Columbia University", "tracks": ["ml-systems"]},
    {"name": "Michael Franklin", "institution": "University of Chicago", "tracks": ["ml-systems"]},
    {"name": "Chenhao Tan", "institution": "University of Chicago", "tracks": ["ai-ml"]},
    {"name": "Samir Khuller", "institution": "Northwestern University", "tracks": ["quant-cse"]},
    {"name": "Doug Downey", "institution": "Northwestern University", "tracks": ["ai-ml"]},
    {"name": "Carlo Tomasi", "institution": "Duke University", "tracks": ["ai-ml"]},
    {"name": "Yiran Chen", "institution": "Duke University", "tracks": ["ml-systems"]},
    {"name": "Alan Yuille", "institution": "Johns Hopkins University", "tracks": ["ai-ml"]},
    {"name": "Suchi Saria", "institution": "Johns Hopkins University", "tracks": ["ai4science", "ai-ml"]},
    {"name": "Quanquan Gu", "institution": "University of California, Los Angeles", "tracks": ["ai-ml"]},
    {"name": "Jason Cong", "institution": "University of California, Los Angeles", "tracks": ["ml-systems"]},
    {"name": "Baharan Mirzasoleiman", "institution": "University of California, Los Angeles", "tracks": ["ai-ml", "ml-systems"]},
]

# --------------------------------------------------------------------------
# arXiv live feeds (real arXiv query syntax)
# --------------------------------------------------------------------------

ARXIV_FEEDS = [
    {
        "id": "multi-agent",
        "name_en": "Multi-Agent Systems",
        "name_zh": "多智能体",
        "query": "cat:cs.MA",
        "hint_en": "arXiv category cs.MA, newest first",
        "hint_zh": "arXiv 分类 cs.MA，按最新提交排序",
    },
    {
        "id": "ml-systems",
        "name_en": "ML Systems & Infra",
        "name_zh": "ML 系统与基础设施",
        "query": 'cat:cs.DC AND abs:"machine learning"',
        "hint_en": "cs.DC papers mentioning machine learning",
        "hint_zh": "cs.DC 分类中涉及 machine learning 的论文",
    },
    {
        "id": "ai4science",
        "name_en": "AI for Science",
        "name_zh": "AI for Science",
        "query": 'cat:cs.LG AND abs:"scientific discovery"',
        "hint_en": "cs.LG papers on scientific discovery",
        "hint_zh": "cs.LG 分类中关于 scientific discovery 的论文",
    },
    {
        "id": "llm-reasoning",
        "name_en": "LLM Reasoning",
        "name_zh": "LLM 推理",
        "query": 'cat:cs.CL AND abs:"reasoning"',
        "hint_en": "cs.CL papers mentioning reasoning",
        "hint_zh": "cs.CL 分类中涉及 reasoning 的论文",
    },
]

ARXIV_FEED_IDS = [f["id"] for f in ARXIV_FEEDS]

# --------------------------------------------------------------------------
# Verification entry points (no login-wall scraping; links only)
# --------------------------------------------------------------------------

VERIFY_LINK_TEMPLATES = [
    {
        "id": "openalex",
        "label_en": "OpenAlex profile",
        "label_zh": "OpenAlex 学者主页",
        "url": "https://openalex.org/authors?page=1&filter=display_name.search:{name}",
    },
    {
        "id": "scholar",
        "label_en": "Google Scholar search",
        "label_zh": "Google Scholar 检索",
        "url": "https://scholar.google.com/scholar?q={name}",
    },
    {
        "id": "dblp",
        "label_en": "DBLP search",
        "label_zh": "DBLP 检索",
        "url": "https://dblp.org/search?q={name}",
    },
    {
        "id": "csrankings",
        "label_en": "CSRankings (select the area manually)",
        "label_zh": "CSRankings（需手动勾选方向）",
        "url": "https://csrankings.org/",
    },
    {
        "id": "semanticscholar",
        "label_en": "Semantic Scholar search",
        "label_zh": "Semantic Scholar 检索",
        "url": "https://www.semanticscholar.org/search?q={name}",
    },
    {
        "id": "web",
        "label_en": "Web search (reviews / lab pages)",
        "label_zh": "公开网页检索（风评/实验室主页）",
        "url": "https://duckduckgo.com/?q={name}+{institution}+advisor+review",
    },
]

CSRANKINGS_HOME = "https://csrankings.org/"

# --------------------------------------------------------------------------
# Quick filter presets (pure structural filters + weight presets)
# --------------------------------------------------------------------------
# A preset never introduces a new fact: `program_filter` only reads the labels
# already stored on a program (degree, tracks, internship / research flags) and
# `weights` only moves the five sliders the user already controls by hand.

QUICK_PRESETS = [
    {
        "id": "two_year_internship",
        "name_en": "1.5–2 years · internship room",
        "name_zh": "1.5–2 年 · 有实习空间",
        "hint_en": "Keeps non-PhD programs flagged internship-friendly and ranks them by the "
                   "2-year axis: a documented 2-year length scores 1, a documented 1-year length "
                   "scores 0 and an unspecified length scores 0.5. Always confirm the real length "
                   "on the official program page.",
        "hint_zh": "只保留非博士且标注「适合实习」的项目，并按「2 年制 · 留实习空间」维度重排："
                   "学制标注 2 年记 1 分、标注 1 年记 0 分、未标注记 0.5 分。实际学制请以项目官网为准。",
        "program_filter": {"degrees": ["MS", "MEng"], "internship_friendly": True},
        "weights": {"two_year": 100, "phd_research": 0, "ai_ml": 50, "systems": 50, "region": 50},
    },
    {
        "id": "phd_research",
        "name_en": "PhD · research-oriented",
        "name_zh": "PhD · 科研导向",
        "hint_en": "Keeps doctorate programs only and ranks schools by how research-heavy their "
                   "catalogue is. Funding is not curated here: check the official program page "
                   "for what a doctorate actually covers.",
        "hint_zh": "只保留博士项目，并按「PhD 科研导向」维度重排。本工具不收录资助信息，"
                   "是否全额资助、资助形式与金额请以项目官网为准。",
        "program_filter": {"degrees": ["PhD"]},
        "weights": {"two_year": 0, "phd_research": 100, "ai_ml": 50, "systems": 50, "region": 50},
    },
    {
        "id": "ai_systems",
        "name_en": "AI + Systems coverage",
        "name_zh": "AI + Systems 双方向",
        "hint_en": "Keeps programs tagged with both the AI / ML and the ML Systems & Infra tracks "
                   "and ranks schools by that coverage. This is a coverage ratio, never a ranking "
                   "of research quality.",
        "hint_zh": "只保留同时带 AI / ML 与 ML 系统与基础设施方向标签的项目，并按两项覆盖比例重排。"
                   "这是覆盖比例，不是科研实力排名。",
        "program_filter": {"tracks_all": ["ai-ml", "ml-systems"]},
        "weights": {"two_year": 50, "phd_research": 50, "ai_ml": 100, "systems": 100, "region": 50},
    },
]

QUICK_PRESET_IDS = [preset["id"] for preset in QUICK_PRESETS]

# --------------------------------------------------------------------------
# Application prep checklist (generic process steps, no school-specific data)
# --------------------------------------------------------------------------

PREP_CHECKLIST = [
    {
        "id": "target",
        "name_en": "Target list",
        "name_zh": "定位与选校",
        "items": [
            {
                "id": "target_degree",
                "text_en": "Decide the degree you are aiming for (MS / MEng / PhD).",
                "text_zh": "确定目标学位（MS / MEng / PhD）。",
            },
            {
                "id": "target_shortlist",
                "text_en": "Shortlist 8–12 programs with the matcher and bookmark them.",
                "text_zh": "用选校匹配器筛出 8–12 个项目并收藏。",
            },
            {
                "id": "target_official",
                "text_en": "Re-read every shortlisted official admissions page for requirements and deadlines.",
                "text_zh": "逐个复核目标项目的官方招生页，核对要求与截止日期。",
            },
        ],
    },
    {
        "id": "background",
        "name_en": "Hard background",
        "name_zh": "硬背景",
        "items": [
            {
                "id": "bg_tests",
                "text_en": "Plan the language test and any required graduate exam.",
                "text_zh": "安排语言考试与项目要求的其他考试。",
            },
            {
                "id": "bg_gpa",
                "text_en": "Keep the transcript in good shape and confirm the grading scale.",
                "text_zh": "保持成绩单状态，并确认评分口径与在读证明。",
            },
            {
                "id": "bg_cv",
                "text_en": "Turn research and project experience into a CV draft.",
                "text_zh": "把科研与项目经历整理成 CV 初稿。",
            },
        ],
    },
    {
        "id": "outreach",
        "name_en": "Outreach & essays",
        "name_zh": "套磁与文书",
        "items": [
            {
                "id": "outreach_papers",
                "text_en": "Read 2–3 real papers per target advisor and write your own notes.",
                "text_zh": "每位目标导师精读 2–3 篇真实论文，并写下自己的笔记。",
            },
            {
                "id": "outreach_email",
                "text_en": "Draft the outreach email from the skeleton and fill every placeholder yourself.",
                "text_zh": "用套磁骨架起草邮件，并亲自如实填写每一个方括号占位符。",
            },
            {
                "id": "outreach_statement",
                "text_en": "Draft the statement of purpose / research plan.",
                "text_zh": "起草个人陈述或研究计划。",
            },
        ],
    },
    {
        "id": "submit",
        "name_en": "Submission & follow-up",
        "name_zh": "网申与收尾",
        "items": [
            {
                "id": "submit_apply",
                "text_en": "Submit each application and record the application number.",
                "text_zh": "逐个提交网申并记录申请号。",
            },
            {
                "id": "submit_letters",
                "text_en": "Follow up on recommendation letters until every one is in.",
                "text_zh": "跟进推荐信，直到全部提交完成。",
            },
            {
                "id": "submit_interview",
                "text_en": "Prepare for interviews with your own paper notes.",
                "text_zh": "用你自己的论文笔记准备面试。",
            },
            {
                "id": "submit_offer",
                "text_en": "Compare offers against the official funding and deadline terms.",
                "text_zh": "收到 offer 后，对照官方资助条款与回复截止日期做决定。",
            },
        ],
    },
]

PREP_CHECKLIST_IDS = [item["id"] for phase in PREP_CHECKLIST for item in phase["items"]]

DATA_SOURCES = [
    {
        "id": "openalex",
        "name": "OpenAlex API",
        "url": "https://api.openalex.org/",
        "note_en": "Live author metrics (works count, citations, h-index), works and co-authors.",
        "note_zh": "实时学者指标（论文数、引用数、h-index）、论文与合作者。",
    },
    {
        "id": "arxiv",
        "name": "arXiv API",
        "url": "https://export.arxiv.org/api/query",
        "note_en": "Live newest papers for a category / query.",
        "note_zh": "按分类或查询实时获取最新论文。",
    },
    {
        "id": "curated",
        "name": "Curated official links",
        "url": "",
        "note_en": "School and program entry points are official public pages; always confirm on them.",
        "note_zh": "院校与项目入口均为官方公开页面，请以其为准。",
    },
]

# --------------------------------------------------------------------------
# Help & feedback entry points (served through /api/bootstrap)
# --------------------------------------------------------------------------

FEEDBACK_CONTACTS = [
    {
        "id": "github_issues",
        "label_en": "GitHub Issues",
        "label_zh": "GitHub Issues",
        "url": "https://github.com/2687386380-afk/phd-radar/issues",
    },
    {
        "id": "email",
        "label_en": "Email",
        "label_zh": "邮箱交流",
        "url": "mailto:2687386380@qq.com",
        "value": "2687386380@qq.com",
    },
    {
        "id": "author_home",
        "label_en": "Author homepage",
        "label_zh": "作者主页",
        "url": "https://zhuoyixie.com",
    },
]


def track_by_id(track_id: str) -> dict | None:
    for t in TRACKS:
        if t["id"] == track_id:
            return t
    return None


def school_by_id(school_id: str) -> dict | None:
    for s in SCHOOLS:
        if s["id"] == school_id:
            return s
    return None


def csrankings_areas_for_tracks(track_ids) -> list[str]:
    """Return the CSRankings area names that correspond to the given tracks."""
    areas: list[str] = []
    for tid in track_ids:
        track = track_by_id(tid)
        if not track:
            continue
        for area in track["csrankings_areas"]:
            if area not in areas:
                areas.append(area)
    return areas
