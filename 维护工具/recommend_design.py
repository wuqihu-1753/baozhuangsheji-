#!/usr/bin/env python3
"""按任务关键词定位方法文档，并按类型/风格/香型/产区/价格筛选 07 案例。

只做本地检索，不联网、不替代人工判型与合规审核。案例分类全部实时解析：
- 案例台账.json：状态、价格带、来源；
- 案例分类体系.md 第九节：一案一“唯一主类”、香型、产区交叉；
- 竞品案例类型导航.md：货架/参考分组与“一句话提取方向”（风格语料）；
- 案例分类体系.md 第八节：细分交叉矩阵（环保/出海/封坛等）。
不在本脚本复制案例编号，新增案例后只要同步上述文档即可被检索。

用法：
    python 维护工具/recommend_design.py 白酒瓶型三视图怎么标尺寸
    python 维护工具/recommend_design.py 潮牌案例有哪些
    python 维护工具/recommend_design.py --list-types
    python 维护工具/recommend_design.py --type 潮牌
    python 维护工具/recommend_design.py --type 宴席 --style 红金
    python 维护工具/recommend_design.py --style 青花
    python 维护工具/recommend_design.py --group 徽酒
    python 维护工具/recommend_design.py --aroma 酱香 --region 黔 --json
    python 维护工具/recommend_design.py --self-test
"""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KB = ROOT / "07-风格类型定义和案例"
CASE_LEDGER = KB / "案例台账.json"
TAXONOMY = KB / "案例分类体系.md"
NAVIGATION = KB / "竞品案例类型导航.md"

