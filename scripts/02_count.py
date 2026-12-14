# -*- coding: utf-8 -*-
"""方法①数据直读: 按真实块名(BlockTableRecord)+图层 统计图块。
用法:
  python 02_count.py 图_dwg.xlsx                      # 全部块名×图层 直方图
  python 02_count.py 图_dwg.xlsx --by layer           # 只按图层汇总
  python 02_count.py 图_dwg.xlsx --layers EM-强电,RC-LIGHT   # 只看这些图层
  python 02_count.py 图_dwg.xlsx --map map.json        # map.json: {"块名":"设备类型"} 汇总到类型
输出 UTF-8 到 stdout 和同名 .count.txt(避免控制台中文乱码)。
"""
import argparse, json, io, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load, block_refs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx")
    ap.add_argument("--by", choices=["name","layer","both"], default="both")
    ap.add_argument("--layers", help="逗号分隔,只统计这些图层")
    ap.add_argument("--map", help="块名->类型 的 json")
    a = ap.parse_args()
    df = load(a.xlsx); br = block_refs(df)
    if a.layers:
        keep = set(a.layers.split(",")); br = br[br["_layer"].isin(keep)]
    out = []
    if a.map:
        m = json.load(open(a.map, encoding="utf-8"))
        cnt = collections.Counter()
        for nm in br["_name"]:
            t = m.get(nm)
            if t: cnt[t] += 1
        out.append("=== 按类型(map)汇总 ===")
        for t, c in cnt.most_common(): out.append("  %5d  %s" % (c, t))
        unmapped = collections.Counter(nm for nm in br["_name"] if nm not in m)
        out.append("\n--- 未映射块名(top30,可补进map) ---")
        for nm, c in unmapped.most_common(30): out.append("  %5d  %s" % (c, nm))
    else:
        if a.by in ("layer","both"):
            out.append("=== 按图层 ===")
            for L, c in br["_layer"].value_counts().items(): out.append("  %5d  %s" % (c, L))
        if a.by in ("name","both"):
            out.append("\n=== 按真实块名(BlockTableRecord) ===")
            for nm, c in br["_name"].value_counts().head(80).items(): out.append("  %5d  %s" % (c, nm))
    txt = "\n".join(out)
    io.open(a.xlsx + ".count.txt", "w", encoding="utf-8").write(txt)
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    print(txt); print("\n(已存", a.xlsx + ".count.txt", ")")

if __name__ == "__main__":
    main()
