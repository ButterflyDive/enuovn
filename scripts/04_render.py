# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
# -*- coding: utf-8 -*-
"""方法③渲染: 把块符号/图例区/任意区域从几何重绘成 PNG(带中文字),用 Read 看图认部件。
用法:
  python 04_render.py 图_dwg.xlsx block "A$C11255a00" -o sym.png      # 单个块符号
  python 04_render.py 图_dwg.xlsx legend "灯具图例" -o legend.png      # 图例区(按关键字自动框bbox)
  python 04_render.py 图_dwg.xlsx region 18000 60000 -18000 8000 -o area.png  # 指定区域
关键: rcParams 设 Microsoft YaHei 才显示中文。块符号画的是其块定义几何,按插入点平移。
"""
import argparse, os, sys, math, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Circle
import pandas as pd
from _common import load, xy, pt2, gettext
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei","SimSun","SimHei"]
plt.rcParams["axes.unicode_minus"] = False

def block_local_geom(df):
    """{块名: [('L',a,e)|('C',c,r)|('A',c,r,sa,ea), ...]} 局部几何(用于平移重绘)。"""
    desc = df["Description"].astype(str); bid = df["BlockId"].astype(str)
    g = collections.defaultdict(list)
    for i, d in zip(df.index, desc):
        b = bid[i]
        if d == "<AcDbLine>":
            a = pt2(df.at[i,"StartPoint"]); e = pt2(df.at[i,"EndPoint"])
            if a and e: g[b].append(("L", a, e))
        elif d == "<AcDbCircle>":
            c = pt2(df.at[i,"Center"]); r = df.at[i,"Radius"]
            if c and pd.notna(r): g[b].append(("C", c, float(r)))
        elif d == "<AcDbArc>":
            c = pt2(df.at[i,"Center"]); r = df.at[i,"Radius"]; sa = df.at[i,"StartAngle"]; ea = df.at[i,"EndAngle"]
            if c and pd.notna(r) and pd.notna(sa) and pd.notna(ea):
                g[b].append(("A", c, float(r), float(sa), float(ea)))
    return g

def draw_geom(ax, g, ox, oy):
    for e in g:
        if e[0] == "L": a, b = e[1], e[2]; ax.plot([a[0]+ox,b[0]+ox],[a[1]+oy,b[1]+oy],"k-",lw=0.6)
        elif e[0] == "C": c, r = e[1], e[2]; ax.add_patch(Circle((c[0]+ox,c[1]+oy), r, fill=False, lw=0.6))
        elif e[0] == "A":
            c, r, sa, ea = e[1:]; ax.add_patch(Arc((c[0]+ox,c[1]+oy), 2*r, 2*r, angle=0,
                                                   theta1=math.degrees(sa), theta2=math.degrees(ea), lw=0.6))

def render_region(df, defs, x0, x1, y0, y1, out, title, figsize=(13,9)):
    fig, ax = plt.subplots(figsize=figsize)
    desc = df["Description"].astype(str)
    br = df[desc == "<AcDbBlockReference>"]; btr = br["BlockTableRecord"].astype(str)
    for idx in br.index:
        p = xy(df.at[idx,"Position"])
        if not p or not (x0<=p[0]<=x1 and y0<=p[1]<=y1): continue
        g = defs.get(btr[idx])
        if g: draw_geom(ax, g, p[0], p[1])
    tx = df[desc.isin(["<AcDbText>","<AcDbMText>"])]
    for idx in tx.index:
        p = xy(df.at[idx,"Position"])
        if not p or not (x0<=p[0]<=x1 and y0<=p[1]<=y1): continue
        t = gettext(df.loc[idx])
        if t: ax.text(p[0], p[1], t[:18], fontsize=5, va="bottom")
    ax.set_aspect("equal"); ax.set_xlim(x0,x1); ax.set_ylim(y0,y1)
    ax.set_title(title, fontsize=12); ax.axis("off")
    plt.savefig(out, dpi=155, bbox_inches="tight"); plt.close(); print("saved", out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx"); ap.add_argument("-o","--out", default="render.png")
    sub = ap.add_argument
    ap.add_argument("mode", choices=["block","legend","region"])
    ap.add_argument("args", nargs="*")
    a = ap.parse_args()
    df = load(a.xlsx); defs = block_local_geom(df)
    if a.mode == "block":
        name = a.args[0]
        g = defs.get(name)
        if not g: print("块无几何或不存在:", name); return
        fig, ax = plt.subplots(figsize=(3,3)); draw_geom(ax, g, 0, 0)
        ax.set_aspect("equal"); ax.autoscale_view(); ax.set_title(name, fontsize=9); ax.axis("off")
        plt.savefig(a.out, dpi=140, bbox_inches="tight"); plt.close(); print("saved", a.out)
    elif a.mode == "region":
        # 给排水/天正常把图例/大样放在大负坐标。argparse 会把 -30000 当选项;
        # 用法用 '=' 形式避开: region x0=-30000 x1=500000 y0=-150000 y1=850000
        # 或直接传正常顺序的4个数(含负数也可,这里剥掉可能的 '--' 与 'x0=' 前缀)。
        raw = [t for t in a.args if t != "--"]
        nums = [t.split("=")[-1] for t in raw[:4]]
        x0,x1,y0,y1 = map(float, nums)
        render_region(df, defs, x0,x1,y0,y1, a.out, "region")
    elif a.mode == "legend":
        kw = a.args[0]
        desc = df["Description"].astype(str); tx = df[desc.isin(["<AcDbText>","<AcDbMText>"])]
        pts = []
        for idx in tx.index:
            t = gettext(df.loc[idx]); p = xy(df.at[idx,"Position"])
            if p and kw in t: pts.append(p)
        if not pts:
            print("没找到含'%s'的文字。先用 02_count 或直接 region 模式。" % kw); return
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        # 图例表通常在锚点右下方,给一个外扩 bbox
        x0, x1 = min(xs)-3000, max(xs)+25000
        y0, y1 = min(ys)-22000, max(ys)+3000
        render_region(df, defs, x0,x1,y0,y1, a.out, "图例: "+kw)

if __name__ == "__main__":
    main()