# (关键词列表, 仓库内相对路径, 命中后给人的提示)
ROUTES = [
    (["调研", "受众", "定位", "人群", "竞品调研", "问卷", "访谈"],
     "01-品牌定位与受众调研/README.md", "先明确 SKU、人群、价格带与使用场景"),
    (["三视图", "尺寸标注", "瓶型尺寸", "工程图", "投影", "口径", "瓶高", "壁厚"],
     "02-瓶型与容器造型/02-瓶型三视图与尺寸标注规范.md", "按第一角投影与必标尺寸出图，工程值以瓶厂确认为准"),
    (["建模", "渲染", "效果图", "材质灯光", "机位", "keyshot", "blender", "c4d", "贴图", "曲面贴标"],
     "02-瓶型与容器造型/01-瓶型建模与效果图出图步骤.md", "先锁比例白模与标签版本，再做材质灯光与分层"),
    (["瓶型", "酒瓶", "瓶身", "瓶盖", "玻璃", "清玻", "容器造型"],
     "02-瓶型与容器造型/README.md", "区分概念造型、结构可行与量产开模三档"),
    (["印前", "拼版", "出血", "安全区", "条码", "喷码", "烫印版", "专色", "pdf/x", "标签展开", "周长", "搭接"],
     "03-标签与版面排版/01-标签平面展开与印前拼版步骤.md", "按印厂版本与标签实测周长输出，文字转曲"),
    (["字体", "版权", "授权", "商用字", "素材", "图片来源", "ip授权", "肖像", "字体许可", "抄袭"],
     "03-标签与版面排版/02-字体与素材版权规范.md", "先确认授权范围与凭证，禁止无授权商用"),
    (["标签", "排版", "版面", "正标", "背标", "颈标", "信息层级", "字体搭配"],
     "03-标签与版面排版/README.md", "逐面核对识别层级与强制标注"),
    (["材料", "纸张", "纸板", "克重", "工艺成本", "报价", "起订量", "供应链", "玻璃材质", "瓶盖材质", "eva", "内托材料"],
     "04-材料工艺与供应链/README.md", "按基材、数量、工艺与接触材料要求询价核证"),
    (["vscf", "风格克隆", "风格迁移", "风格体系", "提示词结构", "视觉风格"],
     "05-VSCF视觉风格克隆/README.md", "分离锁定特征与可调参数，保留参考来源"),
    (["开箱", "握持", "开启体验", "取用", "缓冲体验", "结构体验", "手感"],
     "06-包装结构与开箱体验/README.md", "从握持、开启、取用与陈列动线评估结构"),
    (["案例", "竞品", "风格分类", "潮牌", "潮流", "文创", "宴席", "商务", "光瓶", "价格带", "类型库", "风格定义"],
     "07-风格类型定义和案例/案例分类体系.md", "先确定唯一主类，风格族仅作交叉标签；再查案例证据完整度"),
    (["酒瓶设计风格", "酒瓶风格", "瓶型风格", "容器风格", "酒瓶表现手法", "瓶子风格"],
     "07-风格类型定义和案例/视觉风格定义/酒瓶设计风格定义与表现手法.md", "按八大风格谱系、材质/装饰/瓶盖/光影与价格带选型"),
    (["酒盒设计风格", "酒盒风格", "包装盒风格", "礼盒风格", "酒盒表现手法", "盒子风格"],
     "07-风格类型定义和案例/视觉风格定义/酒盒设计风格定义与表现手法.md", "按盒型、印后、内托、开箱动线与过度包装合规选型"),
    (["评分", "评审", "评估表", "打分", "审美评分", "评分维度"],
     "08-设计评估与人工门禁/评审标准与评分表.md", "按 8 维证据评分，缺实样记未测试，不以总分替代阻断项"),
    (["门禁", "打样放行", "g1", "g5", "g7", "g8", "签样", "首件", "结构签认", "终测", "评审流程"],
     "08-设计评估与人工门禁/门禁规则说明.md", "按 G1–G8 最小证据与三档交付边界推进，不代签"),
    (["品牌叙事", "命名", "故事", "瓶盒协同", "文案", "卖点", "主题研究"],
     "09-品牌叙事与瓶盒协同/README.md", "让瓶、盖、标、盒、托与传播口径一致"),
    (["法规", "标准", "合规", "食品标识", "gb", "生产许可", "警示语", "过度包装", "空隙率", "执行标准", "净含量", "配料", "生产日期", "监管"],
     "10-法规与标准库/README.md", "核对产品类别、生效日期与适用标准，原文优先"),
    (["刀版", "盒型", "展开图", "压线", "粘口", "插舌", "防尘翼", "内托", "尺寸链", "dfm", "板厚", "白样", "刀模", "结构设计", "锁底"],
     "11-结构与刀版/刀版图层与DFM核对表.md", "先填尺寸链，再做白样装配与 DFM，系数以厂家为准"),
    (["结构索引", "结构选型", "盒型结构族"],
     "11-结构与刀版/盒型结构族分类.md", "按成型方式与承重选型"),
    (["交付清单", "齐套", "交付物", "归档清单", "签收"],
     "12-白酒包装设计项目/项目模板/04-交付齐套清单.md", "逐项核对源文件、授权、合规、打样与遗留问题"),
    (["提示词日志", "ai协作", "prompt日志", "生成记录", "ai提示词"],
     "12-白酒包装设计项目/项目模板/05-AI协作提示词日志.md", "记录真实调用、参数与人工采纳理由"),
    (["项目模板", "建档", "立项", "设计任务书", "项目流程", "打样与交付", "瓶盖酒标"],
     "12-白酒包装设计项目/项目模板/README.md", "按项目阶段选用模板并回写可复用参数"),
    (["受众调研", "品牌策略", "定位策略"],
     "01-品牌定位与受众调研/README.md", "核对调研口径与结论来源"),
    (["数字资产", "命名规范", "文件版本", "资产前置", "目录规范"],
     "00-设计链路/03-设计规范与数字资产前置原则.md", "先锁命名、版本与可编辑源，再开始生产"),
]

FALLBACK = "README.md"
CASE_ID_RE = re.compile(r"CASE-\d{4}")
FOUR_DIGIT_RE = re.compile(r"(?<!\d)(\d{4})(?!\d)")
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")

