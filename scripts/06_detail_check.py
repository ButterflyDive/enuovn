# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
# -*- coding: utf-8 -*-
"""详图陷阱检测: 某类部件是"每间都画"还是"只画一个典型房间(详图)"?
把该块的 X 坐标按开间宽分箱,看散布在几个开间。
用法:
  python 06_detail_check.py 图_dwg.xlsx --name "$equip$00001489" --bin 3600
  python 06_detail_check.py 图_dwg.xlsx --layer EM-强电 --bin 3600
判读:
  有部件的开间数 ≈ 房间/商铺数  -> 全平面布点, 总数即真实总数
  只集中在 1-2 个开间          -> 是详图, 真实总数 = 详图数 × 房间数
"""
import argparse, sys, os, io, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load, xy, block_refs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx")
    ap.add_argument("--name", help="按真实块名筛")
    ap.add_argument("--layer", help="按图层筛")
    ap.add_argument("--bin", type=float, default=3600, help="开间宽(模型单位,常≈3600mm)")
    a = ap.parse_args()
    df = load(a.xlsx); br = block_refs(df)
    if a.name: br = br[br["_name"] == a.name]
    if a.layer: br = br[br["_layer"] == a.layer]
    xs = sorted(p[0] for p in (xy(v) for v in br["Position"]) if p)
    out = []
    if not xs:
        out.append("没有匹配的块。");
    else:
        out.append("匹配 %d 个; X 跨度 %.1f 米 (%.0f..%.0f)" % (len(xs), (xs[-1]-xs[0])/1000, xs[0], xs[-1]))
        hist = collections.Counter()
        for x in xs: hist[int((x-xs[0])//a.bin)] += 1
        out.append("\n按 %.0f 分箱:" % a.bin)
        for k in sorted(hist):
            out.append("  开间%3d : %3d  %s" % (k, hist[k], "#"*min(hist[k],60)))
        nz = sum(1 for v in hist.values() if v)
        out.append("\n有部件的开间数: %d" % nz)
        out.append("=> 若≈房间数: 全平面布点(总数即真实). 若只1-2个: 是详图(真实总数=详图数×房间数).")
    txt = "\n".join(out)
    io.open(a.xlsx + ".detailcheck.txt", "w", encoding="utf-8").write(txt)
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    print(txt)

if __name__ == "__main__":
    main()
