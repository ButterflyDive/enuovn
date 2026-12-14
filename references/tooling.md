# 依赖工具与安装(装了 skill 跑不起来先看这页)

本 skill 只含**方法和脚本**,不含二进制工具。脚本依赖以下外部程序/库,**未装会直接报错**。按需安装(大多数算量只要前 3 个;OCR 抄清单才要 PaddleOCR)。

## 必备

| 工具 | 用途 | 安装 / 获取 | 验证 |
|---|---|---|---|
| **Python 3.11** | 跑所有脚本 | 系统已带即可 | `python --version` |
| **DwgExporter** (DDC) | DWG→Excel,**无需 AutoCAD** | DataDrivenConstruction `cad2data` 仓库的 `DDC_WINDOWS_Converters/DDC_CONVERTER_DWG/DwgExporter.exe`(~217MB,含 ODA 库)。⚠️ Community 版仅个人/研究免费,**商用需付费 EULA**(info@datadrivenconstruction.io) | `DwgExporter.exe "x.dwg"` 出 `x_dwg.xlsx` |
| **pandas + xlsxwriter** | 读导出表 / 出清单 | `pip install pandas xlsxwriter` | —— |

> ⚠️ **本机 openpyxl 写 xlsx 会崩**(`Fill() takes no arguments`)→ 出表一律 `pd.ExcelWriter(engine="xlsxwriter")`,别用 openpyxl。

## 按需(代理对象 / 管线长度 / 大图)

| 工具 | 用途 | 安装 |
|---|---|---|
| **ODA File Converter** | DWG→DXF(免费免 AutoCAD),给排水/天正代理对象、大图转换 | 官网下载 MSI;静默免管理员装:`msiexec /i ODAFileConverter.msi MSIINSTALLPERUSER=1 /qn` |
| **ezdxf 1.4.x** | 读 DXF / 量多段线长 / 渲染 / `odafc` 直读 DWG | `pip install ezdxf` |
| **PyMuPDF (fitz)** | 渲染 PDF 图纸/清单为高清 PNG(`scripts` 里渲染清单用) | `pip install pymupdf` |

## OCR(只有要把 OLE/光栅清单自动抄成表才装 —— 装修 `08.清单与计价表` 这类)

> 背景:装修的"清单与计价表"、材料表常以 **OLE 嵌入对象**存放,DwgExporter 和 PDF 文字层都读不出(只有图框标题栏有字),表体是光栅图。**渲染成 PNG 后用 OCR 抄数**,再用 合价=量×单价 自洽校验。详见 `disciplines.md` 装修节。

```
pip install paddlepaddle paddleocr      # 基础 OCR(det+rec),足够读清单
```

**实测 4 个坑(Win10 + Python3.11 + paddlepaddle 3.3.1 / paddleocr 3.7.0,务必照做):**

1. **别用 PP-StructureV3 全家桶**。它要额外 `pip install "paddlex[ocr]"`,且加载版面/表格/公式/图表一大堆模型、首跑从百度服务器下载常 SSL 崩。**基础 `PaddleOCR(lang="ch")` 拿带坐标的文字框 + 自己按 y 聚行/按 x 排列就够**(见 `scripts/09_ocr_table.py`)。
2. **模型下载走 ModelScope,别走默认百度源**(`paddle-model-ecology.bj.bcebos.com` 从国内/代理常 `SSLEOFError`):跑前 `set/export PADDLE_PDX_MODEL_SOURCE=modelscope`(`pip install paddleocr` 已带 modelscope 包)。
3. **paddlepaddle 3.3.1 CPU 的 oneDNN+PIR 执行器有 bug**:推理报 `NotImplementedError: ConvertPirAttribute2RuntimeAttribute not support [pir::ArrayAttribute<pir::DoubleAttribute>]` → **构造时传 `enable_mkldnn=False`**(env `FLAGS_use_mkldnn=0` 不生效,必须代码里传)。
4. **pip 装到一半被锁文件中断**会留下 `site-packages\~xxx` 残目录,下次装报 `WinError 5 拒绝访问`。删掉所有 `~*` 残目录再装:`Get-ChildItem $site -Filter "~*" -Directory | Remove-Item -Recurse -Force`。
5. 附带:paddle 会把 **numpy 升到 2.x**。本机 pandas/ezdxf 兼容,但若别的脚本崩在 numpy,留意版本。

## computer-use / 天正(自动化驱动不了的情况)

- 天正代理对象要管线长度 → 让用户在天正手动 `文件布图→图形导出→天正3(T3)` 炸开后再 DwgExporter(见 disciplines.md 给排水节)。
- ⚠️ AutoCAD/天正常**以管理员运行**,Windows UIPI 挡住 computer-use 键鼠、COM 报"需提升权限",**自动化驱动不了 → 让用户手点**,或重启为非管理员。

## 脚本清单(`scripts/`)
`01_dwg_to_excel` 转表 · `02_count` 块/层直方图 · `03_fingerprint` 匿名块指纹 · `04_render` 渲染块/图例/区域 · `05_viewport_windows` 图框去重 · `06_detail_check` 详图陷阱 · `07_build_xlsx` 出表 · `08_proxy_to_geom` 代理几何/管长 · `09_ocr_table` 清单 PNG→结构化行(PaddleOCR)


---

📡 Signals: [free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