# 货架主类画像：key 为归一类型；alias 是用户口语；primary_anchor 只在第九节
# “唯一主类”列匹配，避免“年轻饮品”等交叉自由文本污染主类。不登记案例编号。
TYPE_PROFILE = [
    ("潮牌", ["潮牌", "潮流", "年轻品牌", "潮玩", "z世代", "新消费"], ["潮牌"]),
    ("文创", ["文创", "ip", "博物馆", "艺术联名", "文物", "书画", "联名"], ["文创"]),
    ("生肖节庆", ["生肖", "节庆", "年货", "贺岁", "收藏礼赠", "纪念"], ["生肖"]),
    ("宴席", ["宴席", "宴会", "婚宴", "喜宴", "红色宴", "请客"], ["宴"]),
    ("商务高端", ["商务", "高端", "宴请", "礼赠", "送礼"], ["商务"]),
    ("光瓶口粮", ["光瓶", "口粮", "民酒", "下沉", "自饮", "大众酒"], ["光瓶"]),
    ("低度饮品", ["低度", "果酒", "气泡", "鸡尾酒", "微醺", "配制酒"], ["低度"]),
    ("米酒黄酒", ["米酒", "黄酒", "地域酿造"], ["米酒", "黄酒"]),
    ("养生保健", ["养生", "保健", "露酒", "草本", "健康酒"], ["养生"]),
]

# 交叉分组/产区口语别名（用于 --group / --region 与自然语言产区识别）。
GROUP_SYNONYMS = {
    "徽酒": ["徽酒", "安徽"],
    "川酒": ["川酒", "四川"],
    "黔酒": ["黔酒", "贵州"],
    "晋酒": ["晋酒", "山西"],
    "苏酒": ["苏酒", "江苏"],
    "环保可持续": ["环保", "可持续", "轻量化", "以竹代塑"],
    "出海免税": ["出海", "免税", "双语", "出口"],
    "封坛定制": ["封坛", "企业定制", "定制", "收藏"],
}

LIST_INTENT_WORDS = ("案例", "有哪些", "推荐", "找找", "列表", "都有啥", "有什么", "筛选", "哪些品牌")

# 视觉风格族画像：族名对齐《案例分类体系.md》7.7，检索词用于匹配导航“提取方向”。
# 这是关键词画像（一案可命中多族），不是逐案人工风格标签；精确归属需另建结构化标签。
STYLE_PROFILE = [
    ("红金喜庆", ["红金", "中国红", "喜庆", "朱红", "烫金"]),
    ("黑金高端", ["黑金", "雅黑", "烫金", "金属铭牌", "深色"]),
    ("蓝金商务", ["蓝金", "深蓝", "香槟金", "商务蓝"]),
    ("青花/东方雅韵", ["青花", "青瓷", "东方", "雅韵", "水墨", "书画", "釉"]),
    ("生态绿色", ["生态", "绿色", "山水", "自然", "竹绿"]),
    ("国潮文创", ["国潮", "文创", "博物馆", "文物", "传统纹样", "浮雕"]),
    ("极简现代/留白", ["极简", "留白", "简约", "现代"]),
    ("书法大字", ["书法", "大字", "毛笔", "题字"]),
    ("数据/理性符号", ["数据", "数字标签", "符号", "徽章", "铭牌"]),
    ("卡通IP/插画", ["卡通", "插画", "ip", "萌", "脸谱", "拟人"]),
    ("女性柔美", ["女性", "柔美", "柔和", "花果", "水彩"]),
    ("中性去性别", ["中性", "去性别", "极简", "克制"]),
    ("复古怀旧", ["复古", "怀旧", "年代", "老"]),
    ("赛博/潮玩", ["赛博", "潮玩", "盲盒", "发光", "话题器型", "机关"]),
]


def resolve_style_terms(value: str):
    """用户风格词若命中标准族名/族内词，扩展为该族检索词；否则按原词检索。"""
    raw_terms = _split_terms(value)
    expanded = []
    for term in raw_terms:
        matched_profile = False
        for family, words in STYLE_PROFILE:
            family_l = family.lower()
            if term in family_l or any(term in w.lower() or w.lower() in term for w in [family] + words):
                expanded.extend(w.lower() for w in words)
                matched_profile = True
        if not matched_profile:
            expanded.append(term)
    return list(dict.fromkeys(expanded))


