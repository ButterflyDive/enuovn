---
name: dwg-quantity-takeoff
description: >-
  从 AutoCAD DWG 图纸提取部件/材料数量做工程量统计(算量/take-off),覆盖所有建筑专业——电气、给排水、建筑、结构、装修。
  当用户给了 .dwg/CAD 图并想"数一数有多少""算材料""统计图块/部件""做材料清单/BOM""核对数量""工程量"时,务必使用本技能,
  即使用户没明说"算量"也要触发(例如"这层楼需要多少灯""统计一下插座""管件有多少")。
  核心是"三方取证法":①数据直读(按真实块名+图层数) ②几何指纹匹配(认匿名块) ③渲染图例对比(定名/辨详图),
  外加图框窗口去重和"详图陷阱/图例陷阱"质检。不止电气——给排水的管件阀门洁具、建筑的门窗、结构的构件、装修的家具洁具同理适用。
---

# DWG 工程量取证统计 (三方取证法)

## 为什么需要它

DWG 是二进制图纸,设备/部件都以**图块(block reference)**为载体。算量的本质就是把图块按类型数清楚。难点有三个,本技能逐一破解:

1. **匿名块认不出**——动态块炸开/数组复制后块名变成 `A$C...`,连 EffectiveName 都读不出。
2. **图例/详图混进来**——图里除了真实平面,还并排画着图例表、典型房间大样、原始图/布置图副本,盲数会把这些算进去。
3. **多套图共用模型空间**——多栋/多层常画在同一模型里,无法按文件拆分。

算量最容易出错的不是"数不出",而是**数错了还以为对**。所以本技能强调取证(三个独立角度互相印证)和质检(详图陷阱、图例陷阱)。

## 工具:DwgExporter (首选,无需 AutoCAD)

> **装了 skill 跑不起来?先看 [`references/tooling.md`](references/tooling.md)** —— 列全所有外部依赖(DwgExporter / ODA File Converter / ezdxf / PyMuPDF / PaddleOCR)的用途、安装命令、本机踩过的坑。本 skill 只含方法+脚本,不含二进制工具,缺哪个装哪个。

DDC DwgExporter 把 DWG 每个实体导成 Excel 一行,**不开 AutoCAD、不要 Autodesk 许可**(个人/研究免费;**商用报价需接受其 EULA**,见 info@datadrivenconstruction.io)。

```
DwgExporter.exe "图纸.dwg"            # → 同目录 图纸_dwg.xlsx
DwgExporter.exe --sheets-to-pdf "x.dwg"  # 导每张布局为PDF(但图例太小,改用方法③重绘)
```

来源:`datadrivenconstruction/cad2data...` 仓库的 `DDC_WINDOWS_Converters/DDC_CONVERTER_DWG/`(约217MB,含ODA库)。
没有 DwgExporter 时退回 AutoCAD COM 自动化——坑很多,见 `references/com-fallback.md`。

批量转换用 `scripts/01_dwg_to_excel.py`(中文路径必须用 Python 跑,**别用 .ps1**——PowerShell 5.1 读含中文的脚本会乱码)。

## 先搞懂 DDC Excel 的关键列(读错列必数错)

| 列 | 含义 |
|---|---|
| `Description` | 实体类型:`<AcDbBlockReference>` `<AcDbText>` `<AcDbArc>` `<AcDbCircle>` `<AcDbLine>`… |
| `BlockTableRecord` | 块引用的**真实块名**。⚠️不是 `Name` 列——`Name` 恒为 "BlockReference" |
| `BlockId` | 实体属于哪个空间/块定义(`*Model_Space` / 块名)。用它把块定义的几何聚起来 |
| `Layer` | 图层(各专业最可靠的分类依据) |
| `Position` `Center` `Radius` `StartPoint`/`EndPoint` `StartAngle`/`EndAngle` | 几何(字符串 "x, y, z") |
| `ViewCenter` `ViewHeight` `Width` `Height` `Number` | 图框视口的视图参数(去重/分栋用) |

详见 `references/ddc-excel-columns.md`。

## 三方取证法

