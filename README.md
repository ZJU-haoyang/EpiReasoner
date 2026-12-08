# EpiReasoner

[![中文](docs/assets/language-zh.svg)](README.zh-CN.md) [![English](docs/assets/language-en-active.svg)](README.md)

EpiReasoner is a desktop tool for plant epidermal cell instance segmentation and phenotype analysis.

The software uses the SAM3-based EpiVision model to segment stomatal complexes, pavement cells, and stomatal apertures. After segmentation, you can edit masks, define regions of interest (ROIs), and measure cell morphology and spatial distributions. It also supports comparison with manually annotated references and text-based Q&A through EpiBrain.

You can process a single image, a folder of independent images, or a large field-of-view image using tiled inference. Both English and Chinese interfaces are available.

| Start here | What you will find |
| --- | --- |
| [Illustrated user guide](docs/USER_GUIDE.en.md) | Button locations, walkthroughs, the three processing modes, review, analysis, and saving |
| [Metrics and exports](docs/METRICS_AND_EXPORTS.en.md) | Formulas, inclusion rules, export fields, and interpretation limits |

[![EpiReasoner running EpiVision on the bundled example image](docs/assets/overview.en.png)](docs/assets/overview.en.png)

*EpiReasoner main window. The left panel contains controls and measurements, the center shows the image and segmentation masks, and EpiBrain is on the right. The screenshot uses a 512 × 512 example image. Its spatial scale has not been calibrated, so the physical measurements shown are for demonstration only.*

## Download and run

### Windows portable package (recommended)

Windows users can download the portable package and run the application after extracting it, without setting up Python manually.

1. Download the Windows portable archive from the repository's **Releases** page or the download location provided with the repository.
2. Extract the entire archive to a local folder. Do not run the program directly from the archive.
3. Double-click `EpiReasoner.exe` in the extracted folder.
4. Before running segmentation for the first time, select the EpiVision checkpoint under **Setup & Calibration > Model Setup** and click **Load Model**. The checkpoint location depends on whether model files are included in the package.

Running the segmentation model still requires compatible hardware and graphics drivers. Check the release notes to see which model files are included.

