#!/usr/bin/env python3
"""按任务关键词定位本仓库的方法文档与具体案例。

只做本地关键词路由，不联网、不替代人工判型与合规审核。
用法：
    python 维护工具/recommend_design.py 白酒瓶型三视图怎么标尺寸
    python 维护工具/recommend_design.py 潮牌案例 --json
    python 维护工具/recommend_design.py --self-test
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASE_LEDGER = ROOT / "07-风格类型定义和案例" / "案例台账.json"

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
    (["案例", "竞品", "风格分类", "潮牌", "潮流", "文创", "宴席", "商务", "光瓶", "价格带", "类型库", "风格定义", "酒盒风格", "酒瓶风格"],
     "07-风格类型定义和案例/案例分类体系.md", "先确定唯一主类，风格族仅作交叉标签；再查案例证据完整度"),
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


def _case_rows(query: str):
    """仅在命中具体案例名/编号/品类词时返回案例，避免泛查询灌入全部台账。"""
    if not CASE_LEDGER.is_file():
        return []
    try:
        data = json.loads(CASE_LEDGER.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return []
    q = query.lower()
    out = []
    for row in data.get("cases", []):
        hay = " ".join(str(row.get(k, "")) for k in
                       ("case_id", "name", "brand_category", "price_band")).lower()
        cid = str(row.get("case_id", "")).lower()
        name = str(row.get("name", "")).lower()
        hit = None
        if cid and cid in q:
            hit = cid
        elif name and name in q:
            hit = name
        else:
            # 品牌/品类短语（长度>=2）命中，如“汾酒”“侏罗纪”“冰雪”“观云”
            for token in name.replace(" · ", " ").split():
                token = token.strip()
                if len(token) >= 2 and token in q:
                    hit = token
                    break
        if hit and row.get("file"):
            out.append({
                "path": "07-风格类型定义和案例/" + row["file"].replace("\\", "/"),
                "reason": f"{row.get('name', '')} · {row.get('brand_category', '')} · {row.get('status', '')}（命中：{hit}；证据与授权以正文为准）",
                "hits": [hit],
            })
    return out


def candidates(query: str):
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
    rows.extend(_case_rows(q))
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
    if CASE_LEDGER.is_file():
        json.loads(CASE_LEDGER.read_text(encoding="utf-8-sig"))

    cases = {
        "白酒瓶型三视图尺寸标注": ["02-瓶型与容器造型/02"],
        "建模渲染效果图灯光": ["02-瓶型与容器造型/01"],
        "标签印前拼版出血条码": ["03-标签与版面排版/01"],
        "商用字体版权授权": ["03-标签与版面排版/02"],
        "刀版尺寸链DFM白样": ["11-结构与刀版/刀版图层与DFM"],
        "食品标识法规和GB标准": ["10-法规与标准库/"],
        "潮牌文创案例怎么分类": ["07-风格类型定义和案例/"],
        "交付齐套清单": ["12-白酒包装设计项目/项目模板/04"],
        "AI提示词日志": ["12-白酒包装设计项目/项目模板/05"],
        "评审评分维度": ["08-设计评估与人工门禁/评审标准"],
        "g7签样首件放行": ["08-设计评估与人工门禁/门禁规则"],
        "材料成本与起订量": ["04-材料工艺与供应链/"],
        "zzzz无意义查询": [FALLBACK],
    }
    for query, prefixes in cases.items():
        found = recommend(query)
        for prefix in prefixes:
            if not any(p.replace("\\", "/").startswith(prefix) for p in found):
                raise AssertionError((query, prefix, found))

    # 具体案例名应路由到 07 正文
    found = recommend("侏罗纪汾酒案例")
    if not any("CASE-0001" in p for p in found):
        raise AssertionError(("案例直查失败", found))

    print(f"OK: {len(cases)} 组路由查询 + 案例直查通过，{len(ROUTES)} 条文档路由。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="*", help="设计任务关键词")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--self-test", action="store_true", help="运行内置自测")
    args = parser.parse_args()

    if args.self_test:
        self_test()
    elif not args.query:
        parser.error("请输入任务关键词，或使用 --self-test")
    else:
        rows = candidates(" ".join(args.query))
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=2))
        else:
            for row in rows:
                hits = ("（命中：" + "、".join(row["hits"]) + "）") if row["hits"] else ""
                print(f"{row['path']}\n    {row['reason']}{hits}")
