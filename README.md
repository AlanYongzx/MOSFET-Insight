# MOSFET Insight · V3.7

本地运行的 MOSFET 数据手册分析工具。上传 PDF，核对参数与曲线，比较候选器件，再用自己的功率波形估算结温。界面与计算服务运行在本机，无需云端模型或 API 密钥。

[更新记录](CHANGELOG.md) · [电热分析指南](docs/ELECTROTHERMAL.md) · [验证与复现](docs/VALIDATION.md) · [功率波形示例](waveforms/power37.csv)

![STP8NK80Z 的两周期功率与结温示例，壳温 60 °C](audit/pulseui.png)

## Windows 快速启动

使用 64 位 Python 3.14。在可写目录解压 [main 源码](https://github.com/AlanYongzx/MOSFET-Insight/archive/refs/heads/main.zip)，双击 **启动V3.7.cmd**。首次安装依赖需要网络。也可以在项目根目录执行以下 PowerShell 命令。

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe launcher.py
```

浏览器自动打开。默认地址为 http://127.0.0.1:8037/ ，端口占用时依次尝试到 8056，以控制台地址为准。保持窗口运行，按 Ctrl+C 退出。使用 `launcher.py --quiet` 可关闭自动打开浏览器的行为。

**本次发布提供 V3.7 源码。** 历史 [v1.2](https://github.com/AlanYongzx/MOSFET-Insight/tree/v1.2) 的可执行文件仍属于旧版。不要用旧版数据库覆盖新版目录。

## 第一次试用

首次启动导入 [8 份 PDF](datasheets/)。可先查看参数页码、测试条件、曲线标定和器件对比。公开样本与 232 份回归测试库范围不同，随附的 8 份均未提取到自动 ZθJC 候选。

**不需要额外 PDF 就能运行瞬态示例。** 任选一款器件，进入「电热仿真」，将热模型改为「手工 Foster 网络」，粘贴以下两行演示参数。每行依次为热阻 K/W 和时间常数 s。

```text
0.2,0.001
0.6,0.01
```

壳温设为 50 °C，上限设为 125 °C。保留内置波形、线性插值与默认温度系数，重复 2 次，点击「计算瞬态结温」。示例峰温约 53.83 °C，累计耗散约 42.68 mJ。这组支路只用于验证软件流程，不能当作所选器件的实际模型。

**试用自动识别**可从厂商下载 [STP8NK80Z](https://www.st.com/resource/en/datasheet/stp8nk80z.pdf)、[IRF540](https://www.vishay.com/docs/91021/irf540.pdf) 或 [CSD19536KCS](https://www.ti.com/lit/ds/symlink/csd19536kcs.pdf)。上传后检查粉色路径、单脉冲分支、坐标、封装与 RθJC，确认后再试算。厂商更新版式可能改变结果。

## 功能与边界

| 模块 | 可以做什么 |
| --- | --- |
| 器件库 | PDF 导入、搜索与删除，参数来源定位、人工修订、HTML / Excel / JSON 导出 |
| 曲线 | 矢量与栅格候选、手工标定、Coss / Qoss / Eoss 物理一致性检查 |
| 工况与换流 | 热态导通、死区估算、非线性 Coss 半桥换流、工况约束提示 |
| 对比与波形 | 多器件比较，导入 CSV 或 MAT 电气波形 |
| 电热仿真 | 损耗分项或总能量法、Foster 网络、周期包络与任意功率输入、温度和功率 CSV |

同一批 232 份 PDF 中，V3.7 提取到 148 条 ZθJC 候选，146 条通过自动热网络筛查。覆盖率不代表准确率。软件假设单管固定壳温，未覆盖所有 SOA、安装条件和散热器动态。请依据手册和实测复核工程决策。

## 数据与升级

- 新版使用 `data37/` 存储本地 PDF、SQLite 和计算缓存。关闭服务后备份整个目录。可用环境变量 `MOS_DATA` 指定独立位置。
- 从 V1.2 升级时建议在新目录运行并重新导入个人 PDF。保留原来的 `data/` 和历史导出。浏览器中保存的工况可能随端口变化。
- 删除器件会清理当前库中相应文件与缓存。原始 `datasheets/` 文件保持不变。首次导入完成后不会每次启动都恢复已删除示例。
- 运行 `.\.venv\Scripts\python.exe smoke37.py` 可在临时库验证启动、8 份手册与瞬态示例。

示例 PDF 版权归各制造商。英文 OCR 数据来自 [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast)，许可见 [tessdata/LICENSE](tessdata/LICENSE)。其他依赖遵循各自的许可证。
