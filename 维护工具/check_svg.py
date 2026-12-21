#!/usr/bin/env python3
"""教学 SVG 图纸的轻量一致性检查（仅标准库）。

设计为“渐进严格”：
- 所有 SVG：XML 可解析、根节点为 svg、viewBox 合法、几何坐标有限且不明显越界。
- 仅当文件存在 id="CUT" / id="CREASE" 命名图层时，额外检查闭合切线轮廓与非零压线。
  早期未分层的教学示意图只做基础检查并给提示，不强制返工。

用法：
    python 维护工具/check_svg.py                 # 扫描 02、11 模块下全部 .svg
    python 维护工具/check_svg.py path/a.svg ... # 检查指定文件
    python 维护工具/check_svg.py --self-test
退出码：发现 ERROR 为 1，否则 0（WARN 不改变退出码）。
"""
import sys
from math import isfinite
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DIRS = ["02-瓶型与容器造型", "11-结构与刀版"]
NS = "{http://www.w3.org/2000/svg}"
TOL = 2.0  # 允许描边宽度等造成的轻微越界


def _local(tag: str) -> str:
    return tag.split("}", 1)[-1]


def _float_list(text):
    vals = []
    for chunk in (text or "").replace(",", " ").split():
        try:
            vals.append(float(chunk))
        except ValueError:
            return None
    return vals


def _points(el):
    raw = el.get("points")
    if raw is None:
        return None
    nums = _float_list(raw)
    if nums is None or len(nums) % 2:
        return None
    return list(zip(nums[0::2], nums[1::2]))


def check_svg_text(name: str, text: str, expect_dieline: bool = False):
    """返回 (errors, warnings, stats)。expect_dieline 时才要求 CUT/CREASE 图层。"""
    errors, warnings = [], []
    stats = {"polygons": 0, "polylines": 0, "lines": 0, "named_layers": []}
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        return [f"XML 解析失败: {exc}"], warnings, stats

    if _local(root.tag) != "svg":
        errors.append("根节点不是 <svg>")
        return errors, warnings, stats

    vb = _float_list(root.get("viewBox"))
    if not vb or len(vb) != 4:
        warnings.append("缺少合法 viewBox（应为 min-x min-y width height）")
        minx = miny = 0.0
        maxx = maxy = None
    else:
        minx, miny, w, h = vb
        if w <= 0 or h <= 0:
            errors.append(f"viewBox 宽高必须为正: {vb}")
            return errors, warnings, stats
        maxx, maxy = minx + w, miny + h

    def in_bounds(x, y):
        if maxx is None:
            return True
        return (minx - TOL) <= x <= (maxx + TOL) and (miny - TOL) <= y <= (maxy + TOL)

    # 命名图层
    layers = {}
    for g in root.iter(NS + "g"):
        gid = g.get("id")
        if gid:
            layers[gid] = g
            stats["named_layers"].append(gid)

    def check_geom(el, where):
        tag = _local(el.tag)
        if tag in ("polygon", "polyline"):
            pts = _points(el)
            if pts is None:
                errors.append(f"{where}: points 无法解析或坐标不成对")
                return
            if any(not (isfinite(x) and isfinite(y)) for x, y in pts):
                errors.append(f"{where}: 存在非有限坐标")
            elif any(not in_bounds(x, y) for x, y in pts):
                warnings.append(f"{where}: 坐标超出 viewBox 容差范围")
            if tag == "polygon":
                stats["polygons"] += 1
        elif tag == "line":
            try:
                x1, y1, x2, y2 = (float(el.get(k)) for k in ("x1", "y1", "x2", "y2"))
            except (TypeError, ValueError):
                errors.append(f"{where}: line 坐标缺失或非数字")
                return
            stats["lines"] += 1
            if not all(isfinite(v) for v in (x1, y1, x2, y2)):
                errors.append(f"{where}: 存在非有限坐标")
            elif not (in_bounds(x1, y1) and in_bounds(x2, y2)):
                warnings.append(f"{where}: 端点超出 viewBox 容差范围")

    for el in root.iter():
        if _local(el.tag) in ("polygon", "polyline", "line"):
            check_geom(el, _local(el.tag))

    # CUT 层：至少一个闭合多边形，顶点不重复
    if "CUT" in layers:
        cut_polys = [p for p in layers["CUT"].iter(NS + "polygon")]
        if not cut_polys:
            errors.append("存在 CUT 图层但没有闭合 polygon 切线轮廓")
        for i, poly in enumerate(cut_polys):
            pts = _points(poly) or []
            if len(pts) < 3:
                errors.append(f"CUT polygon #{i + 1} 少于 3 个顶点")
            elif len(set(pts)) < len(pts) - 1:
                # 允许首尾闭合点相同；其余重复视为异常
                body = pts[:-1] if pts[0] == pts[-1] else pts
                if len(set(body)) != len(body):
                    errors.append(f"CUT polygon #{i + 1} 存在重复顶点")

    # CREASE 层：压线不能是零长度
    if "CREASE" in layers:
        for i, line in enumerate(layers["CREASE"].iter(NS + "line")):
            try:
                x1, y1, x2, y2 = (float(line.get(k)) for k in ("x1", "y1", "x2", "y2"))
                if (x1, y1) == (x2, y2):
                    errors.append(f"CREASE line #{i + 1} 为零长度")
            except (TypeError, ValueError):
                pass  # 已在全局检查报错
        for i, pl in enumerate(layers["CREASE"].iter(NS + "polyline")):
            pts = _points(pl) or []
            if len(pts) < 2:
                errors.append(f"CREASE polyline #{i + 1} 少于两个点")
            elif all(a == b for a, b in zip(pts, pts[1:])):
                errors.append(f"CREASE polyline #{i + 1} 为零长度")

    if expect_dieline and not any(k in layers for k in ("CUT", "CREASE")):
        warnings.append("刀版文件未发现 CUT/CREASE 命名图层，仅完成基础良构检查（建议按 DFM 核对表分层）")

    return errors, warnings, stats


