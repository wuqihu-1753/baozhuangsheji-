#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""仓库结构与规范文件检查。

在项目根目录执行：python 维护工具/check_repo.py
只使用 Python 标准库；检查：
1. 根导航、变更日志、链路目录与各知识库目录是否齐备；
2. 当前规范文件清单中的文件是否存在；
3. 当前文档本地链接、案例一致性与修订备份指纹。
"""

import csv
import hashlib
import json
from collections import Counter
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "09-品牌叙事与瓶盒协同/README.md",
    "12-白酒包装设计项目/项目模板/README.md",
    "README.md",
    "CHANGELOG.md",
    "00-设计链路/01-跨系统配合链路.md",
    "00-设计链路/02-包装与酒瓶设计流程规范.md",
    "00-设计链路/03-设计规范与数字资产前置原则.md",
    "00-设计链路/04-大模型协作与案例分析引导.md",
    "00-设计链路/05-全局术语与系统边界速查.md",
    "05-VSCF视觉风格克隆/README.md",
    "05-VSCF视觉风格克隆/AI视觉风格克隆体系说明文档_VSCF.md",
    "05-VSCF视觉风格克隆/00-风格系统说明.md",
    "05-VSCF视觉风格克隆/01-风格克隆与迁移方法.md",
    "05-VSCF视觉风格克隆/03-风格库/00-风格库索引.md",
    "05-VSCF视觉风格克隆/03-风格库/风格档案模板.md",
    "05-VSCF视觉风格克隆/04-字段参数词典.md",
    "01-品牌定位与受众调研/00-概念定义与分类.md",
    "02-瓶型与容器造型/00-概念定义与分类.md",
    "03-标签与版面排版/00-概念定义与分类.md",
    "04-材料工艺与供应链/00-概念定义与分类.md",
    "06-包装结构与开箱体验/00-概念定义与分类.md",
    "07-风格类型定义和案例/案例分类体系.md",
    "07-风格类型定义和案例/案例类型库/瓶型造型类型卡.md",
    "07-风格类型定义和案例/案例类型库/标签版面类型卡.md",
    "07-风格类型定义和案例/案例类型库/礼盒结构类型卡.md",
    "07-风格类型定义和案例/案例类型库/风格类型卡.md",
    "12-白酒包装设计项目/00-项目索引与建档规范.md",
]

REQUIRED_DIRS = [
    "00-设计链路",
    "01-品牌定位与受众调研",
    "02-瓶型与容器造型",
    "03-标签与版面排版",
    "04-材料工艺与供应链",
    "05-VSCF视觉风格克隆",
    "06-包装结构与开箱体验",
    "07-风格类型定义和案例",
    "08-设计评估与人工门禁",
    "09-品牌叙事与瓶盒协同",
    "12-白酒包装设计项目",
    "10-法规与标准库",
    "11-结构与刀版",
    "维护工具",
    "修订记录",
]

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def check_required() -> list[str]:
    errors: list[str] = []
    for d in REQUIRED_DIRS:
        if not (ROOT / d).is_dir():
            errors.append(f"缺少目录：{d}")
    for f in REQUIRED_FILES:
        if not (ROOT / f).is_file():
            errors.append(f"缺少文件：{f}")
    return errors


def check_manifest() -> list[str]:
    manifest = ROOT / "维护工具/当前规范文件.json"
    try:
        entries = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"无法读取规范清单：{exc}"]
    if not isinstance(entries, list) or not all(isinstance(x, str) for x in entries):
        return ["规范清单应为路径数组"]
    expected = {"README.md", "CHANGELOG.md", "12-白酒包装设计项目/00-项目索引与建档规范.md",
                "维护工具/README.md", "维护工具/check_repo.py", "维护工具/当前规范文件.json"}
    modules = [d for d in REQUIRED_DIRS if re.match(r"^\d{2}-", d)]
    for folder in modules + ["12-白酒包装设计项目/项目模板"]:
        expected.update(p.relative_to(ROOT).as_posix() for p in (ROOT / folder).rglob("*")
                        if p.is_file() and p.suffix in {".md", ".json"})
    errors = [f"清单重复：{p}" for p, n in Counter(entries).items() if n > 1]
    errors.extend(f"规范未登记：{p}" for p in sorted(expected - set(entries)))
    errors.extend(f"规范文件缺失或超出范围：{p}" for p in sorted(set(entries) - expected))
    errors.extend(f"缺少文件：{p}" for p in expected if not (ROOT / p).is_file())
    return errors


def check_cases() -> list[str]:
    base = ROOT / "07-风格类型定义和案例"
    try:
        data = json.loads((base / "案例台账.json").read_text(encoding="utf-8"))
        index = (base / "案例索引.md").read_text(encoding="utf-8")
    except (OSError, ValueError) as exc:
        return [f"无法读取案例资料：{exc}"]
    if not isinstance(data, dict) or not isinstance(data.get("cases"), list):
        return ["台账缺少 cases 数组"]
    files = {p.relative_to(base).as_posix() for sub in ("竞品案例", "参考案例")
             for p in (base / sub).rglob("*.md") if p.name != "README.md"}
    rows = [tuple(s.strip() for s in line.strip().strip("|").split("|"))
            for line in index.splitlines() if re.match(r"^\s*\|\s*CASE-", line)]
    errors, seen, registered = [], set(), set()
    fields = "case_id name brand_category price_band entry_date file status copyright".split()
    for i, item in enumerate(data["cases"], 1):
        if not isinstance(item, dict) or not all(
            isinstance(item.get(k), str) and item[k].strip() for k in fields
        ):
            errors.append(f"案例第 {i} 条缺少文本字段")
            continue
        cid, path, name = item["case_id"], item["file"], item["name"]
        if not re.fullmatch(r"CASE-\d{4}", cid) or cid in seen:
            errors.append(f"案例编号重复或格式错误：{cid}")
        seen.add(cid)
        registered.add(path)
        if path not in files or not Path(path).name.startswith(cid + "-"):
            errors.append(f"案例路径或编号不符：{cid} {path}")
        for key in ("sources", "extract_dirs", "pending"):
            values = item.get(key)
            if (not isinstance(values, list) or (key != "pending" and not values)
                    or not all(isinstance(x, str) and x.strip() for x in values)):
                errors.append(f"{cid} 字段异常：{key}")
        if item["status"] not in ("待核", "部分待核", "已验证") or (
                item["status"] == "已验证" and item.get("pending")):
            errors.append(f"{cid} 核实状态异常")
        matches = [r for r in rows if r[0] == cid]
        if (len(matches) != 1 or len(matches[0]) != 7
                or matches[0][1] != f"[{name}]({path})"
                or matches[0][-2:] != (item["entry_date"], item["status"])):
            errors.append(f"索引与台账不一致：{cid}")
    errors.extend(f"案例文件未登记：{p}" for p in sorted(files - registered))
    errors.extend(f"索引多余编号：{cid}" for cid in {r[0] for r in rows} - seen)
    return errors


def check_archive() -> list[str]:
    base = ROOT / "修订记录/20261221-瓶盒协同"
    try:
        hashes = json.loads((base / "原件指纹.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"无法读取原件指纹：{exc}"]
    if not isinstance(hashes, dict) or not hashes:
        return ["原件指纹格式错误"]
    source = base / "原文件"
    actual = {p.relative_to(source).as_posix():
              hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
              for p in source.rglob("*") if p.is_file()}
    return [f"备份原件缺失或变化：{p}" for p in sorted(actual.keys() | hashes.keys())
            if actual.get(p) != hashes.get(p)]


CSV_SPECS = [
    ("10-法规与标准库/标准索引.csv", "std_id", "STD-", True,
     ["code", "title", "status", "scope"]),
    ("11-结构与刀版/结构索引.csv", "struct_id", "STRUCT-", True,
     ["family", "object", "confirmed"]),
    ("04-材料工艺与供应链/材料选型.csv", "mat_id", "MAT-", True,
     ["family", "candidate_use", "verify"]),
    ("08-设计评估与人工门禁/人工评估表.csv", "pack_id", None, False,
     ["维度", "证据", "1分", "3分", "5分"]),
]


def _read_csv(rel: str) -> tuple[list[str], list[dict]]:
    path = ROOT / rel
    if not path.is_file():
        return [], []
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        return (reader.fieldnames or []), list(reader)


def check_csv() -> list[str]:
    errors: list[str] = []
    for rel, id_col, prefix, unique, required in CSV_SPECS:
        header, rows = _read_csv(rel)
        if not header:
            errors.append(f"数据表缺失或为空：{rel}")
            continue
        missing = [c for c in [id_col, *required] if c not in header]
        if missing:
            errors.append(f"{rel} 缺少列：{', '.join(missing)}")
            continue
        ids: list[str] = []
        for row in rows:
            cid = (row.get(id_col) or "").strip()
            if not cid:
                errors.append(f"{rel} 存在空 {id_col} 行")
                continue
            if prefix and not cid.startswith(prefix):
                errors.append(f"{rel} 编号格式错误：{cid}")
            ids.append(cid)
            for col in required:
                if not (row.get(col) or "").strip():
                    errors.append(f"{rel} 中 {cid} 的 {col} 为空")
        if unique:
            dup = [x for x, n in Counter(ids).items() if n > 1]
            if dup:
                errors.append(f"{rel} 编号重复：{', '.join(dup)}")

    ds_dir = ROOT / "07-风格类型定义和案例/竞品案例"
    for ds in ds_dir.glob("*-数据集.csv"):
        header, rows = _read_csv(ds.relative_to(ROOT).as_posix())
        if not header or "case_id" not in header or "row_id" not in header:
            errors.append(f"案例数据集列缺失：{ds.name}")
            continue
        stem = ds.name.split("-数据集.csv")[0]
        for row in rows:
            cid = (row.get("case_id") or "").strip()
            if not re.fullmatch(r"CASE-\d{4}", cid):
                errors.append(f"{ds.name} 案例编号格式错误：{cid}")
            if not (row.get("row_id") or "").strip():
                errors.append(f"{ds.name} 存在空 row_id")
            if cid and not stem.startswith(cid):
                errors.append(f"{ds.name} 文件名与案例编号不符：{cid}")
    return errors


def check_links() -> list[str]:
    errors: list[str] = []
    md_files = [p for p in ROOT.rglob("*.md") if p.relative_to(ROOT).parts[0] not in {"_ref_xinxin", "修订记录", ".git"}]
    for md in md_files:
        text = md.read_text(encoding="utf-8", errors="replace")
        for raw in LINK_RE.findall(text):
            target = unquote(raw.split("#", 1)[0].strip())
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (md.parent / target).resolve()
            if not resolved.exists():
                errors.append(f"失效本地链接：{md.relative_to(ROOT)} -> {target}")
    return errors


def main() -> int:
    errors: list[str] = []
    errors += check_required()
    errors += check_manifest()
    errors += check_cases()
    errors += check_csv()
    errors += check_archive()
    errors += check_links()

    if errors:
        print("仓库检查未通过：")
        for e in errors:
            print(f"  - {e}")
        return 1

    print("仓库结构、规范清单、案例、备份与本地链接检查通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
