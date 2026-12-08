# EpiReasoner User Guide

[![中文](assets/language-zh.svg)](USER_GUIDE.zh-CN.md) [![English](assets/language-en-active.svg)](USER_GUIDE.en.md)

This guide walks through the EpiReasoner workflow, from loading plant epidermal images and running segmentation to reviewing masks, measuring phenotypes, and exporting results.

[README](../README.md) · [Metrics and exports](METRICS_AND_EXPORTS.en.md)

**Getting started:** If you downloaded the Windows portable build, extract the archive and run `EpiReasoner.exe`; you do not need to set up Python or Conda. For source installation, see the [README](../README.md#source). Load EpiVision before segmenting images, and check the release notes to see whether the model weights are included.

**About the screenshots:** The main window and analysis views were captured from local EpiVision runs; close-ups show where to find specific controls. The example was left at the uncalibrated default of `1.0 px/μm`, so physical measurements shown in the images are for illustration only. Click an image to see it at full resolution. See [image sources and capture notes](assets/README.md).

## Contents

- [Example walkthrough](#example-walkthrough)
- [1. Interface and data](#interface)
- [2. Startup, language, and models](#startup)
- [3. Scale calibration](#calibration)
- [4. Standard mode](#single)
- [5. Batch folder mode](#batch)
- [6. Large FOV mode](#fov)
- [7. Mask fragment cleanup](#cleanup)
- [8. Manual review and mask editing](#review)
- [9. ROI and inclusion policies](#roi)
- [10. Numerical measurements and overlays](#measurements)
- [11. Single-cell geometry](#geometry)
- [12. Population spatial analysis](#spatial)
- [13. Reference annotation evaluation](#validation)
- [14. Projects and recovery](#projects)
- [15. EpiBrain text Q&A](#epibrain)
- [16. Display, shortcuts, and export choices](#display)
- [17. Workflow recipes](#recipes)
- [18. Troubleshooting and limits](#troubleshooting)

<a id="example-walkthrough"></a>
## Example walkthrough: from image to saved results

We recommend trying the [512 × 512 image](../example/20250119-21-20-40+cpout_patch_r0_c0.png) first, then using the [4096 × 2732 image](../example/20250119-21-23-39+cpout.png) to practice Large FOV processing. These are provided as separate examples.

| Step | What to do | What to check before continuing |
| --- | --- | --- |
| 1. Prepare | Load EpiVision; enter the known px/μm calibration | For these examples, obtain calibration separately before reporting physical quantities |
| 2. Import | Segmentation → Standard → Upload Single Image → select the patch | The image appears on the center canvas |
| 3. Segment | Analyze All Phenotypes | Inspect Stomata, Pavement, and Aperture separately; predictions need review |
| 4. Review | Preview cleanup, then Open Review Workspace | Check fragmented masks, merged cells, missed cells, and boundaries |
| 5. Analyze | Phenotypes → Current Image → Calculate; Geometry/Spatial → Analyze → Visualize | Geometry needs a standard class; spatial analysis needs all three class runs |
| 6. Preserve | Export data, Export all results, and Save Project | Tables/PNG evidence and the editable project serve different purposes |

| Input image | Actual analysis gallery |
| --- | --- |
| [![Bundled microscopy patch before segmentation](../example/20250119-21-20-40+cpout_patch_r0_c0.png)](../example/20250119-21-20-40+cpout_patch_r0_c0.png) | [![Actual gallery showing pavement cell 33 and its solidity evidence](assets/geometry.en.png)](assets/geometry.en.png) |

*In this example run, EpiVision detected 25 stomata, 63 pavement cells, and 11 apertures. The gallery shows pavement cell #33. These are raw model predictions, not hand-labeled counts; the counts and IDs may change with different weights or environments.*

<a id="interface"></a>
## 1. Interface and data

[![Main window with operations, image canvas, and text assistant](assets/overview.en.png)](assets/overview.en.png)

*EpiVision controls are on the left, the image and masks are in the center, and EpiBrain is on the right. Switch languages at the top right.*

Use the left **Workspace** selector to navigate:

| Page | Purpose |
| --- | --- |
| Setup & Calibration | Visual model, scale, and project controls |
| Segmentation | Standard, Batch, Large FOV, cleanup, and review |
| Phenotypes | Measurements, overlays, geometry, and spatial evidence |
| Display | Zoom, IDs, guides, and dark theme |

The top **Project** menu opens/saves projects; **Review** opens the workspace and measurement definitions.

### 1.1 Classes

| UI class | Interpretation | Preset prompt / internal key |
| --- | --- | --- |
| Stomata | Stomatal complexes | `stoma` |
| Pavement Cells | Pavement cells | `pavement-cell` |
| Stomatal Aperture / Apertures | Stomatal pores | `area` |

Class presets insert English prompts, regardless of the interface language. For routine measurements, use these presets so results are assigned to the expected classes. Custom prompts can produce masks that are not mapped to those classes. A stoma is counted as **one stomatal complex**, not as two separate guard cells.

### 1.2 Predictions, current masks, and evidence

- **Raw predictions:** original model masks and confidence; read-only in review.
- **Current masks:** displayed/measured masks, possibly cleaned or edited.
- **Analysis evidence:** derived from the masks, threshold, scale, and ROI at analysis time.

If you change masks, thresholds, calibration, or ROI, run **Analyze** again to refresh the evidence. Save an `.epireasoner` project to keep your edits, and export figures and tables separately.

<a id="startup"></a>
## 2. Startup, language, and models

### 2.1 Launch

For the Windows portable build, extract the entire archive and double-click `EpiReasoner.exe`. Keep the supporting files in the same extracted folder. If you are working from source, set up the environment as described in the [README](../README.md#source), then run:

```powershell
python main.py
```

### 2.2 Switch languages

Click **中文 / English** in the top-right corner. Menus, controls, dialogs, and analysis captions are translated, and the setting is remembered. Paths, filenames, prompts, class keys, and machine-readable fields are preserved. Existing exported image text is not rewritten; rerun analysis for new evidence when appropriate.

The language links at the top of this guide switch between the English and Chinese documents; they do not change the application language.

### 2.3 Load EpiVision

1. Select **Setup & Calibration**.
2. In **Model Setup**, check `model/EpiVision/EpiVision.pt`, or click **Browse**.
3. Click **Load Model** and wait for the ready status.
4. If requested, select the matching `bpe_simple_vocab_16e6.txt.gz` vocabulary.

[![Model path, Browse, Load Model, Unload, and ready indicator](179ff5f4-2673-4b58-804b-37c01eab2683.png)](179ff5f4-2673-4b58-804b-37c01eab2683.png)

*Model setup close-up from the existing documentation. A successful load enables new image segmentation.*

When switching checkpoints, the application asks whether to unload the current model. You can also click **Unload** to free resources. Existing projects can be opened, reviewed, and measured without loading EpiVision again; only new predictions require the model.

<a id="calibration"></a>
## 3. Scale calibration

### 3.1 Enter a known resolution

Enter the resolution under **Setup & Calibration > Scale Calibration > Spatial Resolution (px/μm)**. For example, if 200 px corresponds to 100 μm, enter `2.0 px/μm`. At this scale, 100 px is 50 μm and 400 px² is 100 μm². If your metadata uses `0.5 μm/px`, take the reciprocal before entering the value.

[![Scale calibration image controls and px per micrometer input](318615d0-9683-463e-b3e1-30d2c1288c33.png)](318615d0-9683-463e-b3e1-30d2c1288c33.png)

### 3.2 Measure a micrometer image

1. Before importing your sample, click **Load Image** for the micrometer/scale image.
2. Click **Draw Reference Line**.
3. Drag along a known scale distance and release.
4. In the dialog, enter the corresponding physical length in μm.
5. Confirm the updated px/μm value; click **Close** to leave the scale image.
6. Import the biological sample in Segmentation.

Use a clear, sufficiently long interval. Lines shorter than 5 px cannot calibrate the image.

### 3.3 Calibration cautions

Loading a scale image replaces whatever is currently on the canvas, and closing it does not bring the previous sample back. It is easiest to calibrate before importing the sample. If you have already started working, save the project first and check the scale again after reopening.

**Reset (1.0)** resets the number; it does not calibrate the image. Verify each image after changes to magnification, pixel binning, resizing, or resampling. Projects store per-image calibration. Recalculate measurements and evidence after a calibration change.

<a id="single"></a>
## 4. Standard mode

Entry: **Segmentation > Standard**.

### 4.1 Upload

Load EpiVision and click **Upload Single Image**. The application accepts PNG, JPG/JPEG, TIF/TIFF, and BMP as two-dimensional RGB images. For multi-page TIFF files, 3D stacks, or time series, export the plane or frame you want to analyze first, then check its calibration.

[![Standard mode and Upload Single Image](2cf16ff6-f208-403e-b8dc-eaeb1e856d56.png)](2cf16ff6-f208-403e-b8dc-eaeb1e856d56.png)

### 4.2 Segment one class

1. Choose **Text Prompt**.
2. Click **Stomata**, **Pavement Cells**, or **Stomatal Aperture**.
3. Check the prompt and click **Segment**, or press Enter in the input.
4. Inspect masks and the confidence threshold.
5. Repeat with other presets if needed.

[![Text prompt presets and Segment control](9781f8e4-adaa-4f48-9f9f-843eecb5ce51.png)](9781f8e4-adaa-4f48-9f9f-843eecb5ce51.png)

This runs segmentation for the selected class only. To get all three classes, repeat with the other presets or use **Analyze All Phenotypes** in the next section.

### 4.3 Segment all three classes

Click **Multi-Prompt Analysis > Analyze All Phenotypes**. Switch the displayed class with **Stomata / Pavement / Aperture**.

[![Multi-Prompt Analysis and class display buttons](42aa5ad5-a124-4adf-9927-e0f97caac6c7.png)](42aa5ad5-a124-4adf-9927-e0f97caac6c7.png)

*The two Analyze buttons do different jobs: Analyze All Phenotypes runs segmentation, while Analyze on the Phenotypes page generates evidence from masks you already have.*

### 4.4 Box prompts

1. Select **Box Prompt** and enable **Enable Box Drawing Tool**.
2. Select include or exclude mode and drag rectangles on the canvas; multiple boxes are allowed.
3. Click **Segment with Box**.
4. Turn drawing off to resume normal browsing.

[![Box prompt include and exclude modes](54d74d7a-4a03-461e-86e7-667d5610a104.png)](54d74d7a-4a03-461e-86e7-667d5610a104.png)

Boxes guide the segmentation model; they do not define the ROI used for measurements. Draw the ROI in the review workspace, where you can also correct any ambiguous class assignments.

### 4.5 Confidence and resetting

The confidence threshold starts at `0.50`. Increasing it can filter out false positives, but may also remove real cells. Check the masks against the image and keep a record of the threshold used.

**Reset** clears the prompt and related segmentation state while retaining the image. **Clear All** clears more state. Neither acts as mask-edit Undo; save first when needed.

<a id="batch"></a>
## 5. Batch folder mode

Entry: **Segmentation > Batch**.

### 5.1 Prepare and import

1. Place images in one folder with unique, meaningful names.
2. Verify the model and calibration; click **Upload Image Folder**.
3. Check the image count and first image.

[![Batch folder upload](f916af8e-9876-4eef-a528-050a746c9d99.png)](f916af8e-9876-4eef-a528-050a746c9d99.png)

Batch mode reads files from the selected folder only, not its subfolders. It accepts `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff`, `.bmp`, and `.gif`, but does not process GIF animations frame by frame. Files are sorted by name, so numbered names such as `001`, `002`, and `010` help keep the intended order.

### 5.2 One class

Choose a preset or prompt in **Batch Single Prompt**, then click **Process All (Single)**.

[![Batch prompt and Process All Single](b7587c7a-e4d5-457c-9e9d-91b2b304c9e3.png)](b7587c7a-e4d5-457c-9e9d-91b2b304c9e3.png)

Before processing, the **Batch Visualization** dialog lets you choose **Yes (Save Images)** and an output folder, or **No (Data Only)**. Saved previews show the results as they were at segmentation time; edits made afterward do not update those images. Run analysis and export again after review if you need the latest evidence.

One-class processing suits single-class studies. Complete the remaining classes before spatial analysis.

### 5.3 All three classes

Click **Multi-Prompt Batch > Analyze All (Multi)**, wait for all image/class runs, and inspect **Stomata / Pavement / Aperture**. Use Previous, Next, or the jump index to check images beyond the first.

[![Multi-Prompt Batch and per-class display](28050a94-70ec-4410-9a44-d1dcf024df4b.png)](28050a94-70ec-4410-9a44-d1dcf024df4b.png)

### 5.4 Cleanup, review, and analysis

Set **Mask Cleanup > Source** to **Batch Folder** to preview the batch. Select **Batch Folder** for review, then switch images inside the review window. In **Phenotypes > Analysis source**, also select **Batch Folder** before geometry or spatial Analyze.

Cleanup, review, and phenotype analysis each have their own source selector, so changing one will not update the others. Before applying cleanup to a whole batch, check a mix of clear, blurry, crowded, and boundary-heavy images.

### 5.5 Export

| Need | Entry | Output |
| --- | --- | --- |
| Basic instance rows | Phenotypes > Current image measurements > Export data, while in batch mode | CSV |
| Class details and per-image summaries | Batch > Export Batch Results > Export Data | Excel, after multi-prompt processing |
| All geometry/spatial figures and tables | Corresponding gallery > Export all results | Result folder |

For one-class runs, use basic CSV or complete the other classes before comprehensive export. Images are independent fields: spatial adjacency is not calculated between images.

<a id="fov"></a>
## 6. Large FOV mode

Entry: **Segmentation > Large FOV**. Process one high-resolution two-dimensional image:

```text
Upload image → Preview tiles → Predict tiles → Merge
                                              ↓
                      Review / analyze / export Merged FOV
```

### 6.1 Tile preview

1. Load EpiVision and click **Upload High-Res Image**.
2. Set **Tile Width / Tile Height**; defaults are `512 × 512 px`.
3. Set **Overlap X / Y**; defaults are `20%` each.
4. Click **Preview** and inspect coverage with **Prev / Next**.

[![Actual grid preview on the supplied large image](assets/fov-preview.en.png)](assets/fov-preview.en.png)

*The supplied 4096 × 2732 image generates 70 tiles at 512 × 512 and 20% overlap in this run. This picture is a preview, not a completed merged segmentation.*

Width/height range: 256–4096 px; overlap: 0–50%. Larger tiles provide more context but increase computation. More overlap increases repeated predictions and merge work. Pay particular attention to cells crossing tile seams.

### 6.2 Single-prompt route

Enter/select **FOV Prompt**, click **Save**, check **Current prompt**, run **Process All Tiles**, then click **Merge All Results**.

### 6.3 Three-class route

After preview, run **Process FOV Multi-Prompt**, wait for all tiles/classes, then click **Merge FOV Multi-Results**. Inspect all class buttons. **Export FOV Data** provides the comprehensive table.

For population spatial analysis, use the three-class workflow. After predicting the tiles, merge them before reviewing or analyzing the full image.

### 6.4 After merging

Inspect seams for duplication, incorrect merging, and truncated objects. Select **Merged FOV** for cleanup, **Merged Large FOV** for review, and **Merged FOV** in Phenotypes. Clean conservative fragments first, then manually repair errors.

Merged IDs may differ from local tile IDs. Record full-image results using the merged image, class, and instance ID.

### 6.5 Intermediate files and merge parameters

Large FOV processing writes tile settings, predictions, and merge files to `fov_results/`, grouped by image and time. Source runs create this folder in the repository root; the portable build may use another output location. These are intermediate files, not `.epireasoner` projects, and a saved project cannot necessarily resume an interrupted tiling run.

**About merge settings:** The **Overlap Threshold** and **Distance Threshold** sliders are not yet connected to the edge-healing function used by the current merge workflow. Changing them does not affect the internal merge rules, so do not record their displayed values as parameters actually used in the analysis.

<a id="cleanup"></a>
## 7. Mask fragment cleanup

Expand **Segmentation > Mask Cleanup**.

### 7.1 What it removes

Cleanup is intended for masks that have one main body plus a few small, disconnected fragments. It checks 8-connected components and removes the fragments only if the largest component meets **Minimum main area** and every other component is strictly smaller than the main area multiplied by **Maximum fragment**.

| Class | Minimum main fraction | Each fragment / main area |
| --- | --- | --- |
| Pavement cell | 95% | Strictly below 1% |
| Stoma | 99% | Strictly below 0.5% |
| Aperture | 99% | Strictly below 0.5% |

The class selector configures each profile. Processing checks all existing classes in the selected source using their respective profiles.

### 7.2 Preview and apply

1. Choose **Current Image / Batch Folder / Merged FOV**.
2. Check class profiles; start with defaults.
3. Click **Preview cleanup**.
4. Inspect `cleaned`, `review`, `empty`, and `unchanged` rows.
5. Select an instance to compare input and candidate; magenta marks proposed removal.
6. Click **Apply cleanup** to commit; closing the preview does not apply changes.
7. Use **Export cleanup report** to retain the audit.
8. Recalculate measurements and evidence after applying.

[![Actual cleanup preview table with before and candidate masks](assets/cleanup.en.png)](assets/cleanup.en.png)

*Select an instance in the preview to compare the original and proposed masks. `unchanged` means there is nothing to remove for that instance.*

Masks with large secondary components, too little area in the main component, or no pixels are left for manual review. This tool does not fill holes, smooth contours, reconnect broken cells, merge neighbors, or delete an entire mask simply because it is small.

### 7.3 Restore

**Restore original** restores the pre-cleanup mask; it does not rerun prediction. Raw model predictions remain separately viewable in review. Cleanup preserves IDs and original confidence. After new prediction or edits following preview, generate a new preview before applying.

<a id="review"></a>
## 8. Manual review and mask editing

Open **Segmentation > Mask review & validation > Open Review Workspace**, or **Review > Review Workspace**. Check the review source first for Batch/FOV.

[![Review workspace with image/class selectors, editing tools, and quality table](assets/review.en.png)](assets/review.en.png)

*Choose image and class at the top. Select a mask or table row, edit with the toolbar, and inspect quality/status on the right.*

### 8.1 Select an object

Click a mask or table row. **Ctrl + click** selects multiple same-class objects. Match IDs to the main canvas/gallery.

**Raw predictions (read only)** displays uneditable model output. Switch back to current masks to edit. After new segmentation, **Import Latest Segmentation** refreshes review input; verify its source.

### 8.2 Tools

| Tool | Operation | Result |
| --- | --- | --- |
| Select / Ctrl: multi-select | Click; Ctrl adds selections | Select same-class instances |
| Pan | Drag | Move the view |
| Paint selected | Select, then paint | Add pixels to the selected mask |
| Erase selected | Select, then erase | Remove selected-mask pixels |
| Add polygon | Click vertices; double-click, Enter, or Finish Polygon | Add an instance without covering existing same-class masks |
| Split selected with line | Select one mask and draw a cut | Split only if the cut produces multiple connected regions |
| Merge Selected | Select same-class masks, then click | Merge into one instance |
| Delete | Button or Delete key | Clear selected instance masks |
| Change Class | Select one instance and destination | Assign another class |
| Undo / Redo | Buttons or Ctrl+Z / Ctrl+Y | Reverse/reapply supported edits |

**Brush / cut (px)** sets brush, eraser, and cut width: 1–200 px, default 3. **Esc** cancels an unfinished polygon.

When splitting, the largest part retains the ID; other parts get new IDs. Merging retains the smallest selected ID. Deleting does not shift other IDs; reclassification allocates an ID in the destination class.

### 8.3 Quality queue and status

In **Instances & Quality**, filter all, unresolved, or excluded rows. Inspect low/invalid confidence, disconnected components, boundary/ROI problems, unusual area, same-class overlap, and ambiguous stoma/aperture pairing.

Quality flags tell you what to inspect. They do not change masks, and a flagged instance is not necessarily wrong.

| Action/status | Meaning |
| --- | --- |
| Accept | Manually checked; still subject to confidence and ROI policies |
| Exclude | Retain for audit; omit from measurements and counts |
| Reset Review | Return to unreviewed state |
| corrected | Edited mask; no new model probability is estimated |

**Low confidence below** controls the quality warning independently of the main analysis threshold. **Export Quality CSV** exports all classes in the current review image, regardless of the table filter.

### 8.4 Confidence after editing

Manually added masks are marked with `confidence=1`. This is an editing marker, not a 100% confidence estimate from the model. Editing an existing mask does not recalculate its probability either. If you have reference annotations, use **Validation** to compare raw and reviewed results.

<a id="roi"></a>
## 9. ROI and inclusion policies

Select **Analysis Region** on the right side of review.

[![Analysis Region controls, inclusion rules, and effective area](assets/roi.en.png)](assets/roi.en.png)

*Draw ROI defines the valid polygon; Exclude Area removes unusable regions. Review shape and count rules separately.*

### 9.1 Define a valid region

Click **Draw ROI**, draw and finish a polygon. Use **Exclude Area** for damaged/contaminated regions. Check effective area and policies. **Restore Full Image ROI** resets the region.

An ROI controls which instances enter the statistics; it does not alter their masks. Even when you include masks intersecting the ROI, shape measurements are calculated from the full mask rather than just the part inside the region.

### 9.2 Defaults

| Purpose | Default | Boundary-touching instance |
| --- | --- | --- |
| Shape statistics | Exclude boundary-touching masks | Excluded from shape summaries; shape values may be NaN |
| Count & density | Centroid inside valid region | Counts if the centroid is inside |

Boundary includes the image edge and a one-pixel perimeter of the effective ROI. The mean foreground-pixel centroid is rounded to the nearest pixel for region membership.

Alternatives are **Include any intersecting mask** for shape and **Entire mask away from boundary** for counting. Rerun calculations after changing policies.

### 9.3 Read results correctly

An edge cell may have `include_count=True`, `include_shape=False`: it contributes to density but not mean area. The density denominator is effective ROI pixel area / scale², including valid boundary pixels. **Exclude** and confidence filtering also affect eligibility.

Some Voronoi/Ripley summaries assume a rectangular field and are unavailable with a custom ROI. Cells near the ROI boundary may also have incomplete neighborhoods, so check the region when interpreting spatial results.

<a id="measurements"></a>
## 10. Numerical measurements and overlays

Open **Workspace > Phenotypes**.

### 10.1 Calculate and export

Click **Current image measurements > Calculate** to measure the active class in the current image. Check the selected class before running it. Batch summaries and geometry galleries have separate controls.

**Export data** creates an Excel file in single-image mode and a basic CSV in batch mode. A single-image worksheet may still be named `Stomata` for another class, so verify the class under `Summary_Report > Prompt`. The advanced gallery also exports class-specific measurements in `measurements.csv`.

### 10.2 Canvas overlays

In **Image overlays**, **Metric labels** adds numerical values, **Geometry overlay** adds explanatory geometry, and **None** disables that overlay. ECT Fingerprint has no fixed spatial location and appears only in the single-cell gallery.

### 10.3 Analysis source

| Source | Input |
| --- | --- |
| Current Image | Available standard-class masks in the current image |
| Batch Folder | Existing masks and analysis state for each batch image |
| Merged FOV | Full-field merged masks |

The **Analysis source** selector applies to geometry and spatial analysis below. It does not run missing class segmentations or change what **Current image measurements** calculates. Scroll down the sidebar if the advanced controls are out of view.

[![Advanced analysis controls after scrolling down the Phenotypes sidebar](assets/analysis-controls.en.png)](assets/analysis-controls.en.png)

*Choose the source above, then Analyze and Visualize for the required analysis. This screenshot has real cached results with visualization available.*

<a id="geometry"></a>
## 11. Single-cell geometry

1. Obtain at least one standard class in the chosen source.
2. Finalize cleanup, edits, threshold, calibration, and ROI.
3. Click **Single-Cell Geometry > Analyze** and wait.
4. Click **Visualize**.
5. Choose **Image → Class → Target → Metric**.

[![Single-cell gallery with image reference, metric evidence, interpretation, and exports](assets/geometry.en.png)](assets/geometry.en.png)

*Left: the target location and evidence crop. Right: the selected metric. Target IDs belong to the current image/class. This example gallery contains 20 views for one selected pavement cell.*

### 11.1 Twenty view types

| Shape | Structure and graphs | Heatmaps and scans |
| --- | --- | --- |
| Solidity | Skeleton | Thickness Heatmap |
| Circularity | Convexity Defects (Lobes) | Curvature Heatmap |
| Feret Diameter | Multi-Scale Lobes | Geometric Stress Proxy |
| PCA Axes | Visibility Graph | ECT Scan 45 deg |
| Rectangularity | Closeness Centrality | ECT Scan 90 deg |
| Inscribed Circle | Betweenness Centrality | ECT Fingerprint |
| — | Lobe-Neck Structure | — |
| — | Protrusion Depth and Width | — |

These are 20 types of visualization, not the full list of numeric measurements. Some views may be unavailable for boundary-excluded or irregular masks.

### 11.2 Read and export

Use **Interpretation** for the current view and **Measurements and notes** for quantitative context. **View** switches between white-background evidence and original-image overlays where available. **Fit both**, **100%**, wheel zoom, and drag pan affect display.

**Export PNG** saves the selected evidence image on the right, rather than the entire gallery window. **Export all results** copies the analysis files and tables into a separate folder. The PNG keeps its original pixel size regardless of zoom; SVG export is not currently available.

<a id="spatial"></a>
## 12. Population spatial analysis

1. Run segmentation for `stoma`, `pavement-cell`, and `area`.
2. For Large FOV, complete **Merge FOV Multi-Results**.
3. Choose the source in Phenotypes and click **Population Spatial Analysis > Analyze**.
4. If classes are missing, return to segmentation and complete them manually.
5. Click **Visualize**, then choose a whole-field map or matched object.

[![Population spatial gallery with prediction overlay and spacing map](assets/spatial.en.png)](assets/spatial.en.png)

*Compare the left prediction overlay against the white-background spatial map on the right. Change Target/Metric to inspect field maps or local matched pairs.*

A completed class run with zero detections differs from a class that was never run. Zero detections can be recorded, although there may be no matched view. Check the original image and threshold.

### 12.1 Evidence types

| Evidence | Inspect | Table |
| --- | --- | --- |
| Stomatal one-cell spacing rule | Candidate connections and intervening pavement cells | `spacing_pairs.csv` |
| Tricellular junctions | Candidate pavement-cell junction regions | `tricellular_junctions.csv` |
| Matched stoma/aperture | Local pairing and shape relationship | `aperture_matches.csv` |

The left field overlay uses fixed green for stomata, orange for apertures, and per-instance pavement colors. The right retains white-background evidence without per-object text labels.

### 12.2 Spacing colors

- **Red solid:** no intervening pavement cell on the graph path.
- **Orange solid:** one intervening pavement cell.
- **Blue dashed:** two or more intervening pavement cells.
- Missing/filtered paths are not drawn.

Spacing classifications depend on the masks and the adjacency paths built from them. Missed or merged pavement cells and incomplete boundary neighborhoods can change a line category, so check the original image before interpreting the pattern.

**Entire image - field maps** selects the full field. **Stoma #16 / Aperture #5** identifies two independent class IDs in a matched pair. Verify crowded or overlapping candidates visually.

<a id="validation"></a>
## 13. Reference annotation evaluation

Open **Validation** in review. Each evaluation covers **one image and one class**; it does not train a model or automatically evaluate a folder.

[![Validation controls before importing reference annotations](assets/validation.en.png)](assets/validation.en.png)

*This screenshot shows the import, source, IoU, evaluation, and export controls. No reference annotation was supplied for the example, so it shows no accuracy result.*

### 13.1 Preferred input: integer instance labels

Prepare a two-dimensional integer TIFF or PNG of exactly the original dimensions:

```text
0 = background
1 = all pixels of instance 1
2 = all pixels of instance 2
...
```

Positive labels need not be consecutive (`1, 4, 19` is valid). Each ID denotes one instance of the selected class. Use sufficient bit depth for more than 255 objects.

RGB overlays and floating probability maps are invalid. A binary 0/255 semantic mask of many cells does not encode separate instances.

### 13.2 COCO JSON

COCO JSON must contain `images`, `categories`, and `annotations`. Images match by `file_name`; a single-image record can be a candidate, but dimensions must match. Class names accept standard keys and common aliases such as `stomata`, `pavement cells`, and `aperture`.

Polygons are rasterized; decodable uncompressed RLE is also supported. **Compressed RLE and crowd annotations are unsupported.** Prefer integer labels for holes and complex outlines.

### 13.3 Evaluate

1. Select image/class and **Import Ground Truth**.
2. Choose the label file; dimensions must match without automatic resizing.
3. Optionally enable **Show reference outlines (rose)**.
4. Choose **Reviewed masks · all non-excluded instances** or **Raw model predictions · all instances**.
5. Set **Matching IoU**, default `0.5`.
6. Decide whether the protocol requires **Apply count / ROI rule to both sets**.
7. Click **Evaluate Selected Class**.
8. Read TP/FP/FN, precision/recall/F1, pixel IoU/Dice, matched boundary and morphology errors.
9. Select matched rows to locate predictions; inspect unmatched IDs too.
10. Click **Export Validation JSON + Matches CSV**.

Evaluation uses all raw predictions or all reviewed instances that have not been excluded. It does not automatically apply the main-window confidence threshold. Keep Matching IoU, ROI, and instance inclusion rules the same when comparing runs.

One-to-one matching first maximizes valid matches, then improves IoU. Matched morphology errors omit unmatched objects, so assess FP/FN alongside them. Reevaluate after edits before export.

<a id="projects"></a>
## 14. Projects and recovery

### 14.1 Save

Use **Project > Save Project / Ctrl+S** or **Save Project As / Ctrl+Shift+S**. Files use `.epireasoner`.

An `.epireasoner` project stores the original image, raw predictions and edited masks, instance IDs, review and cleanup records, ROI, calibration, analysis settings, edit history, and imported annotations/evaluation results. Because the image is included, you do not need its original file path when reopening the project.

The project does not include model weights, EpiBrain session state, or the complete analysis gallery. It also cannot fully resume an interrupted Large FOV tiling job. Export any figures and tables you want to keep separately.

### 14.2 Resume

Use **Project > Open Project / Ctrl+O**. Save or deliberately discard unsaved changes first. Check image, class, scale, ROI, and status. Continue review/editing/measurement without model loading; load EpiVision only for new predictions. Rerun advanced **Analyze** to rebuild galleries.

### 14.3 Autosave

Every 120 seconds, EpiReasoner checks whether it can autosave. It writes a recovery file when there is an image to save, unsaved work, and no conflicting background task. Autosave is not triggered by every edit, so manual saving is still useful.

| Situation | Recovery location |
| --- | --- |
| Named project | Original path plus `.autosave.epireasoner`, e.g. `sample.epireasoner.autosave.epireasoner` |
| Unnamed project | Qt GenericDataLocation / `EpiReasoner/recovery.epireasoner` |

The unnamed Windows location depends on the account/system configuration. Opening a project offers a newer adjacent autosave when available. You can also use **Project > Recover Autosave…**. Inspect the recovered state and save manually.

### 14.4 Closing and files

The application prompts for unsaved changes. Follow background-task messages before closing. Projects use ZIP/JSON/numeric arrays internally; retain a copy and error details if damaged rather than editing archive members. FOV NPZ intermediates are not project files.

<a id="epibrain"></a>
## 15. EpiBrain text Q&A

In the right **EpiBrain Model Setup** panel, choose the default/custom directory or an accessible model repository ID. Click Load, wait, then type and press Enter or **Send**. **Clear History** clears displayed history; Unload releases resources.

A directory needs matching configuration, weights, and tokenizer. The loader uses Transformers with `trust_remote_code=True`; load models from trusted sources. CUDA loading attempts half precision and automatic device placement; memory depends on model/hardware.

EpiBrain reads the text you enter, but the visible chat history may not all be passed into the next response. If your question depends on earlier measurements, include them again. For example: “Sample A has a stomatal density of …, a calibration of …, and an ROI of …. How should I interpret this result, and what measurement errors should I check?” EpiBrain does not pull values directly from the open image, masks, or tables, so you need to provide that context yourself.

<a id="display"></a>
## 16. Display, shortcuts, and export choices

### 16.1 Display

**Display** controls zoom, instance/area labels, fonts, boxes, and PCA axes/recalculation. Hide labels in dense images. The main canvas fits/centers the image; wheel zooms and dragging pans, unless a drawing/calibration tool is active.

**Dark Mode** themes windows without changing image colors or white evidence backgrounds. Some closed dropdowns intentionally ignore the mouse wheel; open them or use the keyboard to change a value.

### 16.2 Shortcuts

| Location | Action | Purpose |
| --- | --- | --- |
| Main window | Ctrl+O | Open project |
| Main window | Ctrl+S / Ctrl+Shift+S | Save / Save As |
| Prompt/chat input | Enter | Submit |
| Review | Ctrl+Z / Ctrl+Y | Undo / Redo |
| Review | Ctrl + click | Same-class multi-selection |
| Review | Delete | Delete selected masks |
| Polygon | Double-click / Enter | Finish |
| Drawing | Esc | Cancel unfinished drawing |
| Review/gallery | Wheel / drag | Zoom / pan according to active tool |

### 16.3 Which files to keep

| Purpose | Save |
| --- | --- |
| Continue editing | `.epireasoner` project |
| Batch statistics | Basic CSV or comprehensive Excel, plus inclusion rules |
| Share a metric figure | Current evidence PNG, with dimensions/interpretation checked |
| Preserve the full analysis | Entire Export all results folder |
| Report segmentation accuracy | Validation JSON, Matches CSV, reference version, and protocol |
| Audit edits/cleanup | Quality CSV, cleanup report, and project history |

CSV exports use UTF-8; some include a BOM so Excel reads non-ASCII text correctly. If you see blanks or `NaN`, check inclusion rules, sample size, and metric requirements before replacing them with zero.

<a id="recipes"></a>
## 17. Workflow recipes

### A. Pavement-cell morphology in one image

Load/calibrate → Standard upload → `pavement-cell` Segment → Current Image cleanup preview/apply → Review masks and ROI → Phenotypes/Current Image Calculate → Geometry Analyze/Visualize → locate target and inspect Solidity/PCA/skeleton/thickness → Export all results and Save Project.

### B. Batch density and cell morphology

Verify per-image scale → Batch folder → Analyze All (Multi) → Batch Folder cleanup and representative checks → Batch review per-image ROI/policies → Batch Export Data → Batch Folder geometry/spatial analyses and complete exports → retain per-image counts/effective area → save project. Perform experimental-group statistics separately using the correct experimental units.

### C. Large-FOV spatial organization

Calibrate/upload large image → start with 512 × 512, 20% overlap → Preview → Process FOV Multi-Prompt → Merge FOV Multi-Results → inspect seams/classes → Merged FOV cleanup/review → Population Spatial Analysis → compare spacing, junctions, and local matches to predictions → export spatial folder, FOV Excel, and merged project.

<a id="troubleshooting"></a>
## 18. Troubleshooting and limits

| Symptom | Check/action |
| --- | --- |
| Upload/prediction requests a model | Load EpiVision in Setup |
| BPE vocabulary missing | Select the matching compressed vocabulary in `model/EpiVision/` |
| Portable DLL/file error | Extract the entire package; keep companion files and record the error |
| Source SAM3 import/DLL error | Verify environment, PyTorch/CUDA, SAM3, and terminal traceback |
| Source edits do not affect the window | Launch this repository's `main.py`, not an older EXE |
| Cleanup leaves fragmented bodies | Substantial components are retained for manual review |
| Boundary cells have no geometry view | Check ROI and `include_shape` |
| Advanced result disabled/stale | Verify source/classes and rerun Analyze |
| No aperture matches | Check `area` completion, zero detections, confidence, and actual correspondence |
| Nonconsecutive target IDs | IDs are stable; filtering/exclusion/deletion leaves gaps |
| Unexpected single-image Excel class name | Check Prompt; advanced `measurements.csv` has explicit class data |
| Area/density has implausible magnitude | Check px/μm versus μm/px, resizing, and small effective ROI |
| Empty means/fields | Check boundary policy, sample size, and metric requirements |
| Reference import fails | Use same-size, nonnegative 2D integer labels; no RGB or auto-resizing |
| COCO import fails | Check filename, dimensions, class, and polygon/RLE type; no compressed RLE/crowd |
| Reopened project has no model/gallery | Weights are external; rerun Analyze for evidence |
| Large FOV is slow or memory-heavy | Validate a representative subset; unload idle text model |
| Merge sliders have no effect | Current edge-healing merge does not read those two UI values |
| Prompts remain English in Chinese UI | Prompts and machine fields intentionally remain stable |

**Current scope:** EpiReasoner is designed for two-dimensional image segmentation, manual review, and phenotype measurement. It does not currently manage experimental groups, retrain models from edited annotations, stitch separate images, track time series, or reconstruct 3D cells. EpiBrain cannot read image or phenotype data on its own. For research reporting, keep the source images, review records, and any independent validation alongside the exported results.
