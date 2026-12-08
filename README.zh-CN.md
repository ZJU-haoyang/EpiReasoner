# EpiReasoner

[![中文](docs/assets/language-zh-active.svg)](README.zh-CN.md) [![English](docs/assets/language-en.svg)](README.md)

EpiReasoner 是一款用于植物叶表皮细胞分割与表型分析的桌面工具

软件使用基于 SAM3 的 EpiVision 模型分割气孔、铺板细胞和气孔孔隙。分割完成后，可以手动修改掩码、设置感兴趣区域（ROI），并计算细胞形态和空间分布指标。软件还支持与人工标注结果进行对比，以及通过 EpiBrain 进行文本问答。

目前支持单张图像处理、文件夹批量处理和大视场图像分块分析，界面可在中文和英文之间切换。

| 阅读入口 | 内容 |
| --- | --- |
| [图文使用手册](docs/USER_GUIDE.zh-CN.md) | 按钮位置、示例实操、三种模式、复核、分析与保存 |
| [指标与导出说明](docs/METRICS_AND_EXPORTS.zh-CN.md) | 公式、纳入规则、导出字段和解释限制 |

[![使用仓库示例图完成本地 EpiVision 推理后的主界面](docs/assets/overview.zh-CN.png)](docs/assets/overview.zh-CN.png)

*EpiReasoner 主界面。左侧为操作和测量面板，中间显示原图及分割结果，右侧为 EpiBrain 文本问答区。截图使用 512 × 512 示例图，尚未进行实际比例尺标定。*

## 下载与运行

### Windows 免安装版（推荐）

Windows 用户可以直接下载免安装版，解压后即可启动程序，无需自行配置 Python 环境。

1. 在本仓库的 **Releases** 页面，或仓库提供的下载文件中获取 Windows 免安装压缩包。
2. 将压缩包完整解压到本地文件夹，不要直接在压缩包内运行程序。
3. 双击解压目录中的 `EpiReasoner.exe` 启动软件。
4. 首次进行图像分割时，在 **Setup & Calibration > Model Setup** 中选择 EpiVision 模型文件并点击 **Load Model**；具体位置取决于压缩包是否附带模型文件。

运行分割模型仍需要满足相应的硬件和驱动要求。

