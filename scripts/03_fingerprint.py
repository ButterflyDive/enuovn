# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
# -*- coding: utf-8 -*-
"""方法②几何指纹: 按块定义几何把匿名块(A$C...)归类,并匹配已知命名块。
用法:
  python 03_fingerprint.py 图_dwg.xlsx                          # 列出各块名的指纹
  python 03_fingerprint.py 图_dwg.xlsx --layers RC-LIGHT,EQUIP-照明   # 只看这些图层的块
  python 03_fingerprint.py 图_dwg.xlsx --known known.json        # known.json: {"块名":"类型"} 做指纹传播
逻辑: 相同几何签名=同一符号。已知命名块的签名传播给同签名的匿名块。
无命名孪生的匿名块会单列(再用 04_render.py 渲染定名)。
"""
import argparse, json, io, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load, block_refs, block_def_signatures

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx")
    ap.add_argument("--layers", help="逗号分隔图层过滤")
    ap.add_argument("--known", help="块名->类型 json")
    a = ap.parse_args()
    df = load(a.xlsx); sig = block_def_signatures(df); br = block_refs(df)
    if a.layers:
        br = br[br["_layer"].isin(set(a.layers.split(",")))]
    cnt = br["_name"].value_counts()
    known = json.load(open(a.known, encoding="utf-8")) if a.known else {}
    # 已知签名 -> 类型
    sig2type = {}
    for nm, t in known.items():
        s = sig.get(nm)
        if s: sig2type.setdefault(s, t)
    out = ["=== 块名 计数 / 指纹 / 归类 ==="]
    result = collections.Counter()
    for nm, c in cnt.items():
        s = sig.get(nm, ("?",))
        if nm in known:
            typ = known[nm]; how = "命名"
        elif s in sig2type:
            typ = sig2type[s] + "(指纹匹配)"; how = "指纹同已知"
        else:
            typ = "未识别"; how = "需渲染定名"
        result[typ] += c
        out.append("  %5d  %-16s %-22s %s" % (c, nm, str(s)[:40], typ))
    out.append("\n=== 归类汇总 ===")
    for t, c in result.most_common(): out.append("  %5d  %s" % (c, t))
    txt = "\n".join(out)
    io.open(a.xlsx + ".fingerprint.txt", "w", encoding="utf-8").write(txt)
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    print(txt); print("\n(已存", a.xlsx + ".fingerprint.txt", ")")

if __name__ == "__main__":
    main()
