"""Chinese display catalog. English source strings remain the canonical UI keys."""

TEXT = dict(line.split('|',1) for line in r'''
Setup & Calibration|设置与校准
Workspace|工作区
Segmentation|图像分割
Phenotypes|表型分析
Display|显示设置
Project|项目
Review|复核
Open Project…|打开项目…
Save Project|保存项目
Save Project As…|项目另存为…
Recover Autosave…|恢复自动保存…
Review Workspace|复核工作区
Measurement Definitions|测量定义
EpiReasoner - Plant Epidermal Analysis|EpiReasoner - 植物叶表皮分析
EpiReasoner · Review Workspace|EpiReasoner · 复核工作区
EpiVision Console|EpiVision 视觉工作台
EpiBrain Assistant|EpiBrain 智能助手
System Status|系统状态
Ready. Please load model and image to begin.|就绪。请加载模型和图像后开始。
Model Setup|模型设置
Optional: Custom model path...|可选：自定义模型路径…
Browse|浏览
Load Model|加载模型
Unload|卸载模型
EpiVision Status: Model Not Loaded|EpiVision 状态：模型未加载
EpiVision Status: Model Loaded and Ready|EpiVision 状态：模型已加载，就绪
Standard|单图
Batch|批量
Large FOV|大视场
Image Upload|图像导入
Upload Single Image|导入单张图像
Prompt Mode|提示方式
Text Prompt|文本提示
Box Prompt|框选提示
Preset Templates|预设类别
Stomata|气孔
Stoma|气孔
Pavement Cells|铺板细胞
Pavement cells|铺板细胞
Pavement cell|铺板细胞
Pavement|铺板细胞
Apertures|气孔开口
Aperture|气孔开口
Stomatal Aperture|气孔开口
Stomatal Apertures|气孔开口
Enter text prompt...|输入分割提示词…
Segment|开始分割
Enable Box Drawing Tool|启用框选工具
Box Selection Mode:|框选模式：
INCLUDE - Select objects inside|包含：选择框内对象
EXCLUDE - Remove objects inside|排除：移除框内对象
Segment with Box|执行框选分割
Multi-Prompt Analysis|多类别分析
Analyze All Phenotypes|分割全部表型类别
Confidence Settings|置信度设置
Actions|操作
Reset|重置
Clear All|全部清除
Batch Image Upload|批量图像导入
Upload Image Folder|导入图像文件夹
No folder selected|尚未选择文件夹
Batch Single Prompt|批量单类别提示
Enter prompt for batch processing...|输入批量处理提示词…
Single Prompt Processing|单类别处理
Process All (Single)|批量处理单类别
Multi-Prompt Batch|批量多类别处理
Analyze All (Multi)|批量分析全部类别
View Batch Results:|查看批量结果：
Export Batch Results|导出批量结果
Export Data|导出数据
Export data|导出数据
Upload High-Res Image|导入高分辨率图像
Tile Configuration|图块配置
Tile Width:|图块宽度：
Tile Height:|图块高度：
Overlap X (%):|水平重叠（%）：
Overlap Y (%):|垂直重叠（%）：
Preview|预览
Clear|清除
Prev|上一张
Previous|上一张
Next|下一张
Go to:|跳转到：
FOV Prompt|大视场提示词
Enter prompt for FOV processing...|输入大视场处理提示词…
Save|保存
Current prompt: None|当前提示词：无
Process Tiles|图块处理
Process All Tiles|处理全部图块
Merge Settings|合并设置
Overlap Threshold:|重叠阈值：
Distance Threshold:|距离阈值：
Merge All Results|合并全部结果
FOV Multi-Analysis|大视场多类别分析
Process FOV Multi-Prompt|大视场多类别分割
Merge FOV Multi-Results|合并大视场多类别结果
Export FOV Data|导出大视场数据
Display Settings|显示设置
Zoom|缩放
Instance Labels|实例标签
Label Font Size|标签字号
Display Options|显示选项
Show Bounding Boxes|显示边界框
Dark Mode|深色模式
Measurement Axes|测量轴线
Show Major Axis|显示长轴
Show Minor Axis|显示短轴
Recalculate Axes|重新计算轴线
Show Index|显示编号
Show Index & Area|显示编号与面积
Hide Labels|隐藏标签
Scale Calibration|空间尺度校准
Load Image|加载图像
Load a micrometer image|加载测微尺图像
Close|关闭
Close scale image view|关闭标尺图像视图
Draw Reference Line|绘制参考线
Click points on image to measure scale bar|在图像上绘制线段以测量标尺
Spatial Resolution (px/μm)|空间分辨率（像素/μm）
Reset (1.0)|重置为 1.0
Reset to 1.0 px/μm|重置为 1.0 像素/μm
Current image measurements|当前图像测量
Calculate measurements for the active segmentation. Export the current results or the completed batch.|计算当前分割的测量值，可导出当前结果或已完成的批量结果。
Calculate|计算
Project & recovery|项目与恢复
Keep images, raw masks, edits, calibration and analysis rules in one project.|将图像、原始掩码、编辑记录、尺度校准和分析规则保存在同一项目中。
Open Project|打开项目
Save As|另存为
Mask review & validation|掩码复核与评估
Open Review Workspace|打开复核工作区
Current Image|当前图像
Current image|当前图像
Batch Folder|批量文件夹
Merged Large FOV|已合并的大视场
Merged FOV|已合并视场
Edit instances · Review quality · Define ROI · Evaluate against labels|编辑实例 · 质量复核 · 设置有效区域 · 标注对照评估
EPIREASONER  /  PHENOTYPES|EPIREASONER  /  表型分析
Phenotype analysis|表型分析
Explore shape, structure and spatial organization.|分析细胞形态、结构及空间组织。
Analysis source|分析数据来源
Uses your segmentation, confidence threshold and calibration.|使用当前分割结果、置信度阈值和尺度校准。
Image overlays|图像叠加显示
Metric labels|指标标签
Geometry overlay|几何证据叠加
Draws on the main image. The ECT fingerprint is available in the single-cell gallery.|在主图像上叠加显示；ECT 指纹图请在单细胞可视化窗口查看。
Select a metric to explore its meaning on the main image.|选择一个指标，在主图像上查看其含义。
Single-cell geometry|单细胞几何分析
Single-Cell Geometry|单细胞几何分析
Single-Cell Geometry Gallery|单细胞几何可视化
20 geometric views per cell, from shape to structural fingerprints.|每个细胞提供 20 种几何证据视图，涵盖形态与结构指纹。
Population spatial analysis|群体空间分析
Population Spatial Analysis|群体空间分析
Population Spatial Analysis Gallery|群体空间分析可视化
Spacing rules, cell junctions and stoma-aperture matching.|分析气孔间距规则、细胞连接点及气孔与开口配对。
Analyze|分析
Visualize|可视化
Not analyzed|尚未分析
None|无
Image|图像
Class|类别
Target|目标实例
Metric|指标
View|显示方式
White-background Evidence|白底几何证据
Original Image Overlay|原图叠加
White-background evidence|白底几何证据
Original image overlay|原图叠加
Choose an image, target and metric. Cell IDs remain in the selectors; images stay free of text labels.|选择图像、实例及指标；编号仅显示在选择栏中，图像内不添加文字标签。
Original rendering preserved · Export at native resolution|保持原始绘图风格 · 按原始分辨率导出
Wheel to zoom · Drag to pan|滚轮缩放 · 拖动平移
Original image location|原图位置
Dashed rectangle: selected evidence crop.|虚线框表示当前证据图的裁剪区域。
Interpretation|结果解读
Measurements and notes|测量结果与说明
IDs refer to segmented cells within each class. Confidence filtering can leave gaps in the numbering.|编号对应各类别中的分割实例；置信度筛选可能使编号不连续。
EpiReasoner  /  Compare segmentation with quantitative evidence|EpiReasoner  /  对照分割结果与定量证据
Metric evidence|指标证据
Image reference|原图参考
Fit both|适配两侧视图
Fit Image|适配图像
Fit to Window|适配窗口
Export PNG|导出 PNG
Export all results|导出全部结果
Field Maps and Matched Stomata|全视场图与气孔配对
Entire image - field maps|全视场分析图
Original image|原始图像
Original image + prediction masks|原图与预测掩码叠加
Fixed class colors · Pavement cells colored by instance|类别颜色固定 · 铺板细胞按实例着色
Prediction masks (original unavailable)|预测掩码（原图不可用）
Segmentation overview (original unavailable)|分割概览（原图不可用）
Switch backgrounds without changing the selected metric or target.|切换背景，不改变所选指标或目标实例。
Cannot read the cached image. Run the analysis again.|无法读取缓存图像，请重新分析。
Location reference unavailable. Run the analysis again.|原图位置参考不可用，请重新分析。
The ECT fingerprint has no image coordinates.|ECT 指纹图不对应原图空间坐标。
The original image is unavailable for this result.|此结果的原始图像不可用。
No drawable instances. Analysis tables can still be exported.|没有可绘制的实例，仍可导出分析数据表。
Prediction masks blended with the original image.|预测掩码与原图混合显示。
Analysis Notes:|分析说明：
Mask Cleanup  ▸|掩码清理  ▸
Mask Cleanup  ▾|掩码清理  ▾
Mask Cleanup|掩码清理
Class profile|类别配置
Minimum main area|主体最小占比
Maximum fragment|碎片最大占比
Minimum fraction of the entire instance occupied by its largest connected component.|最大连通区域占整个实例面积的最低比例。
Every other component must be strictly smaller than this fraction of the main component.|其他每个连通区域的面积必须严格小于主体面积的这一比例。
Preview cleanup|预览清理结果
Restore original|恢复清理前掩码
Optional. Apply after each new prediction. No hole filling or contour smoothing.|可在每次新预测后按需清理；不会填充孔洞或平滑轮廓。
Remove small disconnected fragments. Ambiguous cells are kept for review.|移除离散的小碎片；存在歧义的细胞保留供人工复核。
Profiles are saved per class. Cleanup checks all available classes.|按类别保存清理配置，清理时检查所有已有类别。
Mask Cleanup — Preview and Review|掩码清理 — 预览与复核
Mask cleanup preview|掩码清理预览
Original prediction|清理前掩码
Cleanup candidate|清理候选结果
Select an instance. Magenta marks removed pixels on the candidate. Wheel to zoom; drag to pan.|选择实例；洋红色标示候选结果中拟移除的像素。滚轮缩放，拖动平移。
Export cleanup report|导出清理报告
Apply cleanup|应用清理
All instances|全部实例
Proposed changes|拟修改实例
Needs review|需要复核
Instance IDs remain unchanged. Review cases are never automatically removed.|实例编号保持不变；需要复核的对象不会自动删除。
Removed pixels|移除像素数
Main area (%)|主体占比（%）
No instances in this filter.|当前筛选条件下没有实例。
Cleanup applied. Review instances were retained. Run phenotype evidence analysis again.|已应用清理，待复核实例已保留。请重新运行表型证据分析。
Magenta = proposed removal; main contour and holes are preserved.|洋红色表示拟移除像素；主体轮廓和孔洞保留。
Export Cleanup Report|导出清理报告
Cleanup Not Applied|未应用清理
Review & measure|复核与测量
Raw predictions (read only)|原始预测（只读）
Import Latest Segmentation|导入最新分割结果
Methods|测量方法
Finish Polygon|完成多边形
Undo|撤销
Redo|重做
Select an instance to locate and review it.|选择一个实例以定位并复核。
Select / Ctrl: multi-select|选择 / Ctrl 多选
Pan|平移
Paint selected|涂画选中实例
Erase selected|擦除选中实例
Add polygon|添加多边形实例
Split selected with line|画线切分实例
Set ROI polygon|绘制有效区域
Exclude ROI polygon|绘制排除区域
Brush / cut (px)|画笔/切分宽度（像素）
Wheel: zoom  ·  Polygon: double-click / Enter  ·  Esc: cancel|滚轮缩放 · 双击或回车完成多边形 · Esc 取消
Instances & Quality|实例与质量
Analysis Region|有效分析区域
Validation|标注评估
History|操作历史
Turn off Raw predictions before editing.|编辑前请关闭“原始预测”显示。
No instance selected.|尚未选择实例。
Review queue|复核队列
All live instances|全部有效实例
Unresolved issues|未处理的问题
Excluded instances|已排除的实例
Low confidence below|低置信度阈值
ID|编号
State|复核状态
Confidence|置信度
Quality flags|质量提示
Accept|确认通过
Exclude|排除统计
Reset Review|重置复核状态
Merge Selected|合并选中实例
Delete|删除
Change Class|修改类别
Export Quality CSV|导出质量报告 CSV
Flags are review suggestions. Accepted items remain measurable; excluded instances retain masks but do not enter measurements. IDs remain stable after deletions.|质量提示仅供复核参考。确认通过的实例继续参与测量；排除的实例保留掩码但不参与统计。删除后其他编号保持不变。
Select one instance to change class.|请选择一个实例以修改类别。
Select one instance first.|请先选择一个实例。
Destination class|目标类别
Export Quality|导出质量报告
Effective analysis region|有效分析区域
Use Set ROI polygon to define the valid region; Exclude ROI polygon removes damaged or unusable areas. Original masks are never cropped.|绘制有效区域以限定分析范围，绘制排除区域以去除损坏或不可用区域。原始掩码不会被裁剪。
Draw ROI|绘制有效区域
Exclude Area|排除局部区域
Restore Full Image ROI|恢复全图分析区域
Shape statistics|形态统计规则
Count & density|计数与密度规则
Exclude boundary-touching masks|排除接触边界的实例
Include any intersecting mask|纳入与有效区域相交的实例
Centroid inside valid region|重心位于有效区域内
Entire mask away from boundary|整个掩码不接触边界
Boundary means the image edge or the one-pixel perimeter of the effective region. Density uses valid ROI area, including its boundary. Centroids use foreground pixel centers, rounded to the nearest pixel.|边界指图像边缘或有效区域一像素宽的边缘。密度使用有效区域的实际面积（含边界）；重心取前景像素中心均值，并四舍五入至最近像素。
Segmentation validation|分割标注评估
Integer TIFF / PNG labels: 0 = background, each positive integer = one instance of the selected class. COCO polygon JSON is also supported. Dimensions must match exactly.|整数 TIFF/PNG 标签图：0 为背景，每个正整数对应当前类别的一个实例。同时支持 COCO 多边形 JSON。图像尺寸必须完全一致。
Import Ground Truth|导入人工标注
Matching IoU|配对 IoU 阈值
Show reference outlines (rose)|显示人工标注轮廓（玫红色）
Reviewed masks · all non-excluded instances|复核掩码 · 全部未排除实例
Raw model predictions · all instances|原始模型预测 · 全部实例
Apply count / ROI rule to both sets|对预测和标注同时应用计数/区域规则
Evaluate Selected Class|评估当前类别
Prediction ID|预测实例编号
Reference ID|标注实例编号
Export Validation JSON + Matches CSV|导出评估 JSON 与配对 CSV
One-to-one matching maximizes matches above the threshold, then IoU. Measurement errors use matched pairs only; inspect misses and merges separately.|一对一配对先最大化达到阈值的配对数量，再最大化 IoU。测量误差仅基于已配对实例；漏检和合并错误需单独检查。
Import reference instances, then evaluate. No model inference is required.|导入人工标注后进行评估，无需重新运行分割模型。
Import ground truth for this image and class first.|请先导入当前图像、当前类别的人工标注。
Ground Truth|人工标注
STALE — masks or analysis settings changed. Evaluate again.|结果已过期：掩码或分析设置发生变化，请重新评估。
Unmatched prediction IDs:|未配对的预测实例编号：
Unmatched reference IDs:|未配对的标注实例编号：
Evaluate the class first.|请先评估当前类别。
Export Validation|导出评估结果
Reversible history|可撤销的操作历史
Action|操作
UTC time|UTC 时间
Project files include raw predictions, reviewed masks, review states, ROI, calibration, validation results and undo history. Model weights are referenced by path.|项目文件包含原始预测、复核掩码、复核状态、有效区域、尺度校准、评估结果和撤销历史。模型权重以路径记录。
Cancelling validation. Close again when it finishes.|正在取消评估，请完成后再关闭窗口。
Measurement methods|测量方法
Units, formulas and interpretation limits|单位、公式与解释范围
Export Definitions JSON|导出测量定义 JSON
Export Definitions|导出测量定义
Draw at least three polygon vertices.|多边形至少需要三个顶点。
Workflow Guide|使用流程
1. Load EpiBrain ➔ 2. Chat / Analyze ➔ 3. Export|1. 加载 EpiBrain ➔ 2. 对话/分析 ➔ 3. 导出
1. 🤖 EpiBrain Model Setup|1. 🤖 EpiBrain 模型设置
Browse Path|浏览路径
Browse for custom model directory|选择自定义模型目录
Model directory path...|模型目录路径…
2. 💭 Chat Interface|2. 💭 对话界面
Clear History|清除对话记录
Type a message to the AI...|输入要发送给智能助手的内容…
Send|发送
Custom Model|自定义模型
System Ready.|系统已就绪。
Ask about:|可以询问：
Image segmentation results|图像分割结果
Biological interpretation|生物学解释
Statistical outliers|统计异常值
Success|成功
Warning|提示
Error|错误
Information|信息
Question|确认
Export|导出
Import|导入
Cancel|取消
OK|确定
Yes|是
No|否
Discard|放弃修改
Apply|应用
Reset|重置
Open|打开
Help|帮助
Save All|全部保存
Yes to All|全部选择“是”
No to All|全部选择“否”
Abort|中止
Retry|重试
Ignore|忽略
Close without Saving|不保存并关闭
Undo|撤销
Redo|重做
Cut|剪切
Copy|复制
Paste|粘贴
Select All|全选
Look in:|查找范围：
File name:|文件名：
Files of type:|文件类型：
File &name:|文件名：
All Files|所有文件
Images|图像
Image Files|图像文件
Excel Files|Excel 文件
CSV Files|CSV 文件
Checkpoint Files|模型权重文件
EpiReasoner Project|EpiReasoner 项目
Unsaved Project|未保存的项目
Save review changes before closing?|关闭前保存复核修改吗？
Finishing project or measurement work. Please close again shortly.|正在结束项目保存或测量任务，请稍后再关闭。
Cancelling mask cleanup. Please wait before closing.|正在取消掩码清理，请稍后关闭。
Cancelling background analysis. Please wait before closing.|正在取消后台分析，请稍后关闭。
Export in progress. Please wait before closing.|正在导出，请完成后再关闭。
Unsaved Review Changes|存在未保存的复核修改
Replace the current project without saving?|不保存当前修改并打开其他项目吗？
Recovery Available|存在自动恢复文件
Open the newer autosaved project?|打开较新的自动保存项目吗？
Recover Autosaved Project|恢复自动保存的项目
Saving Project|正在保存项目
Opening Project|正在打开项目
Recovering Project|正在恢复项目
Autosaving Recovery Project|正在自动保存恢复快照
Save EpiReasoner Project|保存 EpiReasoner 项目
Open EpiReasoner Project|打开 EpiReasoner 项目
Load an image first.|请先加载图像。
Project opened. Masks, history and analysis rules restored; model weights were not loaded.|项目已打开。已恢复掩码、操作历史和分析规则；模型权重需单独加载。
Recovery loaded. Save Project to keep this recovered version.|已载入恢复快照，请保存项目以保留此版本。
Replace current changes with a recovery file?|使用恢复文件替换当前修改吗？
Review or analysis rules changed. Run Analyze again.|复核结果或分析规则已改变，请重新分析。
Measurements are being recalculated from the reviewed masks and analysis rules.|正在按复核掩码和分析规则重新计算测量结果。
Segmentation changed outside this window. Use Import Latest Segmentation before editing this image.|此窗口外的分割结果已变化。请先导入最新分割结果，再编辑当前图像。
No valid masks|没有有效掩码
Calculation yielded no results|当前规则下没有可计算的实例
No phenotype data available. Click 'Calculate' first.|暂无表型数据，请先点击“计算”。
No comprehensive phenotype data available|暂无综合表型数据
Analysis cancelled. No new results were saved.|分析已取消，未保存新结果。
Analysis Failed|分析失败
Missing Analysis Data|缺少分析数据
Not Analyzed|尚未分析
Run the corresponding analysis first.|请先运行对应的分析。
Outdated Analysis Results|分析结果已过期
The image, segmentation, confidence or calibration has changed. Run the analysis again.|图像、分割、置信度或尺度校准已变化，请重新分析。
Preparing analysis...|正在准备分析…
Export Failed|导出失败
Export complete|导出完成
Export Original-Resolution PNG|导出原始分辨率 PNG
Select Export Directory (a new results folder will be created)|选择导出目录（将创建新的结果文件夹）
Select EpiVision Model Checkpoint|选择 EpiVision 模型权重
Please load EpiVision model first|请先加载 EpiVision 模型
Please upload an image first|请先导入图像
Please enter a prompt|请输入提示词
Please load an image first.|请先加载图像。
Please load model and image first|请先加载模型和图像
Please switch to Box Prompt mode first|请先切换到框选提示模式
Please load a scale image first.|请先加载标尺图像。
Open Scale Bar Image|打开标尺图像
Set Scale|设置空间尺度
Image unloaded. Ready to load biological sample.|标尺图像已关闭，可以加载生物样本图像。
Scale image loaded. Draw a reference line.|标尺图像已加载，请绘制参考线。
Calibration Mode: Click and drag to draw a line along the scale bar.|尺度校准：沿标尺点击并拖动画出线段。
Calibration Mode: Click and drag to draw a line of known length.|尺度校准：点击并拖动画出已知长度的线段。
Line too short. Please try again.|线段过短，请重新绘制。
Select Metric Labels or a Geometry Overlay in the phenotype panel to view its interpretation.|在表型面板中选择指标标签或几何叠加，以查看指标说明。
Full Phenotype Analysis|全部表型分析
Running full phenotype analysis...|正在执行全部表型分析…
Full phenotype analysis completed!|全部表型分析已完成！
Auto Resource Management|自动资源管理
EpiBrain has been idle for a while and is using significant GPU memory. Would you like to unload it to free resources?|EpiBrain 已闲置一段时间，且占用较多显存。是否卸载模型以释放资源？
(I'll ask again in 10 minutes if you say no)|(若选择“否”，10 分钟后会再次询问)
Solidity|实心度
Circularity|圆度
Convexity|凸度
Aspect Ratio|长宽比
Undulation Index|波状指数
Lobeyness|裂瓣程度
Perimeter|周长
Area|面积
Feret Diameter|最大卡尺直径
Feret diameter|最大卡尺直径
PCA Axes|PCA 主轴
Rectangularity|矩形度
Skeleton|骨架
Inscribed Circle|最大内切圆
Convexity Defects (Lobes)|凸缺陷（裂瓣）
Multi-Scale Lobes|多尺度裂瓣
Visibility Graph|可视图
Closeness Centrality|接近中心性
Betweenness Centrality|中介中心性
Lobe-Neck Structure|裂瓣与颈部结构
Protrusion Depth and Width|突起深度与宽度
Thickness Heatmap|厚度热图
Curvature Heatmap|曲率热图
Geometric Stress Proxy|几何应力代理图
Mechanical Stress Map|几何应力代理图
ECT Scan 45 deg|ECT 45° 扫描
ECT Scan 90 deg|ECT 90° 扫描
ECT Fingerprint|ECT 指纹图
Lobe Count (Basic)|裂瓣数量（基础）
Lobe Count (Multi-Scale)|裂瓣数量（多尺度）
ECT Complexity|ECT 复杂度
Thickness Mean|平均厚度
Curvature Mean|平均曲率
VG Betweenness|可视图中介中心性
Ripley L_max|Ripley L 最大值
VG Lobe Count|可视图裂瓣数量
VG Neck Count|可视图颈部数量
LEC Coverage|最大内切圆覆盖率
VG Avg Degree|可视图平均度
VG Density|可视图密度
VG Closeness|可视图接近中心性
VG Degree Skew|可视图度分布偏度
Voronoi Entropy|Voronoi 熵
One-cell spacing rule|单细胞间隔规则
Stomatal one-cell spacing rule|气孔单细胞间隔规则
Tricellular junctions|三细胞连接点
Stoma-aperture matching|气孔与开口配对
unreviewed|未复核
accepted|已通过
corrected|已修正
excluded|已排除
deleted|已删除
boundary|接触边界
outside_roi|位于有效区域外
low_confidence|低置信度
invalid_confidence|无效置信度
disconnected|掩码不连通
area_outlier|面积异常
same_class_overlap|同类别重叠
aperture_pairing|气孔与开口配对异常
unchanged|未改变
cleaned|已清理
review|待复核
empty|空掩码
Add instance|添加实例
Delete instances|删除实例
Paint mask|涂画掩码
Erase mask|擦除掩码
Change analysis region|修改有效分析区域
Change boundary rules|修改边界规则
Change calibration|修改尺度校准
Change confidence threshold|修改置信度阈值
Import updated predictions|导入更新的预测
Apply mask cleanup|应用掩码清理
Restore masks before cleanup|恢复清理前掩码
No model inference is required.|无需运行模型推理。
Switch interface language|切换界面语言
Language|界面语言
Statistics will appear here...|统计结果将在此显示…
Example:|示例：
Mean Area:|平均面积：
Count:|数量：
Instance|实例
Components|连通区域数
Reason|说明
Unit|单位
Version:|版本：
Copied files were retained in:|已复制的文件保存在：
Canonical measurements|标准定量测量值
Illustration geometry uses the reference renderer; numeric values above use the shared measurement kernel. See measurement_definitions.json for sampling details.|几何示意图沿用参考绘图方法；上述数值由统一测量模块计算。采样细节见 measurement_definitions.json。
The line must divide the selected mask into at least two new regions.|切分线必须将选中掩码分成至少两个新的连通区域。
Cannot add an empty instance.|不能添加空实例。
Select at least two instances of the same class.|请至少选择两个同类别实例。
The effective analysis region cannot be empty.|有效分析区域不能为空。
Mask and original image dimensions must match; no rescaling is applied.|掩码与原图的尺寸必须一致，系统不会自动缩放。
Use a two-dimensional integer instance label image, not an RGB overlay.|请使用二维整数实例标签图，不能使用 RGB 叠加图。
Ground truth and source image dimensions differ. Automatic resizing is disabled.|人工标注与原图尺寸不同，系统不会自动缩放。
Instance labels must be non-negative integers.|实例标签必须为非负整数。
Select a COCO JSON containing exactly one matching image filename.|请选择包含唯一匹配图像文件名的 COCO JSON。
COCO image dimensions do not match the source image.|COCO 图像尺寸与原图不匹配。
Crowd annotations are not individual-cell ground truth. Use per-instance labels.|群体 crowd 标注不属于单细胞实例标注，请使用逐实例标签。
Compressed COCO RLE is not supported here. Use polygon JSON or an integer TIFF label map.|不支持压缩 COCO RLE，请使用多边形 JSON 或整数 TIFF 标签图。
Prediction and ground-truth dimensions must match exactly.|预测与人工标注尺寸必须完全一致。
Validation cancelled.|评估已取消。
Calibration must be positive.|空间校准值必须为正数。
Calibration must be a positive finite value (px/um).|空间校准值必须为正的有限数值（像素/μm）。
No merged FOV results. Segment and merge the tiles first.|没有已合并的大视场结果，请先分割并合并图块。
Load a folder in Batch mode and complete segmentation first.|请在批量模式下加载文件夹并完成分割。
Load an image and complete segmentation first.|请先加载图像并完成分割。
No shape-eligible instances at the current confidence and boundary rules. Review the ROI or boundary policy.|当前置信度和边界规则下没有可纳入形态统计的实例，请检查有效区域或边界设置。
No valid instances at the current confidence threshold.|当前置信度阈值下没有有效实例。
Please upload an image first|请先导入图像
Please load a model first|请先加载模型
No batch comprehensive data to export|没有可导出的批量综合数据
No data to export. Please calculate phenotype first.|没有可导出的数据，请先计算表型。
No images loaded|尚未加载图像
No images loaded.|尚未加载图像。
Tokens:|词元数：
Status:|状态：
Model Not Loaded|模型未加载
Not Loaded|未加载
Loaded|已加载
AI Generating Response...|正在生成回复…
EpiBrain Active & Ready|EpiBrain 已加载，就绪
Not available (CPU only)|不可用（仅 CPU）
Image loaded - Ready for segmentation|图像已加载，可开始分割
Box drawing enabled. Click and drag on the image to draw a box.|框选已启用，请在图像上点击并拖动绘制选框。
Box drawing disabled.|框选已关闭。
FOV Multi-Analysis: Ready|大视场多类别分析：就绪
Text segmentation complete|文本提示分割已完成
Original predictions restored.|已恢复清理前的掩码。
Masks changed. Run Analyze again.|掩码已改变，请重新分析。
Re-run phenotype evidence analysis after any mask change.|修改掩码后，请重新运行表型证据分析。
Wait for the current analysis before changing masks.|请等待当前分析完成后再修改掩码。
Analysis Running|正在分析
Wait for the current analysis before applying cleanup.|请等待当前分析完成后再应用清理。
Wait for the current evidence export before applying cleanup.|请等待当前证据导出完成后再应用清理。
The selected image or result dataset changed. Generate a new preview first.|所选图像或结果数据已改变，请重新生成预览。
Segmentation changed after preview. Generate a new preview first.|预览后分割结果已改变，请重新生成预览。
Only disconnected small fragments removed; main component unchanged.|仅移除不连通的小碎片，主体区域保持不变。
Multiple substantial regions: retained for manual review.|存在多个较大区域，已保留供人工复核。
Empty mask retained; no instance IDs were removed.|已保留空掩码，实例编号未删除。
Complete these classes manually first (or use Analyze All Phenotypes):|请先手动完成以下类别的分割（或使用全部表型分割）：
Project save cancelled; the previous file is unchanged.|项目保存已取消，原有文件保持不变。
Project loading cancelled; current results are unchanged.|项目加载已取消，当前结果保持不变。
Unsupported project format or version.|不支持此项目格式或版本。
This project has no image documents.|此项目没有图像数据。
A project array exceeds the supported memory limit.|项目数组超过支持的内存上限。
Integer instance labels|整数实例标签
Exporting Results|正在导出结果
Cannot save PNG.|无法保存 PNG 图像。
Source image unavailable|原图不可用
Cell|细胞
Merge instances|合并实例
Split instance|切分实例
Edit mask|编辑掩码
Change class|修改类别
Review:|复核状态：
Width|宽度
Height|高度
Length|长度
Image Information|图像信息
Object Counts|对象计数
Density and Index|密度与指数
Summary|汇总
Image Count|图像数量
Stomatal Count|气孔数量
Pavement Cell Count|铺板细胞数量
Aperture Count|开口数量
Total Count|总数量
Min|最小值
Max|最大值
Mean|均值
Std|标准差
Analysis Notes|分析说明
Select Image|选择图像
Select Folder|选择文件夹
Select Model Directory|选择模型目录
Select Output Directory|选择输出目录
Select Export Directory|选择导出目录
File Path|文件路径
Model Path|模型路径
Loading Model|正在加载模型
Model loaded successfully!|模型已成功加载！
Export successful|导出成功
No results available|没有可用结果
Effective area:|有效面积：
Calibration:|空间校准：
Shape-eligible:|可纳入形态统计：
Counts use a separate inclusion rule.|计数采用独立的纳入规则。
Target location|目标位置
origin: top left|原点：左上角
Stoma-Aperture Matching|气孔与开口配对
Prediction|预测
Reference|人工标注
Precision|精确率
Recall|召回率
IoU threshold|IoU 阈值
Shape inclusion|形态统计纳入状态
Count inclusion|计数纳入状态
Inclusion reason|纳入规则说明
Prediction confidence|预测置信度
Measurement version|测量版本
Instance ID|实例编号
Centroid X|重心 X 坐标
Centroid Y|重心 Y 坐标
Foreground pixels|前景像素数
Bounding width|边界框宽度
Bounding height|边界框高度
PCA orientation|PCA 方向角
PCA major axis|PCA 长轴
PCA minor axis|PCA 短轴
Maximum inscribed diameter|最大内切圆直径
Skeleton length proxy|骨架长度代理值
Thickness standard deviation|厚度标准差
Thickness CV|厚度变异系数
Turning-angle standard deviation|转角标准差
Turning-angle skewness|转角偏度
Turning-angle kurtosis|转角峰度
Slice-run variance|切片连通段方差
Slice-run amplitude|切片连通段振幅
Slice-run DC amplitude|切片连通段直流分量
Defect triangle area|缺陷三角形面积
Defect chord width|缺陷弦宽
Defect-spacing proxy|缺陷间距代理值
Idealized conductance capacity|理想化导度潜力
Idealized maximum conductance|理想化最大导度
Matched aperture area ratio|配对开口面积比
Nearest-neighbor uniformity proxy|最近邻均匀性代理值
Finite Voronoi area|有限 Voronoi 区域面积
Pair-correlation maximum|对相关函数最大值
CSR deviation proxy|完全空间随机性偏差代理值
Stomatal density|气孔密度
Stomatal index|气孔指数
Cleanup decision|清理判定
Cleanup removed pixels|清理移除像素数
VG degree kurtosis|可视图度分布峰度
VG closeness skewness|可视图接近中心性偏度
VG closeness kurtosis|可视图接近中心性峰度
VG mean clustering|可视图平均聚类系数
Geometric stress proxy|几何应力代理图
Aspect ratio|长宽比
Undulation index|波状指数
vg_avg_degree|可视图平均度
vg_density|可视图密度
center_x|重心 X 坐标
center_y|重心 Y 坐标
area_um2|面积（μm²）
perimeter_um|周长（μm）
major_axis_um|PCA 长轴（μm）
minor_axis_um|PCA 短轴（μm）
instance_id|实例编号
include_shape|纳入形态统计
include_count|纳入计数统计
inclusion_reason|纳入说明
measurement_version|测量版本
predicted_instances|预测实例数
reference_instances|人工标注实例数
tp|正确检出数（TP）
fp|误检数（FP）
fn|漏检数（FN）
precision|精确率
recall|召回率
f1|F1 分数
pixel_iou|像素 IoU
pixel_dice|像素 Dice
matched_mean_iou|配对实例平均 IoU
matched_boundary_f1_2px|配对实例边界 F1（2 像素容差）
iou_threshold|配对 IoU 阈值
reference_overlapping_multiple_predictions|与多个预测重叠的标注数
prediction_overlapping_multiple_references|与多个标注重叠的预测数
area_mae_um2|面积平均绝对误差（μm²）
area_bias_um2|面积平均偏差（μm²）
perimeter_mae_um|周长平均绝对误差（μm）
perimeter_bias_um|周长平均偏差（μm）
major_axis_mae_um|PCA 长轴平均绝对误差（μm）
major_axis_bias_um|PCA 长轴平均偏差（μm）
minor_axis_mae_um|PCA 短轴平均绝对误差（μm）
minor_axis_bias_um|PCA 短轴平均偏差（μm）
stoma|气孔
pavement-cell|铺板细胞
area|开口
fully_inside|完全位于区域内且不接触边界
centroid|重心位于有效区域内
legacy_all|全部实例（旧规则）
all|与有效区域相交
below_confidence|低于置信度阈值
true|是
false|否
True|是
False|否
''' .strip().splitlines())