> **需要修改代码？** 可直接下载或克隆仓库源码，按下方[从源码运行](#从源码运行)的步骤配置环境。

## 主要功能

| 功能 | 说明 |
| --- | --- |
| 实例分割 | EpiVision 支持文本提示和框提示分割，可分别识别气孔、铺板细胞和气孔孔隙 |
| 批量处理 | 对文件夹中的图像逐张分割与分析 |
| 大视场处理 | 对单张高分辨率图像分块预测，并将结果合并回完整视场 |
| 掩码清理与人工复核 | 预览并清理小型掩码碎片；支持增补、擦除、分割、合并和类别修正 |
| ROI 与边缘规则 | 指定有效分析区域，分别控制实例是否参与形态统计和计数 |
| 表型分析 | 计算细胞形态指标、单细胞几何特征及空间分布特征 |
| 分割结果评估 | 导入人工标注，与预测结果进行对照评估 |
| 结果导出与项目保存 | 导出测量表、证据图和评估结果；保存并恢复 `.epireasoner` 项目 |
| 文本问答 | EpiBrain 提供基于语言模型的文本问答 |
| 界面设置 | 支持中文 / English 切换及深色模式 |

EpiBrain 目前只支持文本问答，不会自动读取软件中的图像、分割掩码或测量结果。如果想讨论具体的分析数据，需要在提问时提供相关数值和实验条件。模型回答可作为参考，但仍需要结合实际数据进行验证。

## 选择处理模式

| 数据类型 | 模式 | 处理流程 |
| --- | --- | --- |
| 单张显微图像 | **Standard** | 加载图像 → 分割 → 复核 → 表型分析 |
| 文件夹中的多张独立图像 | **Batch** | 选择文件夹 → 逐图分割 → 复核 → 批量分析与导出 |
| 单张高分辨率大视场图像 | **Large FOV** | 分块 → 预测 → 合并 → 复核与分析 |

`Batch` 不会把多张图像拼接在一起。`Large FOV` 用于处理一张已有的大图，不提供多张照片的配准拼接功能。

| 单图入门 | 大视场练习 |
| --- | --- |
| [![512 × 512 显微图示例](example/20250119-21-20-40+cpout_patch_r0_c0.png)](example/20250119-21-20-40+cpout_patch_r0_c0.png) | [![4096 × 2732 大视场示例](example/20250119-21-23-39+cpout.png)](example/20250119-21-23-39+cpout.png) |
| [512 × 512 小图](example/20250119-21-20-40+cpout_patch_r0_c0.png)：先用 Standard 熟悉流程。 | [4096 × 2732 大图](example/20250119-21-23-39+cpout.png)：用于 Large FOV 分块练习。 |

*两张图片分别用于单图分割和大视场处理的操作演示。*

## 快速上手：分析一张图像

1. 启动软件，按需通过右上角的 **中文 / English** 切换语言。
2. 在 **Setup & Calibration > Model Setup** 加载 EpiVision 模型。
3. 设置比例尺：输入 **Spatial Resolution (px/μm)**，或使用标尺图进行校准。
4. 进入 **Segmentation > Standard**，点击 **Upload Single Image** 导入图像。
5. 点击 **Analyze All Phenotypes**，获得气孔、铺板细胞及开口的分割结果；也可以分别运行各类别的预设分割。
6. 检查分割掩码。需要时先通过 **Mask Cleanup > Preview cleanup** 预览清理效果，再点击 **Apply cleanup**；复杂错误可在 **Review Workspace** 中手动修正，并设置 ROI。
7. 进入 **Phenotypes**。数值测量使用 **Calculate**；单细胞几何与空间分析先点击 **Analyze**，再通过 **Visualize** 查看结果。
8. 导出测量表或 PNG 证据图。通过 **Project > Save Project** 保存 `.epireasoner` 项目，便于下次继续编辑。

[![单细胞图库中的原图定位、实心度证据与导出按钮](docs/assets/geometry.zh-CN.png)](docs/assets/geometry.zh-CN.png)

*单细胞分析结果示例。左侧显示目标细胞在原图中的位置，右侧展示对应的指标分析结果。可以按图像、类别、实例和指标查看结果，并将证据图导出为 PNG。*

可先照着[示例图实操](docs/USER_GUIDE.zh-CN.md#example-walkthrough)完成一遍流程。完整的操作步骤、按钮位置和三种模式的具体用法见[详细使用手册](docs/USER_GUIDE.zh-CN.md)。

<a id="source"></a>
## 从源码运行

以下说明面向需要修改或调试代码的用户。**使用免安装压缩包不需要执行本节命令。**

### 运行环境

项目目前主要在 Windows 和 Python 3.12 环境下开发，依赖包括 PyTorch、PyQt5、SAM3、Transformers 等，具体见 [requirements.txt](requirements.txt)。

运行前需要准备与本机硬件兼容的 PyTorch 和 SAM3 环境，并确认依赖版本匹配。然后在项目根目录执行：

```powershell
conda create -n epireasoner python=3.12 -y
conda activate epireasoner
python -m pip install -r requirements.txt
python -m pip check
python main.py
```

`requirements.txt` 不包含模型权重和 SAM3 源码。环境配置完成后，可以用示例图片测试模型加载和分割功能。

### 模型文件

源码项目可按以下结构放置模型文件：

```text
model/
├── EpiVision/
│   ├── EpiVision.pt
│   └── bpe_simple_vocab_16e6.txt.gz
└── EpiBrain/
    ├── config.json
    └── ... 其他配套权重、tokenizer 和配置文件
```

在 **Model Setup** 中选择 EpiVision 权重并加载。如果缺少 BPE 词表，程序会提示选择对应文件。

EpiBrain 需要选择完整的语言模型目录，也支持填写可访问的 Hugging Face 仓库 ID；后者可能需要网络和模型访问权限。只做图像分割和表型分析时，**不必加载 EpiBrain**。

### 从源码打包

项目包含 [EpiReasoner.spec](EpiReasoner.spec) 和 `run_dist.py`，用于 Windows 环境下的 PyInstaller 打包。构建前需要检查 `.spec` 中的 `SAM3_REPO_ROOT`，将其设置为本机实际的 SAM3 源码位置，并准备好相关依赖与打包资源。

```powershell
python -m PyInstaller EpiReasoner.spec
```

构建后应测试程序启动、模型加载、图像分割、语言切换、项目读写和结果导出。模型文件需要按发布包的组织方式另行放置或打包；仅生成 EXE 不代表已包含全部模型权重。

## 统计与结果说明

使用表型结果时，请留意以下规则：

- **比例尺单位为 px/μm。** 长度用像素值除以比例尺，面积用像素面积除以比例尺平方。初始值 `1.0` 不能代替真实标定。
- **形态统计和计数的边缘规则不同。** 默认情况下，接触图像或 ROI 边界的实例不参与形态统计；重心位于有效 ROI 内的实例仍可参与计数和密度计算。这些规则可以在复核窗口修改。
- **密度按有效 ROI 面积计算。** 如果排除了损伤区域，面积分母也会相应变化。
- **掩码清理需要手动确认。** 预览不会改变测量输入，点击应用后才会更新掩码；清理不会自动平滑轮廓、填孔或删除整个小实例。
- **修改结果后应重新分析。** 掩码、置信度阈值、比例尺或 ROI 变化后，需要重新生成相关高级分析证据。
- **实例编号可能不连续。** 编号对应特定图像和类别，过滤或删除实例后可能出现跳号。

完整的指标公式、统计口径和解释限制见[指标与导出说明](docs/METRICS_AND_EXPORTS.zh-CN.md)，也可在软件中查看 **Review > Measurement Definitions**。

### 保存与导出

| 文件或目录 | 内容 |
| --- | --- |
| `.epireasoner` | 图像、预测、人工修正、ROI、标定等可继续编辑的项目状态 |
| Excel / CSV | 测量表、汇总结果及质量记录，实际格式以导出文件为准 |
| PNG / 完整结果文件夹 | 单细胞或群体分析的证据图和相关输出 |
| Validation JSON / Matches CSV | 人工标注评估的设置、统计指标和匹配结果 |
| `fov_results/` | 大视场处理产生的分块配置、预测及合并结果 |

证据图目前以 **PNG** 格式导出，暂不支持 SVG。

`.epireasoner` 项目文件保存图像、掩码及编辑状态，但不包含模型权重和已生成的完整证据图库。重新打开项目后，可以通过 **Analyze** 重新生成证据图。如果需要保留当前分析结果，可以使用 **Export all results** 导出。

## 项目结构

```text
EpiReasoner/
├── main.py                 # 源码运行入口
├── run_dist.py             # 打包运行入口
├── EpiReasoner.spec        # PyInstaller 配置
├── requirements.txt        # Python 依赖
├── core/                   # 模型管理、分割、复核与表型计算
├── ui/                     # 桌面界面
├── utils/                  # 公共工具
├── model/                  # 外置模型文件
└── docs/                   # 使用手册与指标文档
```

### 主要代码模块

| 模块 | 功能 |
| --- | --- |
| `main.py`、`run_dist.py`、`EpiReasoner.spec` | 程序启动与 Windows 打包 |
| `core/epivision_manager.py`、`core/epibrain_manager.py` | EpiVision 和 EpiBrain 模型管理 |
| `core/segmentation.py`、`core/fov_manager.py` | 单图、批量和大视场图像分割 |
| `core/review_document.py`、`core/review_manager.py`、`core/project_store.py` | 掩码编辑、人工复核与项目保存 |
| `core/phenotype_calculator.py`、`core/evidence_analysis.py` | 细胞表型计算及几何、空间分析 |
| `core/segmentation_validation.py` | 分割结果与参考标注的对比评估 |
| `ui/` | 主界面、图像画布及功能面板 |
| `utils/` | 公共工具与界面样式 |


## 常见问题

| 问题 | 解决方向 |
| --- | --- |
| 无法上传待分割图像 | 检查 EpiVision 是否已加载 |
| 空间分析提示缺少类别 | 确认气孔、铺板细胞和开口的分割均已完成；大视场结果需先合并 |
| 掩码存在碎片或断裂 | 小碎片可先预览清理；较大的断裂建议在复核窗口手动处理 |
| 形态统计数量与计数不同 | 检查形态和计数的边缘纳入规则（`include_shape` / `include_count`） |
| 图库中的实例编号跳号 | 可能由置信度过滤、边缘规则或手动排除导致 |
| 导出的 CSV 文件实际为 Excel | 部分内部导出接口使用 CSV 命名，但最终写入 Excel 文件，请以实际扩展名和内容为准 |
| 重新打开项目后看不到证据图 | 重新点击 **Analyze** 生成证据图，或查看此前导出的 PNG |
| 中文界面中仍有英文文件名或字段 | 语言切换不修改文件路径、类别键、模型提示词和数据字段 |
| 运行时显存不足 | 卸载暂时不用的模型；大图可尝试分块处理，并避免同时运行多个任务 |

更多内容见[使用手册中的故障排查](docs/USER_GUIDE.zh-CN.md#troubleshooting)。

插图来源、真实推理与演示范围见[配图说明](docs/assets/README.md)。