def _read(path: Path):
    try:
        return path.read_text(encoding="utf-8-sig")
    except OSError:
        return ""


def _cells(line: str):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _section(text: str, title_prefix: str):
    """取某个二级标题到下一个二级标题之间的文本（如 '## 九'）。"""
    start = text.find(title_prefix)
    if start < 0:
        return ""
    body_start = start + len(title_prefix)
    m = re.search(r"\n## ", text[body_start:])
    end = body_start + m.start() if m else len(text)
    return text[start:end]


def load_cases():
    """融合台账、第九节主类表、导航分组/提取方向、第八节交叉矩阵。"""
    cases = {}

    # 1) 台账
    if CASE_LEDGER.is_file():
        try:
            data = json.loads(_read(CASE_LEDGER))
            for row in data.get("cases", []):
                cid = row.get("case_id")
                if cid:
                    cases[cid] = {
                        "id": cid,
                        "name": row.get("name", ""),
                        "primary": "",
                        "aroma": "",
                        "region": "",
                        "category": row.get("brand_category", ""),
                        "price": row.get("price_band", ""),
                        "status": row.get("status", ""),
                        "path": ("07-风格类型定义和案例/" + row.get("file", "")).replace("\\", "/"),
                        "groups": [],
                        "matrix_tags": [],
                        "direction": "",
                    }
        except json.JSONDecodeError:
            pass

    tax = _read(TAXONOMY)

    # 2) 第九节：唯一主类
    sec9 = _section(tax, "## 九")
    for line in sec9.splitlines():
        if "CASE-" not in line or not line.strip().startswith("|"):
            continue
        cells = _cells(line)
        if len(cells) < 5:
            continue
        m = CASE_ID_RE.search(cells[0])
        if not m:
            continue
        cid = m.group(0)
        link = LINK_RE.search(cells[1])
        name = link.group(1) if link else cells[1]
        path = link.group(2) if link else ""
        rec = cases.setdefault(cid, {
            "id": cid, "name": name, "primary": "", "aroma": "", "region": "",
            "category": "", "price": "", "status": "", "path": "",
            "groups": [], "matrix_tags": [], "direction": "",
        })
        rec["name"] = name or rec["name"]
        rec["primary"] = cells[2]
        rec["aroma"] = cells[3]
        rec["region"] = cells[4]
        if path:
            rec["path"] = "07-风格类型定义和案例/" + path.replace("\\", "/")

    # 3) 第八节：交叉矩阵（环保/出海/封坛/徽酒等）
    sec8 = _section(tax, "## 八")
    for line in sec8.splitlines():
        stripped = line.strip()
        # 矩阵用 4 位简写编号；跳过非表格行、分隔行与表头
        if not stripped.startswith("|") or "---" in stripped or "细分类型" in stripped:
            continue
        cells = _cells(line)
        if len(cells) < 2:
            continue
        tag = re.sub(r"[（(].*?[)）]", "", cells[0]).strip()
        if not tag:
            continue
        for num in FOUR_DIGIT_RE.findall(cells[1]):
            cid = f"CASE-{num}"
            if cid in cases and tag not in cases[cid]["matrix_tags"]:
                cases[cid]["matrix_tags"].append(tag)

    # 4) 导航：货架/参考分组 + 一句话提取方向
    nav = _read(NAVIGATION)
    h2 = h3 = ""
    for raw in nav.splitlines():
        line = raw.strip()
        if line.startswith("### "):
            h3 = line.lstrip("# ").strip()
        elif line.startswith("## "):
            h2 = line.lstrip("# ").strip()
            h3 = ""
        if "CASE-" not in line or not line.startswith("|"):
            continue
        cells = _cells(line)
        if len(cells) < 5:
            continue
        m = CASE_ID_RE.search(cells[0])
        if not m:
            continue
        cid = m.group(0)
        rec = cases.get(cid)
        if rec is None:
            continue
        group = h3 or h2
        if group and group not in rec["groups"]:
            rec["groups"].append(group)
        link = LINK_RE.search(cells[1])
        if link:
            if not rec["name"]:
                rec["name"] = link.group(1)
            if not rec["path"]:
                rec["path"] = "07-风格类型定义和案例/" + link.group(2).replace("\\", "/")
        if not rec["category"]:
            rec["category"] = cells[2]
        if not rec["price"]:
            rec["price"] = cells[3]
        # 导航 5 列时第 5 列为提取方向；7 列索引表不会出现在本文件
        direction = cells[4]
        if direction and direction not in rec["direction"]:
            rec["direction"] = (rec["direction"] + " " + direction).strip()

    return cases