# Longest-match phrases allow live status messages to retain their numeric values.
PHRASES = dict(line.split('|',1) for line in r'''
Project saved:|项目已保存：
Analyzed|已分析
image(s)|张图像
generated|已生成
view(s)|个视图
note(s)|条说明
see the gallery|请查看可视化窗口
instances across classes|个实例（所有类别）
reference instances for|个人工标注实例，类别：
Imported|已导入
Selected|已选择
Cell #|细胞 #
Stoma #|气孔 #
Pavement cell #|铺板细胞 #
Aperture #|开口 #
Image:|图像：
Tile:|图块：
Progress:|进度：
images|张图像
tiles|个图块
views|个视图
instances|个实例
can be cleaned|可清理
need review|需要复核
Predictions are unchanged until Apply.|应用前预测掩码保持不变。
Scale calibrated:|尺度校准完成：
Scale factor set to:|尺度已设置为：
Confidence threshold set to:|置信度阈值已设置为：
Confidence Threshold:|置信度阈值：
Preset selected:|已选择预设：
Box mode set to:|框选模式已设置为：
threshold ≥|阈值 ≥
above threshold|高于阈值
No objects above confidence threshold|没有高于置信度阈值的对象
Found|已检测到
allocated|已分配
Pixel Distance:|像素距离：
Enter known physical length (μm):|输入已知的实际长度（μm）：
Segmenting:|正在分割：
Segmenting|正在分割
Loading image|正在加载图像
Loading model|正在加载模型
Loading|正在加载
Processing|正在处理
Exporting|正在导出
Exporting batch data...|正在导出批量数据…
Exporting batch comprehensive data...|正在导出批量综合数据…
Preparing|正在准备
Merging|正在合并
Saving|正在保存
Additional|其他
additional images have missing segmentation.|张其他图像缺少分割类别。
additional notes. See the exported manifest.json for the complete record.|条其他说明；完整记录请查看导出的 manifest.json。
No stomata detected; spacing and aperture views were skipped.|未检测到气孔，已跳过间距与开口视图。
No pavement cells detected; the junction view was skipped.|未检测到铺板细胞，已跳过连接点视图。
No aperture centroid was found inside a stoma.|未找到重心位于气孔内部的开口。
The shape does not meet the calculation requirements.|此形状不满足计算要求。
No new results were saved.|未保存新结果。
Analysis failed:|分析失败：
Export failed:|导出失败：
Failed to load image:|图像加载失败：
Failed to load folder:|文件夹加载失败：
Failed to load model:|模型加载失败：
Failed to segment image:|图像分割失败：
Segmentation failed:|分割失败：
Failed to export data:|数据导出失败：
Calculation Error:|计算错误：
Phenotype calculated (Count:|表型计算完成（数量：
Successfully|成功
completed|已完成
Apply after|应用于
Applied:|已应用：
instance(s) cleaned|个实例已清理
need manual review; they were retained in the analysis.|个实例需要人工复核，分析中仍保留了这些实例。
Applied|已应用
Mask cleanup:|掩码清理：
are segmentation instance IDs, not image or panel numbers.|为分割实例编号，不是图像或图板编号。
Target numbers|目标编号
Complete segmentation manually first:|请先手动完成以下分割类别：
Red solid: zero intervening pavement cells.|红色实线：两气孔之间没有铺板细胞。
Orange solid: one intervening pavement cell.|橙色实线：两气孔之间隔一个铺板细胞。
Blue dashed: two or more intervening pavement cells.|蓝色虚线：两气孔之间隔两个或更多铺板细胞。
Missing paths or filtered candidate edges are not drawn.|未找到路径或被筛除的候选连线不显示。
Purple markers indicate detected tricellular junctions.|紫色标记表示检测到的三细胞连接点。
Whole-image map.|全视场图。
Target IDs below this entry identify matched local stoma-aperture crops.|下方目标编号对应局部气孔与开口配对裁剪图。
Geometry-derived proxy|基于几何形态的代理指标
Not measured mechanical stress|并非实测机械应力
Number of foreground pixels|前景像素数量
Holes are excluded.|不包含孔洞。
Physical units require a valid px/um calibration.|物理单位需要有效的像素/μm 校准。
Confidence filtering|置信度筛选
No results|没有结果
No masks|没有掩码
No valid|没有有效
mean|均值
std|标准差
count|数量
confidence|置信度
image_area_um2|有效图像面积（μm²）
effective_area_um2|有效区域面积（μm²）
scale_factor_px_per_um|尺度（像素/μm）
confidence_threshold|置信度阈值
shape_rule|形态纳入规则
count_rule|计数纳入规则
stoma_count|气孔数量
pavement-cell_count|铺板细胞数量
area_count|开口数量
stomatal_density_per_mm2|气孔密度（个/mm²）
stomatal_index_percent|气孔指数（%）
stomatal_count|气孔数量
pavement_cell_count|铺板细胞数量
aperture_count|开口数量
Not Loaded|未加载
Loaded|已加载
Ready|就绪
Idle|空闲
Done|完成
Model|模型
Count|数量
Total|总计
Statistics|统计
Version|版本
source|来源
image|图像
''' .strip().splitlines())

