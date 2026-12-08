# EpiReasoner Metrics and Exports

[![中文](assets/language-zh.svg)](METRICS_AND_EXPORTS.zh-CN.md) [![English](assets/language-en-active.svg)](METRICS_AND_EXPORTS.en.md)

This page explains how EpiReasoner calculates measurements, selects instances for analysis, and writes results to disk. For step-by-step instructions, see the [user guide](USER_GUIDE.en.md). Installation and source setup are covered in the [README](../README.md).

**Measurement definition version:** `epireasoner-measurements-2`. The calculations below refer to this version. Check the definitions before pooling results from different versions.

The definitions are maintained in [`core/measurement_registry.py`](../core/measurement_registry.py). You can also inspect them in **Review > Measurement Definitions**, under **Methods** in the review window, or in the exported Excel `Measurement_Definitions` sheet and `measurement_definitions.json`.

[![Actual Measurement Definitions window with the version, metric list, and selected formula](assets/methods.en.png)](assets/methods.en.png)

*Select a metric to see its units, formula, and limitations. The window also lets you export the definitions as JSON. Data keys stay the same in either interface language.*

## Contents

- [1. Coordinates, units, and inputs](#units)
- [2. Inclusion and data state](#inclusion)
- [3. Basic geometry](#geometry)
- [4. Skeleton, thickness, lobes, graphs, and ECT](#descriptors)
- [5. Population metrics and proxies](#population)
- [6. Spatial evidence tables](#spatial)
- [7. Reference evaluation metrics](#validation)
- [8. Export files and fields](#exports)
- [9. Reporting and reproducibility](#reporting)

<a id="units"></a>
## 1. Coordinates, units, and inputs

The calibration value `s` is expressed in **px/μm**. Use it to convert lengths, areas, and densities:

```text
Length L_μm = L_px / s
Area A_μm² = A_px / s²
Area A_mm² = A_μm² / 1,000,000
Density D_mm⁻² = included instance count / A_mm²
```

For example, an effective region of 1,000,000 pixels at 2 px/μm covers 250,000 μm² (0.25 mm²). If 50 stomata meet the counting rules, the density is **200 mm⁻²**.

| Check | Pixel input | At 2 px/μm |
| --- | --- | --- |
| Length | 200 px | 100 μm |
| Area | 400 px² | 100 μm² |
| Density | 50 stomata / 1,000,000 valid px² | 200 mm⁻² |

Image coordinates start at the top-left corner, with x increasing to the right and y downward. `center_x` and `center_y` are stored in **pixels**, not μm. PCA angles are measured from the image x axis; orientations 180° apart describe the same axis.

Measurements are calculated from binary instance masks. Area counts foreground pixels, so holes remain background. Any disconnected fragments left in a mask are also included and can affect area, convex hull, perimeter, centroid, and covariance.

The initial scale value of `1.0` is only a default, not a calibration. Until the image is calibrated, measurements displayed in μm, μm², or mm⁻² should not be reported as physical values.

<a id="inclusion"></a>
## 2. Inclusion and data state

### 2.1 Shape versus count

| Field | Meaning |
| --- | --- |
| `include_shape` | Eligible for shape measurements |
| `include_count` | Eligible for counts |
| `inclusion_reason` | Main spatial exclusion reason, e.g. `boundary`, `outside_roi`; some exports also record `excluded` |
| `area_px` | Original foreground-pixel count; diagnostic, not proof of shape inclusion |

With the default `shape_rule=fully_inside`, a mask must lie entirely inside the image and effective ROI to enter shape statistics. The default `count_rule=centroid` counts an instance when its centroid falls inside the valid region. For boundary checks, the application erodes the valid region with a 3 × 3 kernel, excluding a one-pixel perimeter.

[![Actual review window with separate shape and count rules](assets/roi.en.png)](assets/roi.en.png)

*An edge instance may count toward density without contributing to mean area. Check `include_shape` and `include_count` separately.*

Setting `shape_rule=all` includes masks that intersect the valid region, but shape measurements still use the **entire mask**, not an ROI-clipped version. With `count_rule=fully_inside`, boundary-touching instances are excluded from counts. The density denominator remains the full effective ROI area.

Confidence thresholds, empty masks, manual **Exclude**, and spatial rules can also determine whether an instance is included. Export files do not all contain the same set of instances: the basic batch CSV may retain diagnostic rows for excluded objects, while advanced geometry `measurements.csv` mainly contains analyzed instances. A table's row count is therefore not necessarily the segmentation count.

### 2.2 Zero, NaN, and missing rows

- **Zero:** a valid computed value under that definition, such as no detected structure.
- **NaN / blank:** boundary exclusion, insufficient samples, invalid graph, zero denominator, or inapplicability.
- **No row:** filtering, exclusion, deletion, or an export restricted to analyzable objects.

Do not replace every blank, NaN, or missing row with zero. When reporting sample sizes, keep separate totals for counted instances, shape-eligible instances, and instances with valid measurements.

### 2.3 Review and confidence

`accepted` marks an instance as manually reviewed; confidence and boundary rules still apply. An `excluded` instance remains in the record but does not contribute to counts or measurements. Newly drawn instances use `confidence=1` as an edit marker, not as a model-estimated probability. IDs are assigned by image and class, and deleting instances does not renumber the rest.

<a id="geometry"></a>
## 3. Basic geometry

In the table below, `A_px` is the number of foreground pixels and `P_px` is the contour length in pixels. `λmax` and `λmin` are the largest and smallest eigenvalues of the sample covariance matrix of foreground pixel centers.

| Field | Metric and unit | Calculation |
| --- | --- | --- |
| `area_um2` | Area, μm² | `A_px / s²`, holes excluded |
| `perimeter_um` | Perimeter, μm | Sum of closed OpenCV contour lengths / s, including all components and hole boundaries |
| `center_x` / `center_y` | Centroid, px | Mean foreground pixel-center x/y |
| `width_um` / `height_um` | Axis-aligned extent, μm | `(max−min+1)/s` |
| `major_axis_um` | PCA major axis, μm | `4√λmax / s` |
| `minor_axis_um` | PCA minor axis, μm | `4√λmin / s` |
| `pca_angle` | Orientation, degrees | Major eigenvector versus x axis, modulo 180° |
| `aspect_ratio` | Aspect ratio, dimensionless | PCA major / minor axis |
| `feret_diameter_um` | Maximum Feret diameter, μm | Maximum pairwise distance between hull pixel centers / s |
| `circularity` | Circularity, dimensionless | `4πA_px / P_px²` |
| `solidity` | Solidity, dimensionless | Foreground pixel area / raster hull pixel area |
| `convexity` | Convexity, dimensionless | Hull contour perimeter / object contour perimeter |
| `rectangularity` | Rectangularity, dimensionless | Pixel area / minimum rotated rectangle area of pixel centers |
| `undulation_index` | Undulation index, dimensionless | `P_px / (2√(πA_px))` |
| `lobeyness` | Lobeyness, dimensionless | Object perimeter / hull perimeter |

| Solidity: compare the outline and hull | PCA axes: statistical direction and spread |
| --- | --- |
| [![Actual solidity PNG exported for example pavement cell 33](assets/example-solidity.png)](assets/example-solidity.png) | [![Actual PCA axes PNG exported for the same cell](assets/example-pca.png)](assets/example-pca.png) |

*Both images show pavement cell #33 from the example run: solidity on the left and PCA axes on the right.*

PCA axes describe the direction and spread of foreground pixels. They are not the same as a manually measured maximum length, minimum width, or maximum Feret diameter, and may extend outside a deeply lobed cell. For small instances, pixel discretization and contour estimates can occasionally produce circularity or rectangularity above 1; the software does not cap these values.

<a id="descriptors"></a>
## 4. Skeleton, thickness, lobes, graphs, and ECT

### 4.1 Skeleton and thickness

| Field | Definition | Limitation |
| --- | --- | --- |
| `skeleton_len_um` | Skeleton-pixel count / s | Length proxy; diagonal steps are not weighted by √2 |
| `max_inscribed_width_um` | `2 × maximum Euclidean distance transform / s` | Maximum inscribed diameter, not width at arbitrary positions |
| `thickness_mean_um` | Mean foreground `2 × distance transform / s` | Area-weighted local thickness description |
| `thickness_std_um` | Population SD of that thickness | Shape/sampling dependent |
| `thickness_cv` | Population SD / mean distance transform | Dimensionless; thickness has the same CV |
| `lec_coverage` | Maximum inscribed circle area / foreground area | Geometric coverage, not a physiological area fraction |

| Skeleton: a pixel-length proxy | Thickness: local distance to background |
| --- | --- |
| [![Actual skeleton evidence PNG for cell 33](assets/example-skeleton.png)](assets/example-skeleton.png) | [![Actual thickness heatmap PNG for cell 33](assets/example-thickness.png)](assets/example-thickness.png) |

*The left image shows the skeleton; the right shows local thickness. Use the measurement table for numerical values rather than estimating them from line lengths or heatmap colors.*

### 4.2 Lobes and protrusions

| Field | Calculation |
| --- | --- |
| `lobe_count` | Convexity defects deeper than 2 px on the selected outer contour |
| `lobe_count_multi` | Mean accepted defect count at 2, 4, and 8 px depth thresholds |
| `lobe_area_mean` | Mean `depth × hull-chord width / 2` over accepted multi-threshold defects, divided by s² |
| `lobe_width_mean` | Mean chord width of the same defects / s |
| `lobe_autocorr` | Normalized mean inverse-distance proxy between defect-triangle centers; requires more than five detections |

The same lobe may be detected at several depth thresholds. Because `lobe_count_multi` averages those threshold-specific counts, it can be fractional and should not be read as the number of manually identified lobes. Thresholds are specified in pixels, so differences in resolution matter. `lobe_autocorr` is a geometric proxy, not Moran's I, and no spatial significance test is performed.

### 4.3 Visibility graph (VG)

The visibility graph is built from the largest outer contour. The contour is approximated with a tolerance of 0.5% of its perimeter and sampled at up to 50 nodes. Adjacent nodes are connected directly; nonadjacent nodes are connected when the midpoint of their line lies inside the mask. Since the full segment and its relationship to holes are not checked, the graph is only an approximation.

| Field/group | Meaning |
| --- | --- |
| `vg_avg_degree` | Mean node degree |
| `vg_density` | Undirected density `2E/[N(N−1)]` |
| `vg_degree_skew` / `vg_degree_kurt` | Degree skewness / excess kurtosis |
| `vg_closeness_mean` | Mean NetworkX closeness centrality |
| `vg_closeness_skew` / `vg_closeness_kurt` | Closeness skewness / excess kurtosis |
| `vg_betweenness_mean` | Mean normalized betweenness |
| `vg_clustering_mean` | Mean local clustering coefficient |
| `lobe_count_vg` / `neck_count_vg` | Complementary accepted extrema of the closeness profile |

Evidence images may use different contour sampling or line tests from the shared measurement table. For comparisons between samples, use the values in that table rather than counting nodes or edges in a visualization.

### 4.4 Curvature and geometric stress proxy

`curvature_mean`, `curvature_std`, `curvature_skew`, and `curvature_kurt` summarize the absolute turning angles between neighboring contour segments; the mean is reported as a **radian proxy**. These are not arc-length-normalized continuous curvature measurements, and their values depend on contour sampling.

The **Geometric Stress Proxy** heatmap combines contour turning angles with local thickness from a distance transform, followed by maximum filtering and Gaussian smoothing. Its intensity has no physical unit: **it is not a direct measurement of stress, force, pressure, or material properties**.

### 4.5 ECT / slice-run features

For the ECT-related descriptors, the mask is rotated on a fixed canvas at 36 angles between 0° and less than 180°, using nearest-neighbor interpolation. At each angle, the software counts contiguous foreground runs along each row.

| Field | Meaning |
| --- | --- |
| `ect_mean` | Mean of the angle-by-row run-count matrix |
| `ect_var` | Population variance of that matrix |
| `ect_max_amp` | Matrix maximum minus minimum |
| `ect_fourier_low` | Magnitude of FFT coefficient zero of the angle-averaged run profile: the DC component |

The viewer includes 45° and 90° scans plus the full Fingerprint. The calculation is a **slice-run proxy**, not a cumulative Euler characteristic transform that accounts fully for holes. Rotating within a fixed canvas may crop structures near its edges. `ect_fourier_low` is the FFT DC component, not a nonzero low-frequency oscillation.

<a id="population"></a>
## 5. Population metrics and proxies

| Metric/field | Definition and interpretation |
| --- | --- |
| `stomatal_density_per_mm2` | Count-included stomata / effective area in mm² |
| `stomatal_index_percent` | `100 × stomata / (stomata + pavement cells)`; use consistent subsidiary-cell conventions |
| `voronoi_area_um2` | Finite Voronoi polygon intersected with the rectangular field, in μm²; unbounded cells unavailable |
| `voronoi_entropy` | Shannon entropy of side-count frequencies of valid finite polygons; requires more than five regions; not area-distribution entropy |
| `ripley_L_max` | `max(√(K(r)/π)−r)` on the radius grid, μm |
| `pcf_g_max` | Maximum pair correlation derived from finite differences of Ripley K |
| `csr_deviation` | Mean squared `√(K(r)/π)−r`, μm²; not significance |
| `stomatal_distribution_uniformity` | Nearest-neighbor `1/(1+CV)` uniformity proxy |
| `aperture_ratio_mean` | Mean valid-shape aperture area / nearest stoma area, requiring distance below 50 μm |

Ripley analysis requires at least 10 counted points. The software samples 20 radii from 1 μm to half the shorter physical image dimension, provided that range is valid. The calculation includes **no edge correction, random envelope, or significance test**. Voronoi and Ripley summaries that assume a rectangular field are unavailable when a custom ROI is used.

### 5.1 Idealized stomatal conductance

`gs_capacity_mol_s` estimates theoretical conductance capacity for one stoma from assumed geometric parameters. `theoretical_gsmax_mol_m2_s` sums those capacities over shape-eligible stomata and divides by the effective area in m².

```text
a_max = π × (PCA major axis / 2) × (PCA major axis / 4)
depth = PCA minor axis
capacity = D × a_max / [Vm × (depth + π/2 × √(a_max/π))]
D = 2.49×10⁻⁵ m²/s
Vm = 0.0244 m³/mol
```

Before applying the formula, convert all lengths from μm to m. The constants correspond to approximately 25°C and 101.325 kPa. Maximum pore area and pore depth are inferred from geometry, not measured directly. These values are theoretical estimates for stomatal complexes, **not measurements of gas exchange or instantaneous stomatal conductance**. A similarly named proxy for pavement cells must not be interpreted as stomatal conductance.

<a id="spatial"></a>
## 6. Spatial evidence tables

Spatial relationships are calculated in [`core/spatial_evidence.py`](../core/spatial_evidence.py). This step uses instances eligible for counting and builds a graph from their contours rather than using the foreground-pixel measurements described earlier.

[![Actual spatial gallery with candidate spacing connections](assets/spatial.en.png)](assets/spatial.en.png)

*Red solid lines indicate no intervening pavement cell; orange solid lines indicate one, and blue dashed lines indicate two or more. Check the overlay and exported table for the corresponding pairs.*

### 6.1 spacing_pairs.csv

| Field | Meaning |
| --- | --- |
| `stoma_a` / `stoma_b` | Stomatal instance IDs in the current image/class |
| `pavement_cells_between` | Intervening pavement-cell count along the current relation-graph path |
| `distance_px` | Distance between contour centroids, px |
| `distance_um` | Appended by advanced export: distance_px / scale |

The table lists candidate stomatal pairs selected by the relationship graph, rather than every possible combination. Pairs without a valid path are not drawn as connections. Paths with zero, one, or at least two intervening pavement cells are shown as red solid, orange solid, and blue dashed lines, respectively.

### 6.2 tricellular_junctions.csv

| Field | Meaning |
| --- | --- |
| `x_px` / `y_px` | Center of the detected junction region |
| `region_area_px` | Candidate junction-region pixel area |

These junction regions are candidates inferred from mask geometry, not manually verified mechanical junctions in the cell walls. Segmentation gaps, touching masks, and image boundaries can affect detection.

### 6.3 aperture_matches.csv

| Field | Meaning |
| --- | --- |
| `stoma_id` / `aperture_id` | Matched class-specific instance IDs |
| `stoma_area_px` / `aperture_area_px` | Areas recorded by spatial contour objects; not replacements for canonical pixel measurements |
| `aperture_ratio` | Aperture area / stoma area in this spatial pairing |

**Spatial evidence pairing:** the software takes the first aperture candidate whose centroid falls inside the stomatal contour. It does not solve a global one-to-one matching problem.

**Comprehensive `aperture_ratio_mean`** follows a different rule: each aperture is associated with the nearest stoma within 50 μm. The two outputs can therefore use different matches; check the image when several candidate apertures occur near one stoma.

<a id="validation"></a>
## 7. Reference evaluation metrics

Reference evaluation is implemented in [`core/segmentation_validation.py`](../core/segmentation_validation.py), with a default IoU threshold of 0.5. Instances are matched one to one: the algorithm first maximizes the number of matches meeting the threshold, then optimizes IoU for those matches.

| Metric | Meaning |
| --- | --- |
| TP | Matched instance count |
| FP | Unmatched predictions |
| FN | Unmatched reference instances |
| Precision | `TP/(TP+FP)` |
| Recall | `TP/(TP+FN)` |
| F1 | `2TP/(2TP+FP+FN)` |
| `pixel_iou` | IoU of the two unions of prediction/reference foreground |
| `pixel_dice` | Dice of those foreground unions, not mean per-instance Dice |
| `matched_mean_iou` | Mean IoU over matched pairs |
| `matched_boundary_f1_2px` | Mean matched-pair boundary F1 with bidirectional 2 px tolerance |
| Area/perimeter/PCA-axis Bias | Mean signed `prediction−reference` error over matches |
| Corresponding MAE | Mean absolute matched-pair error |

**Worked example:** if TP=8, FP=2, and FN=1, then precision is 0.8, recall is 8/9, and F1 is 16/19. These values only illustrate the formulas; the supplied screenshot example does not include reference annotations for accuracy evaluation.

When a denominator is zero, the result may be blank or `None`; it is not automatically assigned a perfect score. Shape errors are calculated only for matched instances, so FP/FN and other diagnostics are still needed to assess missed, split, or incorrectly merged objects.

`reference_overlapping_multiple_predictions` and `prediction_overlapping_multiple_references` flag possible over- or undersegmentation when overlap with multiple corresponding objects reaches at least 10% of each relevant object's area. These are segmentation-quality checks, not biological categories.

By default, evaluation uses all raw predictions or all reviewed masks that have not been excluded. The main analysis confidence threshold is not applied automatically. When using count or ROI rules, apply the same criteria to predictions and references. Boundary F1 uses a 2 px tolerance, which represents different physical distances at different image resolutions; record that setting when comparing datasets.

<a id="exports"></a>
## 8. Export files and fields

### Choose an export by purpose

| What you need | Entry | Inspect afterward |
| --- | --- | --- |
| Editable session | Project > Save Project | `.epireasoner` |
| Current numerical results | Current image measurements > Export data | `.xlsx` for single image; basic batch CSV in batch mode |
| Three-class batch summary | Batch > Export Data | Overview and per-class Excel sheets |
| One evidence figure | Gallery > Export PNG | Current right-hand view at native resolution |
| Full evidence/data package | Gallery > Export all results | Manifest, definitions, per-image tables, and PNGs |
| Reference accuracy | Review > Validation > Export Validation JSON + Matches CSV | JSON protocol and `.matches.csv` |

[![Gallery showing native PNG and full-result export controls](assets/geometry.en.png)](assets/geometry.en.png)

*Use **Export PNG** for the currently selected evidence image, or **Export all results** for the full analysis package. Save a separate project if you need to continue editing masks.*

### 8.1 Single-image Excel

Single-image measurements are exported as Excel (`.xlsx`). Despite its name, [`PhenotypeCalculator.export_to_csv`](../core/phenotype_calculator.py) creates an Excel file. If you specify a `.csv` or `.txt` extension, the application changes it to `.xlsx`. Use the saved path shown in the confirmation message.

| Sheet | Content |
| --- | --- |
| `Stomata` | Measurements passed into that slot |
| `Pavement_Cells` | Pavement measurements, if present |
| `Apertures` | Aperture measurements, if present |
| `Summary_Report` | Flattened summary with Key, Value, Raw_Value |
| `Measurement_Definitions` | Keys, titles, units, definitions, limits, version |

When you use **Current image measurements > Export data**, the active class may be written to the `Stomata` worksheet even if it is not stomatal. Check `Summary_Report > Prompt` to identify the class. Comprehensive Batch and FOV exports keep classes in separate sheets.

### 8.2 Comprehensive batch Excel

After multi-class processing, **Batch > Export Data** writes:

- `Summary_Overview`: image summaries, effective area, counts, and combined metrics.
- `Detail_Stomata_All`: all-image stomatal details.
- `Detail_Pavement_All`: pavement details.
- `Detail_Aperture_All`: aperture details.
- `Measurement_Definitions`: version and definitions.

A class with no valid data may have no detail sheet. The export recalculates measurements from the current masks and analysis rules, so the newly exported file is the source for that run.

### 8.3 Basic batch CSV

```text
Image_Index, Image_Name, Image_Path, Instance_Index,
Area_um2, Center_X, Center_Y, Class, Confidence,
Include_Shape, Include_Count, Inclusion_Reason,
Effective_Area_um2, Measurement_Version
```

`Image_Index` and `Instance_Index` start at 1. Interpret instance IDs together with their image and class. `Class` contains the prompt-related internal key, and center coordinates are in px. Area may be blank when an instance is excluded from shape statistics. To count included instances, use `Include_Count` rather than the number of CSV rows.

### 8.4 Advanced evidence folders

In a geometry or spatial gallery, click **Export all results** and choose where to save it. EpiReasoner creates a result folder named `EpiReasoner_geometry_...` or `EpiReasoner_spatial_...`.

```text
EpiReasoner_geometry_timestamp/
├── analysis_summary.csv
├── measurement_definitions.json
├── manifest.json
└── 0001_image_name/
    ├── analysis_policy.json           # when analysis context is available
    ├── effective_region.png           # when an explicit ROI exists
    ├── instance_inclusion.csv         # when analysis context is available
    ├── mask_cleanup_audit.csv         # when cleanup records exist
    ├── measurements.csv               # geometry analysis
    └── Instance_033_pavement-cell/
        ├── 01_Solidity.png
        ├── 01_Solidity_image_overlay.png
        ├── 01_Solidity_insight.txt
        └── ... other available metrics
```

Spatial analysis folders include `spacing_pairs.csv`, `tricellular_junctions.csv`, `aperture_matches.csv`, plus whole-field and local evidence PNGs. Original-image locators and prediction overlays are saved alongside them. The exact file list is recorded in `manifest.json`.

| File | Use |
| --- | --- |
| `analysis_summary.csv` | Check images, analysis size, calibration, threshold, summaries |
| `measurement_definitions.json` | Machine-readable versioned definitions |
| `manifest.json` | Analysis type, input signatures, panel paths, full warnings |
| `analysis_policy.json` | Version, shape/count rules, valid area, calibration |
| `instance_inclusion.csv` | Class, ID, shape/count flags, reason |
| `effective_region.png` | Effective region bitmap; not an instance label map |
| `measurements.csv` | Canonical geometry measurements plus selected illustration descriptors |
| `*_insight.txt` | Interpretation/canonical values, possibly alongside illustration values |
| `mask_cleanup_audit.csv` | Cleanup decisions and removal records applied to analyzed instances |

Some fields prefixed with metric numbers, such as `01_...`, are extra values generated for evidence figures. For comparisons across samples, use the shared measurement fields and check the version in `measurement_definitions.json`. Input signatures identify the analysis state, not an experimental sample.

Geometry evidence images are usually cropped around the target with some padding. Fingerprint uses a fixed canvas, while spatial images show the full field or a local pair. Exported PNGs retain those individual image dimensions, **which may differ from the original microscopy image**.

### 8.5 Cleanup, quality, and validation

| Entry | Content/scope |
| --- | --- |
| Export cleanup report | Per-instance preview/applied decisions, components, removed pixels; verify whether Apply occurred |
| Export Quality CSV | IDs, states, confidence, quality flags across classes in the current review image |
| Export Validation JSON + Matches CSV | JSON summaries/unmatched IDs/protocol; same-stem `.matches.csv` with pair errors |

Quality records and cleanup reports document review decisions but do not contain full prediction label maps. Validation files reflect the latest completed evaluation. If masks or evaluation settings change, run the evaluation again before exporting.

### 8.6 Projects and FOV intermediates

`.epireasoner` preserves images, predictions, edits/history, ROI, calibration, and evaluation state. It omits weights and complete galleries.

`fov_results/` contains tile configurations, NPZ/JSON intermediates, and merged results in internal formats. It is not general COCO annotation or an integer instance label export.

To make a run reproducible, keep the original images, software release or source commit, merged project, exported results, and any required FOV intermediate files together.

<a id="reporting"></a>
## 9. Reporting and reproducibility

For experimental comparisons or publications, record the following:

1. **Images/material:** species/material, source, instrument, magnification, pixel size, preprocessing.
2. **Software/model:** release or source commit, EpiVision weight source, prompts.
3. **Scale:** per-image calibration and resizing/resampling.
4. **Segmentation/review:** confidence, cleanup parameters, edits, exclusion policy.
5. **Region:** effective ROI area, shape/count policy, separate sample counts.
6. **FOV:** effective tile size, overlap, merge checks; do not report unused UI sliders as active parameters.
7. **Metrics/statistics:** definition version, fields, NaN handling, experimental unit.
8. **Evaluation:** reference source/version, image/class, prediction source, IoU, ROI policy, FP/FN, matched errors.
9. **Assumptions:** graph, ECT, Ripley, and conductance proxy limits.

EpiReasoner reports measurements for images and cell instances; it does not determine biological replication. If several fields come from the same leaf or plant, retain that grouping in subsequent statistical analysis rather than treating every cell as an independent biological replicate. Experimental comparisons, statistical inference, and biological interpretation still depend on the study design.
