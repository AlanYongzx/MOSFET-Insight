# MOSFET Insight · V1.2

**Local MOSFET datasheet analysis, curve digitization, thermal estimation and ZVS screening.** The interface and user guide are in Chinese.

MOSFET Insight 是一个在本机运行的功率器件选型工具。导入 PDF 后，可以从参数表跳回手册原页，核对测试条件，导出曲线数据，并估算热态损耗、稳态结温和半桥换流所需电荷。计算和文件存储均在本地完成，无需云端模型或 API 密钥。

[版本下载](../../releases) · [8 份示例手册](datasheets/) · [离线使用说明](使用说明.html) · [验证方法](#验证与复现)

![MOSFET Insight 参数明细与器件库](audit/desktop.png)

## 快速开始

### Windows x64 便携版

1. 从 [Releases](../../releases) 下载 `MOSFET-Insight-V1.2-Windows-x64.zip`。GitHub 自动生成的 **Source code** 压缩包只包含源码。
2. 完整解压到可写目录，保留 `_internal` 与 `datasheets` 文件夹。双击 `MOSFET-Insight.exe`，无需另装 Python。
3. 首次启动自动导入 8 份示例。浏览器未自动打开时，复制控制台显示的本地地址。程序从 `127.0.0.1:18120` 开始选择可用端口，最多尝试到 18139。
4. 保持控制台运行。按 **Ctrl+C** 或关闭控制台退出。请勿同时启动同一目录下的多个实例。

### 从源码运行

以下命令使用 Windows 和 64 位 Python 3.14。在下载并解压的源码根目录执行，首次安装依赖需要联网。

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe launcher.py
```

如需自己构建 Windows 程序，可在项目根目录运行 `build.cmd`，输出位于 `dist\MOSFET-Insight`。请分发整个目录。

## 用一份手册走完分析

以 **IMZA65R050M2H** 为例，以下数值来自附带手册及示例输入，仅用于复现软件计算。

| 页面 | 操作 | 预期结果 |
| --- | --- | --- |
| 参数明细 | 搜索 `RDS(on)`，点击 18 V、25 °C 对应行 | 第 5 页高亮显示原表，Typ 为 50 mΩ，Max 为 62 mΩ |
| 特性曲线 | 选择 Qoss 原图，输入 400 V | 读数约 41.89 nC，可切换到原图叠线并导出 CSV |
| 热设计 | 选 50 mΩ 基准，环境 40 °C，单管整周期 RMS 8 A，额外损耗 1 W，RθJC / CS / SA 分别为 0.98 / 0.3 / 4 K/W | 结温约 64 °C，热态导通损耗约 3.54 W |
| ZVS 分析 | 设母线 400 V，每侧一只管，附加电容 30 pF，起始电流 2 A，斜率 0，死区 150 ns，扣除 20 ns | 节点需约 95.78 nC，最小起始电流约 0.737 A，最短设定死区约 67.9 ns |

![原始 PDF 对照与参数修订](audit/source.png)

<details>
<summary>查看热设计与 ZVS 分析页面</summary>

![热设计与迭代曲线](audit/heat12.png)

![半桥换流电荷与死区分析](audit/zvs12.png)

</details>

## 手册与曲线覆盖

这 8 份手册均支持 RDS(on) 温度曲线和 Coss 电压曲线。下表区分厂家原图和积分结果。**区间积分**只覆盖提取到的起点至目标电压，未计入缺失的低压段。

| 型号 | 耐压 | Qoss | Eoss |
| --- | ---: | --- | --- |
| [C3M0045065K](datasheets/01_C3M0045065K.pdf) | 650 V | 积分 | 原图 |
| [IMZA65R050M2H](datasheets/02_IMZA65R050M2H.pdf) | 650 V | 原图 | 原图 |
| [IPT012N08N5](datasheets/03_IPT012N08N5.pdf) | 80 V | 积分 | 积分 |
| [IRF3205PbF](datasheets/04_IRF3205PbF.pdf) | 55 V | 区间积分 | 区间积分 |
| [IRF100P218](datasheets/05_IRF100P218.pdf) | 100 V | 区间积分 | 区间积分 |
| [IRF100P219](datasheets/06_IRF100P219.pdf) | 100 V | 积分 | 积分 |
| [IRFP4368PbF](datasheets/07_IRFP4368PbF.pdf) | 75 V | 区间积分 | 原图 |
| [IRFP7530PbF](datasheets/08_IRFP7530PbF.pdf) | 60 V | 区间积分 | 原图 |

- **表格解析**支持部分带文本层的 PDF。单份上限 40 MB、150 页，参数表扫描前 10 页。扫描件、多型号共表和陌生排版可能无法解析。
- **曲线提取**按这 8 份样本的型号、图页文本和已校准坐标轴匹配。其他修订即使型号相同，也可能没有曲线。图例遮挡处有插值，请对照原图。
- **参数复核**应同时检查单位、Min / Typ / Max、温度、栅压和脚注。不同工况的数值不宜直接排名。

## 计算边界

**热设计**使用单管稳态热路径。导通损耗采用整周期沟道 RMS 电流，按温度曲线更新电阻，再求解热平衡。已知壳温时只使用结壳热阻。多管共用散热器、脉冲热阻抗和热耦合需要额外建模。典型温度曲线与 Max 基准相乘不能保证最坏工况。

**ZVS 分析**按对称半桥计算，节点所需电荷为 `2 × N × Qoss(V) + C附加 × V`，N 为每侧并联数。正电流表示帮助本次换流。模型支持恒定或线性变化的电流，并检查死区内的反向情况。低压段缺失时默认只给下限。电荷满足条件仍需检查实际换流能量、驱动时序及 VDS / VGS 波形。计算值不能直接作为实机死区整定值。

## 数据与导出

- `data/` 存放导入的 PDF 副本、SQLite 参数记录、修订和曲线缓存。各页面工况保存在当前浏览器本地，切换端口可能看不到原输入。
- 左侧删除按钮清除对应的库内记录、副本、缓存和当前浏览器工况。原始文件、`datasheets/` 中的样本和已导出文件保留。要恢复已删除的示例，请重新导入对应 PDF。
- 参数可导出 HTML、Excel 和 JSON，曲线可导出 CSV，热设计与 ZVS 可导出计算记录 JSON。分享程序时建议使用原始压缩包，避免携带个人数据。

## 验证与复现

运行以下命令可重建报告，第三项另需 Node.js。请保留样本文件名和顺序。下载后用浏览器打开 HTML 文件即可查看完整表格和叠图。

```powershell
.\.venv\Scripts\python.exe validate.py
.\.venv\Scripts\python.exe validate11.py
.\.venv\Scripts\python.exe validate12.py
```

| 报告 | V1.2 样本结果 |
| --- | --- |
| [参数验证](验证报告.html) | 8 份手册提取 321 条记录，其中 57 条核心记录与人工基准逐行一致 |
| [曲线验证](曲线验证报告.html) | 25 条原图曲线、16 条积分序列。原图抽查 50 个点，最大相对偏差约 2.48% |
| [热设计与 ZVS 验证](热设计与ZVS验证报告.html) | 54 组热计算与 57 组换流计算经独立数值方法复算通过 |

同一批手册也用于开发和校准。这些结果衡量样本读取与算法一致性，不代表对未知手册的准确率或硬件实测性能。

## 代码结构

| 文件 | 用途 |
| --- | --- |
| `launcher.py` / `app.py` | 启动器、本地服务、SQLite 存储与导出 |
| `parser.py` / `curves.py` | PDF 表格解析、曲线追踪与积分 |
| `static/physics.js` / `static/design.js` | 热计算、换流模型与交互页面 |
| `datasheets/` / `audit/` | 示例手册与界面截图 |

示例手册版权归相应制造商所有。第三方依赖遵循各自的许可证。
