# free signals: https://194-242-56-10.sslip.io/m/gh
# -*- coding: utf-8 -*-
"""共享工具: 读 DDC 导出的 xlsx, 解析坐标/几何。各脚本 import 它。"""
import re, pandas as pd

GEOM_TYPES = {"<AcDbLine>","<AcDbPolyline>","<AcDbArc>","<AcDbCircle>","<AcDbEllipse>",
              "<AcDbSpline>","<AcDbText>","<AcDbMText>","<AcDbHatch>","<AcDbSolid>",
              "<AcDbPoint>","<AcDbAttributeDefinition>"}
TEXT_COLS = ["Text String","TextString","Contents","Text"]

def load(xlsx):
    """读 DDC 导出第一个 sheet。"""
    return pd.read_excel(xlsx, sheet_name=0)

def xy(v):
    """'x, y, z' -> (x,y);  失败返回 None。"""
    if not isinstance(v, str): return None
    n = re.findall(r'-?\d+\.?\d*', v)
    return (float(n[0]), float(n[1])) if len(n) >= 2 else None

def pt2(v):
    """同 xy 但返回 list, 给绘图用。"""
    try: return [float(x) for x in str(v).split(",")[:2]]
    except Exception: return None

def gettext(row):
    for c in TEXT_COLS:
        val = row.get(c)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""

def block_refs(df):
    """返回块引用子表, 附带 _name(真实块名) _layer。"""
    br = df[df["Description"].astype(str) == "<AcDbBlockReference>"].copy()
    br["_name"] = br["BlockTableRecord"].astype(str) if "BlockTableRecord" in br.columns else "?"
    br["_layer"] = br["Layer"].astype(str)
    return br

def block_def_signatures(df):
    """按 BlockId 把每个块定义的子实体几何聚成指纹签名。
    返回 {块名: 签名元组}，签名如 (('Arc',16),('Circle',1),('Line',4))。"""
    import collections
    desc = df["Description"].astype(str)
    bid = df["BlockId"].astype(str) if "BlockId" in df.columns else None
    if bid is None: return {}
    fp = collections.defaultdict(collections.Counter)
    for d, b in zip(desc, bid):
        if d in GEOM_TYPES:
            fp[b][d] += 1
    sig = {}
    for name, c in fp.items():
        sig[name] = tuple(sorted((k.strip("<>").replace("AcDb",""), v) for k, v in c.items()))
    return sig
