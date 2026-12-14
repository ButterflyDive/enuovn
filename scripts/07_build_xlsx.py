# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
# -*- coding: utf-8 -*-
"""出材料清单 Excel 的模板 —— 用 xlsxwriter(本类环境 openpyxl 写xlsx会崩)。
这是个可改的样例: 把 SHEETS 里的数据换成你统计出来的即可。每项带"精确度/取证依据"。
用法: python 07_build_xlsx.py 输出.xlsx
"""
import sys, pandas as pd

# —— 把这里换成你的统计结果 ——（每个 sheet = (DataFrame, 标题, 各列宽)）
材料清单 = pd.DataFrame([
 ["1","普通五孔插座","250V10A","247","精确","三方取证:窗内真实布点(总256含图例9)"],
 ["2","空调/防水插座","WP/BT 250V10A","29","精确","总32含图例3"],
 ["3","其它小类插座","带开关三极/冰箱等","0","精确","渲染图例确认=仅图例符号,平面未布点"],
 ["—","【合计】","主要电气部件","≈755","汇总","已用块名+图层+图框窗口去重;不含线缆长度"],
], columns=["序号","设备名称","规格","数量","精确度","取证依据"])

SHEETS = {
 "材料清单": (材料清单, "工程量材料清单 — 三方取证(块名+图层+图框窗口去重)", [6,22,22,10,14,46]),
}

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "材料清单.xlsx"
    with pd.ExcelWriter(out, engine="xlsxwriter") as xw:
        wb = xw.book
        tfmt = wb.add_format({"bold":True,"font_size":12,"font_color":"#1F4E78","font_name":"Microsoft YaHei"})
        hfmt = wb.add_format({"bold":True,"bg_color":"#1F4E78","font_color":"white","border":1,
                              "align":"center","valign":"vcenter","text_wrap":True,"font_name":"Microsoft YaHei"})
        cfmt = wb.add_format({"border":1,"valign":"vcenter","text_wrap":True,"font_name":"Microsoft YaHei","font_size":10})
        for name,(df,title,widths) in SHEETS.items():
            df.to_excel(xw, sheet_name=name, startrow=2, header=False, index=False)
            ws = xw.sheets[name]
            ws.merge_range(0,0,0,len(df.columns)-1, title, tfmt)
            for j,col in enumerate(df.columns):
                ws.write(1,j,col,hfmt); ws.set_column(j,j,widths[j],cfmt)
            ws.freeze_panes(2,0)
    print("saved", out)

if __name__ == "__main__":
    main()
