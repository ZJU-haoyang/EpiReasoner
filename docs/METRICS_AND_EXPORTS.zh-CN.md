# EpiReasoner 指标与导出说明

[![中文](assets/language-zh-active.svg)](METRICS_AND_EXPORTS.zh-CN.md) [![English](assets/language-en.svg)](METRICS_AND_EXPORTS.en.md)

这里整理了 EpiReasoner 的测量指标、统计规则和导出文件格式。具体操作参见[使用手册](USER_GUIDE.zh-CN.md)；安装和源码运行方法见 [README](../README.zh-CN.md)。

**测量定义版本：** `epireasoner-measurements-2`。本文按这一版本说明各项计算方法；合并不同版本的结果前，请先核对指标定义。

各项指标的定义维护在 [`core/measurement_registry.py`](../core/measurement_registry.py)。软件内可通过 **Review > Measurement Definitions** 或复核窗口的 **Methods** 查看；导出结果中的 Excel 工作表 `Measurement_Definitions` 和 `measurement_definitions.json` 也保存了定义及使用限制。

[![测量定义窗口中的版本、指标列表与当前公式](assets/methods.zh-CN.png)](assets/methods.zh-CN.png)

*在测量定义窗口中选择指标，可以查看单位、公式和使用限制，也可以导出 JSON。中英文界面的数据字段键保持一致。*

## 目录

