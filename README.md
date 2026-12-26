# MOSFET Insight V3.10

在本机读取 MOSFET 数据手册，核对参数和曲线，比较器件并估算损耗、结温与换流条件。

[下载 V3.10 源码与示例](https://github.com/AlanYongzx/MOSFET-Insight/archive/refs/heads/main.zip) · [更新记录](CHANGELOG.md) · [识别验证报告](docs/validation310.html)

## Windows 快速启动

1. 安装 Python 3.14 x64 和 Python 启动器 `py`，将压缩包完整解压到可写目录。
2. 双击 `启动V3.10.cmd`，首次联网安装依赖。保留命令窗口，浏览器打开 [本地系统](http://127.0.0.1:8322/)。
3. 上传 PDF。源码中的 `datasheets/` 提供 8 份示例，可自行导入。轻量本地包不含 PDF。
4. 关闭服务请在命令窗口按 Ctrl+C。若已启动其他副本，请先关闭旧服务。

也可在安装依赖后运行 `python start3.py`。使用 `python launcher.py` 可在首次启动时自动导入示例，端口占用时请使用窗口打印的地址。用 `python smoke310.py` 在临时库测试 8 份示例、导出与瞬态热算例。

## 从识别到复核

- 在参数明细中查看 VDSS、ID、IDM、RDS(on)、Qg 和输出特性。点「重新识别」补齐缺项，原记录和已保存标定保留。图片表格读数逐项核对后才参与计算。
- 从候选进入原页，检查坐标类型、量程、单位、图例和工况。无法自动提取时，手动选页、框图、标轴、描点、预览并另存。支持输出特性、转移特性与自定义曲线。
- 在特性曲线中查看 Coss、Qoss 和 Eoss 交叉校验。积分估算受可用电压范围限制，缺少独立参考时无法确认精度。
- 可比较多款器件、导入 CSV 或 MAT 波形、估算热态损耗、ZVS 电流及死区、使用 Foster 热网络模拟功率脉冲。支持 HTML、Excel、JSON 和曲线 CSV 导出。

## 验证与边界

英飞凌 SiC 留出组首次检出 195/207，修复后为 207/207。跨厂商组检出 183/232。检出指至少一类输出曲线有直接轨迹或候选。下载后用浏览器打开 `docs/validation310.html` 可按型号检索复测记录。详见[版本说明](docs/release310.md)。

原图读数、积分和热模型均需在真实工况下复核。IDM 不能单独确定允许过流，需结合 SOA、脉宽、散热与保护。软件结果不能替代样机验证。

## 数据与升级

默认库为 `data310/`。备份时关闭服务并复制整个目录。可用 `MOS_DATA` 指定独立目录。升级请保留原库，在新目录重新导入 PDF。浏览器草稿与设置随地址和端口隔离，请提前保存。不会自动迁移旧版本数据库。

示例 PDF 版权归各制造商。英文 OCR 数据来自 [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast)，许可见 [tessdata/LICENSE](tessdata/LICENSE)。其他依赖遵循各自的许可证。