def _split_terms(value: str):
    return [s.lower() for s in re.split(r"[\s,，、/]+", value or "") if s.strip()]


def resolve_primary_anchors(value: str):
    """把 --type/自然语言类型归一到第九节主类锚点；未命中画像时回退原词子串。"""
    q = (value or "").strip().lower()
    if not q:
        return []
    for _key, aliases, anchors in TYPE_PROFILE:
        if q == _key.lower() or _key.lower() in q or any(a in q for a in aliases):
            return anchors
    return [q]


def resolve_group_terms(value: str):
    """交叉分组/产区词扩展；未登记别名时原样返回。"""
    q = (value or "").strip().lower()
    if not q:
        return []
    terms = [q]
    for _key, syns in GROUP_SYNONYMS.items():
        if _key.lower() in q or any(s in q for s in syns):
            terms.extend(syns)
    return list(dict.fromkeys(t for t in terms if t))


def _cross_text(rec):
    # 交叉口径：导航分组 + 第八节矩阵标签 + 第九节产区/交叉列（不含唯一主类本身）
    return " ".join([
        rec.get("region", ""), " ".join(rec.get("groups", [])),
        " ".join(rec.get("matrix_tags", [])),
    ]).lower()


def _style_text(rec):
    # 视觉/手法语料：导航“提取方向” + 品牌品类 + 名称。
    # 注意：这是文本检索，不是逐案人工风格标签，召回以导航短评覆盖范围为限。
    return " ".join([
        rec.get("direction", ""), rec.get("category", ""), rec.get("name", "")
    ]).lower()


def search_cases(cases, type_=None, group=None, style=None, aroma=None,
                 region=None, price=None, keyword=None):
    """多条件 AND；同一维度内多词 OR。

    type_ 只匹配第九节唯一主类；group 匹配导航/矩阵/产区等交叉分组；
    style 匹配“提取方向”视觉语料；region 匹配产区列。
    """
    type_terms = resolve_primary_anchors(type_) if type_ else []
    group_terms = resolve_group_terms(group) if group else []
    style_terms = resolve_style_terms(style) if style else []
    aroma_terms = _split_terms(aroma)
    region_terms = resolve_group_terms(region) if region else []
    price_terms = _split_terms(price)
    kw_terms = _split_terms(keyword)

    out = []
    for cid in sorted(cases):
        rec = cases[cid]
        primary = rec.get("primary", "").lower()
        cross = _cross_text(rec)
        sty = _style_text(rec)
        aroma_text = (rec.get("aroma", "") + " " + rec.get("category", "")).lower()
        price_text = (rec.get("price", "") + " " + rec.get("category", "")).lower()
        all_text = " ".join([
            primary, cross, sty, price_text, rec.get("status", ""),
            rec.get("name", ""), rec.get("direction", ""),
        ]).lower()

        def hit_any(terms, text):
            return (not terms) or any(t in text for t in terms)

        if not hit_any(type_terms, primary):
            continue
        if not hit_any(group_terms, cross):
            continue
        if not hit_any(style_terms, sty):
            continue
        if not hit_any(aroma_terms, aroma_text):
            continue
        if not hit_any(region_terms, cross):
            continue
        if not hit_any(price_terms, price_text):
            continue
        if not hit_any(kw_terms, all_text):
            continue
        out.append(rec)
    return out