- [1. 坐标、单位与输入](#units)
- [2. 纳入规则与数据状态](#inclusion)
- [3. 基础几何指标](#geometry)
- [4. 骨架、厚度、裂片、图特征与 ECT](#descriptors)
- [5. 群体指标与几何代理量](#population)
- [6. 空间证据表](#spatial)
- [7. 人工标注评估指标](#validation)
- [8. 导出文件与字段](#exports)
- [9. 结果记录与复现建议](#reporting)

<a id="units"></a>
## 1. 坐标、单位与输入

图像比例尺记为 `s`，单位是 **px/μm**。长度、面积和密度的换算公式如下：

```text
长度 L_μm = L_px / s
面积 A_μm² = A_px / s²
面积 A_mm² = A_μm² / 1,000,000
密度 D_mm⁻² = 实例计数 / A_mm²
```

例如，有效区域有 1,000,000 个像素，比例尺为 2 px/μm，换算后面积是 250,000 μm²（0.25 mm²）。若其中有 50 个符合计数规则的气孔，密度为 200 mm⁻²。

| 换算检查 | 像素输入 | 在 2 px/μm 下 |
| --- | --- | --- |
| 长度 | 200 px | 100 μm |
| 面积 | 400 px² | 100 μm² |
| 密度 | 50 个气孔 / 1,000,000 有效 px² | 200 mm⁻² |

图像以左上角为坐标原点，x 向右、y 向下。`center_x`、`center_y` 保留像素坐标（px），不会自动转换成 μm。PCA 朝向以 x 轴为基准，相差 180° 的两个方向表示同一条轴。

所有测量均基于二值实例掩码：面积按前景像素计数，掩码里的孔洞算背景。未清理的离散碎片同样参与计算，因此可能影响面积、凸包、周长、重心和协方差。

默认比例尺 `1.0` 只是初始设置，并非真实标定。没有校准的图像，即使软件显示 μm、μm² 或 mm⁻²，也不能直接将这些数值当作实际物理测量结果。

<a id="inclusion"></a>
## 2. 纳入规则与数据状态

### 2.1 形态统计与计数规则

| 字段 | 含义 |
| --- | --- |
| `include_shape` | 是否满足形态测量条件 |
| `include_count` | 是否满足计数条件 |
| `inclusion_reason` | 主要空间排除原因，如 `boundary`、`outside_roi`；部分导出文件还会记录 `excluded` |
| `area_px` | 原始前景像素数量，作为诊断信息，不等于一定进入形态汇总 |

形态统计默认使用 `shape_rule=fully_inside`：掩码必须完全位于图像和有效 ROI 内部。计数默认使用 `count_rule=centroid`：重心落在有效区域内即可计数。边界判断基于有效区域的 3×3 腐蚀结果，相当于排除一像素宽的边缘。

[![复核窗口中的形态规则、计数规则与有效区域设置](assets/roi.zh-CN.png)](assets/roi.zh-CN.png)

*靠近边缘的实例可能计入密度，但不参与平均面积计算。请分别查看形态统计和计数的纳入标志。*

如果把形态规则改为 `all`，只要掩码与有效区域相交就可参与统计，且计算仍使用完整掩码，不会按 ROI 裁切。计数规则改为 `fully_inside` 后，接触边界的实例不再计数。无论选用哪种规则，密度分母始终是有效 ROI 的全部有效像素面积。

置信度阈值、空掩码、人工 **Exclude** 和空间规则也会影响实例是否纳入统计。不同导出文件保留的记录并不完全相同：基础批量 CSV 可能包含被排除的诊断行，高级几何分析的 `measurements.csv` 则主要记录实际参与分析的实例。因此，不能直接把某个文件的行数当作分割实例总数。

### 2.2 NaN、空值与零

- **零**：在该定义下得到的有效数值，例如没有检测到某种结构。
- **NaN / 空值**：可能为边缘排除、样本不足、没有有效图、分母为零或指标不适用。
- **无行**：可能是被过滤、排除、删除，或者该出口只保留可分析对象。

后续整理表格时要区分零、空值和缺失行，不要统一填成零。最好同时记录符合计数规则、符合形态规则以及实际得到有效测量值的实例数量。

### 2.3 人工复核与置信度

`accepted` 表示已经人工检查，并不免除置信度和边界规则；`excluded` 则保留实例记录，但不再参与测量和计数。

人工新增的实例会使用 `confidence=1` 作为编辑标记，这不是模型给出的 100% 置信度。实例 ID 按图像、类别分别编号，删除后不会自动补齐空缺。

<a id="geometry"></a>
## 3. 基础几何指标

下表使用 `A_px` 表示前景像素数，`P_px` 表示像素单位的轮廓长度；`λmax`、`λmin` 分别是前景像素中心样本协方差矩阵的最大和最小特征值。

| 字段 | 指标及单位 | 计算方法 |
| --- | --- | --- |
| `area_um2` | 面积，μm² | `A_px / s²`，不计孔洞 |
| `perimeter_um` | 周长，μm | OpenCV 闭合轮廓长度总和除以 s，包括多个连通部分及孔洞边界 |
| `center_x` / `center_y` | 重心，px | 全部前景像素中心的 x/y 均值 |
| `width_um` / `height_um` | 轴对齐包围框宽高，μm | `(max−min+1)/s` |
| `major_axis_um` | PCA 长轴，μm | `4√λmax / s` |
| `minor_axis_um` | PCA 短轴，μm | `4√λmin / s` |
| `pca_angle` | PCA 朝向，degree | 最大特征向量相对 x 轴的角度，按 180° 等价理解 |
| `aspect_ratio` | 长宽比，无量纲 | PCA 长轴 / PCA 短轴 |
| `feret_diameter_um` | 最大 Feret 直径，μm | 凸包像素中心之间最大两点距离除以 s |
| `circularity` | 圆度，无量纲 | `4πA_px / P_px²` |
| `solidity` | 实心度，无量纲 | 前景像素面积 / 栅格凸包像素面积 |
| `convexity` | 凸性，无量纲 | 凸包轮廓周长 / 对象轮廓周长 |
| `rectangularity` | 矩形度，无量纲 | 像素面积 / 像素中心的最小旋转矩形面积 |
| `undulation_index` | 起伏指数，无量纲 | `P_px / (2√(πA_px))` |
| `lobeyness` | 裂片起伏比，无量纲 | 对象周长 / 凸包周长 |

| 实心度：轮廓与凸包 | PCA 轴线：像素分布方向与尺度 |
| --- | --- |
| [![铺板细胞 33 实际导出的实心度 PNG](assets/example-solidity.png)](assets/example-solidity.png) | [![同一实例实际导出的 PCA 轴线 PNG](assets/example-pca.png)](assets/example-pca.png) |

*两张 PNG 均来自示例中的铺板细胞 #33，分别展示实心度和 PCA 轴线。*

PCA 长短轴基于前景像素坐标的协方差矩阵计算，表征细胞沿主轴方向的分布尺度，不等同于轮廓的最大长度、最小宽度或最大 Feret 直径。对于裂片较深的细胞，轴线可能超出细胞轮廓。小实例还容易受到像素离散化和轮廓估计的影响，圆度、矩形度偶尔会大于 1；软件不会强制截断这些值。

<a id="descriptors"></a>
## 4. 骨架、厚度、裂片、图特征与 ECT

### 4.1 骨架与厚度

| 字段 | 定义 | 解释限制 |
| --- | --- | --- |
| `skeleton_len_um` | 二值骨架像素数 / s | 是长度代理，斜向步长未乘 √2 |
| `max_inscribed_width_um` | `2 × 最大欧氏距离变换 / s` | 表示最大内切直径，不是任意位置细胞宽度 |
| `thickness_mean_um` | 所有前景像素的 `2×距离变换/s` 均值 | 是面积加权的局部厚度描述 |
| `thickness_std_um` | 上述厚度的总体标准差 | 随形状与采样改变 |
| `thickness_cv` | 距离变换的总体标准差 / 均值 | 无量纲，厚度比例的 CV 相同 |
| `lec_coverage` | 最大内切圆面积 / 实例前景像素面积 | 几何覆盖率，不是生理面积占比 |

| 骨架：基于骨架像素数的长度估算 | 厚度：到背景的局部距离 |
| --- | --- |
| [![细胞 33 的实际骨架证据 PNG](assets/example-skeleton.png)](assets/example-skeleton.png) | [![细胞 33 的实际厚度热图 PNG](assets/example-thickness.png)](assets/example-thickness.png) |

*左图展示骨架，右图展示局部厚度。具体数值请查看测量表，不能仅凭线条长度或热图颜色估算。*

### 4.2 裂片与突出部

| 字段 | 计算方法 |
| --- | --- |
| `lobe_count` | 选定外轮廓中深度超过 2 px 的凸缺陷计数 |
| `lobe_count_multi` | 在 2、4、8 px 深度阈值下的有效凸缺陷计数均值 |
| `lobe_area_mean` | 多阈值有效缺陷的 `深度×凸包弦宽/2` 均值，再除以 s² |
| `lobe_width_mean` | 相同缺陷集合的凸包弦宽均值 / s |
| `lobe_autocorr` | 缺陷三角形中心的平均反距离归一化代理，需超过 5 次检出 |

同一个裂片在不同阈值下可能被重复检出，因此 `lobe_count_multi` 是多个阈值下的平均计数，可能出现小数，不代表人工标注的裂片总数。这里的阈值以像素为单位，跨分辨率比较时需要注意采样差异。`lobe_autocorr` 只是几何代理量，不是 Moran's I，也没有做空间显著性检验。

### 4.3 可见性图（VG）

可见性图使用实例最大的外轮廓。程序先以轮廓周长的 0.5% 为容差进行近似，再采样最多 50 个节点。相邻节点直接连接，非相邻节点则根据连线中点是否落在掩码内决定是否连接。由于没有完整检查线段与孔洞的关系，这是一种近似的图特征。

| 字段组 | 含义 |
| --- | --- |
| `vg_avg_degree` | 节点平均度 |
| `vg_density` | 无向图密度 `2E/[N(N−1)]` |
| `vg_degree_skew` / `vg_degree_kurt` | 度分布偏度 / 超额峰度 |
| `vg_closeness_mean` | NetworkX 接近中心性均值 |
| `vg_closeness_skew` / `vg_closeness_kurt` | 接近中心性分布偏度 / 超额峰度 |
| `vg_betweenness_mean` | 归一化介数中心性均值 |
| `vg_clustering_mean` | 平均局部聚类系数 |
| `lobe_count_vg` / `neck_count_vg` | 接近中心性轮廓上满足条件的互补极值计数 |

证据图与共享测量表在轮廓采样和线段判断上可能采用不同方法。比较不同样本时应使用共享测量表中的字段，不要直接数图上的节点或连线来推算指标。

### 4.4 轮廓转角与几何特征分析

`curvature_mean`、`curvature_std`、`curvature_skew` 和 `curvature_kurt` 统计外轮廓相邻线段的绝对转角，其中均值使用 **radian proxy**。这些数值并非按弧长归一化后的连续曲率，轮廓像素的采样方式也会影响结果。

**Geometric Stress Proxy** 热图综合了离散轮廓转角和距离变换得到的局部厚度，并经过最大值滤波和高斯平滑。颜色强度没有物理单位，只能用来观察几何变化，**不能当作力、压力、材料参数或细胞机械应力的实测值**。

### 4.5 ECT / 切片游程特征

ECT 相关特征通过旋转掩码计算：在固定画布上取 36 个角度（从 0° 到小于 180°），使用最近邻插值，并统计每个角度下各行的前景连续区段数（游程数）。

| 字段 | 含义 |
| --- | --- |
| `ect_mean` | 角度—行游程矩阵均值 |
| `ect_var` | 同一矩阵总体方差 |
| `ect_max_amp` | 矩阵最大值减最小值 |
| `ect_fourier_low` | 角度平均游程剖面的 FFT 零号系数幅度，即 DC 分量 |

界面提供 45°、90° 扫描图和完整 Fingerprint。这里计算的是 **slice-run proxy**，不是完整考虑孔洞的累积 Euler characteristic transform。由于掩码在固定画布上旋转，边缘结构可能被截断。另外，`ect_fourier_low` 取的是 FFT 直流分量（DC），而不是非零低频振荡项。

<a id="population"></a>
## 5. 群体指标与几何代理量

| 指标或字段 | 定义与解释 |
| --- | --- |
| `stomatal_density_per_mm2` | 计数纳入气孔数 / 有效面积 mm² |
| `stomatal_index_percent` | `100 × 气孔数 / (气孔数 + 铺板细胞数)`；附属细胞的分类口径需在样本间一致 |
| `voronoi_area_um2` | 有限 Voronoi 区域与矩形视场相交后的面积；无界区域不可用 |
| `voronoi_entropy` | 有效有限 Voronoi 多边形“边数频率”的 Shannon 熵，超过 5 个有效区域才计算；不是面积分布熵 |
| `ripley_L_max` | 一组半径上的 `max(√(K(r)/π)−r)`，单位 μm |
| `pcf_g_max` | Ripley K 的有限差分导数构成的 pair-correlation 最大值 |
| `csr_deviation` | `√(K(r)/π)−r` 的均方值，单位 μm²；不是统计显著性 |
| `stomatal_distribution_uniformity` | 气孔最近邻距离的 `1/(1+CV)`，作为均匀性代理 |
| `aperture_ratio_mean` | 形态面积有效的开口与最近气孔的面积比均值，距离条件为小于 50 μm |

Ripley 分析需要至少 10 个符合计数规则的点，并在 1 μm 至图像较短边物理长度一半之间取 20 个半径；如果没有有效半径区间，则无法计算。当前实现**没有边缘校正、随机包络或显著性检验**。设置自定义 ROI 后，依赖矩形视场的 Voronoi 和 Ripley 汇总指标也将不可用。

### 5.1 理想化气孔导度

`gs_capacity_mol_s` 根据假定的几何参数计算单个气孔的理论导度容量。`theoretical_gsmax_mol_m2_s` 将符合形态纳入规则的气孔容量相加，再除以有效面积（m²）。

```text
a_max = π × (PCA 长轴/2) × (PCA 长轴/4)
depth = PCA 短轴
capacity = D × a_max / [Vm × (depth + π/2 × √(a_max/π))]
D = 2.49×10⁻⁵ m²/s
Vm = 0.0244 m³/mol
```

代入公式前，长度需要从 μm 转换为 m。常数对应约 25°C、101.325 kPa；最大开口面积和孔道深度来自几何假设，并未直接测量真实孔道。因此结果只能视为气孔复合体的理论估算，**不能代替实际气体交换速率或瞬时气孔导度**。铺板细胞若有同名几何代理量，也不能按气孔导度解释。

<a id="spatial"></a>
## 6. 空间证据表

空间关系分析的实现位于 [`core/spatial_evidence.py`](../core/spatial_evidence.py)。它只使用符合计数规则的实例，根据轮廓构建关系图；这一流程与逐像素的形态测量不同。

[![原图预测叠加与气孔候选间隔关系图](assets/spatial.zh-CN.png)](assets/spatial.zh-CN.png)

*红色实线表示路径上没有间隔铺板细胞，橙色实线表示一个，蓝色虚线表示两个或以上。具体配对结果可结合原图和导出表检查。*

### 6.1 spacing_pairs.csv

| 字段 | 含义 |
| --- | --- |
| `stoma_a` / `stoma_b` | 当前图像气孔类别中的两个实例 ID |
| `pavement_cells_between` | 按当前关系图路径计算的间隔铺板细胞数 |
| `distance_px` | 两气孔轮廓重心之间的像素距离；物理距离需除以标定 |
| `distance_um` | 高级分析导出时追加的物理距离，等于 distance_px / 标定 |

该表只包含关系图筛选出的候选气孔对，不会列出全部两两组合。没有有效路径的候选不会画出连接线。`pavement_cells_between` 分别为 0、1、≥2 时，对应红色实线、橙色实线和蓝色虚线。

### 6.2 tricellular_junctions.csv

| 字段 | 含义 |
| --- | --- |
| `x_px` / `y_px` | 检出的交会区域中心位置 |
| `region_area_px` | 对应候选连接区域的像素面积 |

表中记录的是根据掩码和几何规则找到的三细胞交会区域候选，不是经过人工确认的细胞壁力学结点。分割间隙、掩码粘连以及图像边界均可能影响检出结果。

### 6.3 aperture_matches.csv

| 字段 | 含义 |
| --- | --- |
| `stoma_id` / `aperture_id` | 匹配的气孔与开口实例 ID |
| `stoma_area_px` / `aperture_area_px` | 空间证据轮廓对象记录的面积，不应替代共享像素测量表 |
| `aperture_ratio` | 上述开口面积 / 气孔面积 |

**空间证据图的配对方式：** 依次查找重心位于气孔轮廓内的开口，并采用第一个符合条件的候选，而不是进行全局一对一最优匹配。

**综合数值报告的 `aperture_ratio_mean`** 使用另一套规则：开口匹配最近的气孔，且距离必须小于 50 μm。因此它与空间证据图中的配对可能不同；出现多个候选开口时，建议回到原图核对。

<a id="validation"></a>
## 7. 人工标注评估指标

与人工标注对照的评估代码位于 [`core/segmentation_validation.py`](../core/segmentation_validation.py)，默认 IoU 阈值为 0.5。实例按一对一方式匹配：先尽可能多地找到达到阈值的匹配对，再优化这些匹配对的 IoU。

| 指标 | 含义 |
| --- | --- |
| TP | 成功匹配实例数 |
| FP | 未匹配预测数 |
| FN | 未匹配人工实例数 |
| Precision | `TP/(TP+FP)` |
| Recall | `TP/(TP+FN)` |
| F1 | `2TP/(2TP+FP+FN)` |
| `pixel_iou` | 全部预测前景并集与全部参考前景并集的交并比 |
| `pixel_dice` | 上述两个前景并集的 Dice，不是逐实例 Dice 的简单均值 |
| `matched_mean_iou` | 成功匹配对的 IoU 均值 |
| `matched_boundary_f1_2px` | 匹配对边界 F1 的均值，双向边界距离容许 2 px |
| 面积、周长、PCA 长短轴 Bias | 对成功匹配对计算 `预测−人工` 的平均有符号误差 |
| 相应 MAE | 成功匹配对绝对误差均值 |

**计算示例：** 如果 TP=8、FP=2、FN=1，则 Precision=0.8，Recall=8/9，F1=16/19。这组数字仅演示公式；仓库示例图没有提供用于计算准确率的人工参考标签。

若分母为零，相关指标可能返回空值或 `None`，不会自动记为满分。形态误差只在成功匹配的实例之间计算，因此还需结合 FP、FN 等信息判断漏检、过分割或错误合并。

`reference_overlapping_multiple_predictions` 和 `prediction_overlapping_multiple_references` 用于提示可能的过分割或欠分割：如果与多个对应对象的重叠分别达到其面积的至少 10%，就会触发相关诊断。这些字段描述的是分割质量，不是生物学类别。

评估默认使用全部原始预测，或全部未被排除的人工修正实例，并不会自动采用主界面的置信度阈值。如果需要应用计数和 ROI 规则，应对预测与人工标注采用一致的筛选口径。边界 F1 使用 2 px 容差；比较不同分辨率图像时，要记录这一设置对应的物理距离。

<a id="exports"></a>
## 8. 导出文件与字段

### 按目的选择出口

| 需要保留什么 | 操作入口 | 导出后核对 |
| --- | --- | --- |
| 可继续编辑的状态 | Project > Save Project | `.epireasoner` |
| 当前数值结果 | Current image measurements > Export data | 单图 `.xlsx`；批量状态下基础 CSV |
| 三类别批量汇总 | Batch > Export Data | 逐图概览与分类明细工作表 |
| 一张指标图 | 图库 > Export PNG | 右侧当前视图、原生像素尺寸 |
| 完整证据与数据包 | 图库 > Export all results | 清单、定义、逐图表格与 PNG |
| 对照人工标注的准确率 | Review > Validation > Export Validation JSON + Matches CSV | JSON 评估协议与匹配表 |

[![单细胞图库底部的 PNG 和全部结果导出按钮](assets/geometry.zh-CN.png)](assets/geometry.zh-CN.png)

*图库底部的 **Export PNG** 导出当前证据图，**Export all results** 导出整套结果。若之后还要编辑掩码，请另外保存项目。*

### 8.1 单图 Excel

单图测量导出的是 Excel（`.xlsx`）。虽然内部方法名为 [`PhenotypeCalculator.export_to_csv`](../core/phenotype_calculator.py)，其中带有 `csv`，实际仍会生成 Excel；即使指定 `.csv` 或 `.txt` 后缀，程序也会改为 `.xlsx`。文件位置以保存成功后的提示为准。

工作簿可能包含以下工作表：

| 工作表 | 内容 |
| --- | --- |
| `Stomata` | 传入该槽位的实例测量 |
| `Pavement_Cells` | 铺板细胞测量，有数据才写 |
| `Apertures` | 开口测量，有数据才写 |
| `Summary_Report` | 展平的汇总，包含 Key、Value、Raw_Value |
| `Measurement_Definitions` | 测量键、标题、单位、定义、限制与版本 |

使用 **Current image measurements > Export data** 导出单图时，活动类别的数据可能被写入 `Stomata` 工作表，即使实际分析的是其他类别。遇到这种情况，请查看 `Summary_Report` 中的 `Prompt` 字段确认类别。批量和大视场的综合导出会按类别分别建表。

### 8.2 批量综合 Excel

完成多类别批量分割后，可通过 **Batch > Export Data** 导出以下工作表：

- `Summary_Overview`：逐图汇总、有效面积、计数和综合量等。
- `Detail_Stomata_All`：全部图像的气孔明细。
- `Detail_Pavement_All`：铺板细胞明细。
- `Detail_Aperture_All`：开口明细。
- `Measurement_Definitions`：定义版本与解释。

没有有效数据的类别可能不会生成明细工作表。每次导出都会按当前掩码和统计规则重新计算，分析时请使用当次导出的结果。

### 8.3 基础批量 CSV 字段

```text
Image_Index, Image_Name, Image_Path, Instance_Index,
Area_um2, Center_X, Center_Y, Class, Confidence,
Include_Shape, Include_Count, Inclusion_Reason,
Effective_Area_um2, Measurement_Version
```

`Image_Index` 和 `Instance_Index` 从 1 开始。实例编号需要与图像及类别一起使用；`Class` 记录提示词对应的内部类别键，`Center_X`、`Center_Y` 的单位是 px。

未纳入形态统计的实例，面积字段可能为空。要统计实际参与计数的实例，请查看 `Include_Count`，不能直接使用 CSV 行数。

### 8.4 高级证据结果目录

在几何或空间分析图库中点击 **Export all results**，并选择保存目录。程序会创建以 `EpiReasoner_geometry_...` 或 `EpiReasoner_spatial_...` 命名的结果文件夹。

下面是几何分析结果目录的一个示例。类别、实例 ID 和实际生成的文件会随分析内容变化：

```text
EpiReasoner_geometry_时间/
├── analysis_summary.csv
├── measurement_definitions.json
├── manifest.json
└── 0001_图像名/
    ├── analysis_policy.json           # 有分析上下文时
    ├── effective_region.png           # 有显式 ROI 时
    ├── instance_inclusion.csv         # 有分析上下文时
    ├── mask_cleanup_audit.csv         # 有清理记录时
    ├── measurements.csv               # 几何分析
    └── Instance_026_pavement-cell/
        ├── 01_Solidity.png
        ├── 01_Solidity_image_overlay.png
        ├── 01_Solidity_insight.txt
        └── ... 其他可生成的指标
```

空间分析会另外保存 `spacing_pairs.csv`、`tricellular_junctions.csv`、`aperture_matches.csv` 等表格，以及全视场、局部证据、原图定位和掩码叠加 PNG。要核对实际输出了哪些文件，可以查看 `manifest.json`。

| 文件 | 使用方式 |
| --- | --- |
| `analysis_summary.csv` | 核对图像、分析规模、标定与阈值等汇总 |
| `measurement_definitions.json` | 机器可读的定义，不依赖界面语言解释字段 |
| `manifest.json` | 分析类型、输入状态签名、图像面板路径与完整警告 |
| `analysis_policy.json` | 测量版本、形态规则、计数规则、有效面积、标定 |
| `instance_inclusion.csv` | 类别、实例 ID、形态与计数纳入及原因 |
| `effective_region.png` | 当次有效区域位图，非原始分割标签图 |
| `measurements.csv` | 当前几何分析的正式测量及部分证据附加描述 |
| `*_insight.txt` | 该图解释与正式数值说明，可能混合显示参考图描述 |
| `mask_cleanup_audit.csv` | 应用到当前分析实例的清理决定和移除记录 |

以 `01_...` 等指标编号开头的部分字段，是生成证据图时附带的描述值。跨样本分析优先使用共享测量字段，同时核对 `measurement_definitions.json` 的版本。文件中的状态签名只用于识别分析输入，不是实验样本编号。

几何证据图一般围绕目标实例裁剪并留出边距；Fingerprint 使用固定画布，空间证据图则按整个视场或局部匹配对象生成。因此导出的 PNG 保留的是各自证据图的尺寸，**不一定与原始显微图像相同**。

### 8.5 清理、质量和评估导出

| 出口 | 内容及范围 |
| --- | --- |
| Export cleanup report | 当前预览方案或已应用方案的逐实例记录，包含状态、连通域与移除像素等；核对是否已 Apply |
| Export Quality CSV | 当前复核图像各类的实例身份、状态、概率及质量标记 |
| Export Validation JSON + Matches CSV | JSON 保存汇总、未匹配 ID 与协议等；同名 `.matches.csv` 列出匹配对及逐对测量误差 |

质量记录和清理报告可用于追踪修改过程，但不包含完整的预测标签图。Validation 文件保存最近一次有效评估的结果；若之后修改掩码或评估规则，应重新评估并导出。

### 8.6 项目和 FOV 中间文件

`.epireasoner` 是可继续编辑的项目文件，保存图像、掩码、人工修正、历史记录、ROI、比例尺和评估状态等内容，但不包含模型权重和完整的证据图库。

`fov_results/` 保存大视场分块配置、NPZ/JSON 中间文件和合并结果，属于程序内部使用的数据格式，不等同于通用 COCO 标注或整数实例标签图。

为便于后续复现，最好一起保存原始图像、软件版本或源码提交记录、合并后的项目文件、正式导出结果，以及需要的大视场中间文件。

<a id="reporting"></a>
## 9. 结果记录与复现建议

如果准备将这些结果用于实验比较或论文，建议在数据记录中写清以下内容：

1. **图像与实验材料**：物种或材料、图像来源、成像设备、倍率、像素尺寸及预处理步骤。
2. **软件与模型**：软件发布版本或源码提交记录、EpiVision 权重来源、使用的分割提示词。
3. **比例尺**：每张图像的标定值，以及图像是否经过缩放或重采样。
4. **分割与复核**：置信度阈值、掩码清理参数、人工修改及排除规则。
5. **统计区域**：ROI 有效面积、形态纳入规则、计数规则，以及两类统计各自的样本数量。
6. **大视场参数**：实际分块尺寸、重叠比例和合并后的检查过程；不应记录尚未生效的界面滑块作为计算参数。
7. **指标与统计处理**：测量定义版本、分析字段、NaN 的处理方式及统计单位。
8. **分割评估**：人工标注来源、评估的图像与类别、预测来源、IoU 阈值、ROI 筛选规则、FP/FN 及匹配误差。
9. **算法限制**：使用图特征、ECT、Ripley 和导度代理量时，说明对应的计算假设与解释范围。

EpiReasoner 的测量单位是图像或细胞实例，它不会判断哪些数据属于同一次生物学重复。如果多个视场来自同一片叶或同一株植物，后续统计时应保留这些层级关系，不要直接把所有细胞当作彼此独立的生物学重复。分组、统计检验和生物学机制验证仍需根据具体实验设计完成。