### 方法① 数据直读 —— 能认名的部件
按 `BlockTableRecord`(真实块名)+ `Layer` 分组计数。大多数部件直接出数。
→ `scripts/02_count.py <xlsx>`(可选 `--map 块名到类型.json`)

### 方法② 几何指纹匹配 —— 匿名块 `A$C...`
匿名块按其**几何组成**(各实体类型计数,如 `(Arc×16, Circle×1, Line×4)`)做"指纹",相同指纹 = 同一符号。用已知命名块(从图例认得的)的指纹去匹配匿名块归类。无命名孪生的,至少能确认"N 个同型",再用方法③渲染成图让人认。
→ `scripts/03_fingerprint.py <xlsx> --layers RC-LIGHT,... --known known.json`

### 方法③ 渲染对比 —— 定名 / 查图例 / 辨详图
**数据认不出时别死磕,把符号/图例渲染成图片看。** 从块定义的几何(line/arc/circle)按插入点平移重绘,叠加中文字(matplotlib + `Microsoft YaHei` 字体才显示中文)。三种用法:
- 渲染**单个匿名块** → 看它长什么样(常一眼认出);
- 渲染**图例区**(搜 "XX图例""图 例""名 称"等文字定位 bbox,把该区所有块按位置重绘)→ 得到权威的"符号↔名称"对照表;
- 渲染**可疑区域** → 判断那一簇到底是图例表还是典型房间大样。

### 方法④ 代理对象几何提取 —— 天正/鸿业 AcDbProxyEntity(给排水必备)
天正等插件的管线/设备在 DwgExporter 里只是一行 `<AcDbProxyEntity>`,几何读不到(管长量不出、平面渲不出)。代理对象其实缓存了 proxy graphics(线/弧/字),可取出:DWG→DXF(ODA File Converter 或 CAD 另存DXF,**别转T3**) → `ezdxf` 的 `proxy.virtual_entities()` 展开,按图层汇总管长/渲染。
→ `scripts/08_proxy_to_geom.py <dxf> [--layers PIPE-给水,...] [--xlsx 管长.xlsx] [--render a.png --window x0 x1 y0 y1]`
有天正时更简单:天正"图形导出→T3"炸开后直接跑 DwgExporter。详见 `references/disciplines.md` 给排水节。

→ `scripts/04_render.py <xlsx> block <块名> -o out.png`
→ `scripts/04_render.py <xlsx> legend <关键字> -o out.png`
→ `scripts/04_render.py <xlsx> -o out.png region x0=<x0> x1=<x1> y0=<y0> y1=<y1>`
  **负坐标必须用 `x0=` 形式且 `-o` 放 mode 前**(天正/给排水常把图例/大样放在大负坐标,如 -2.5e6;直接传 `-30000` 会被 argparse 当选项报错)。
  ⚠️ `04_render` 只重绘**块定义几何 + 文字**。给排水平面大量是 `AcDbProxyEntity`(天正/鸿业插件)和裸 polyline(墙/管),**不在块定义里 → region 渲染平面几乎空白**。给排水靠图层计数+图例+局部商铺/大样渲染,别指望整张平面渲得出来。

渲染完用 Read 看图片自己判断,或拿给用户确认(用户认识图、一秒就能定型号)。

## 去重与质检(不做必错)

### 图框窗口去重
图里常并排多套图 + 图例,原始块计数含重复。用图框视口的 `ViewCenter`+`ViewHeight` 框出真实平面区(COM 的 `Target` 常返回 (0,0) 不可靠,**一定用 DDC 导出的 ViewCenter**),只数窗内、排除图例/详图副本。
→ `scripts/05_viewport_windows.py`

### 同层多副本去重(给排水尤甚)
比图框去重更隐蔽的一种重复:**同一层平面被复制成多张系统分版图**(给水图/排水图/消防图/喷淋图),每张是同一底图副本只突出本系统。给排水**必做**,否则数量翻 2-4 倍。判定:按 X 坐标把块分成并排的"列/簇",逐列统计各图层块数,**若两列逐图层数字几乎一致 = 互为副本,只取最完整一份计数**。详见 `references/disciplines.md` 给排水节(实测某底商 相邻列数量接近、相邻洁具簇数量接近)。电气一般一层一图无此问题。

