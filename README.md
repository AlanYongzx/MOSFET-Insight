# MOSFET Insight V3.12 · 图表工作台

MOSFET Insight 是本地运行的 MOSFET 数据手册分析工具，支持参数提取、曲线数字化、器件对比、损耗与电热分析、ZVS 换流和 SOA 脉冲能力检查。

[下载 V3.12 本地版](https://github.com/AlanYongzx/MOSFET-Insight/releases/download/v3.12/MOSFET-Insight-V3.12-local.zip) · [更新说明](docs/release312.md) · [历史版本](CHANGELOG.md)

[在本机打开](http://127.0.0.1:8312/) · [ST 电容图](http://127.0.0.1:8312/?device=SCT015W120G3-4AG&figure=8) · [可交互的六图核验与全库结果](V3.12图表识别验证.html)

## 曲线标定 · 翻页与草稿

进入「曲线标定」，在精密标定区顶部点击上一页、下一页，或输入 PDF 页码并回车。全屏下保留同一工具栏。焦点在画布时可用 Page Up / Page Down。缩略图标出当前页、草稿和已存曲线。

从「目标曲线」选择图号，可跳到候选图框。IRF3205PbF 示例中，第 3 页有输出、转移特性与 RDS(on)，第 4 页有 Coss。请核对坐标、单位和测试条件，识别不全时可通过缩略图选页后手动框选。

同一浏览器、同一本地地址下，每个器件每页保留一份活动草稿，包括图框、基准、坐标、锁定状态和描点。切回页面时草稿优先。同页要做多条曲线时，请先预览并另存，再重新框选。清除草稿仅影响本页。浏览器草稿不随安装包迁移，清除站点数据会丢失草稿。

## 启动与数据

Windows 建议 Python 3.14 x64 和 py 启动器。完整解压至可写目录，双击「启动V3.12.cmd」。首次在新目录运行会联网安装依赖，需要保留命令窗口。已有环境可直接运行 `python start3.py`。如启动时提示端口被占用，请先关闭另一份服务。关闭服务后备份整个 data312 目录。不要将 MOS_DATA 指向旧库。浏览器内草稿和设置不会跨端口迁移。

开发工作区的 data312 由 V3.11 的 234 份记录独立复制，并加入 ST 专项手册。V3.10 的独立标注未自动合并。轻量 ZIP 不含原始 PDF 或器件库，使用者可自行下载 [ST SCT015W120G3-4AG](https://www.st.com/resource/en/datasheet/sct015w120g3-4ag.pdf) 并上传，报告离线可读。图表内容版权归原厂。

## 一张图如何校对

1. 上传或选择器件，点击「图表工作台」。图表目录按页码和图号定位。左侧是 PDF 原图，右侧是叠加预览。滚轮缩放，拖动平移。识别没有定位时，输入页码并选「＋ 手动框图」。
2. 核对绘图区四边，勿把图题、刻度文字或图例外框算进去。「调图框」可拖角点或重画。「按框读刻度」会更新轴证据。读取不到的轴保留原值，需手动核对。
3. 核对线性或对数坐标。查看「基准线」，用「对齐原图网格」将基准贴合到原图长线，再按轴拟合。可增加、拖动、删除或修改刻度。至少两点才能确定映射，建议至少三个分布较远的点。对数坐标必须大于零。
4. 缺线或调整过框时按「按框重新分线」。点彩色标签单独查看轨迹，核对名称和工况，尤其是交叉、急转弯和共起点位置。没有识别到轨迹时请新建曲线，补描两个以上不同横坐标的点。修正点模式可拖动或按方向键微调，Shift 更细。
5. 点击「保存整图」后可下载 CSV。保存前的编辑只在当前器件会话中暂存。自动图的「还原」会清除本图修订，手动图可删除。删除器件会清除其图表记录。
6. 要把单线交给已有流程，选择曲线后用「送到曲线标定」，再预览并另存。支持 ID–VDS、ID–VGS、温度导通电阻、Coss、Qoss、Eoss 的已有单位。整图记录不自动用于损耗、ZVS 或 SOA 计算。开关能量和其他类型可导出 CSV。

## 方法与开源参考

- [PDFFigures 2](https://github.com/allenai/pdffigures2) 的图题邻域与互斥分配思路用于多图定位。实现结合长线连通域、图题上下布局、全页一对一匹配及轴语义检查。
- [ChartExtractor 标定实现](https://github.com/ov9bo/ChartExtractor/blob/a07b3a77fdadbd8315a30dc22e5dc21408a69a98/src/chart_extractor/calibration.py) 和 [LinePilot](https://github.com/rayana07/LinePilot) 用于对照异常刻度处理。这里用 PDF 文字、局部 OCR、主网格数字切片和多点一致性拟合，比较线性与对数模型。网格吸附独立于轴范围修改。
- [ChartDetective](https://github.com/m-damien/ChartDetective) 的矢量图交互思路用于保留 PDF 原始几何。路径按子段和样式拆分，按切线连续性重组。位图采用独立追踪，保留原页坐标以便手动修正。
- [LineEX](https://github.com/Shiva-sankaran/LineEX/blob/b5776d501696087894613fc7accf2180f98f89fe/modules/Grouping_legend_mapping/grouping.py) 将轨迹分组与图例映射解耦。本版按几何距离、工况和顺序分配标签，证据不足仅编号。没有搭载上述项目的模型权重。OCR 使用随包的英文识别数据，许可见 tessdata/LICENSE。

## 验证边界

开发目录 audit/validation312.csv 为逐份清单，audit/panels312.csv 为逐图结果，reference/Figure*.csv 为六图坐标。图表候选含单位预填与未命名分支。通用引擎与旧版专用提取器互补，同一图可能出现两种候选。多线接近、纯扫描件、未标刻度、图题印错及复杂图例仍需核对。实际器件选择与脉冲能力应复查原厂条件、SOA、热边界与实测。

复现六图测试时，将上述 ST 原厂手册保存为 `reference/SCT015W120G3-4AG.pdf`，安装依赖后在项目根目录运行 `python test_trace312.py` 和 `python anchors312.py`。后者会重新生成 `audit/anchors.csv`。完整批量验证的原始手册未随仓库发布。
