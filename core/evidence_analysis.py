"""Fig. 3b/3c pipelines consuming segmentation masks, without model or Qt imports.

Snapshots store cropped masks. Full-frame masks are reconstructed one at a time
for the reference geometric algorithms, preserving their scan/rotation geometry.
"""
from dataclasses import dataclass, field
from pathlib import Path
import csv
import hashlib
import json
import re

import cv2
import numpy as np
from PIL import Image


CATEGORIES = ('stoma', 'pavement-cell', 'area')
CATEGORY_NAMES = {'stoma': 'Stomata', 'pavement-cell': 'Pavement Cells', 'area': 'Apertures'}
ALIASES = {'stomata': 'stoma', 'stomatal': 'stoma', 'pavement': 'pavement-cell',
           'pavement_cell': 'pavement-cell', 'aperture': 'area', 'pore': 'area'}
from core.phenotype_catalog import GEOMETRY_METRICS as METRICS, explain_geometry
from core.prediction_palette import prediction_rgb, CATEGORY_ALPHA
from core.mask_cleanup import result_audit



class AnalysisCancelled(Exception):
    pass


@dataclass
class CellSnapshot:
    category: str
    instance_id: int
    mask: np.ndarray
    offset: tuple
    shape: tuple
    confidence: float
    scale_factor: float
    cleanup: dict = field(default_factory=dict)
    include_shape: bool = True
    include_count: bool = True
    inclusion_reason: str = ''

    @property
    def area_px(self):
        return int(np.count_nonzero(self.mask))

    @property
    def area_um2(self):
        return self.area_px / self.scale_factor ** 2

    def full_mask(self):
        full = np.zeros(self.shape, np.uint8)
        x, y = self.offset
        h, w = self.mask.shape
        full[y:y+h, x:x+w] = self.mask
        return full

    def annotation(self):
        contours, _ = cv2.findContours(self.mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None
        shift = np.array(self.offset).reshape(1, 1, 2)
        parts = [c + shift for c in contours if len(c) >= 3]
        if not parts:
            return None
        points = max(parts, key=cv2.contourArea)
        moments = cv2.moments(points)
        if not moments['m00']:
            return None
        return {'category': self.category, 'instance_id': self.instance_id,
                'segmentation': points.reshape(-1, 2).tolist(),
                'contours': [p.reshape(-1, 2).tolist() for p in parts],
                'area_px': self.area_px}


@dataclass
class FrameSnapshot:
    name: str
    shape: tuple
    scale_factor: float
    confidence: float
    available_categories: frozenset
    cells: list
    source: str = ''
    image: object = None  # optional RGB snapshot; batch files are read one at a time
    analysis_context: object = None

    def signature(self):
        digest = hashlib.sha256()
        digest.update(repr((self.name, self.shape, self.scale_factor, self.confidence,
                            sorted(self.available_categories), self.source)).encode('utf-8'))
        for cell in self.cells:
            digest.update(repr((cell.category, cell.instance_id, cell.offset,
                                cell.mask.shape, cell.confidence, cell.cleanup,cell.include_shape,cell.include_count,cell.inclusion_reason)).encode('utf-8'))
            digest.update(cell.mask.tobytes())
        if self.analysis_context is not None:
            context=self.analysis_context
            digest.update(repr((context.shape_rule,context.count_rule,context.area_um2)).encode())
            if context.roi is not None:digest.update(context.roi.tobytes())
        return digest.hexdigest()


@dataclass
class Panel:
    frame: str
    category: str
    instance_id: int
    metric: str
    title: str
    path: Path
    insight: str = ''
    overlay_path: object = None
    target_label: str = ''
    context_path: object = None
    context_is_original: bool = False
    roi_bounds: tuple = ()  # full-image pixel coordinates, exclusive right/bottom
    target_contours: list = field(default_factory=list)
    prediction_path: object = None


@dataclass
class AnalysisResult:
    kind: str
    root: Path
    signatures: tuple
    panels: list = field(default_factory=list)
    summaries: list = field(default_factory=list)
    warnings: list = field(default_factory=list)


def _numpy(value):
    if hasattr(value, 'detach'):
        value = value.detach().cpu().numpy()
    return np.asarray(value)


def frame_from_results(name, shape, results, scale_factor=1.0, confidence=0.5, source=''):
    scale_factor = float(scale_factor)
    if not np.isfinite(scale_factor) or scale_factor <= 0:
        raise ValueError('Calibration must be a positive finite value (px/um).')
    if not 0 <= confidence <= 1:
        raise ValueError('Confidence must be between 0 and 1.')
    shape = tuple(int(x) for x in shape[:2])
    if len(shape) != 2 or min(shape) <= 0:
        raise ValueError('Invalid image dimensions.')
    cells, available = [], set()
    analysis_context=None
    for raw_category, data in results.items():
        category = ALIASES.get(raw_category, raw_category)
        if category not in CATEGORIES or data is None:
            continue
        available.add(category)
        masks = data.get('masks', [])
        from core.analysis_policy import context_of,eligible
        context=context_of(masks)
        if context is not None:
            analysis_context=context;scale_factor=context.scale_factor
        cleanup = data.get('cleanup_audit', result_audit(data))
        scores = data.get('confidences', data.get('scores', None))
        for idx, raw in enumerate(masks):
            score = float(_numpy(scores[idx]).item()) if scores is not None and idx < len(scores) else 1.0
            if not np.isfinite(score) or score < confidence:
                continue
            mask = _numpy(raw)
            while mask.ndim > 2 and mask.shape[0] == 1:
                mask = mask[0]
            if mask.shape != shape:
                raise ValueError(f'{name}: {CATEGORY_NAMES[category]} mask dimensions {mask.shape} do not match image dimensions {shape}.')
            cutoff = 127 if np.issubdtype(mask.dtype, np.integer) and mask.max(initial=0) > 1 else 0.5
            binary = np.isfinite(mask) & (mask > cutoff)
            if not binary.any():
                continue
            x, y, w, h = cv2.boundingRect(binary.astype(np.uint8))
            crop = binary[y:y+h, x:x+w].astype(np.uint8)
            crop.setflags(write=False)
            note = dict(cleanup[idx]) if idx < len(cleanup) else {}
            shape_ok,count_ok,reason=eligible(binary,context,idx+1)
            cells.append(CellSnapshot(category, idx+1, crop, (x, y), shape, score, scale_factor, note,shape_ok,count_ok,reason))
    frame=FrameSnapshot(str(name), shape, scale_factor, confidence, frozenset(available), cells, str(source))
    frame.analysis_context=analysis_context
    return frame


def missing_categories(frame, kind):
    if kind == 'geometry':
        return [] if frame.available_categories else list(CATEGORIES)
    return [c for c in CATEGORIES if c not in frame.available_categories]


def _single_result(parent):
    masks = getattr(parent, 'instance_masks', [])
    category = ALIASES.get(getattr(parent, 'current_prompt', '').lower().strip(),
                           getattr(parent, 'current_prompt', '').lower().strip())
    if category in CATEGORIES and len(masks):
        manager = getattr(parent, 'cleanup_manager', None)
        return {category: {'masks': masks, 'confidences': getattr(parent, 'instance_confidences', []),
                           'cleanup_audit': manager.session.active_audit() if manager else []}}
    return {}


def _stored_batch_result(parent, path):
    results = {}
    for row in getattr(parent, 'batch_results', []):
        if row.get('image_path') != path:
            continue
        prompt = row.get('prompt', '').lower().strip()
        category = ALIASES.get(prompt, prompt)
        if category in CATEGORIES and 'masks' in row:
            results[category] = row
        for key, prefix in [('stoma', 'stomata'), ('pavement-cell', 'pavement'), ('area', 'aperture')]:
            if len(row.get(prefix + '_masks', [])):
                results[key] = {'masks': row[prefix + '_masks'],
                                'confidences': row.get(prefix + '_confidences', []),
                                'cleanup_audit': result_audit(row,prefix+'_masks','_mask_cleanup_'+prefix)}
    return results


def collect_frames(parent, scope, confidence=0.5):
    """Read the selected dataset only. Never infer a class from an unknown prompt."""
    if scope=='current' and getattr(parent,'_review_display_kind','')=='fov':scope='fov'
    manager = parent.segmentation_manager
    scale = parent.scale_factor
    paths = getattr(parent, 'image_paths', [])
    index = getattr(parent, 'current_image_index', 0)
    if scope == 'fov':
        fov = parent.fov_manager
        original = getattr(fov, 'original_array', None)
        if original is None:
            raise ValueError('No merged FOV results. Segment and merge the tiles first.')
        results = getattr(fov, 'merged_multi_results', {}) or {}
        if not results:
            results = getattr(manager, 'fov_merged_results', None) or getattr(parent, 'fov_merged_results', None) or {}
        if not results and getattr(fov, 'merged_single_result', None) is not None:
            prompt = getattr(fov, 'merged_single_prompt', '').lower().strip()
            category = ALIASES.get(prompt, prompt)
            if category in CATEGORIES:
                results = {category: fov.merged_single_result}
        if not results:
            raise ValueError('No merged FOV categories. Complete the merge first.')
        original_path = getattr(fov, 'original_source_path', '')
        name = Path(original_path).name if original_path else (Path(paths[0]).name if paths else 'Large FOV')
        frame = frame_from_results(name, original.shape, results, scale, confidence, original_path or 'fov')
        frame.image = np.array(original, copy=True)
        return [frame]
    if scope == 'batch':
        if not getattr(parent, 'batch_mode', False) or not paths:
            raise ValueError('Load a folder in Batch mode and complete segmentation first.')
        indices = range(len(paths))
    elif scope == 'current':
        if getattr(parent, 'current_image_array', None) is None:
            raise ValueError('Load an image and complete segmentation first.')
        indices = [index]
    else:
        raise ValueError('Unknown analysis source.')
    frames = []
    for image_index in indices:
        path = paths[image_index] if image_index < len(paths) else ''
        results = {}
        if getattr(parent, 'batch_mode', False):
            batch = getattr(manager, 'batch_multi_results', None) or []
            if image_index < len(batch) and batch[image_index]:
                results.update(batch[image_index])
            # Single-prompt results may supplement a category missing from a multi-run.
            for key, value in _stored_batch_result(parent, path).items():
                results.setdefault(key, value)
        else:
            for key, attr, prefix in [('stoma', 'stomata_results', 'stomata'),
                                      ('pavement-cell', 'pavement_cell_results', 'pavement'),
                                      ('area', 'aperture_results', 'aperture')]:
                stored = getattr(manager, attr, None)
                if stored is not None:
                    results[key] = stored
                elif len(getattr(parent, prefix + '_masks', [])):
                    results[key] = {'masks': getattr(parent, prefix + '_masks'),
                                    'confidences': getattr(parent, prefix + '_confidences', [])}
        if image_index == index:
            # Current manual re-segmentation takes precedence over that category's cache.
            results.update(_single_result(parent))
        if image_index == index and getattr(parent, 'current_image_array', None) is not None:
            shape = parent.current_image_array.shape[:2]
        else:
            shape = None
            for data in results.values():
                if data and len(data.get('masks', [])):
                    shape = _numpy(data['masks'][0]).shape[-2:]
                    break
            if shape is None:
                with Image.open(path) as image:
                    shape = (image.height, image.width)
        frame = frame_from_results(Path(path).name if path else 'Current image', shape,
                                   results, scale, confidence, path)
        if image_index == index and getattr(parent, 'current_image_array', None) is not None:
            frame.image = np.array(parent.current_image_array, copy=True)
        else:
            review=getattr(parent,'review_manager',None)
            stored=review.frames.get(review.key_for(path)) if review is not None else None
            if stored is not None:frame.image=stored.image
        frames.append(frame)
    return frames


def write_csv(path, rows):
    rows = list(rows)
    columns = list(dict.fromkeys(key for row in rows for key in row))
    with Path(path).open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns or ['status'])
        writer.writeheader()
        writer.writerows(rows)