### 详图陷阱(最易错,差几十倍!)
**先问:平面是"每个房间都画"还是"只画一个典型房间(详图)"?** 把某类部件的 X 坐标按开间宽分箱:
- 散布在 N 个开间(≈房间数) → 全平面布点,**总数即真实总数**;
- 只集中在 1–2 个开间 → 是详图,**真实总数 = 详图数 × 房间数**。

不验证这一步,数量可能差几十倍。→ `scripts/06_detail_check.py <xlsx> --name <块名>`

### 图例陷阱
只出现在图例区(和"XX图例"文字、整齐表格在一起)、平面里没布点的部件 = **图例符号,实际安装 0 个**。用方法③渲染该区确认是图例表还是大样,别把图例当材料数。

### 多栋/多层共用模型 → 分栋做不到要诚实
若各栋/各层平面文件的图块直方图几乎相同(只差几个)→ 共用同一模型空间,**无法按文件拆分**。分栋只能靠各专业**系统图/总图**(逐栋不同)或图框视口范围;视口法常因多套副本叠加而拆不干净。**做不到就直说,给系统图规模 + 按比例估算**,别硬编数字。

## 各专业适配(方法通用,只换图层/块名)

工作流完全一样:先用方法③渲染该专业的**图例**拿到"符号↔名称"对照,再按 `BlockTableRecord`+`Layer` 数,最后窗口去重 + 详图/图例质检。各专业的图层命名习惯、优先权威来源见 `references/disciplines.md`:

- **电气**:`EM-强电/EM-弱电/EM-开关/EQUIP-安防/RC-LIGHT/EQUIP-箱柜` → 插座/开关/灯具/摄像头/配电箱
- **给排水**:管线/阀门/洁具/地漏/水表/管件(图层常 `W-/D-/给水/排水`);**管径靠标注文字,长度图上常没画线只能估**
- **建筑**:门/窗/楼梯/电梯——**门窗表(明细表)是权威来源,优先查表**再核平面
- **结构**:梁/柱/板/墙/钢筋——**构件表/配筋表优先**,平面多为标注
- **装修**:家具/洁具/灯具/造型/门窗——**清单与计价表(已计量,逐项照抄)+ 材料表/物料表优先**。⚠️清单/材料表常以 **OLE 嵌入对象**存放,DwgExporter 和文字提取读不出(只导 `<AcDbOle2Frame>` + 图框标题栏)→ **渲染对应 PDF 逐行读数**(PyMuPDF,合价=量×单价校验);且清单可能**只含拆除**,材料表 AREA 栏常"见图示"=只定材质不定量。详见 `references/disciplines.md` 装修节

## 出表:用 xlsxwriter,别用 openpyxl

本类环境 openpyxl 写 xlsx 常崩(`Fill() takes no arguments`,连默认空表都崩)。一律用 `pd.ExcelWriter(engine="xlsxwriter")`。每项标**精确度**和**取证依据**;模糊的写区间+原因;**做不到的诚实标注**(如管线长度)。模板见 `scripts/07_build_xlsx.py`。

## 算量边界(诚实)

数图块 = 数量统计,只是算量前半段。**导线/管线长度**:平面常只画符号不画连线,几何里量不到 → 只能按回路/标准估算,**不是实际敷设量,别包装成实测**。完整算量还需套定额。把能精确的精确出来,模糊的标区间+原因,物理上做不到的直说——这比给一堆假精确的数字有用得多。

## 典型工作顺序

1. `01_dwg_to_excel.py` 把所有 DWG 转成 Excel。
2. 看每个文件的块/层直方图(`02_count.py` 不带 map),建立全局认识 + 判断是否共用模型。
3. 方法③渲染图例 → 拿到"符号↔名称"对照(各专业第一步)。
4. 方法①按名+层数;方法②指纹收编匿名块;方法③给认不出的渲染定名。
5. 质检:详图陷阱(`06_detail_check.py`)、图例陷阱、窗口去重(`05_viewport_windows.py`)。
6. `07_build_xlsx.py` 出表,逐项标取证依据与精确度。

详见各脚本 `--help` 与 `references/`。
