#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""仓库结构与规范文件检查。

在项目根目录执行：python 维护工具/check_repo.py
只使用 Python 标准库；检查：
1. 根导航、变更日志、链路目录与各知识库目录是否齐备；
2. 当前规范文件清单中的文件是否存在；
3. 规范文档内相对链接是否指向已存在的本地文件。
"""

import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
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
    "07-竞品与案例库/案例分类体系.md",
    "07-竞品与案例库/案例类型库/瓶型造型类型卡.md",
    "07-竞品与案例库/案例类型库/标签版面类型卡.md",
    "07-竞品与案例库/案例类型库/礼盒结构类型卡.md",
    "07-竞品与案例库/案例类型库/风格类型卡.md",
    "10-白酒包装设计项目/00-项目索引与建档规范.md",
]

REQUIRED_DIRS = [
    "00-设计链路",
    "01-品牌定位与受众调研",
    "02-瓶型与容器造型",
    "03-标签与版面排版",
    "04-材料工艺与供应链",
    "05-VSCF视觉风格克隆",
    "06-包装结构与开箱体验",
    "07-竞品与案例库",
    "08-设计评估与人工门禁",
    "10-白酒包装设计项目",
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
    errors: list[str] = []
    manifest = ROOT / "维护工具" / "当前规范文件.json"
    if not manifest.is_file():
        return ["缺少维护工具/当前规范文件.json"]
    try:
        entries = json.loads(manifest.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"规范清单 JSON 解析失败：{exc}"]
    for rel in entries:
        if not (ROOT / rel).is_file():
            errors.append(f"规范清单登记但文件不存在：{rel}")
    return errors


def check_links() -> list[str]:
    errors: list[str] = []
    md_files = [p for p in ROOT.rglob("*.md") if "_ref_xinxin" not in p.parts]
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
    errors += check_links()

    if errors:
        print("仓库检查未通过：")
        for e in errors:
            print(f"  - {e}")
        return 1

    print("仓库结构、规范清单与本地链接检查通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
