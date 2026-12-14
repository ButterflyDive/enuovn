# -*- coding: utf-8 -*-
"""图框窗口去重/分栋: 从图框视口的 ViewCenter+ViewHeight 框出真实平面区,
统计窗内 vs 窗外(图例/详图副本)。
用法:
  python 05_viewport_windows.py 图_dwg.xlsx                 # 只打印各视口窗口
  python 05_viewport_windows.py 图_dwg.xlsx --layers EM-强电  # 顺便按窗口统计该图层块
  python 05_viewport_windows.py a_dwg.xlsx b_dwg.xlsx c_dwg.xlsx --layers RC-LIGHT
        # 多文件(如各栋)合并窗口,看设备落在哪个文件的窗(尝试分栋)
注意: COM 的 Target 常返回 (0,0) 不可靠,必须用 DDC 导出的 ViewCenter。
"""
import argparse, sys, os, io, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load, xy, block_refs

def windows(df, drop_paper=True):
    """返回 [(x0,x1,y0,y1), ...] 模型空间窗口。"""
    vp = df[df["Description"].astype(str) == "<AcDbViewport>"]
    wins = []
    for _, r in vp.iterrows():
        num = r.get("Number")
        if drop_paper and (num is not None) and str(num) not in ("nan",) and float(num) == 1.0:
            continue  # 1号是图纸本身的纸张视口
        vc = r.get("ViewCenter"); vh = r.get("ViewHeight"); pw = r.get("Width"); ph = r.get("Height")
        p = xy(vc) if isinstance(vc, str) else None
        try:
            if p and vh and pw and ph:
                vh = float(vh); mw = vh * float(pw) / float(ph)
                wins.append((p[0]-mw/2, p[0]+mw/2, p[1]-vh/2, p[1]+vh/2))
        except Exception:
            pass
    return wins

def inwins(p, wins):
    if not p: return False
    for x0,x1,y0,y1 in wins:
        if x0<=p[0]<=x1 and y0<=p[1]<=y1: return True
    return False

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx", nargs="+")
    ap.add_argument("--layers", help="逗号分隔,按窗口统计这些图层的块(用第一个文件的块)")
    a = ap.parse_args()
    out = []
    allwins = []
    for x in a.xlsx:
        df = load(x); w = windows(df)
        out.append("%s : %d 窗口" % (os.path.basename(x), len(w)))
        for r in w: out.append("   X[%.0f,%.0f] Y[%.0f,%.0f]" % r)
        allwins += w
    if a.layers:
        df = load(a.xlsx[0]); br = block_refs(df)
        keep = set(a.layers.split(","))
        br = br[br["_layer"].isin(keep)]
        per = collections.Counter()
        for idx in br.index:
            p = xy(df.at[idx,"Position"])
            per["窗内" if inwins(p, allwins) else "窗外"] += 1
        out.append("\n按窗口统计 (图层 %s): 窗内=%d 窗外(图例/详图)=%d 总=%d" %
                   (a.layers, per["窗内"], per["窗外"], sum(per.values())))
    txt = "\n".join(out)
    io.open(a.xlsx[0] + ".windows.txt", "w", encoding="utf-8").write(txt)
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    print(txt)

if __name__ == "__main__":
    main()