def check_file(path: Path):
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        return [f"无法读取: {exc}"], [], {}
    expect_dieline = "11-结构与刀版" in str(path)
    return check_svg_text(str(path), text, expect_dieline=expect_dieline)


def _self_test():
    good = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
      <g id="CUT"><polygon points="10,10 90,10 90,90 10,90"/></g>
      <g id="CREASE"><line x1="10" y1="50" x2="90" y2="50"/></g>
    </svg>'''
    errors, _, stats = check_svg_text("good", good)
    assert not errors, errors
    assert stats["polygons"] == 1 and stats["lines"] == 1

    bad_xml = "<svg viewBox='0 0 1 1'><g id='CUT'></svg>"
    errors, _, _ = check_svg_text("bad-xml", bad_xml)
    assert any("XML" in e for e in errors)

    bad_cut = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
      <g id="CUT"><polygon points="10,10 10,10 90,90"/></g></svg>'''
    errors, _, _ = check_svg_text("bad-cut", bad_cut)
    assert any("重复顶点" in e or "少于" in e for e in errors), errors

    zero_crease = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
      <g id="CREASE"><line x1="1" y1="1" x2="1" y2="1"/></g></svg>'''
    errors, _, _ = check_svg_text("zero-crease", zero_crease)
    assert any("零长度" in e for e in errors), errors

    print("OK: SVG 校验器 4 组内置用例通过。")


def main(argv):
    if "--self-test" in argv:
        _self_test()
        return 0

    if argv:
        files = [Path(a) for a in argv]
    else:
        files = []
        for d in DEFAULT_DIRS:
            files.extend(sorted((ROOT / d).rglob("*.svg")))

    if not files:
        print("未找到 SVG 文件。")
        return 0

    failed = 0
    for path in files:
        errors, warnings, stats = check_file(path)
        rel = path
        try:
            rel = path.relative_to(ROOT)
        except ValueError:
            pass
        if errors:
            failed += 1
            print(f"ERROR {rel}")
            for e in errors:
                print(f"   - {e}")
        elif warnings:
            print(f"WARN  {rel}：{warnings[0]}")
        else:
            layers = "/".join(stats.get("named_layers", [])) or "无命名层"
            print(f"OK    {rel}（{layers}）")

    print(f"\n检查 {len(files)} 个文件，其中 {failed} 个存在错误。")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