TEXT.update(dict(line.split('|',1) for line in r'''
Do you want to save visualization images for each processed file?|是否为每个已处理文件保存可视化图像？
This will save images with masks, labels, and scientific overlays matching current settings.|将按照当前设置保存包含掩码、标签和科学叠加图的图像。
Yes (Save Images)|是（保存图像）
No (Data Only)|否（仅保存数据）
After segmentation, click Calculate to view phenotype info...|分割完成后，点击“计算”查看表型信息…
Batch Complete|批量处理完成
Batch Export|批量导出
Batch Multi-Prompt Segmentation|批量多类别分割
Batch Segmentation|批量分割
Batch Visualization|批量可视化
Chat history cleared. Start a new conversation...|对话记录已清除，可以开始新对话…
Clear Chat|清除对话
Edge-Aware Merging|边界感知合并
EpiBrain Generation Error|EpiBrain 生成出错
Export Batch Comprehensive Data|导出批量综合数据
Export Batch Data|导出批量数据
Export Comprehensive Data|导出综合数据
Export FOV Comprehensive Data|导出大视场综合数据
Export Visualization|导出可视化图像
FOV Multi-Prompt Processing|大视场多类别处理
FOV Multi-Prompt Processing Complete!|大视场多类别处理已完成！
Force Unload|强制卸载
High Memory Usage|内存占用较高
Info|提示
Invalid Index|编号无效
Load EpiBrain and start chatting...|加载 EpiBrain 后开始对话…
Loading EpiBrain|正在加载 EpiBrain
Memory Error|内存错误
Merge Error|合并失败
Merge Results|合并结果
Multi-Prompt Segmentation|多类别分割
Multi-prompt segmentation complete!|多类别分割已完成！
Process All Tiles with Multi-Prompt|对全部图块执行多类别分割
Segmentation Error|分割出错
Select BPE File|选择 BPE 文件
Select Directory to Save Visualization Images|选择可视化图像保存目录
Select EpiBrain Model Directory|选择 EpiBrain 模型目录
Select FOV Results to Display|选择要显示的大视场结果
Select Image Folder|选择图像文件夹
Select Results to Display|选择要显示的结果
Select which results to display:|选择要显示的结果：
Show Apertures|显示气孔开口
Show FOV Apertures|显示大视场开口
Show FOV Pavement Cells|显示大视场铺板细胞
Show FOV Stomata|显示大视场气孔
Show Pavement Cells|显示铺板细胞
Show Stomata|显示气孔
Switch EpiVision Model|切换 EpiVision 模型
Switch Model|切换模型
Tile Multi-Prompt Processing|图块多类别处理
Tile Processing|图块处理
Tip: You can also switch between results using the FOV buttons in the left panel|提示：也可以使用左侧的大视场按钮切换结果。
Tip: You can switch between results using the new buttons in the left panel|提示：也可以使用左侧的类别按钮切换结果。
Unloading|正在卸载
Upload New Image|导入新图像
Calculating phenotypes...|正在计算表型…
Collecting mask fragments...|正在收集掩码片段…
Collecting multi-prompt fragments...|正在收集多类别掩码片段…
Inspecting instance components...|正在检查实例连通区域…
Optimizing output data...|正在优化输出数据…
Out of memory during merge. Try reducing tile size or using safe mode.|合并时内存不足，请减小图块尺寸或使用安全模式。
Partial Failure|部分失败
Partial failure in unloading previous model. Proceeding anyway...|原模型未完全卸载，正在继续处理…
Please draw a box first|请先绘制选框
Please load EpiBrain first|请先加载 EpiBrain
Please perform segmentation first.|请先完成分割。
Please upload a folder first|请先导入文件夹
Refining cells...|正在优化细胞边界…
Some resources may not have been fully released.|部分资源可能尚未完全释放。
Updating interface...|正在更新界面…
EpiBrain is currently generating a response.|EpiBrain 正在生成回复。
Force stop generation and unload the model?|强制停止生成并卸载模型吗？
This will terminate the current response immediately.|此操作会立即终止当前回复。
FOV Manager not initialized.|大视场管理模块尚未初始化。
Loading EpiBrain model...|正在加载 EpiBrain 模型…
Loading EpiVision model...|正在加载 EpiVision 模型…
Releasing GPU memory...|正在释放 GPU 显存…
Unloading previous model...|正在卸载原模型…
Merging with edge healing...|正在合并并修复边界…
Batch processing images...|正在批量处理图像…
Multi-prompt segmentation in progress...|正在进行多类别分割…
Batch multi-prompt segmentation...|正在批量执行多类别分割…
Exporting batch data...|正在导出批量数据…
Exporting batch comprehensive data...|正在导出批量综合数据…
Exporting...|正在导出…
Ratio of Area to Convex Hull.|对象面积与凸包面积之比。
Biology: Indicates the degree of interdigitation in pavement cells.|生物学含义：反映铺板细胞的交错嵌合程度。
High (≈1): Simple shapes (e.g., young cells, stomata).|高值（≈1）：形状较简单，例如幼嫩细胞或气孔。
Low (<0.8): Highly lobed cells, suggesting active ROP-GTPase signaling.|低值（<0.8）：细胞裂瓣较明显，可能提示活跃的 ROP-GTPase 信号。
4π × Area / Perimeter².|4π × 面积 / 周长²。
Biology: A measure of compactness. Stomata are typically high (>0.9).|生物学含义：衡量形状紧凑程度；气孔通常较高（>0.9）。
Pavement Cells: Decreases as cells expand and form lobes to reduce mechanical stress.|铺板细胞：随着细胞扩张并形成裂瓣以降低机械应力，圆度下降。
Major Axis / Minor Axis.|长轴 / 短轴。
Biology: Indicates cell elongation direction.|生物学含义：反映细胞的伸长方向。
Significance: Oriented elongation often aligns with tissue growth axes or microtubule arrays.|意义：定向伸长常与组织生长轴或微管排列方向相关。
The 'Max Caliper' distance.|最大卡尺距离。
Biology: Defines the maximum spatial extent of a cell.|生物学含义：描述细胞的最大空间延伸范围。
Utility: More robust than 'Major Axis' for irregular, crescent-shaped guard cells.|用途：对不规则或新月形保卫细胞，比“长轴”指标更稳健。
Perimeter / Circumference of eq. circle.|周长 / 等面积圆周长。
Biology: Directly quantifies the 'waviness' of cell walls.|生物学含义：量化细胞壁的波状程度。
Function: Enhances mechanical adhesion between cells, preventing tissue tearing under turgor pressure.|功能：增强细胞间的机械黏附，防止组织在膨压作用下撕裂。
Pavement Cell Shape Factor.|铺板细胞形状因子。
Biology: Characterizes the puzzle-piece shape.|生物学含义：描述拼图状细胞轮廓。
Mechanism: Driven by localized auxin accumulation and actin cytoskeleton reorganization.|机制：由局部生长素积累和肌动蛋白骨架重组驱动。
Number of protrusions.|突起数量。
Biology: Correlates with cell ploidy levels (DNA content) and developmental stage in many species.|生物学含义：在许多物种中与细胞倍性（DNA 含量）及发育阶段相关。
Topological Medial Axis.|拓扑中轴。
Biology: Represents the true 'growth path' or branching structure of complex cells better than simple width/length.|生物学含义：比简单长宽更能表征复杂细胞的真实“生长路径”或分支结构。
Deep invaginations (Necks).|深凹陷区域（颈部）。
Mechanics: These are regions of high mechanical stress accumulation, often reinforced by microtubule bundles.|力学含义：这些区域是高机械应力积累的位置，常由微管束强化。
Disorder of spatial arrangement.|空间排列的无序程度。
Biology: Measures the regularity of stomatal spacing.|生物学含义：用于描述气孔空间排列的规则程度。
Insight: Low entropy implies a strict 'one-cell-spacing' rule; High entropy suggests random distribution or clustering mutants.|解释：低熵意味着严格的“单细胞间隔”规则；高熵提示随机分布或聚集型突变表型。
Clustering Deviation.|聚集偏离程度。
Ecology: Quantifies deviation from Random (CSR).|空间统计含义：量化相对于完全空间随机性（CSR）的偏离。
Positive: Clustered (e.g., clustering mutants).|正值：更倾向聚集，例如部分聚集型突变体的排列。
Negative: Dispersed/Regular (typical wild-type stomata).|负值：更倾向离散或规则排列，例如常见野生型气孔。
Largest Empty Circle / Area.|最大内切圆面积 / 对象面积。
Mechanics: Proxy for maximum cell wall stress.|力学含义：细胞壁最大应力的代理指标。
Insight: Large open areas (high LEC) are mechanically vulnerable; lobes reduce this value.|解释：较大开阔区域（高 LEC）在力学上较脆弱；裂瓣可降低该值。
Shape connectivity.|形状连通关系。
Math: Maps shape boundary to a network.|数学含义：将形状边界映射为网络。
Insight: Dense networks correlate with fractal boundaries and high surface-area-to-volume ratios.|解释：密集网络与分形边界及较高的表面积体积比相关。
Network bottlenecks.|网络瓶颈。
Insight: Highlights 'Neck' regions that act as transport bottlenecks or structural hinges in the cell shape.|解释：突出在细胞形状中充当运输瓶颈或结构枢纽的“颈部”区域。
Global visibility.|整体可见性。
Insight: Identifies 'Lobe Tips' (high values) which have the most direct line-of-sight to the rest of the cell.|解释：识别与细胞其余区域具有最多直接可视连接的“裂瓣顶端”（高值）。
Distance from lobe tip to neck line.|裂瓣顶端到颈部基线的距离。
Biology: Indicates the depth of lobe protrusion.|生物学含义：反映裂瓣突出的深度。
Significance: Longer lobes suggest more aggressive interdigitation between neighboring cells.|意义：较长的裂瓣可提示相邻细胞更明显的交错嵌合。
Distance between two adjacent necks.|两个相邻颈部之间的距离。
Biology: Represents the 'gateway' between lobes.|生物学含义：描述裂瓣之间的通道宽度。
Significance: Narrow necks may indicate sites of mechanical stress concentration.|意义：较窄颈部可能与局部机械应力集中有关。
Distance from cell wall to lobe tip.|细胞壁参考线到裂瓣顶端的距离。
Biology: Measures how far a lobe extends into neighboring cell.|生物学含义：描述裂瓣向相邻细胞方向延伸的程度。
Insight: Deeper protrusions increase cell-cell adhesion surface area.|解释：更深的突起可增加细胞之间的接触界面。
Width at 50% depth.|突起深度 50% 处的宽度。
Biology: Characterizes lobe shape (pointed vs. rounded).|生物学含义：区分偏尖或偏圆的裂瓣形状。
Significance: Pointed lobes may focus mechanical stress; rounded lobes distribute it.|意义：尖突起与圆突起可能具有不同的应力分布特征。
Association between lobes and tri-cellular junctions.|裂瓣与三细胞连接点之间的关联。
Biology: Lobes often form at junctions where three cells meet.|生物学含义：裂瓣常形成于三个细胞相交的连接点。
Insight: High correlation suggests coordinated growth between neighboring cells.|解释：较高关联性可能提示相邻细胞之间的协调生长。
Rate of direction change.|方向变化率。
Biology: High curvature peaks mark sites of active lobe initiation or outgrowth.|生物学含义：高曲率峰值标示活跃的裂瓣发生或生长位置。
Local width.|局部宽度。
Biology: Uniform thickness is crucial for guard cell function; variation indicates pavement cell heterogeneity.|生物学含义：均匀厚度对保卫细胞功能至关重要；厚度变化反映铺板细胞的异质性。
Euler Characteristic Transform.|欧拉特征变换。
Math: A topological fingerprint.|数学含义：描述形状结构的指纹。
Utility: Captures subtle shape features lost by scalar metrics, useful for distinguishing mutant phenotypes.|用途：捕捉标量指标遗漏的细微形状特征，有助于区分突变表型。
Jump|跳转
Cells: instance colors|细胞：按实例着色
LIVE|实时叠加
Source|来源
Threshold:|阈值：
Lobe Count|裂瓣数量
Lobe Length|裂瓣长度
Neck Width|颈部宽度
Protrusion Depth|突起深度
Protrusion Width at Half Height|突起半高宽
Junction Correlation|连接点关联性
Number of foreground pixels / (pixels per um)². Holes are excluded.|前景像素数 /（每 μm 的像素数）²，不包含孔洞。
Sum of closed OpenCV contour lengths over all components and hole boundaries / scale.|对所有连通区域及孔洞的闭合 OpenCV 轮廓长度求和，再除以尺度系数。
Pixel-grid estimator; very small shapes can have biased circularity.|基于像素网格的估计；很小的对象可能产生有偏的圆度值。
4 pi Area / Perimeter².|4π × 面积 / 周长²。
Digitization can yield values above 1; values are not clipped.|数字化误差可能使数值超过 1，计算结果不进行截断。
Foreground pixel area / raster convex-hull pixel area.|前景像素面积 / 栅格凸包像素面积。
Convex-hull contour perimeter / object contour perimeter.|凸包轮廓周长 / 对象轮廓周长。
Pixel area / minimum rotated rectangle area of pixel centers.|像素面积 / 像素中心点的最小旋转外接矩形面积。
Discrete pixel area and continuous rectangle area differ for tiny objects.|对很小的对象，离散像素面积与连续矩形面积会存在差异。
Exact maximum pairwise distance between convex-hull pixel centers / scale.|凸包像素中心两两距离的精确最大值 / 尺度系数。
4 sqrt(largest sample covariance eigenvalue of foreground pixel centers) / scale.|4 × sqrt（前景像素中心样本协方差的最大特征值）/ 尺度系数。
A statistical axis; it can extend beyond a deeply lobed contour.|这是统计主轴，可能超出深裂瓣细胞的实际轮廓。
4 sqrt(smallest sample covariance eigenvalue of foreground pixel centers) / scale.|4 × sqrt（前景像素中心样本协方差的最小特征值）/ 尺度系数。
PCA major axis / PCA minor axis.|PCA 长轴 / PCA 短轴。
Perimeter / (2 sqrt(pi Area)).|周长 /（2 × sqrt（π × 面积））。
Convexity defects deeper than 2 pixels on the selected outer contour.|选定外轮廓中深度大于 2 像素的凸缺陷数量。
Mean accepted convexity-defect count across the configured depth thresholds (2, 4, 8 pixels).|在深度阈值 2、4、8 像素下检测到的有效凸缺陷数量的平均值。
Mean row-run count over 36 nearest-neighbor rotations from 0 to <180 degrees on the fixed image canvas.|在固定画布上，以最近邻插值进行 0 至小于 180° 的 36 个角度旋转，计算各行前景连通段数量的均值。
A slice-run proxy, not a hole-aware cumulative Euler transform; rotation may clip objects at image boundaries.|这是切片连通段代理值，不是考虑孔洞的累积欧拉特征变换；旋转可能在图像边界裁剪对象。
Mean of 2 × Euclidean distance-to-background over foreground pixels / scale.|对前景像素的“2 × 到背景的欧氏距离”取均值，再除以尺度系数。
Mean absolute wrapped heading difference between consecutive edges of the selected outer contour; sampling is pixel-based.|选定外轮廓相邻边方向角差经周期归一化后的绝对值均值，基于像素采样。
pi × maximum distance-transform radius² / foreground pixel area.|π × 距离变换最大半径² / 前景像素面积。
Object contour perimeter / convex-hull contour perimeter.|对象轮廓周长 / 凸包轮廓周长。
Mean degree of the boundary visibility graph.|边界可视图节点度的平均值。
2 E / (N (N − 1)) of the undirected visibility graph.|无向可视图的密度：2E /（N（N−1））。
Mean NetworkX closeness centrality of the sampled visibility graph.|采样可视图中 NetworkX 接近中心性的平均值。
Mean normalized NetworkX betweenness centrality of the sampled visibility graph.|采样可视图中 NetworkX 归一化中介中心性的平均值。
Third standardized moment of visibility-graph node degrees.|可视图节点度的三阶标准化矩。
Accepted local extrema of the sampled closeness-centrality profile.|采样接近中心性曲线中满足条件的局部极值数量。
Complementary extrema of the sampled closeness-centrality profile.|采样接近中心性曲线中互补局部极值的数量。
−sum(p_n ln(p_n)), where p_n is the frequency of n-sided finite Voronoi regions lying entirely within the image.|−Σ（p_n ln p_n），其中 p_n 为完全位于图像内部的 n 边有限 Voronoi 区域的频率。
Requires more than five valid finite regions; unbounded regions are omitted. Unavailable for custom ROI.|需要超过 5 个有效的有限区域；不统计无界区域。自定义有效区域时不可用。
max(sqrt(K(r)/pi) − r); K(r)=A × ordered point-pair count below r / n², on 20 radii from 1 um to half the shorter image dimension.|max（sqrt（K(r)/π）−r）；K(r)=A × 距离小于 r 的有序点对数 / n²。半径在 1 μm 至图像较短边长度的一半之间取 20 个值。
Exploratory, without edge correction; at least ten count-included points and a radius range >1 um are required. Unavailable for custom ROI.|探索性指标，未进行边缘校正。至少需要 10 个纳入计数的点，且半径范围上限须大于 1 μm。自定义有效区域时不可用。
Graph/contour descriptors depend on sampling. The canonical table and evidence illustration record their respective sampling parameters.|图结构和轮廓描述符依赖采样；标准测量表与证据示意图分别记录其采样设置。
Absolute discrete contour turning angle / local distance-transform thickness, followed by maximum filtering and Gaussian smoothing.|离散轮廓转角绝对值 / 局部距离变换厚度，再进行最大值滤波和高斯平滑。
A geometry-derived proxy; not measured mechanical stress, force or pressure.|基于几何形态的代理值，并非实测机械应力、力或压力。
White-background vector-style raster evidence. Sampling details are recorded in the method and quantitative catalog.|白底矢量风格栅格证据图；采样细节见测量方法和定量定义目录。
; quantitative values use the versioned measurement table.|；定量值采用具有版本标识的统一测量表。
Stable one-based slot within an image and class. Deleted slots are retained; IDs are never compacted.|在同一图像、同一类别内从 1 开始的稳定编号。删除后保留编号空位，不重新压缩编号。
Mean foreground pixel-center x coordinate; image origin is top left.|前景像素中心的平均 x 坐标；图像原点为左上角。
Mean foreground pixel-center y coordinate; image origin is top left.|前景像素中心的平均 y 坐标；图像原点为左上角。
Number of foreground pixels before analysis inclusion rules; this diagnostic remains available for boundary masks.|应用分析纳入规则前的前景像素数；接触边界的掩码仍保留此诊断值。
Axis-aligned foreground pixel extent (max x − min x + 1) / scale.|前景像素沿 x 轴的范围（max x−min x+1）/ 尺度系数。
Axis-aligned foreground pixel extent (max y − min y + 1) / scale.|前景像素沿 y 轴的范围（max y−min y+1）/ 尺度系数。
Orientation of the major covariance eigenvector relative to the image x axis. Equivalent modulo 180 degrees.|协方差最大特征向量相对于图像 x 轴的方向角；相差 180° 的方向等价。
2 × maximum foreground Euclidean distance transform / scale.|2 × 前景欧氏距离变换最大值 / 尺度系数。
Number of foreground pixels in the skimage binary skeleton / scale; diagonal steps are not weighted by sqrt(2).|skimage 二值骨架中的前景像素数 / 尺度系数；对角步长未乘 sqrt(2)。
Pandas unbiased excess kurtosis of graph node degrees.|图节点度的 Pandas 无偏超额峰度。
Pandas sample skewness of node closeness centralities.|节点接近中心性的 Pandas 样本偏度。
Pandas unbiased excess kurtosis of node closeness centralities.|节点接近中心性的 Pandas 无偏超额峰度。
Mean NetworkX local clustering coefficient.|NetworkX 局部聚类系数的平均值。
Population variance of the 36-angle row-run matrix used by ect_mean.|ect_mean 使用的 36 角度逐行连通段矩阵的总体方差。
Maximum minus minimum entry of the 36-angle row-run matrix.|36 角度逐行连通段矩阵的最大值减最小值。
Magnitude of FFT coefficient zero of the angle-averaged row-run profile; this is the DC component, not an oscillatory low-frequency descriptor.|对按角度平均的逐行连通段曲线计算 FFT，取零号系数幅值。这是直流分量，不是振荡低频描述符。
Population standard deviation of 2 × foreground Euclidean distance transform / scale.|“2 × 前景欧氏距离变换 / 尺度系数”的总体标准差。
Population standard deviation / mean of foreground Euclidean distance-transform values.|前景欧氏距离变换值的总体标准差 / 均值。
Sample standard deviation of wrapped absolute heading differences on the outer contour.|外轮廓周期归一化转角绝对值的样本标准差。
Pandas sample skewness of wrapped absolute heading differences.|周期归一化转角绝对值的 Pandas 样本偏度。
Pandas unbiased excess kurtosis of wrapped absolute heading differences.|周期归一化转角绝对值的 Pandas 无偏超额峰度。
Mean(depth × hull-chord width / 2) for accepted convexity defects across thresholds 2, 4 and 8 px, divided by scale². Repeated detections across thresholds are retained.|在阈值 2、4、8 像素下，对有效凸缺陷的“深度 × 凸包弦宽 / 2”取均值，再除以尺度系数²。跨阈值重复检测会保留。
Mean convexity-defect hull-chord width over the same accepted multi-threshold detections / scale.|相同多阈值有效检测中，凸缺陷凸包弦宽的均值 / 尺度系数。
Mean inverse pairwise defect-triangle-centroid distance / mean(1 / [1..n]); repeated identical positions contribute zero. Requires more than five detections. This is not Moran’s I.|缺陷三角形重心两两距离倒数的均值 / mean（1/[1..n]）；重复的相同位置计为零。需要超过 5 次检测。此值不是 Moran’s I。
D × a_max / (V_m × (depth + pi/2 × sqrt(a_max/pi))); D=2.49e−5 m²/s, V_m=0.0244 m³/mol, depth=PCA minor axis, a_max=pi × (major/2) × (major/4) with lengths converted to meters. Only interpret for stomatal complexes; it is an assumed physiological proxy.|D × a_max /（V_m ×（depth + π/2 × sqrt（a_max/π）））；D=2.49e−5 m²/s，V_m=0.0244 m³/mol，depth 为 PCA 短轴，a_max=π ×（长轴/2）×（长轴/4），长度均换算为米。仅对气孔复合体作解释；此值基于假设，是生理潜力代理指标。
Original model confidence. Newly drawn masks use 1 as an editing sentinel, not an estimated prediction probability.|原始模型置信度。人工新绘制的掩码以 1 作为编辑标记，不代表估计的预测概率。
Passes review status, confidence, ROI intersection and chosen boundary rule. Boundary shape values are NaN when excluded.|通过复核状态、置信度、有效区域相交及所选边界规则。被排除的边界实例形态值为 NaN。
Passes review status, confidence and chosen centroid / full-inside rule. Density uses effective ROI area.|通过复核状态、置信度以及所选重心/完整纳入规则。密度使用有效区域面积。
Reason for ROI / boundary exclusion; empty means no spatial exclusion. Fully excluded masks are listed in the separate review audit.|有效区域/边界排除的原因；为空表示没有空间排除。完全排除的掩码列在独立复核报告中。
Conservative component-cleanup decision: unchanged, cleaned, review or empty. See the quality/cleanup audit for details.|保守连通区域清理判定：未改变、已清理、待复核或空掩码。详情见质量/清理报告。
Number of disconnected foreground pixels removed from this instance by the accepted cleanup operation.|已应用的清理操作从此实例移除的不连通前景像素数量。
Area of the finite Voronoi polygon intersected with the rectangular image / scale². Unbounded cells are unavailable; custom ROI is unsupported.|有限 Voronoi 多边形与矩形图像相交的面积 / 尺度系数²。无界区域不可用；不支持自定义有效区域。
Maximum finite-difference derivative K′(r)/(2 pi r) over the Ripley radius grid; no edge correction.|Ripley 半径网格上有限差分导数 K′(r)/(2πr) 的最大值，未进行边缘校正。
Mean squared (sqrt(K(r)/pi) − r) across the Ripley radius grid. Not a significance test.|Ripley 半径网格上（sqrt（K(r)/π）−r）的均方值。此值不是显著性检验结果。
Sum of shape-included stomatal conductance capacities / effective image area in m²; assumed geometry and 25°C, 101.325 kPa constants, not measured gas exchange.|纳入形态统计的气孔导度潜力总和 / 有效图像面积（m²）。基于几何假设及 25°C、101.325 kPa 条件常数，并非实测气体交换。
Mean aperture area / nearest stomatal-complex area when centroid distance is below 50 um. Both shapes must have finite area; proximity association can be ambiguous.|重心距离小于 50 μm 时，开口面积 / 最近气孔复合体面积的平均值。两者面积必须为有限值；基于距离的关联可能存在歧义。
1/(1+CV) of count-included stomatal nearest-neighbor centroid distances. Not a test against complete spatial randomness.|纳入计数的气孔最近邻重心距离的 1/(1+CV)。此值不是完全空间随机性检验。
Quantitative graph: largest outer contour, approxPolyDP tolerance 0.5% perimeter, at most 50 nodes; adjacent nodes always connected, other edges use a midpoint-inside test. Holes are ignored. Reference illustrations use their original graph sampling and segment test; graph values can differ.|定量可视图：使用最大外轮廓，approxPolyDP 容差为周长的 0.5%，最多 50 个节点；相邻节点总是连通，其他连线按中点是否位于内部判定；忽略孔洞。参考示意图沿用其原始采样及整段连线判定，因此图指标可能不同。
Slice-run proxy, not a full hole-aware Euler characteristic transform; fixed-canvas rotations can clip shapes.|这是切片连通段代理值，不是完整考虑孔洞的欧拉特征变换；固定画布上的旋转可能裁剪形状。
Count-included stomatal instances / effective analysis area in mm².|纳入计数的气孔实例数 / 有效分析面积（mm²）。
One stoma means one stomatal complex, not two guard cells.|一个气孔指一个气孔复合体，不按两个保卫细胞分别计数。
100 × count-included stomata / (count-included stomata + pavement cells).|100 × 纳入计数的气孔数 /（纳入计数的气孔数 + 铺板细胞数）。
This software denominator uses the two defined categories; subsidiary-cell conventions must be consistent across comparisons.|分母采用所定义的气孔和铺板细胞两类；跨样本比较时，副卫细胞的计数约定必须一致。
Physical units require a valid px/um calibration.|物理单位需要有效的像素/μm 校准。
evidence view|证据视图
arbitrary units|任意单位
identifier|标识符
pixel|像素
pixel²|像素²
degree|度
radian proxy|弧度代理值
boolean|布尔值
text|文本
''' .strip().splitlines()))