def detect_auto_type(query: str):
    """自然语言同时出现“找案例意图 + 明确主类词”时返回归一类型 key，否则 None。"""
    q = query.lower()
    if not any(w in q for w in LIST_INTENT_WORDS):
        return None
    for key, aliases, _anchors in TYPE_PROFILE:
        if key.lower() in q or any(a in q for a in aliases):
            return key
    return None


def format_case(rec, as_json=False):
    if as_json:
        return rec
    tags = " / ".join([t for t in [rec.get("primary")] + rec.get("groups", []) if t])
    price = rec.get("price", "") or "价格待核"
    return (f"{rec['id']} {rec.get('name','')}\n"
            f"    分类：{tags or '主类待补'}｜{rec.get('aroma','香型待核')}｜{rec.get('region','产区待核')}\n"
            f"    价格：{price}\n"
            f"    文件：{rec.get('path','')}")


def list_types(cases):
    primary, groups, matrix = {}, {}, {}
    for rec in cases.values():
        if rec.get("primary"):
            primary[rec["primary"]] = primary.get(rec["primary"], 0) + 1
        for g in rec.get("groups", []):
            groups[g] = groups.get(g, 0) + 1
        for t in rec.get("matrix_tags", []):
            matrix[t] = matrix.get(t, 0) + 1
    lines = ["【唯一主类（第九节，一案一类）】"]
    for k, v in sorted(primary.items(), key=lambda x: -x[1]):
        lines.append(f"  {v:>2}  {k}")
    lines.append("\n【导航分组（可交叉重复）】")
    for k, v in sorted(groups.items(), key=lambda x: -x[1]):
        lines.append(f"  {v:>2}  {k}")
    lines.append("\n【第八节交叉矩阵标签】")
    for k, v in sorted(matrix.items(), key=lambda x: -x[1]):
        lines.append(f"  {v:>2}  {k}")
    lines.append("\n视觉风格族见 --list-styles（关键词画像，非人工逐案标签）；"
                 "也可用 --style 直接检索 青花、书法、极简、国潮、浮雕、插画、盲盒、透明、红金。")
    return "\n".join(lines)


def list_styles(cases):
    lines = ["【视觉风格族画像 · 按导航“提取方向”文本命中，一案可命中多族】"]
    for family, words in STYLE_PROFILE:
        ids = []
        for cid in sorted(cases):
            sty = _style_text(cases[cid])
            if any(w.lower() in sty for w in words):
                ids.append(cid.replace("CASE-", ""))
        preview = "、".join(ids[:10]) + ("…" if len(ids) > 10 else "")
        lines.append(f"  {len(ids):>2}  {family:<16} {preview}")
    lines.append("\n说明：未命中不代表该案例无此风格，只表示导航短评未出现对应词；"
                 "精确风格归属需在台账或独立风格标签文件中逐案标注。")
    return "\n".join(lines)


def _case_rows(query: str, cases=None):
    """具体案例名/编号直查。"""
    if cases is None:
        cases = load_cases()
    q = query.lower()
    out = []
    for cid, rec in cases.items():
        hay = " ".join([cid, rec.get("name", ""), rec.get("category", ""),
                        rec.get("primary", "")]).lower()
        hit = None
        if cid.lower() in q:
            hit = cid
        elif rec.get("name") and rec["name"].lower() in q:
            hit = rec["name"]
        else:
            for token in re.split(r"[\s·/]+", rec.get("name", "")):
                token = token.strip()
                if len(token) >= 2 and token.lower() in q:
                    hit = token
                    break
        if hit and rec.get("path"):
            out.append({
                "path": rec["path"],
                "reason": f"{rec.get('name','')} · {rec.get('primary','') or rec.get('category','')} · {rec.get('status','')}（命中：{hit}；证据与授权以正文为准）",
                "hits": [hit],
            })
    return out