def _save_png(path, image):
    ok, encoded = cv2.imencode('.png', image)
    if not ok:
        raise IOError(f'PNG encoding failed: {path}')
    encoded.tofile(str(path))


def _original_bgr(frame):
    if frame.image is not None:
        rgb = np.asarray(frame.image)
    elif frame.source and Path(frame.source).is_file():
        with Image.open(frame.source) as image:
            rgb = np.asarray(image.convert('RGB'))
    else:
        return None
    if rgb.shape[:2] != frame.shape or rgb.ndim != 3 or rgb.shape[2] != 3:
        raise ValueError(f'{frame.name}: original image dimensions do not match the segmentation.')
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def _geometry(frame, folder, result, check, progress):
    from core.evidence_explainer import VisualExplainer
    from core.evidence_renderer import ComprehensiveRenderer
    explainer = VisualExplainer(frame.scale_factor)
    from core.evidence_explainer import HAS_SHAPELY, HAS_NETWORKX
    if not HAS_SHAPELY or not HAS_NETWORKX:
        raise ValueError('Complete geometry analysis requires Shapely and NetworkX. Install the project dependencies and retry.')
    explainer.check_cancel = check
    original = _original_bgr(frame)
    rows = []
    from core.phenotype_calculator import PhenotypeCalculator
    from core.analysis_policy import AnalysisMasks
    from core.measurement_registry import MEASUREMENT_VERSION
    canonical={}
    for category in CATEGORIES:
        cells=[c for c in frame.cells if c.category==category]
        if not cells:continue
        calculator=PhenotypeCalculator(frame.scale_factor)
        def check_calculation():check();return False
        calculator.check_cancel=check_calculation
        masks=[np.broadcast_to(np.uint8(0),frame.shape) for _ in range(max(c.instance_id for c in cells))]
        scores=[0.]*len(masks)
        for cell in cells:masks[cell.instance_id-1]=cell.full_mask();scores[cell.instance_id-1]=cell.confidence
        context=None
        if frame.analysis_context is not None:
            from dataclasses import replace
            context=replace(frame.analysis_context,states={str(c.instance_id):'excluded' for c in cells if c.inclusion_reason=='excluded'})
        values=calculator.calculate_basic_properties(AnalysisMasks(masks,context),confidences=scores)
        for _,value in values.iterrows():canonical[(category,int(value['instance_id']))]=value.to_dict()
    for cell in frame.cells:
        if not cell.include_shape:continue
        check()
        mask = cell.full_mask()
        x, y = cell.offset
        h, w = cell.mask.shape
        x0, y0 = max(0, x-40), max(0, y-40)
        # Same ROI bounds as fig3b_vector.extract_roi_with_padding (inclusive max + 40).
        x1, y1 = min(frame.shape[1], x+w-1+40), min(frame.shape[0], y+h-1+40)
        roi_mask = mask[y0:y1, x0:x1]
        base = np.full((*roi_mask.shape, 3), 255, np.uint8)
        base[roi_mask == 1] = (245, 240, 235)
        contours, _ = cv2.findContours(roi_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(base, contours, -1, (60, 60, 60),
                         max(1, int(max(roi_mask.shape)*0.0025)), cv2.LINE_AA)
        target = folder / f'Instance_{cell.instance_id:03d}_{cell.category}'
        target.mkdir()
        row = {'image': frame.name, 'category': cell.category, 'instance_id': cell.instance_id,
               'confidence': cell.confidence, 'area_px': cell.area_px, 'area_um2': cell.area_um2}
        quantitative=canonical.get((cell.category,cell.instance_id),{})
        row.update({key:value for key,value in quantitative.items() if key!='instance_id'})
        row['measurement_version']=MEASUREMENT_VERSION
        if cell.cleanup:
            row.update({'cleanup_status':cell.cleanup['status'], 'cleanup_removed_pixels':cell.cleanup['removed_pixels']})
        for metric, title, method_name in METRICS:
            check()
            progress(f'{frame.name} · {CATEGORY_NAMES[cell.category]} #{cell.instance_id} · {title}')
            data = explain_geometry(explainer, metric, mask)
            if data is None:
                result.warnings.append(f'{frame.name}/{cell.category}/{cell.instance_id}/{title}: The shape does not meet the calculation requirements.')
                continue
            canvas = np.full((500, 500, 3), 255, np.uint8) if data['type'] == 'fingerprint_heatmap' else base.copy()
            rendered = ComprehensiveRenderer.render(canvas, data, (x0, y0), mask.shape)
            path = target / (metric + '.png')
            _save_png(path, rendered)
            overlay_path = None
            if original is not None and data['type'] != 'fingerprint_heatmap':
                overlay_path = target / (metric + '_image_overlay.png')
                overlay = original[y0:y1, x0:x1].copy()
                overlay[roi_mask == 1] = (overlay[roi_mask == 1]*.8 + np.array([245, 240, 235])*.2).astype(np.uint8)
                overlay = ComprehensiveRenderer.render(overlay, data, (x0, y0), mask.shape)
                _save_png(overlay_path, overlay)
            insight = data.get('insight', '')
            if quantitative:
                insight += '\n\nCanonical measurements ('+MEASUREMENT_VERSION+'):\n'+'\n'.join(f'{key}: {value:.6g}' for key,value in quantitative.items() if key!='instance_id' and isinstance(value,(float,int,np.number)) and np.isfinite(value))
                insight += '\nIllustration geometry uses the reference renderer; numeric values above use the shared measurement kernel. See measurement_definitions.json for sampling details.'
            if cell.cleanup:
                insight += '\n\nMask cleanup: ' + cell.cleanup['status'] + '. ' + cell.cleanup['reason']
            scalars = {k: float(v) for k, v in data.items()
                       if k not in ('type',) and np.isscalar(v) and not isinstance(v, (str, bytes))}
            if scalars:
                insight += '\n\n' + '\n'.join(f'{k}: {v:.6g}' for k, v in scalars.items())
                row.update({metric + '_' + k: v for k, v in scalars.items()})
            if insight:
                (target / (metric + '_insight.txt')).write_text(insight, encoding='utf-8')
            singular = {'stoma': 'Stoma', 'pavement-cell': 'Pavement cell', 'area': 'Aperture'}[cell.category]
            result.panels.append(Panel(frame.name, cell.category, cell.instance_id, metric, title,
                                       path, insight, overlay_path, f'{singular} #{cell.instance_id}',
                                       roi_bounds=(x0, y0, x1, y1), target_contours=_locator_contours([cell])))
        rows.append(row)
        del mask
    write_csv(folder / 'measurements.csv', rows)
    return {'image': frame.name, 'instances': len(rows),
            'scale_factor_px_per_um': frame.scale_factor,
            'confidence_threshold': frame.confidence}


def _spatial(frame, folder, result, check, progress):
    from core.spatial_evidence import SpatialEvidenceRenderer
    annotations = [c.annotation() for c in frame.cells if c.include_count]
    renderer = SpatialEvidenceRenderer(frame.shape, {'objects': [a for a in annotations if a]}, folder, check)
    for title, method in [('One-cell spacing rule', renderer.generate_stomatal_voronoi),
                           ('Tricellular junctions', renderer.generate_tricellular_junctions),
                           ('Stoma-aperture matching', renderer.generate_aperture_stoma_overlay)]:
        check()
        progress(frame.name + ' · ' + title)
        method()
    original = _original_bgr(frame)
    overlay_folder = folder / 'image_overlays'
    if original is not None:
        overlay_renderer = SpatialEvidenceRenderer(frame.shape, {'objects': [a for a in annotations if a]},
                                                    overlay_folder, check, background_image=original)
        for method in (overlay_renderer.generate_stomatal_voronoi,
                       overlay_renderer.generate_tricellular_junctions,
                       overlay_renderer.generate_aperture_stoma_overlay):
            check()
            method()
    for path in sorted(folder.glob('*.png')):
        if path.name.startswith('01_'):
            metric, title, instance = 'spacing', 'Stomatal one-cell spacing rule', 0
        elif path.name.startswith('02_'):
            metric, title, instance = 'junctions', 'Pavement cell tricellular junctions', 0
        else:
            metric, title = 'aperture_overlay', 'Stoma-aperture matching'
            original_index = int(path.stem.rsplit('_', 1)[-1])
            instance = renderer.stomata[original_index]['instance_id']
        target_label = 'Entire image - field maps'
        insight = ('Whole-image map. Target IDs below this entry identify matched local stoma-aperture crops.')
        if metric == 'aperture_overlay':
            match = next(m for m in renderer.matches if m['stoma_id'] == instance)
            target_label = f"Stoma #{instance} / Aperture #{match['aperture_id']}"
            insight = (f"Local crop of {target_label}. These numbers are segmentation IDs within each class.\n"
                       'Matching rule: the aperture centroid lies inside the stomatal contour.\n'
                       f"Stoma area: {match['stoma_area_px']/frame.scale_factor**2:.2f} um^2\n"
                       f"Aperture area: {match['aperture_area_px']/frame.scale_factor**2:.2f} um^2\n"
                       f"Aperture / stoma area ratio: {match['aperture_ratio']:.4f}")
        elif metric == 'spacing':
            insight += ('\nRed solid: zero intervening pavement cells.\n'
                        'Orange solid: one intervening pavement cell.\n'
                        'Blue dashed: two or more intervening pavement cells.\n'
                        'Missing paths or filtered candidate edges are not drawn.')
        else:
            insight += '\nPurple markers indicate detected tricellular junctions.'
        overlay_path = overlay_folder / path.name if original is not None else None
        bounds = (0, 0, frame.shape[1], frame.shape[0])
        selected = frame.cells
        if metric == 'aperture_overlay':
            selected = [c for category, instance_id in [('stoma', instance), ('area', match['aperture_id'])]
                        for c in frame.cells if c.category == category and c.instance_id == instance_id]
            stoma = renderer.stomata[original_index]
            x, y, w, h = cv2.boundingRect(stoma['points'])
            padding = int(50 * renderer.scale_factor)
            bounds = (max(0, x-padding), max(0, y-padding),
                      min(frame.shape[1], x+w+padding), min(frame.shape[0], y+h+padding))
        result.panels.append(Panel(frame.name, 'global', instance, metric, title, path, insight,
                                   overlay_path=overlay_path, target_label=target_label,
                                   roi_bounds=bounds, target_contours=_locator_contours(selected)))
    for pair in renderer.spacing_pairs:
        pair['distance_um'] = pair['distance_px'] / frame.scale_factor
    write_csv(folder / 'spacing_pairs.csv', renderer.spacing_pairs)
    write_csv(folder / 'tricellular_junctions.csv', renderer.junctions)
    write_csv(folder / 'aperture_matches.csv', renderer.matches)
    summary = {'image': frame.name, **renderer.summary, 'scale_factor_px_per_um': frame.scale_factor,
               'confidence_threshold': frame.confidence}
    if frame.analysis_context is not None:
        from core.measurement_registry import MEASUREMENT_VERSION
        area=frame.analysis_context.area_um2
        summary.update(effective_area_um2=area,measurement_version=MEASUREMENT_VERSION,
            stomatal_density_per_mm2=sum(c.category=='stoma' and c.include_count for c in frame.cells)*1e6/area if area else None)
    for category in CATEGORIES:
        summary[category + '_count'] = sum(c.category == category and c.include_count for c in frame.cells)
    if not renderer.stomata:
        result.warnings.append(frame.name + ': No stomata detected; spacing and aperture views were skipped.')
    if not renderer.pavement_cells:
        result.warnings.append(frame.name + ': No pavement cells detected; the junction view was skipped.')
    if not renderer.matches:
        result.warnings.append(frame.name + ': No aperture centroid was found inside a stoma.')
    return summary


def _locator_contours(cells):
    outlines = []
    for cell in cells:
        annotation = cell.annotation()
        if annotation:
            outlines.extend({'category': cell.category, 'instance_id': cell.instance_id, 'points': points}
                            for points in annotation['contours'])
    return outlines


def _save_context(frame, folder, panels, check):
    """Cache a reference image once per frame; leave evidence PNGs untouched."""
    original = _original_bgr(frame)
    is_original = original is not None
    if original is None:
        original = np.full((*frame.shape, 3), 245, np.uint8)
        colors = {'stoma': (170, 130, 80), 'pavement-cell': (120, 160, 120), 'area': (100, 100, 200)}
        for cell in frame.cells:
            check()
            x, y = cell.offset
            h, w = cell.mask.shape
            original[y:y+h, x:x+w][cell.mask > 0] = colors[cell.category]
    path = folder / 'context' / 'reference.png'
    path.parent.mkdir()
    _save_png(path, original)
    prediction_path = None
    if any(p.category == 'global' and p.instance_id == 0 for p in panels):
        # Blend cropped binary predictions directly, retaining disconnected
        # components and holes rather than re-filling approximated polygons.
        prediction = original.copy()
        for category in ('pavement-cell', 'stoma', 'area'):
            for cell in frame.cells:
                check()
                if cell.category != category:
                    continue
                bgr = np.array(prediction_rgb(category, cell.instance_id)[::-1])
                alpha = CATEGORY_ALPHA[category]
                x, y = cell.offset
                h, w = cell.mask.shape
                roi = prediction[y:y+h, x:x+w]
                selected = cell.mask > 0
                # Blend every class against the original so overlapping pavement
                # colors cannot change the fixed stoma/aperture class colors.
                source = original[y:y+h, x:x+w]
                roi[selected] = (source[selected]*(1-alpha) + bgr*alpha).astype(np.uint8)
        prediction_path = path.parent / 'prediction_overlay.png'
        _save_png(prediction_path, prediction)
    for panel in panels:
        panel.context_path = path
        panel.context_is_original = is_original
        if panel.category == 'global' and panel.instance_id == 0:
            panel.prediction_path = prediction_path


def analyze_frames(frames, kind, output_dir, progress=None, cancelled=None):
    if kind not in ('geometry', 'spatial'):
        raise ValueError('Unknown analysis type.')
    frames = list(frames)
    if not frames:
        raise ValueError('No images available for analysis.')
    for frame in frames:
        missing = missing_categories(frame, kind)
        if missing:
            raise ValueError(f'{frame.name}: Complete segmentation manually first: ' + ', '.join(CATEGORY_NAMES[c] for c in missing))
    if kind == 'geometry' and not any(c.include_shape for f in frames for c in f.cells):
        raise ValueError('No shape-eligible instances at the current confidence and boundary rules. Review the ROI or boundary policy.')
    def check():
        if cancelled and cancelled():
            raise AnalysisCancelled('Analysis cancelled.')
    check()
    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    result = AnalysisResult(kind, root, tuple(f.signature() for f in frames))
    notify = progress or (lambda text: None)
    for index, frame in enumerate(frames):
        check()
        slug = re.sub(r'[^\w.-]+', '_', Path(frame.name).stem).strip(' .') or 'image'
        folder = root / f'{index+1:04d}_{slug}'
        folder.mkdir()
        if frame.analysis_context is not None:
            from core.measurement_registry import MEASUREMENT_VERSION
            context=frame.analysis_context
            policy={'measurement_version':MEASUREMENT_VERSION,'shape_rule':context.shape_rule,'count_rule':context.count_rule,
                    'effective_area_um2':context.area_um2,'scale_factor_px_per_um':context.scale_factor}
            (folder/'analysis_policy.json').write_text(json.dumps(policy,indent=2),encoding='utf-8')
            if context.roi is not None:_save_png(folder/'effective_region.png',context.roi.astype(np.uint8)*255)
            write_csv(folder/'instance_inclusion.csv',[{'category':c.category,'instance_id':c.instance_id,'include_shape':c.include_shape,
                'include_count':c.include_count,'reason':c.inclusion_reason} for c in frame.cells])
            if kind=='spatial' and context.roi is not None:result.warnings.append(frame.name+': Spatial relationships use count-eligible instances; boundary neighborhoods may be incomplete. Interpret ROI-edge connections cautiously.')
        start = len(result.panels)
        summary = (_geometry if kind == 'geometry' else _spatial)(frame, folder, result, check, notify)
        check()
        _save_context(frame, folder, result.panels[start:], check)
        audit = [dict(cell.cleanup, image=frame.name, category=cell.category,
                      instance_id=cell.instance_id) for cell in frame.cells if cell.cleanup]
        if audit:
            write_csv(folder / 'mask_cleanup_audit.csv', audit)
            review = sum(row['status'] in ('review','empty') for row in audit)
            if review:
                result.warnings.append(f'{frame.name}: {review} masks need manual review; they were retained in the analysis.')
        result.summaries.append(summary)
    check()
    write_csv(root / 'analysis_summary.csv', result.summaries)
    from core.measurement_registry import metric_definitions,MEASUREMENT_VERSION
    (root/'measurement_definitions.json').write_text(json.dumps(metric_definitions(),indent=2,ensure_ascii=False),encoding='utf-8')
    manifest = {'kind': kind, 'signatures': result.signatures,
                'summaries': result.summaries, 'warnings': result.warnings,
                'panels': [{**vars(p), 'path': p.path.relative_to(root).as_posix(),
                            'context_path': p.context_path.relative_to(root).as_posix() if p.context_path else None,
                            'prediction_path': p.prediction_path.relative_to(root).as_posix() if p.prediction_path else None,
                            'overlay_path': p.overlay_path.relative_to(root).as_posix() if p.overlay_path else None}
                           for p in result.panels]}
    (root / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    return result
