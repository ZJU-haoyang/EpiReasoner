# EpiReasoner 使用手册

[![中文](assets/language-zh-active.svg)](USER_GUIDE.zh-CN.md) [![English](assets/language-en.svg)](USER_GUIDE.en.md)

这份手册按实际使用流程介绍 EpiReasoner：从导入植物叶表皮显微图像、运行分割，到人工修正掩码、计算表型指标和保存结果。

**第一次使用：** Windows 免安装版解压后运行 `EpiReasoner.exe` 即可，无需配置 Python 或 Conda。下载地址和源码安装方式见[项目 README](../README.zh-CN.md)。开始分割前要先加载 EpiVision；模型权重是否随安装包提供，以对应版本的发布说明为准。

[返回 README](../README.zh-CN.md) · [指标说明与导出字段](METRICS_AND_EXPORTS.zh-CN.md)

**关于截图：** 主界面和分析图库截图来自本地运行的 EpiVision，局部截图主要用于标出按钮位置。示例沿用了尚未校准的 `1.0 px/μm`，截图中的物理量仅作演示。点击图片可查看大图，采集过程见[配图说明](assets/README.md)。

## 目录

- [示例图实操：从输入到保存](#example-walkthrough)
- [1. 认识界面与数据](#interface)
- [2. 启动、语言与模型](#startup)
- [3. 比例尺校准](#calibration)
- [4. 单图模式](#single)
- [5. 批量文件夹模式](#batch)
- [6. 大视场模式](#fov)
- [7. 掩码碎片清理](#cleanup)
- [8. 人工复核与掩码编辑](#review)
- [9. ROI、边缘实例与统计规则](#roi)
- [10. 数值表型与主画布叠加](#measurements)
- [11. 单细胞几何分析](#geometry)
- [12. 群体空间分析](#spatial)
- [13. 与人工标注对照评估](#validation)
- [14. 项目保存与自动恢复](#projects)
- [15. EpiBrain 文本问答](#epibrain)
- [16. 显示、快捷操作与导出选择](#display)
- [17. 典型操作流程](#recipes)
- [18. 故障排查与功能限制](#troubleshooting)

<a id="example-walkthrough"></a>
## 示例图实操：从输入到保存

建议先用 [512 × 512 示例图](../example/20250119-21-20-40+cpout_patch_r0_c0.png)走一遍单图流程，再用 [4096 × 2732 大图](../example/20250119-21-23-39+cpout.png)练习分块处理。这是两份独立提供的示例图。

| 步骤 | 操作 | 继续前检查 |
| --- | --- | --- |
| 1. 准备 | 加载 EpiVision，填写已知的 px/μm | 示例未提供真实标定；报告物理量前需另行确认 |
| 2. 导入 | 图像分割 → Standard → Upload Single Image，选择小图 | 中间画布显示原图 |
| 3. 分割 | Analyze All Phenotypes | 分别切换三类查看；预测仍需人工检查 |
| 4. 复核 | 预览清理，再打开 Review Workspace | 检查碎片、粘连、漏检和边界；必要时设置 ROI |
| 5. 分析 | 表型分析 → Current Image → Calculate；几何/空间 Analyze → Visualize | 几何至少需要一个标准类别，空间需要完成三类分割 |
| 6. 保存 | Export data、Export all results、Save Project | 表格/证据图与可编辑项目分别保存 |

| 原始输入 | 实际分析图库 |
| --- | --- |
| [![分割前的仓库小图](../example/20250119-21-20-40+cpout_patch_r0_c0.png)](../example/20250119-21-20-40+cpout_patch_r0_c0.png) | [![铺板细胞 33 的原图定位与实心度证据](assets/geometry.zh-CN.png)](assets/geometry.zh-CN.png) |

*这次示例运行检测到 25 个气孔、63 个铺板细胞和 11 个开口，图中展示的是铺板细胞 #33。数字来自当前模型的原始预测，并非人工标注结果；使用其他权重或环境时，实例数量和编号可能不同。*

<a id="interface"></a>
## 1. 认识界面与数据

主界面分为三个区域：左侧是 EpiVision 操作区，中间是图像画布，右侧是 EpiBrain 问答区。

[![主窗口：左侧工作区、中间图像画布、右侧文本助手](assets/overview.zh-CN.png)](assets/overview.zh-CN.png)

*左侧操作，中间查看原图和掩码，右上角切换中英文。*

左侧 **Workspace / 工作区** 中有四个页面：

[![工作区选择框中的四个页面](QQ_1792483820473.png)](QQ_1792483820473.png)

*通过 Workspace 切换设置、分割、表型分析和显示页面。*

| 页面 | 主要用途 |
| --- | --- |
| Setup & Calibration / 设置与校准 | 加载视觉模型、设置比例尺 |
| Segmentation / 图像分割 | 单图、批量、大视场分割，以及掩码清理和复核 |
| Phenotypes / 表型分析 | 数值测量、图像叠加、单细胞几何分析和群体空间分析 |
| Display / 显示设置 | 缩放、实例编号、辅助线与深色主题 |

顶部的 **Project / 项目** 用于保存和打开项目，**Review / 复核** 可打开复核窗口和测量定义。界面语言通过右上角 **中文 / English** 切换。

### 1.1 三个类别及其含义

| 界面类别 | 本手册称呼 | 分割提示词与内部键 |
| --- | --- | --- |
| Stomata | 气孔复合体，简称气孔 | `stoma` |
| Pavement Cells | 铺板细胞 | `pavement-cell` |
| Stomatal Aperture / Apertures | 气孔孔隙 | `area` |

点击类别预设会自动填入英文提示词，切换界面语言不会改变这些提示词和内部类别键。做常规表型统计时，最好使用内置预设；自定义文本也能分割，但结果未必会归入这三个标准类别。

气孔按**气孔复合体**计数，一个复合体记作一个实例，不会把两侧保卫细胞分别计数。

### 1.2 分清原始预测、当前掩码与分析证据

- **原始预测**：模型输出的掩码和置信度，可在复核窗口查看，但不能直接编辑。
- **当前掩码**：当前用于显示和测量的掩码，可能经过清理或人工修改。
- **分析证据**：按生成时的掩码、阈值、比例尺和 ROI 计算出的图像与数据。

修改掩码、阈值、比例尺或 ROI 后，记得重新运行 **Analyze**。项目文件可以保存编辑状态，但证据图和表格需要单独导出。

<a id="startup"></a>
## 2. 启动、语言与模型

### 2.1 启动软件

**Windows 免安装版**

1. 从仓库的 **Releases** 页面（或 README 指定的下载位置）获取对应版本的压缩包，并完整解压到本地文件夹。
2. 打开解压后的目录，双击 `EpiReasoner.exe`。
3. 进入 **Setup & Calibration**，按需加载 EpiVision 模型后开始处理图像。

不要在压缩包内直接运行 EXE，也不要只复制 `EpiReasoner.exe`，程序还需要解压目录中的配套文件。模型权重是否包含在发布包中，请查看对应版本的说明。

**从源码运行**

需要修改或调试程序时，先按照 [README 的源码部署说明](../README.zh-CN.md#从源码运行) 安装依赖，再在项目根目录执行：

```powershell
python main.py
```

### 2.2 中英文切换

点击右上角 **中文 / English** 即可切换界面语言。菜单、常用提示和已打开的复核、证据窗口会同步更新；软件会记住上次选择。

切换语言不会重新运行分割或分析，也不会修改文件路径、模型提示词、聊天记录、实例编号或导出字段。CSV、Excel 等文件中的部分字段仍使用英文。

文档顶部的“中文 / English”用于切换手册语言，不会改变软件当前的界面语言。

### 2.3 加载 EpiVision

1. 在左侧选择 **Setup & Calibration**。
2. 打开 **Model Setup**，检查默认的 `model/EpiVision/EpiVision.pt` 是否可用；也可以点击 **Browse** 手动选择权重文件。
3. 点击 **Load Model**，确认状态显示加载成功。
4. 如果程序提示选择 BPE 词表，指定与模型匹配的 `bpe_simple_vocab_16e6.txt.gz`。

[![模型路径、浏览、加载及卸载按钮](179ff5f4-2673-4b58-804b-37c01eab2683.png)](179ff5f4-2673-4b58-804b-37c01eab2683.png)

*模型设置页面。加载成功后即可导入新图进行分割。*

切换模型权重时，程序会先询问是否卸载当前模型；暂时不用时也可以点击 **Unload** 释放资源。只有重新进行图像分割才需要加载 EpiVision，打开已有项目查看掩码、人工编辑或测量不需要重新加载。

<a id="calibration"></a>
## 3. 比例尺校准

### 3.1 直接输入已知分辨率

在 **Setup & Calibration > Scale Calibration** 的 **Spatial Resolution (px/μm)** 中输入数值。

例如，200 px 对应实际长度 100 μm，就填 `2.0 px/μm`。按这个比例尺，100 px 等于 50 μm，400 px² 等于 100 μm²。如果显微镜给的是 `0.5 μm/px`，取倒数后再填入 `2.0 px/μm`。

### 3.2 从标尺图测量

1. 在导入待分析样本之前，点击 **Load Image** 加载测微尺或标尺图。
2. 点击 **Draw Reference Line**。
3. 在画布中沿已知标尺长度按下鼠标并拖动，松开。
4. 弹窗显示像素距离，输入对应的真实长度，单位为 μm。
5. 确认更新后的 **px/μm**；点 **Close** 关闭标尺图。
6. 再去分割页面加载生物样本。

尽量选择清晰、较长的标尺区间。短于 5 px 的参考线无法用于校准。

[![标尺图加载、参考线和 px 每微米输入框](318615d0-9683-463e-b3e1-30d2c1288c33.png)](318615d0-9683-463e-b3e1-30d2c1288c33.png)

*输入 px/μm；若仪器给出 μm/px，先取倒数。*

### 3.3 校准注意事项

**加载标尺图会替换当前画布，关闭后也不会自动恢复原来的样本图。** 因此建议先完成校准，再导入样本。如果已经开始分析，先保存项目，校准后再打开样本或项目并检查比例尺。

**Reset (1.0)** 只是将比例尺重置为 `1.0 px/μm`，并不表示完成了校准。拍摄倍率、像素合并或缩放方式不同的图像应分别核对分辨率；项目会保存各张图像的标定信息。

修改比例尺后，需要重新计算数值和高级分析结果，尤其是面积、密度、距离及相关几何指标。

<a id="single"></a>
## 4. 单图模式

入口：**Segmentation > Standard**。

### 4.1 加载图像

先加载 EpiVision，然后点击 **Upload Single Image**。支持 PNG、JPG/JPEG、TIF/TIFF、BMP；软件按二维 RGB 图像读取。

多页 TIFF、三维图像堆栈和时间序列不能在此入口逐层或逐帧查看。请先导出需要分析的二维图像，并确认导出后的比例尺。

[![Standard 模式和 Upload Single Image 入口](2cf16ff6-f208-403e-b8dc-eaeb1e856d56.png)](2cf16ff6-f208-403e-b8dc-eaeb1e856d56.png)

*选择 Standard 后上传一张二维图像。*

### 4.2 只分割一个类别

1. 在 **Prompt Mode** 选择 **Text Prompt**。
2. 点击 **Stomata**、**Pavement Cells** 或 **Stomatal Aperture** 预设。
3. 检查提示词后点击 **Segment**；文本输入框也支持回车提交。
4. 检查当前结果与置信度阈值。
5. 需要其他类别时，切换预设并再次分割。

这种方式一次只处理当前类别。需要三类结果时，可以逐类分割，也可以直接使用下一节的 **Analyze All Phenotypes**。

[![文本提示模式、三类预设和 Segment 按钮](9781f8e4-adaa-4f48-9f9f-843eecb5ce51.png)](9781f8e4-adaa-4f48-9f9f-843eecb5ce51.png)

*先选类别，再确认提示词并执行 Segment。*

### 4.3 一次取得三类结果

点击 **Multi-Prompt Analysis > Analyze All Phenotypes**。该按钮执行三类提示的分割，随后可用 **Stomata / Pavement / Aperture** 按钮切换当前显示结果。

注意区分两个按钮：**Analyze All Phenotypes** 用于运行分割模型，表型分析页面的 **Analyze** 则根据已有掩码生成分析结果。

[![三类自动分割入口与类别显示按钮](42aa5ad5-a124-4adf-9927-e0f97caac6c7.png)](42aa5ad5-a124-4adf-9927-e0f97caac6c7.png)

*Analyze All Phenotypes 执行分割；下方按钮用于切换已取得的类别结果。*

### 4.4 框提示

1. 在 **Prompt Mode** 切换到 **Box Prompt**。
2. 启用 **Enable Box Drawing Tool**。
3. 选择包含或排除模式，在画布拖动矩形。可添加多个框。
4. 点击 **Segment with Box** 执行预测。
5. 完成后关闭绘框，恢复普通浏览。

框选只影响模型如何预测，不等于设置统计用的 ROI。分析区域要在复核窗口单独绘制；如果框提示的结果类别有误，也可以在那里修改。

[![框提示绘制、包含和排除模式](54d74d7a-4a03-461e-86e7-667d5610a104.png)](54d74d7a-4a03-461e-86e7-667d5610a104.png)

*框提示引导模型预测；统计 ROI 要在复核窗口另行设置。*

### 4.5 置信度与重置

默认置信度阈值为 `0.50`。调高阈值可能减少误检，也可能过滤掉真实细胞。建议结合原图检查，并记录分析时使用的阈值。

**Reset** 会保留当前图像，清除提示词和相关分割状态；**Clear All** 清除的内容更多。这两个按钮都不能当作掩码编辑的“撤销”使用，操作前最好先保存项目。

[![置信度滑块与 Reset、Clear All 操作](a02cb15f-4985-427c-afc2-ff18b4834a2d.png)](a02cb15f-4985-427c-afc2-ff18b4834a2d.png)

*调整阈值后检查保留实例；清空状态前先保存所需项目。*

<a id="batch"></a>
## 5. 批量文件夹模式

入口：**Segmentation > Batch**。

[![Batch 模式文件夹上传入口](f916af8e-9876-4eef-a528-050a746c9d99.png)](f916af8e-9876-4eef-a528-050a746c9d99.png)

*选择包含独立视场图像的文件夹，不会递归扫描子目录。*

### 5.1 准备与导入

1. 将待处理图像放入同一文件夹，尽量使用唯一且有实验含义的文件名。
2. 确认模型与标定后，点击 **Upload Image Folder**。
3. 确认导航显示的图像数，并浏览第一张。

Batch 只读取当前选中的文件夹，不会递归扫描子目录。支持 `.png`、`.jpg`、`.jpeg`、`.tif`、`.tiff`、`.bmp` 和 `.gif`，但 GIF 动图不会逐帧处理。图像按文件名排序，建议使用 `001`、`002`、`010` 这样的编号，方便按顺序检查。

### 5.2 单类别批处理

1. 在 **Batch Single Prompt** 选预设或填写提示词。
2. 点击 **Process All (Single)**。
3. 等待进度与完成提示，再检查不同图像的结果。

运行前会弹出 **Batch Visualization** 选项。选择 **Yes (Save Images)** 并指定文件夹，会按当时的阈值与显示设置保存每张图的分割预览；选择 **No (Data Only)** 则不保存预览图。

保存的预览图对应当时的分割结果。之后即使清理或修正了掩码，预览图也不会跟着变化；需要最新的分析图，请在复核完成后重新生成并导出。

适合只研究一类细胞。若要执行三类共同参与的群体空间分析，需补齐类别，或采用下一种流程。

[![批量单提示预设与 Process All Single](b7587c7a-e4d5-457c-9e9d-91b2b304c9e3.png)](b7587c7a-e4d5-457c-9e9d-91b2b304c9e3.png)

*只分析一种类别时使用单提示批处理。*

### 5.3 三类别批处理

1. 点击 **Multi-Prompt Batch > Analyze All (Multi)**。
2. 等待全部图像、全部提示处理完毕。
3. 使用 **Stomata / Pavement / Aperture** 查看不同类别。
4. 使用上一张、下一张或跳转编号逐图检查。

处理完后别只检查第一张，最好同时抽查清晰、模糊、边缘复杂以及细胞密集的图像。

[![批量三提示分析及类别切换按钮](28050a94-70ec-4410-9a44-d1dcf024df4b.png)](28050a94-70ec-4410-9a44-d1dcf024df4b.png)

*等待全部图像完成后，逐图逐类别检查。*

### 5.4 批量清理、复核和高级分析

- 清理时，将 **Mask Cleanup > Source** 设为 **Batch Folder**，预览整个批次，再决定应用。
- 复核入口选择 **Batch Folder**；在独立窗口通过图像下拉框切换和修正。
- 高级分析进入 **Phenotypes > Analysis source** 选择 **Batch Folder**，再分别生成几何或空间证据。

清理、复核和表型分析使用各自的数据来源选择框。切换其中一处，不会自动改变其他模块的来源。

### 5.5 批量导出

| 需要 | 使用入口 | 结果 |
| --- | --- | --- |
| 实例面积、重心、置信度与纳入状态等基础行 | Phenotypes > Current image measurements > Export data，在批量状态下 | CSV |
| 三类别综合明细与逐图汇总 | Batch > Export Batch Results > Export Data | Excel |
| 全部几何或空间图像及关联表格 | 对应图库 > Export all results | 结果文件夹 |

三类别综合 Excel 需要先完成多提示分割。如果只处理了一个类别，可以导出基础 CSV，或补齐其他类别后再导出综合结果。

批量模式中的图像是独立视场，不应跨图计算空间邻接关系。

<a id="fov"></a>
## 6. 大视场模式

入口：**Segmentation > Large FOV**。适合一张高分辨率二维图像，流程为：

```text
加载完整大图 → 预览分块 → 分块预测 → 合并结果
                                   ↓
                    对 Merged FOV 清理、复核、分析、导出
```

[![Large FOV 模式与大图上传入口](5118b9d5-b775-45f6-811b-325ffcc3d8fe.png)](5118b9d5-b775-45f6-811b-325ffcc3d8fe.png)

*一次上传一张已有的高分辨率大图。*

### 6.1 分块

1. 加载 EpiVision，点击 **Upload High-Res Image**。
2. 设置 **Tile Width / Tile Height**，默认 `512 × 512 px`。
3. 设置 **Overlap X / Y**，默认均为 `20%`。
4. 点击 **Preview** 生成并检查分块，用 **Prev / Next** 查看覆盖。

分块宽高可设为 256–4096 px，重叠比例可设为 0–50%。大分块能提供更完整的图像上下文，但会增加计算负担；重叠越多，重复预测和合并工作也越多。建议重点检查分块接缝附近的细胞是否完整。

[![分块宽高、重叠比例与预览导航](daf5971d-bb7c-4a72-813f-a785a1f99c12.png)](daf5971d-bb7c-4a72-813f-a785a1f99c12.png)

*默认 512 × 512、20% 重叠；Preview 后核对覆盖范围。*

[![仓库大图的实际分块网格预览](assets/fov-preview.zh-CN.png)](assets/fov-preview.zh-CN.png)

*4096 × 2732 示例按 512 × 512、20% 重叠生成 70 块。此图只展示预览，不表示已完成大图预测或合并。*

### 6.2 单提示路线

1. 在 **FOV Prompt** 输入或选择类别提示。
2. 点击 **Save**，确认 **Current prompt** 正确。
3. 点击 **Process All Tiles**，确认后等待完成。
4. 点击 **Merge All Results**，取得全视场结果。

### 6.3 三类别路线

1. 分块预览后，点击 **Process FOV Multi-Prompt**。
2. 等待每块的气孔、铺板细胞、开口预测完成。
3. 点击 **Merge FOV Multi-Results**。
4. 用类别按钮检查合并的气孔、铺板细胞与开口。
5. 需要三类综合表时点击 **Export FOV Data**。

如果要做群体空间分析，请使用三类别流程。分块预测完成后还要点击合并，否则后续复核与分析仍不是完整视场的结果。

### 6.4 合并后再做什么

1. 检查接缝是否出现重复、错误粘连、被截断的实例。
2. 清理来源选择 **Merged FOV**；复核来源选择 **Merged Large FOV**。
3. 先清理，再人工修正明显粘连、漏检或错误分类。
4. 表型来源选择 **Merged FOV**，对合并坐标下的整个视场运行分析。

合并后实例 ID 可能与分块中的局部 ID 不同。记录全视场测量结果时，以合并后的图像、类别和实例 ID 为准。

### 6.5 中间文件与合并参数

大视场处理会在 `fov_results/` 中按图像名和时间保存分块配置、预测结果及合并文件。源码运行时，该目录位于项目根目录；免安装版请以实际输出位置为准。它们是处理中间文件，不等同于 `.epireasoner` 项目；保存项目也不能保证从中断位置接着运行分块任务。

**合并参数说明：** 目前 **Overlap Threshold** 和 **Distance Threshold** 两个滑块还没有接入实际调用的边缘修复合并函数。调整它们不会改变本次合并所用的内部规则，记录实验参数时不要把滑块值当作实际生效值。

<a id="cleanup"></a>
## 7. 掩码碎片清理

入口：**Segmentation > Mask Cleanup**，点击卡片展开。

[![真实清理预览：实例表、原始输入与候选掩码](assets/cleanup.zh-CN.png)](assets/cleanup.zh-CN.png)

*在预览表中选择实例，比较原始掩码和清理候选结果。显示 `unchanged` 表示这次不需要清理。*

### 7.1 清理什么

清理工具针对的是“主体完整、但同一个掩码里还有少量独立碎片”的情况。程序按 8 连通域检查，满足以下两个条件时，才会保留最大连通域并移除其他碎片：

1. 最大连通域占整个实例的比例达到 **Minimum main area**。
2. 每一个其他连通域的面积都严格小于“主体面积 × Maximum fragment”。

| 类别 | 默认主体最低占比 | 默认每块碎片与主体面积比上限 |
| --- | --- | --- |
| 铺板细胞 | 95% | 严格小于 1% |
| 气孔 | 99% | 严格小于 0.5% |
| 开口 | 99% | 严格小于 0.5% |

类别下拉框用于设置该类别的清理参数。实际运行时，会检查所选数据来源中的所有已有类别，并分别应用对应参数。

### 7.2 操作

1. 选择来源 **Current Image / Batch Folder / Merged FOV**。
2. 查看各类参数，首次建议保持默认。
3. 点击 **Preview cleanup**。
4. 在预览表中查看 `cleaned`、`review`、`empty` 或 `unchanged`。
5. 点击实例，比较左侧原始输入与右侧候选；洋红色标出拟移除像素。
6. 确认后点击 **Apply cleanup**。只关闭预览不会应用。
7. 需要记录时点击 **Export cleanup report**。
8. 应用后重新计算数值与生成高级证据。

如果其他连通域过大、主体面积占比不足，或掩码本身为空，工具会保留原样并标记供人工检查。它不会填孔、平滑边缘、连接断裂、合并相邻实例，也不会单纯因为实例很小就删除整个掩码。

### 7.3 恢复与人工修正的关系

**Restore original** 恢复的是清理前的掩码，不是重新执行模型预测。模型的原始预测可在复核窗口单独查看。清理过程保留实例编号和原有置信度。

如果重新预测，或在预览之后又修改了掩码，需要重新预览再应用。小碎片清理有助于减少面积、周长等测量中的干扰，但仍应对照原图确认没有误删真实结构。

<a id="review"></a>
## 8. 人工复核与掩码编辑

入口：**Segmentation > Mask review & validation > Open Review Workspace**。也可从顶部 **Review > Review Workspace** 打开；需要指定批量或大视场时，先核对左侧复核来源。

[![复核窗口中的图像类别选择、工具栏和质量表](assets/review.zh-CN.png)](assets/review.zh-CN.png)

*顶部选图像与类别，点击掩码或表格定位实例，右侧检查质量与状态。*

### 8.1 选择对象

先在窗口顶部选择图像和类别，再点击画布中的实例，或在右侧表格中选择对应行。按住 **Ctrl** 点击可多选同一类别的实例。表格 ID 可用于核对主画布和证据图库中的对象。

选择 **Raw predictions (read only)** 可以查看模型原始预测，但不能在该视图中编辑。需要修改时，先切回当前掩码。如果在主窗口重新运行了分割，可用 **Import Latest Segmentation** 更新复核数据，并确认所选来源正确。

### 8.2 工具

| 工具或按钮 | 使用方法 | 结果 |
| --- | --- | --- |
| Select / Ctrl: multi-select | 点击一个实例，Ctrl 添加选择 | 定位或多选同类实例 |
| Pan | 拖动画布 | 改变观察位置 |
| Paint selected | 选实例后涂画 | 给选中实例增加像素 |
| Erase selected | 选实例后擦除 | 去掉选中实例的像素 |
| Add polygon | 逐点画轮廓，双击、Enter 或 Finish Polygon 完成 | 新增实例，避免覆盖同类已有掩码 |
| Split selected with line | 选中一个实例，画分割线 | 线条切开后产生多个连通区域才构成有效拆分 |
| Merge Selected | 多选同类实例后点击 | 合并为一个实例 |
| Delete | 选择后点击或按 Delete | 删除所选实例的有效掩码 |
| Change Class | 选一个实例，指定目标类别 | 变更类别 |
| Undo / Redo | 点击按钮或 Ctrl+Z / Ctrl+Y | 撤销或重做支持的编辑 |

**Brush / cut (px)** 同时决定涂抹、擦除或拆分线的宽度，范围 1–200 px，默认 3 px。画多边形时按 **Esc** 取消尚未完成的绘制。

拆分实例时，最大部分保留原 ID，其余部分分配新 ID；合并时保留参与合并实例中较小的 ID。删除实例后，其他编号不会自动前移。更改类别时，新类别会分配自己的实例 ID。

### 8.3 质量队列

右侧选择 **Instances & Quality**，可按全部、未解决问题、已排除实例过滤。建议先检查以下标记：

- 置信度低或无效；低置信度建议阈值默认 0.5。
- 一个实例包含多个不连通部分。
- 接触边界、超出 ROI 或面积显著异常。
- 同类掩码相互重叠。
- 气孔与开口配对数量不符合一对一预期。

这些标记只是检查线索，不会直接改变掩码；是否需要修正仍要对照原图判断。

| 状态操作 | 含义 |
| --- | --- |
| Accept | 已人工确认；仍需满足置信度与 ROI 等统计规则 |
| Exclude | 保留掩码供追踪，但不纳入测量与计数 |
| Reset Review | 恢复未复核状态 |
| 编辑后的 corrected 状态 | 表示实例被修正，不代表模型新生成了可靠概率 |

质量列表里的 **Low confidence below** 仅控制低置信度提示，与主界面的分析阈值分别设置。点击 **Export Quality CSV** 可以导出当前图像各类别的质量记录，不受列表当前筛选条件限制。

### 8.4 原始概率与人工实例

人工新增的实例会用 `confidence=1` 标记，但这个数值并不是模型给出的 100% 置信度；编辑已有掩码也不会重新估计概率。需要比较修改前后的效果时，可以在 **Validation** 中分别评估原始预测与复核结果。

<a id="roi"></a>
## 9. ROI、边缘实例与统计规则

入口：复核窗口右侧 **Analysis Region**。

[![分析区域页面中的 ROI 绘制、纳入规则与有效面积](assets/roi.zh-CN.png)](assets/roi.zh-CN.png)

*Draw ROI 定义有效区，Exclude Area 排除区域；分别核对形态规则与计数规则。*

### 9.1 定义有效区域

1. 点击 **Draw ROI**，画出可分析的区域并完成多边形。
2. 对损伤、污染或不适合分析的部分，使用 **Exclude Area** 画排除多边形。
3. 观察有效面积，并选择形态和计数规则。
4. 需要恢复时点击 **Restore Full Image ROI**。

ROI 用来决定哪些实例参与统计，不会修改掩码本身。即使形态规则允许纳入与 ROI 相交的实例，计算的也是该实例的完整形状，而非 ROI 内的局部。

### 9.2 默认规则

| 统计用途 | 默认项 | 接触边缘的细胞 |
| --- | --- | --- |
| Shape statistics / 形态统计 | Exclude boundary-touching masks | 不进入形态汇总，相关形态值可为 NaN |
| Count & density / 计数和密度 | Centroid inside valid region | 重心在有效 ROI 内仍可计数 |

边界包括图像外缘和有效 ROI 的一像素周界。重心由所有前景像素中心求均值，四舍五入到最近像素后判断是否在有效区域。

可将形态规则改为 **Include any intersecting mask**，或将计数规则改为 **Entire mask away from boundary**。规则改变后，重新计算与分析。

### 9.3 结果如何解释

例如，某个边缘细胞可能满足 `include_count=True`，但 `include_shape=False`。它参与计数和密度计算，却不参与平均面积计算。因此，形态统计的样本数可能少于计数结果。

密度分母为有效 ROI 的像素面积除以比例尺平方，包含有效区域边界上的像素。标记为 **Exclude** 的实例不参与形态与计数；低于分析阈值的预测也会被过滤。

自定义 ROI 可能使部分要求矩形视场的 Voronoi/Ripley 汇总无法计算。ROI 边缘的细胞也可能缺少完整邻域，解读空间关系时需要结合实际区域检查。

<a id="measurements"></a>
## 10. 数值表型与主画布叠加

入口：**Workspace > Phenotypes**。

### 10.1 当前数值

在 **Current image measurements** 中点击 **Calculate**，软件会计算当前图像、当前类别的基础指标。切换类别后记得再确认一次。批量汇总和几何证据图库需要走各自的分析入口。

**Export data** 在单图模式下导出 Excel，在批量模式下导出基础 CSV。

单图导出的 Excel 工作表有时仍叫 `Stomata`，即使当前处理的是其他类别。核对数据时请查看 `Summary_Report` 中的 `Prompt`，不要只根据工作表名称判断；需要按类别区分的明细，可以导出高级分析中的 `measurements.csv`。

### 10.2 主画布叠加

**Image overlays** 中：

- **Metric labels**：在主画布叠加所选数值指标。
- **Geometry overlay**：在主画布叠加凸包、轴线、骨架等几何解释。
- **None**：关闭对应叠加。

ECT Fingerprint 不对应图像上的某个固定位置，因此只在单细胞图库中显示。指标含义可查看分析卡片和测量定义。

### 10.3 高级分析来源

| 来源 | 输入 |
| --- | --- |
| Current Image | 当前图像已经取得的标准类别掩码 |
| Batch Folder | 批次中各图像已取得的掩码与分析状态 |
| Merged FOV | 完成合并的全视场结果 |

**Analysis source** 只控制下方的几何和空间分析。它不会补做尚未完成的类别分割，也不会改变 **Current image measurements** 的计算范围。如果没看到高级分析按钮，向下滚动左侧面板即可。

[![向下滚动表型面板后显示的几何与空间分析按钮](assets/analysis-controls.zh-CN.png)](assets/analysis-controls.zh-CN.png)

*先在上方选择来源，再对所需分析点击 Analyze 和 Visualize；截图中已有实际生成的结果，因此可视化按钮可用。*

<a id="geometry"></a>
## 11. 单细胞几何分析

1. 确保所选来源至少有一个标准类别的分割结果。
2. 确认清理、人工编辑、阈值、比例尺及 ROI。
3. 点击 **Single-Cell Geometry > Analyze**，等待完成。
4. 点击 **Visualize** 打开独立图库。
5. 依次选择 **Image → Class → Target → Metric**。

结果窗口左侧的 **Image reference** 标出目标在原图中的位置，右侧 **Metric evidence** 显示对应几何证据。使用顶部选择器切换类别、实例编号和指标。`Target` 是当前图像、当前类别下的实例编号。

[![单细胞图库中的原图定位与指标证据](assets/geometry.zh-CN.png)](assets/geometry.zh-CN.png)

*左侧核对原图位置与裁剪范围，右侧查看指标；示例图库只演示一个铺板细胞的 20 个视图。*

### 11.1 可用的 20 个视图

| 形态轮廓 | 结构与图描述 | 热图与扫描 |
| --- | --- | --- |
| Solidity | Skeleton | Thickness Heatmap |
| Circularity | Convexity Defects (Lobes) | Curvature Heatmap |
| Feret Diameter | Multi-Scale Lobes | Geometric Stress Proxy |
| PCA Axes | Visibility Graph | ECT Scan 45 deg |
| Rectangularity | Closeness Centrality | ECT Scan 90 deg |
| Inscribed Circle | Betweenness Centrality | ECT Fingerprint |
| — | Lobe-Neck Structure | — |
| — | Protrusion Depth and Width | — |

这里列出的是 20 种可视化视图，不等于只有 20 个数值指标。某些边缘实例或形状不规则的掩码，可能无法生成全部视图。

### 11.2 阅读与导出

- **Interpretation** 查看当前图的解释。
- **Measurements and notes** 查看测量与分析说明。
- **View** 在支持的指标上切换白底证据与原图叠加。
- **Fit both** 适应两侧窗口；**100%** 按像素显示；滚轮缩放、拖动平移。
- **Export PNG** 保存右侧当前选中的白底或叠加证据，不保存整个双栏界面截图。
- **Export all results** 复制本次分析的所有结果和关联表格到独立目录。

导出的 PNG 使用证据图原始像素尺寸，不受窗口缩放影响。虽然部分图看起来像矢量图，目前保存的仍是 PNG，不能作为 SVG 编辑。

<a id="spatial"></a>
## 12. 群体空间分析

1. 完成气孔 `stoma`、铺板细胞 `pavement-cell`、开口 `area` 三类分割。
2. 大视场还须完成 **Merge FOV Multi-Results**。
3. 在 Phenotypes 选对应来源，点击 **Population Spatial Analysis > Analyze**。
4. 若提示缺少类别，返回分割页面手动补齐；再分析。
5. 点击 **Visualize**，选择全视场或具体匹配实例。

已经运行某类分割但检测到 0 个实例，与尚未对该类别执行分割不同。前一种情况仍可记录零检测结果，只是可能没有可显示的匹配对象。遇到这种情况，应回到原图检查阈值和预测结果。

[![群体空间图库：原图预测叠加与间隔关系证据](assets/spatial.zh-CN.png)](assets/spatial.zh-CN.png)

*左侧检查预测输入，右侧读取空间关系；通过目标与指标选择全视场或局部配对。*

### 12.1 三种主要证据

| 证据 | 观察什么 | 对照表 |
| --- | --- | --- |
| Stomatal one-cell spacing rule | 气孔间是否存在铺板细胞隔离，以及候选连接关系 | `spacing_pairs.csv` |
| Tricellular junctions | 铺板细胞三细胞交会区域 | `tricellular_junctions.csv` |
| Matched stoma/aperture evidence | 气孔复合体与开口的局部配对和形态关系 | `aperture_matches.csv` |

全视场左图将预测掩码叠加到原图：**气孔固定绿色、开口固定橙色、铺板细胞按实例区分颜色**。右侧保留白底空间证据，无需在图上绘制每个类别名和实例标号。

### 12.2 间隔图颜色

- **红色实线**：路径中没有间隔铺板细胞。
- **橙色实线**：有一个间隔铺板细胞。
- **蓝色虚线**：有两个或更多间隔铺板细胞。
- 没有有效路径或被候选过滤的连接不会绘制。

间隔线依赖分割掩码和邻接路径的计算结果。如果铺板细胞漏检、粘连或靠近视场边界，连线分类也可能受影响。解读时请回到原图核对，不要只看连线颜色。

**Entire image - field maps** 显示整个视场。**Stoma #16 / Aperture #5** 表示一个气孔与开口的匹配组合，两个编号分别属于各自的类别。开口密集或掩码重叠时，建议对照原图确认配对结果。

<a id="validation"></a>
## 13. 与人工标注对照评估

入口：复核窗口右侧的 **Validation**。每次评估针对一张图像的一个类别。该功能用于比较预测和人工标注，不会训练模型，也不会自动评估整个文件夹。

[![导入参考标注前的评估界面](assets/validation.zh-CN.png)](assets/validation.zh-CN.png)

*依次设置参考标注、预测来源、IoU 与 ROI 规则，再评估和导出。示例没有人工标签，因此不展示准确率。*

### 13.1 首选：整数实例标签图

准备与原图宽高完全一致的二维整数 TIFF 或 PNG：

```text
0 = 背景
1 = 第一个实例的全部像素
2 = 第二个实例的全部像素
...
```

实例编号允许跳号，例如 `1、4、19`。一个正整数表示一个实例，该实例的所有像素都使用这个编号。导入的标签图应对应当前选中的类别，例如评估铺板细胞时，就只导入铺板细胞的实例标签。

RGB 彩色掩码、浮点概率图，以及仅用 `0/255` 标出多个细胞的二值语义图，都不符合这里的实例标签要求。如果实例超过 255 个，须使用足够位深的整数格式，避免编号被截断。

### 13.2 COCO JSON

还可以导入包含 `images`、`categories`、`annotations` 的 COCO 多边形 JSON。软件根据 `file_name` 匹配当前图像；当 JSON 只有一条 image 记录时，也可以将它作为候选，但图像宽高必须一致。类别名称支持标准键及常见英文别名，例如 `stomata`、`pavement cells`、`aperture`。

导入时会将多边形转为像素掩码，也支持可解码的未压缩 RLE。**压缩 RLE 和 crowd 标注不支持。** 对有孔洞或复杂边界的实例，建议优先使用整数标签图。

### 13.3 执行

1. 选择图像与类别，点击 **Import Ground Truth**。
2. 选择标签文件；尺寸不一致会拒绝，不自动缩放。
3. 需要视觉核对时勾选 **Show reference outlines (rose)**。
4. 选择 **Reviewed masks · all non-excluded instances** 或 **Raw model predictions · all instances**。
5. 设置 **Matching IoU**，默认 `0.5`。
6. 按研究协议决定是否勾选 **Apply count / ROI rule to both sets**。
7. 点击 **Evaluate Selected Class**。
8. 查看 TP、FP、FN、Precision、Recall、F1、像素 IoU/Dice、匹配边界与形态误差。
9. 点击匹配表行定位对应预测，结合未匹配 ID 检查漏检、误检及合并。
10. 点击 **Export Validation JSON + Matches CSV**。

评估使用当前来源中的全部原始预测，或全部未排除的复核实例，不会自动套用主界面的置信度阈值。比较不同结果时，请保持 Matching IoU、ROI 和实例纳入规则一致。

实例采用一对一匹配，先尽量匹配更多符合阈值的对象，再比较 IoU。形态误差只针对匹配成功的实例，因此需要结合 FP、FN 一起判断。修改掩码后应重新评估，再导出结果。

<a id="projects"></a>
## 14. 项目保存与自动恢复

### 14.1 手动保存

使用 **Project > Save Project** 或 **Ctrl+S**；另存为用 **Ctrl+Shift+S**。首次保存选择路径，扩展名为 `.epireasoner`。

`.epireasoner` 项目包含原图、原始预测和当前掩码，也保存实例 ID、复核与清理记录、ROI、比例尺、统计规则、编辑历史以及已导入的标注和评估信息。原图会一起保存，之后打开项目不需要再寻找最初的图片文件。

项目文件不含模型权重、EpiBrain 会话推理状态和完整的高级分析图库，也无法直接续跑中断的大视场任务。需要保留图表时，请另外导出结果文件夹。

### 14.2 打开与继续

1. 点击 **Project > Open Project** 或 **Ctrl+O**。
2. 如有未保存更改，按提示先保存或明确丢弃。
3. 选择项目；检查当前图像、类别、比例尺、ROI 和实例状态。
4. 可以直接继续复核、编辑与计算。
5. 需要重新预测时，再加载 EpiVision；项目不会自动加载权重。
6. 需要高级图库时重新 **Analyze**。

### 14.3 自动保存

软件每 120 秒检查一次自动保存条件：已有可保存的图像、存在未保存的更改，并且没有冲突的后台任务时，才会写入恢复文件。因此，自动保存不等于每次编辑都会立刻落盘。

| 情况 | 恢复文件位置 |
| --- | --- |
| 已保存过的项目 | 原路径后追加 `.autosave.epireasoner`，例如 `sample.epireasoner.autosave.epireasoner` |
| 尚未指定项目路径 | Qt 的 GenericDataLocation 下 `EpiReasoner/recovery.epireasoner` |

在 Windows 上，未命名项目的恢复文件通常位于当前用户的应用数据目录下。具体路径因系统账户和配置而异。

打开项目时，如旁边有更新的自动保存，软件会提示恢复。也可使用 **Project > Recover Autosave…**。恢复后检查内容，再手动保存为需要保留的项目。

### 14.4 关闭与文件管理

退出程序时，如果有未保存的修改，软件会询问是否保存。后台任务未结束时，请按界面提示处理，不建议直接结束进程。

`.epireasoner` 内部采用 ZIP、JSON 和数组数据组织。遇到项目损坏时，请保留原文件副本和错误信息，不要直接修改压缩包内部成员。大视场生成的 NPZ 中间文件也不能当作项目文件使用。

<a id="epibrain"></a>
## 15. EpiBrain 文本问答

1. 在右侧 **EpiBrain Model Setup** 选择默认模型或自定义路径。
2. 使用 **Browse** 选择完整模型目录，或输入可访问的模型 repo ID。
3. 点击加载，等待状态就绪。
4. 输入问题，按 Enter 或点击 **Send**。
5. 用 **Clear History** 清理界面历史；暂时不用时点击卸载释放资源。

模型目录需要包含匹配的配置文件、权重和 tokenizer。EpiBrain 使用 Transformers 加载模型，并启用了 `trust_remote_code=True`，因此**只应加载来源可信的模型**。如果设备支持 CUDA，加载器会优先尝试半精度及自动设备分配，实际内存需求取决于模型和硬件。

EpiBrain 目前只读取输入框中的文字，界面上的聊天历史未必会完整送入下一轮推理。需要引用之前的实验数据时，建议在新问题中再写一次。

例如可以这样提问：“样本 A 的气孔密度为……，比例尺为……，ROI 为……，这些数据应如何解释？可能有哪些测量误差？”相关数值需要自己填写，EpiBrain 不会自动读取当前分割结果或表型表格。

<a id="display"></a>
## 16. 显示、快捷操作与导出选择

### 16.1 显示设置

**Display** 可调整缩放、实例编号、面积标签、字体、边界框和长短轴，也可以重新计算轴线。细胞较密集时，可以隐藏编号减少遮挡。主画布默认居中适配图像；平时用滚轮缩放、拖动画布平移，启用绘框或标尺工具后，拖动操作则用于绘制。

**Dark Mode** 会切换主窗口及相关窗口的主题，但不会改变原图的颜色，也不会把白底分析证据改成黑底。

部分下拉框关闭时不会响应滚轮，以免误切换选项。需要修改时，请点击展开或使用键盘选择。

### 16.2 快捷操作

| 位置 | 操作 | 用途 |
| --- | --- | --- |
| 主窗口 | Ctrl+O | 打开项目 |
| 主窗口 | Ctrl+S | 保存项目 |
| 主窗口 | Ctrl+Shift+S | 项目另存为 |
| 文本分割 / 聊天输入 | Enter | 提交当前输入 |
| 复核窗口 | Ctrl+Z / Ctrl+Y | 撤销 / 重做 |
| 复核窗口 | Ctrl + 点击 | 多选同类实例 |
| 复核窗口 | Delete | 删除选择的实例 |
| 复核多边形 | 双击 / Enter | 完成 |
| 复核绘制 | Esc | 取消未完成绘制 |
| 复核与图库画布 | 滚轮 / 拖动 | 缩放 / 按当前工具平移 |

### 16.3 应保存哪种文件

| 目的 | 保存内容 |
| --- | --- |
| 下次接着修正 | `.epireasoner` 项目 |
| 统计某一批图像 | 基础 CSV 或批量综合 Excel，并保留纳入规则 |
| 投稿或分享某一指标图 | 当前证据 PNG，核对尺寸和解释 |
| 保存完整可核查的几何或空间分析 | Export all results 的整个文件夹 |
| 报告分割准确性 | Validation JSON、Matches CSV、标注版本和评估协议 |
| 追踪手动排除与清理 | Quality CSV、Cleanup report、项目历史 |

CSV 使用 UTF-8 编码，部分文件带有 BOM，方便 Excel 识别中文。遇到空值或 `NaN` 时，先检查实例纳入规则、样本量和指标计算条件，不要直接用 0 填充。

<a id="recipes"></a>
## 17. 典型操作流程

### 示例 A：单张图像的铺板细胞形态分析

1. 加载 EpiVision，先设置比例尺。
2. Standard 上传图像，预设 `pavement-cell`，Segment。
3. Mask Cleanup 来源 Current Image，预览后应用合适的清理。
4. Review Workspace 检查破碎、误粘连、漏检与边缘；定义 ROI。
5. Phenotypes 选择 Current Image，Calculate 查看当前数值。
6. Single-Cell Geometry Analyze / Visualize。
7. 按 Target 找到感兴趣细胞，对照原图与 Solidity、PCA、骨架或厚度。
8. Export all results，保存项目。

### 示例 B：批量分析气孔密度与细胞形态

1. 准备同倍率图像，核对标定；不同倍率的图像分别确认其分辨率。
2. Batch 选择文件夹，Analyze All (Multi)。
3. 清理来源 Batch Folder，预览；选择代表性结果核验后应用。
4. 复核来源 Batch Folder，逐图确认 ROI、形态与计数规则。
5. Batch Export Data 导出综合 Excel。
6. Phenotypes 来源 Batch Folder，分别运行几何与空间分析并完整导出。
7. 记录每张图像有效面积和计数，不用“整批平均密度”替代逐图数据。
8. 保存项目；如需科研分组统计，在导出的逐图表上另行按实验单位分析。

### 示例 C：大视场图像的空间分布分析

1. 校准并上传 High-Res Image。
2. 512×512、20% 重叠作为初始分块设置，Preview 检查。
3. Process FOV Multi-Prompt，完成后 Merge FOV Multi-Results。
4. 检查拼接缝和三类完整性，Merged FOV 清理与人工复核。
5. 在有效区域规则一致的前提下，运行 Population Spatial Analysis。
6. 对照左侧固定类别色掩码，查看间隔关系、三连接点和局部配对。
7. 导出完整空间结果及 FOV Excel，保存合并后的项目。

<a id="troubleshooting"></a>
## 18. 故障排查与功能限制

| 现象 | 检查与处理 |
| --- | --- |
| 入口提示先加载模型 | 新图上传与预测需要已加载 EpiVision；从 Setup 加载后重试 |
| 找不到 BPE 文件 | 选择真实的 BPE 压缩词表，核对 `model/EpiVision/` |
| 免安装版提示缺少文件或 DLL | 确认已完整解压发布包，没有单独复制 EXE；保留错误信息并核对发布说明 |
| 从源码启动时 SAM3 导入或 DLL 报错 | 检查 Python 环境、PyTorch/CUDA 和 SAM3 安装，记录终端错误信息 |
| 修改了源码，但运行的界面没有变化 | 确认启动的是源码目录中的 `main.py`，而不是之前打包的 EXE |
| 清理后仍有破碎主体 | 较大多连通区域会保留为 review；用人工工具检查，而不是无限提高阈值 |
| 边缘细胞没有形态图 | 默认形态规则排除边界实例，检查 ROI 和 include_shape |
| 高级分析按钮灰色或提示过期 | 检查来源、类别是否齐全；在当前状态重新 Analyze |
| 空间分析没有开口匹配 | 核对 `area` 已完成、是否检测为零、阈值是否过滤掉实例及原图对应关系 |
| Target 编号不连续 | ID 稳定且按类别独立，删除、过滤与纳入规则会留下空号 |
| 单图 Excel 类别看起来不对 | 基础出口可能统一用 Stomata 表名，查看 Prompt；分类明细可用高级 measurements.csv |
| 面积或密度数量级不合理 | 检查是否把 μm/px 当成 px/μm，是否缩放后未更新标定，是否 ROI 面积很小 |
| 均值或部分字段空白 | 可能为边缘排除、样本不足或算法条件不满足；查看定义与纳入列 |
| 参考标签导入失败 | 必须二维整数、同宽高、非负；RGB 掩码及自动缩放不支持 |
| COCO 导入失败 | 检查文件名、宽高、类别与多边形格式，压缩 RLE/crowd 不支持 |
| 打开项目没有模型 | 项目记录路径，不包含权重；需要预测时手动加载 |
| 打开项目没有图库 | 项目保留输入状态，重新 Analyze；此前图像需从导出目录查看 |
| 大视场运行很慢或内存高 | 实例数及高级图数量均会增加开销；先少量代表性图验证，卸载闲置语言模型 |
| 改合并滑块没效果 | 当前边缘修复合并未读取这两个 UI 值，见大视场章节 |
| 切换中文后提示词还是英文 | 模型输入和机器字段保持不变，是预期行为 |

**目前的功能范围：** EpiReasoner 面向二维显微图像的分割、复核和表型测量，暂不提供实验分组管理、利用标注重新训练模型、多图配准拼接、时间序列追踪或三维重建。EpiBrain 也不能直接读取图像和表型结果。用于科研报告时，建议保留原始图像、复核记录和必要的独立验证结果。