> **Working with the source code?** Download or clone the repository and follow [Run from source](#source).

## Main features

| Feature | Description |
| --- | --- |
| Instance segmentation | Use EpiVision with text or box prompts to segment stomatal complexes, pavement cells, and apertures |
| Batch processing | Segment and analyze images in a folder one at a time |
| Large FOV processing | Tile a high-resolution image, predict each tile, and merge the results into the full image |
| Mask cleanup and manual review | Preview and remove small mask fragments; paint, erase, split, merge, add, delete, and reclassify masks |
| ROI and boundary rules | Define the analysis region and control inclusion in shape measurements and counts separately |
| Phenotype analysis | Measure cell morphology, single-cell geometry, and spatial distributions |
| Segmentation evaluation | Compare predictions with imported reference annotations |
| Exports and projects | Export measurement tables, evidence images, and evaluation results; save and reopen `.epireasoner` projects |
| Text Q&A | Ask text-based questions through EpiBrain |
| Interface settings | Switch between Chinese and English or use dark mode |

EpiBrain currently supports text input only. It does not automatically read images, segmentation masks, or measurements from the application. To discuss a specific result, include the relevant values and experimental details in your question. Its answers are for reference and should be checked against the actual data.

## Choose a processing mode

| Input | Mode | Workflow |
| --- | --- | --- |
| One microscopy image | **Standard** | Load image → segment → review → analyze phenotypes |
| Independent images in a folder | **Batch** | Select folder → segment each image → review → batch analysis and export |
| One high-resolution large-FOV image | **Large FOV** | Tile → predict → merge → review and analyze |

`Batch` does not stitch multiple images together. `Large FOV` processes a single existing image; it does not align or stitch separate photographs.

| Single-image example | Large-FOV example |
| --- | --- |
| [![512 × 512 microscopy example](example/20250119-21-20-40+cpout_patch_r0_c0.png)](example/20250119-21-20-40+cpout_patch_r0_c0.png) | [![4096 × 2732 large-FOV example](example/20250119-21-23-39+cpout.png)](example/20250119-21-23-39+cpout.png) |
| [512 × 512 image](example/20250119-21-20-40+cpout_patch_r0_c0.png): start with Standard mode. | [4096 × 2732 image](example/20250119-21-23-39+cpout.png): try Large FOV tiling. |

*These images are provided as examples for the single-image and large-FOV workflows.*

## Quick start: analyze one image

1. Start the application. Use the **中文 / English** button in the top-right corner to switch languages if needed.
2. Load EpiVision under **Setup & Calibration > Model Setup**.
3. Set **Spatial Resolution (px/μm)** or calibrate the scale using a micrometer image.
4. Go to **Segmentation > Standard** and click **Upload Single Image** to load an image.
5. Click **Analyze All Phenotypes** to segment stomatal complexes, pavement cells, and apertures, or run the class presets separately.
6. Check the masks. If needed, use **Mask Cleanup > Preview cleanup** before **Apply cleanup**. More complex errors can be corrected in **Review Workspace**, where you can also define an ROI.
7. Open **Phenotypes**. Use **Calculate** for numerical measurements. For single-cell geometry and spatial analysis, click **Analyze**, then **Visualize** to view the results.
8. Export measurement tables or PNG evidence images. Use **Project > Save Project** to save an editable `.epireasoner` project.

[![Single-cell gallery showing image location, geometry evidence, and export controls](docs/assets/geometry.en.png)](docs/assets/geometry.en.png)

*Example of single-cell analysis. The left side shows the selected cell in the original image, while the right side displays its metric results. Select an image, class, instance, and metric to inspect the results and export evidence images as PNG.*

Try the [example walkthrough](docs/USER_GUIDE.en.md#example-walkthrough) first. For button locations, step-by-step instructions, and all three processing modes, see the [full user guide](docs/USER_GUIDE.en.md).

<a id="source"></a>
## Run from source

This section is for users who want to modify or debug the code. You do not need these commands if you are using the portable package.

### Environment

Development currently focuses on Windows with Python 3.12. Main dependencies include PyTorch, PyQt5, SAM3, and Transformers; see [requirements.txt](requirements.txt).

Set up PyTorch and SAM3 versions compatible with your hardware and confirm that the dependencies work together. Then run the following commands from the repository root:

```powershell
conda create -n epireasoner python=3.12 -y
conda activate epireasoner
python -m pip install -r requirements.txt
python -m pip check
python main.py
```

`requirements.txt` does not include model weights or the SAM3 source code. After setting up the environment, load the model and run segmentation on an example image to check that everything works. Other operating systems and Python versions have not been fully tested.

### Model files

For a source installation, model files can be placed as follows:

```text
model/
├── EpiVision/
│   ├── EpiVision.pt
│   └── bpe_simple_vocab_16e6.txt.gz
└── EpiBrain/
    ├── config.json
    └── ... other matching weights, tokenizer, and configuration files
```

Select and load the EpiVision checkpoint in **Model Setup**. If the BPE vocabulary file is missing, the application will prompt you to select it.

EpiBrain requires a complete language-model directory or an accessible Hugging Face repository ID. Using a repository ID may require internet access and model permissions. You do not need to load EpiBrain for segmentation or phenotype analysis.

### Build from source

The project includes [EpiReasoner.spec](EpiReasoner.spec) and [run_dist.py](run_dist.py) for packaging with PyInstaller on Windows. Before building, check `SAM3_REPO_ROOT` in the `.spec` file, set it to the local SAM3 source directory, and prepare the required dependencies and resources.

```powershell
python -m PyInstaller EpiReasoner.spec
```

After building, test application startup, model loading, segmentation, language switching, project saving/loading, and exports. Model weights must be included in the package or provided separately; generating the EXE alone does not include them automatically.

## Measurements and results

Keep the following rules in mind when using phenotype measurements:

- **Spatial resolution is measured in px/μm.** Divide pixel lengths by the scale and pixel areas by its square. The initial value of `1.0` is not a valid substitute for calibration.
- **Shape measurements and counts use different boundary rules.** By default, instances touching the image or ROI boundary are excluded from shape statistics, while instances whose centroids fall within the valid ROI can still contribute to counts and density. These rules can be changed in the review workspace.
- **Density uses the effective ROI area.** Excluding damaged regions also changes the area used as the denominator.
- **Mask cleanup must be applied.** Previewing cleanup does not change the masks used for measurements. Cleanup does not automatically smooth contours, fill holes, or remove entire small instances.
- **Run analysis again after edits.** Changes to masks, confidence thresholds, scale, or ROI require the related analysis evidence to be regenerated.
- **Instance IDs may have gaps.** IDs are specific to an image and class; filtering or deleting instances may leave gaps.

For formulas, counting rules, and interpretation limits, see [Metrics and exports](docs/METRICS_AND_EXPORTS.en.md) or open **Review > Measurement Definitions** in the application.

### Saving and exporting

| File or directory | Contents |
| --- | --- |
| `.epireasoner` | Editable project state, including images, predictions, manual corrections, ROI, and calibration |
| Excel / CSV | Measurement tables, summaries, and quality records; check the actual exported file format |
| PNG / complete results folder | Evidence images and related results from single-cell or population analysis |
| Validation JSON / Matches CSV | Reference evaluation settings, statistics, and instance matches |
| `fov_results/` | Large-FOV tile settings, predictions, and merged results |

Evidence images can currently be exported as **PNG**, but not SVG.

An `.epireasoner` project stores images, masks, and edit state, but it does not include model weights or the full gallery of generated evidence images. After reopening a project, run **Analyze** to regenerate them. Use **Export all results** if you want to keep the current results.

## Project structure

```text
EpiReasoner/
├── main.py                 # Source entry point
├── run_dist.py             # Packaged application entry point
├── EpiReasoner.spec        # PyInstaller configuration
├── requirements.txt        # Python dependencies
├── core/                   # Models, segmentation, review, and phenotype calculations
├── ui/                     # Desktop interface
├── utils/                  # Shared utilities
├── model/                  # External model files
└── docs/                   # User guides and metric documentation
```

### Main code modules

| Module | Purpose |
| --- | --- |
| `main.py`, `run_dist.py`, `EpiReasoner.spec` | Application startup and Windows packaging |
| `core/epivision_manager.py`, `core/epibrain_manager.py` | EpiVision and EpiBrain model management |
| `core/segmentation.py`, `core/fov_manager.py` | Single-image, batch, and large-FOV segmentation |
| `core/review_document.py`, `core/review_manager.py`, `core/project_store.py` | Mask editing, manual review, and project saving |
| `core/phenotype_calculator.py`, `core/evidence_analysis.py` | Phenotype measurements, geometry, and spatial analysis |
| `core/segmentation_validation.py` | Evaluation against reference annotations |
| `ui/` | Main window, image canvas, and feature panels |
| `utils/` | Shared utilities and interface styles |

## Troubleshooting

| Issue | What to check |
| --- | --- |
| Cannot upload an image for segmentation | Check that EpiVision has been loaded |
| Spatial analysis reports missing classes | Confirm that stomatal complexes, pavement cells, and apertures have all been segmented; merge Large FOV results first |
| Masks contain fragments or disconnected regions | Preview cleanup for small fragments; correct larger disconnected regions in the review workspace |
| Shape sample size differs from the count | Check the boundary inclusion rules (`include_shape` / `include_count`) |
| Instance IDs have gaps in the gallery | Confidence filtering, boundary rules, or manual exclusion may have removed instances |
| A CSV export is actually an Excel file | Some internal export methods use CSV in their names but write Excel files; check the extension and actual contents |
| Evidence gallery is missing after reopening a project | Click **Analyze** again or open the previously exported PNG images |
| Some filenames or fields remain in English in the Chinese interface | Language switching does not change file paths, class keys, model prompts, or data fields |
| GPU runs out of memory | Unload models that are not in use; try tiled processing for large images and avoid running multiple tasks at once |

For more help, see [troubleshooting in the user guide](docs/USER_GUIDE.en.md#troubleshooting).

See [illustration provenance and scope](docs/assets/README.md) for details about the images used in the documentation.
