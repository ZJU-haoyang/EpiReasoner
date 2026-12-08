# Documentation illustrations / 文档配图说明

[中文](#zh) · [English](#en)

<a id="zh"></a>
## 中文

本目录为中英文文档提供本地配图和语言按钮。所有图片引用均不依赖外部图床；语言按钮链接到同一份文档的另一语言版本，适用于 GitHub 和支持相对链接的 Markdown 阅读器。

| 文件 | 来源与含义 |
| --- | --- |
| `overview.*.png` | 实际 PyQt5 主界面，显示仓库小图的本地 EpiVision 预测 |
| `setup.*.png`、`segmentation.*.png`、`phenotypes.*.png`、`analysis-controls.*.png` | 实际操作面板；分析控制图滚动到了高级分析按钮所在位置 |
| `review.*.png`、`roi.*.png` | 同一预测数据的人工复核和分析区域界面；没有为截图伪造人工修正结果 |
| `cleanup.*.png` | 实际清理预览，未执行 Apply；候选可能保持原样 |
| `geometry.*.png` | 以铺板细胞 #33 为例，实际生成的 20 视图图库 |
| `spatial.*.png` | 由三类实际预测生成的空间证据图库 |
| `validation.*.png` | 尚未导入参考标签的评估界面，不包含准确率结论 |
| `methods.*.png` | 软件测量定义窗口，版本为 `epireasoner-measurements-2` |
| `fov-preview.*.png` | 仓库大图的真实分块网格预览，未展示预测或合并完成状态 |
| `example-solidity.png`、`example-pca.png`、`example-skeleton.png`、`example-thickness.png` | 从同一次几何分析复制的原生证据 PNG，未重绘结果 |
| `language-*.svg` | 本地矢量语言按钮；深色按钮表示当前语言 |
| `screenshot-provenance.json` | 示例路径与 SHA-256、权重路径、标定说明、预测数、目标实例和分块参数 |

截图后缀 `en` / `zh-CN` 表示界面语言。采集时直接运行仓库 PyQt5 窗口与分析模块，使用 Qt offscreen 渲染及显式加载的本机字体，没有生成式 AI 界面图。截图是在分析过程中采集，不是用户桌面截屏。

小图来源：[512 × 512 示例](../../example/20250119-21-20-40+cpout_patch_r0_c0.png)；本地权重为 `model/EpiVision/EpiVision.pt`，原始预测分别为气孔 25、铺板细胞 63、开口 11。截图使用默认的 `1.0 px/μm` 和 `0.50` 分析阈值。**示例没有经核实的真实比例尺，也没有参考标签；物理量仅作界面演示，预测数不是准确率或人工真值。** 两张示例图不视为已确认的裁剪配对。

大图来源：[4096 × 2732 示例](../../example/20250119-21-23-39+cpout.png)；512 × 512、X/Y 各 20% 重叠，实际预览得到 70 块。

原先手册中的 14 张局部截图仍保留在上一级目录，文件名未改；新增图替代了空白主界面的展示，并补齐复核、ROI、清理、图库与评估入口。局部旧截图中的英文控件可与正文的中英文名称对应。切换文档语言不会改变这些既有英文截图。

<a id="en"></a>
## English

These local assets provide bilingual documentation figures and language buttons. Buttons link to the same document in the other language. Relative links work in GitHub and compatible Markdown readers without an external image host or JavaScript.

`en` / `zh-CN` suffixes identify UI language. Screenshots were rendered from the repository's actual PyQt5 widgets using Qt offscreen and explicitly loaded installed fonts. They are application captures, not generated UI mockups or screenshots of the user's desktop.

The [512 × 512 example](../../example/20250119-21-20-40+cpout_patch_r0_c0.png) was inferred locally with `model/EpiVision/EpiVision.pt`: 25 raw stomatal, 63 pavement-cell, and 11 aperture predictions. Geometry illustrates pavement-cell ID 33 and its 20 available view types; spatial evidence uses the actual three-class results. The four `example-*.png` files are native evidence outputs from that same instance, copied without redrawing.

**No verified physical calibration or reference instance labels were supplied.** The screenshot scale is the default `1.0 px/μm`, and the analysis threshold is `0.50`. Physical values illustrate the UI only. Prediction counts are not ground truth or an accuracy benchmark. Validation screenshots intentionally show controls before reference import. Cleanup screenshots show a preview without Apply; unchanged candidates are valid.

The [4096 × 2732 example](../../example/20250119-21-23-39+cpout.png) generated a real 70-tile preview at 512 × 512 with 20% overlap in each direction. It is a preview, not a completed full-image inference/merge. The two examples are not assumed to be a verified crop pair.

The original 14 close-ups remain in the parent directory with their filenames preserved. They retain their original English controls. New captures cover review, ROI, cleanup, analysis galleries, definitions, and evaluation controls. See [screenshot-provenance.json](screenshot-provenance.json) for machine-readable provenance and [the user guide](../USER_GUIDE.en.md) for operations.