def candidates(query: str, cases=None):
    q = query.lower().strip()
    scored = {}
    for words, rel, reason in ROUTES:
        hits = [w for w in words if w.lower() in q]
        if hits:
            prev = scored.get(rel)
            score = len(hits)
            if prev is None or score > prev[0]:
                scored[rel] = (score, {"path": rel, "reason": reason, "hits": hits})
    rows = [item[1] for item in sorted(scored.values(), key=lambda x: -x[0])]

    if cases is None:
        cases = load_cases()
    rows.extend(_case_rows(q, cases))

    # 自然语言“找某类案例”：追加该主类/分组案例
    auto_type = detect_auto_type(q)
    if auto_type:
        matched = search_cases(cases, type_=auto_type)
        for rec in matched:
            rows.append({
                "path": rec.get("path", ""),
                "reason": f"[{auto_type}类] {rec.get('name','')} · {rec.get('primary','')} · {rec.get('price','')}",
                "hits": [auto_type],
            })

    if not rows:
        rows.append({"path": FALLBACK, "reason": "未匹配到专门文档，请先明确品类、部件、阶段或合规问题", "hits": []})
    return rows


def recommend(query: str):
    return [r["path"] for r in candidates(query)]


def self_test():
    missing = [rel for _, rel, _ in ROUTES if not (ROOT / rel).is_file()]
    if missing:
        raise FileNotFoundError("路由目标不存在: " + ", ".join(missing))
    if not (ROOT / FALLBACK).is_file():
        raise FileNotFoundError("兜底文件不存在: " + FALLBACK)

    cases = load_cases()
    if len(cases) < 57:
        raise AssertionError(f"第九节/台账解析案例数不足 57：{len(cases)}")

    # 每个案例必须有主类和可打开文件
    no_primary = [cid for cid, r in cases.items() if not r.get("primary")]
    if no_primary:
        raise AssertionError("第九节缺少主类: " + ",".join(no_primary))
    missing_files = [r["path"] for r in cases.values()
                     if not r.get("path") or not (ROOT / r["path"]).is_file()]
    if missing_files:
        raise FileNotFoundError("案例文件不存在: " + "; ".join(missing_files[:5]))

    # 锁定“潮牌”与“文创 IP”拆分：潮牌含 0001/0056，文创恰为 0054/0055/0057
    trendy = {r["id"] for r in search_cases(cases, type_="潮牌")}
    if not {"CASE-0001", "CASE-0056"} <= trendy:
        raise AssertionError("潮牌筛选缺少 CASE-0001/0056", trendy)
    cultural = {r["id"] for r in search_cases(cases, type_="文创")}
    if cultural != {"CASE-0054", "CASE-0055", "CASE-0057"}:
        raise AssertionError("文创主类集合应为 0054/0055/0057", cultural)
    # 主类筛选不得被“年轻饮品”等交叉分组污染
    if "CASE-0017" in trendy:
        raise AssertionError("低度参考案例不应进入潮牌唯一主类", trendy)

    # 交叉分组/产区：徽酒专区
    hui = {r["id"] for r in search_cases(cases, group="徽酒")}
    if "CASE-0018" not in hui:
        raise AssertionError("徽酒交叉分组缺少 CASE-0018", hui)

    # 宴席同义词、风格关键词、香型/产区
    banquet = {r["id"] for r in search_cases(cases, type_="婚宴")}
    if "CASE-0012" not in banquet:
        raise AssertionError("婚宴别名未命中宴席案例", banquet)
    qinghua = {r["id"] for r in search_cases(cases, style="青花")}
    if not ({"CASE-0019", "CASE-0020"} & qinghua):
        raise AssertionError("青花风格检索未命中青花郎/青花汾", qinghua)
    # 标准风格族全名应扩展到族内检索词（国潮文创 → 国潮）
    guochao = {r["id"] for r in search_cases(cases, style="国潮文创")}
    if "CASE-0001" not in guochao:
        raise AssertionError("风格族“国潮文创”未扩展命中 CASE-0001", guochao)
    jiangxiang_qian = search_cases(cases, aroma="酱香", region="黔")
    if not any(r["id"] == "CASE-0009" for r in jiangxiang_qian):
        raise AssertionError("酱香+黔酒联合筛选未命中飞天茅台")

    # 自然语言找案例意图
    auto = recommend("潮牌案例有哪些")
    if not any("CASE-0001" in p for p in auto):
        raise AssertionError("自然语言类型案例未追加", auto)

    # 文档路由回归
    queries = {
        "白酒瓶型三视图尺寸标注": "02-瓶型与容器造型/02",
        "标签印前拼版出血条码": "03-标签与版面排版/01",
        "商用字体版权授权": "03-标签与版面排版/02",
        "刀版尺寸链DFM白样": "11-结构与刀版/刀版图层与DFM",
        "食品标识法规和GB标准": "10-法规与标准库/",
        "交付齐套清单": "12-白酒包装设计项目/项目模板/04",
        "AI提示词日志": "12-白酒包装设计项目/项目模板/05",
        "评审评分维度": "08-设计评估与人工门禁/评审标准",
        "g7签样首件放行": "08-设计评估与人工门禁/门禁规则",
        "材料成本与起订量": "04-材料工艺与供应链/",
        "zzzz无意义查询": FALLBACK,
    }
    for query, prefix in queries.items():
        found = recommend(query)
        if not any(p.replace("\\", "/").startswith(prefix) for p in found):
            raise AssertionError((query, prefix, found))

    print(f"OK: {len(cases)} 个案例解析、类型/风格/香型/产区筛选与 {len(queries)} 组路由回归通过，{len(ROUTES)} 条文档路由。")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("query", nargs="*", help="设计任务关键词（自然语言路由）")
    parser.add_argument("--type", "-t", help="按第九节唯一主类筛选，如 潮牌、文创、宴席、商务、生肖、光瓶、低度、养生")
    parser.add_argument("--group", "-g", help="按交叉分组/产区/专题筛选，如 徽酒、川酒、环保、出海、封坛定制")
    parser.add_argument("--style", "-s", help="按视觉手法关键词筛选（匹配导航提取方向），如 青花、书法、极简、国潮、浮雕、盲盒")
    parser.add_argument("--aroma", help="按香型筛选，如 酱香、浓香、清香")
    parser.add_argument("--region", help="按产区筛选，如 徽酒、川酒、黔酒、晋酒")
    parser.add_argument("--price", help="按价格带文本筛选，如 光瓶、百元、高端")
    parser.add_argument("--keyword", "-k", help="跨字段任意关键词")
    parser.add_argument("--list-types", action="store_true", help="列出全部主类、分组与交叉标签计数")
    parser.add_argument("--list-styles", action="store_true", help="列出视觉风格族画像及文本命中案例")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--self-test", action="store_true", help="运行内置自测")
    args = parser.parse_args(argv)

    if args.self_test:
        self_test()
        return 0

    cases = load_cases()

    if args.list_types:
        print(list_types(cases))
        return 0

    if args.list_styles:
        print(list_styles(cases))
        return 0

    if any([args.type, args.group, args.style, args.aroma, args.region,
            args.price, args.keyword]):
        matched = search_cases(
            cases, type_=args.type, group=args.group, style=args.style,
            aroma=args.aroma, region=args.region, price=args.price,
            keyword=args.keyword)
        if args.json:
            print(json.dumps(matched, ensure_ascii=False, indent=2))
        else:
            cond = " ".join(f"{k}={v}" for k, v in [
                ("主类", args.type), ("交叉分组", args.group), ("风格", args.style),
                ("香型", args.aroma), ("产区", args.region), ("价格", args.price),
                ("关键词", args.keyword)] if v)
            print(f"筛选条件：{cond or '无'}；命中 {len(matched)} 个案例\n")
            for rec in matched:
                print(format_case(rec))
                print()
        return 0

    if not args.query:
        parser.error("请输入任务关键词，或使用 --type/--style/--list-types/--self-test")

    rows = candidates(" ".join(args.query), cases)
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        for row in rows:
            hits = ("（命中：" + "、".join(row["hits"]) + "）") if row["hits"] else ""
            print(f"{row['path']}\n    {row['reason']}{hits}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
