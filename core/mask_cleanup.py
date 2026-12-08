"""Conservative, reversible instance cleanup. No Qt or model dependencies."""
from dataclasses import dataclass, field, asdict
import cv2
import numpy as np

ALIASES = {'stomata':'stoma', 'pavement':'pavement-cell', 'pavement_cell':'pavement-cell',
           'aperture':'area', 'pore':'area'}
CATEGORY_ATTRS = {'stoma':'stomata_results', 'pavement-cell':'pavement_cell_results', 'area':'aperture_results'}
PREFIXES = {'stoma':'stomata', 'pavement-cell':'pavement', 'area':'aperture'}


@dataclass(frozen=True)
class CleanupPolicy:
    dominant_fraction: float = .95
    fragment_fraction: float = .01

    def __post_init__(self):
        if not .95 <= self.dominant_fraction <= 1 or not 0 < self.fragment_fraction <= .05:
            raise ValueError('Main component must be 95–100%; fragment limit must be >0–5%.')


def default_policies():
    return {'pavement-cell': CleanupPolicy(), 'stoma': CleanupPolicy(.99, .005),
            'area': CleanupPolicy(.99, .005)}


def binary_mask(mask):
    if hasattr(mask, 'detach'):
        mask = mask.detach().cpu().numpy()
    mask = np.asarray(mask)
    while mask.ndim > 2 and mask.shape[0] == 1:
        mask = mask[0]
    if mask.ndim != 2:
        raise ValueError('Cleanup requires a two-dimensional instance mask.')
    cutoff = 127 if np.issubdtype(mask.dtype, np.integer) and mask.max(initial=0) > 1 else .5
    return (np.isfinite(mask) & (mask > cutoff)).astype(np.uint8)


def clean_mask(mask, policy):
    binary = binary_mask(mask)
    x,y,w,h = cv2.boundingRect(binary)
    if not w or not h:
        return binary, {'status':'empty', 'components':0, 'original_pixels':0,
                        'removed_pixels':0, 'main_fraction':0.,
                        'reason':'Empty mask retained; no instance IDs were removed.'}
    count, labels, stats, _ = cv2.connectedComponentsWithStats(binary[y:y+h,x:x+w], connectivity=8)
    areas = stats[1:, cv2.CC_STAT_AREA]
    total = int(areas.sum())
    audit = {'status':'unchanged', 'components':count-1, 'original_pixels':total,
             'removed_pixels':0, 'main_fraction':1. if total else 0., 'reason':''}
    if not total:
        audit.update(status='empty', reason='Empty mask retained; no instance IDs were removed.')
    elif count > 2:
        largest = int(np.argmax(areas))
        main = int(areas[largest])
        audit['main_fraction'] = main / total
        secondary = np.delete(areas, largest)
        # Never partially clean an ambiguous fragmented cell or change its topology.
        if main / total >= policy.dominant_fraction and np.all(secondary < main * policy.fragment_fraction):
            binary = np.zeros_like(binary)
            binary[y:y+h,x:x+w] = (labels == largest+1)
            audit.update(status='cleaned', removed_pixels=total-main,
                         reason='Only disconnected small fragments removed; main component unchanged.')
        else:
            audit.update(status='review', reason='Multiple substantial regions: retained for manual review.')
    return binary, audit


def mask_identity(masks):
    return tuple(id(mask) for mask in masks)


def valid_backup(data, masks_key='masks', metadata_key='_mask_cleanup'):
    backup = data.get(metadata_key)
    if backup and mask_identity(data.get(masks_key, [])) == mask_identity(backup['applied']):
        return backup
    return None


def result_audit(data, masks_key='masks', metadata_key='_mask_cleanup'):
    backup = valid_backup(data,masks_key,metadata_key)
    return backup['audit'] if backup else []


@dataclass
class Binding:
    data: dict
    image: str
    category: str
    masks_key: str = 'masks'
    boxes_key: str = 'boxes'
    metadata_key: str = '_mask_cleanup'


@dataclass
class CleanupPlan:
    entries: list = field(default_factory=list)
    rows: list = field(default_factory=list)
    samples: list = field(default_factory=list)
    restore: bool = False
    scope: str = ''
    binding_keys: frozenset = field(default_factory=frozenset)


def build_plan(bindings, policies=None, restore=False, cancelled=lambda:False, progress=lambda *_:None):
    policies = policies or default_policies()
    plan = CleanupPlan(restore=restore)
    plan.binding_keys = frozenset((id(b.data),b.masks_key,b.image,b.category) for b in bindings)
    registry = {}
    for binding in bindings:
        backup = valid_backup(binding.data, binding.masks_key, binding.metadata_key)
        if backup:
            registry[(binding.image, binding.category, mask_identity(backup['applied']))] = backup
    processed = {}
    reports = {}
    for index, binding in enumerate(bindings):
        if cancelled():
            raise InterruptedError('Cleanup cancelled; no masks changed.')
        data = binding.data
        current = data.get(binding.masks_key, [])
        identity = mask_identity(current)
        prior = registry.get((binding.image, binding.category, identity))
        if restore and prior is None:
            continue
        raw = prior['raw'] if prior else current
        raw_boxes = prior['boxes'] if prior else data.get(binding.boxes_key, [])
        cache_key = (binding.image, binding.category, mask_identity(raw))
        if cache_key not in processed:
            masks, boxes, audits = [], [], []
            policy = policies.get(binding.category, CleanupPolicy(.99, .005))
            for instance, mask in enumerate(raw):
                if cancelled():
                    raise InterruptedError('Cleanup cancelled; no masks changed.')
                clean, audit = clean_mask(mask, policy)
                row = dict(audit, image=binding.image, category=binding.category, instance_id=instance+1,
                           **asdict(policy))
                # Unchanged predictions retain their exact original arrays and boundaries.
                masks.append(clean if audit['status']=='cleaned' else mask)
                x,y,w,h = cv2.boundingRect(clean)
                boxes.append([x,y,x+w,y+h])
                audits.append(row)
            processed[cache_key] = (masks, boxes, audits)
        masks, boxes, audits = processed[cache_key]
        # A dataset can expose the same instances through several legacy aliases.
        # Show one row per image/class/ID, giving the active view precedence.
        for raw_mask, cleaned_mask, audit in zip(raw,masks,audits):
            reports[(binding.image,binding.category,audit['instance_id'])] = (audit,(raw_mask,cleaned_mask))
        new_masks, new_boxes = (raw, raw_boxes) if restore else (masks, boxes)
        backup = None if restore else {'raw':raw, 'boxes':raw_boxes, 'applied':masks, 'audit':audits,
                                      'policy':asdict(policies.get(binding.category, CleanupPolicy(.99,.005)))}
        plan.entries.append((binding, identity, current, new_masks, new_boxes, backup))
        progress(int((index+1)*100/max(1,len(bindings))), binding.image)
    plan.rows = [value[0] for value in reports.values()]
    plan.samples = [value[1] for value in reports.values()]
    return plan


class CleanupSession:
    def __init__(self, parent):
        self.parent = parent

    def bindings(self, scope):
        p = self.parent
        m = p.segmentation_manager
        bindings, seen = [], set()
        def add(data, image, category, masks='masks', boxes='boxes', meta='_mask_cleanup'):
            if not isinstance(data, dict) or masks not in data:
                return
            key = (id(data),masks)
            if key not in seen:
                seen.add(key)
                bindings.append(Binding(data,str(image),ALIASES.get(category,category),masks,boxes,meta))
        def grouped(results, image):
            for key,data in (results or {}).items():
                category = ALIASES.get(key,key)
                if category in CATEGORY_ATTRS: add(data,image,category)
        paths = getattr(p,'image_paths',[])
        index = getattr(p,'current_image_index',0)
        image = paths[index] if index<len(paths) else 'Current image'
        displayed_fov=(getattr(p,'_review_display_kind','')=='fov' and
            getattr(p,'current_image_array',None) is getattr(getattr(p,'fov_manager',None),'original_array',None))
        if displayed_fov and scope=='current':scope='fov'
        active = False
        if scope == 'fov':
            fov = p.fov_manager
            if getattr(fov,'original_array',None) is None:
                raise ValueError('Segment and merge the large FOV first.')
            image = getattr(fov,'original_source_path','') or 'Merged FOV'
            grouped(getattr(m,'fov_merged_results',None),image)
            grouped(getattr(p,'fov_merged_results',None),image)
            grouped(getattr(fov,'merged_multi_results',None),image)
            single = getattr(fov,'merged_single_result',None)
            if single is not None:
                add(single,image,getattr(fov,'merged_single_prompt',getattr(p,'current_prompt','')))
            if not bindings:
                raise ValueError('No merged FOV masks. Segment and merge the tiles first.')
            active = getattr(p,'current_image_array',None) is fov.original_array
        elif scope in ('batch','current'):
            if scope=='batch' and (not getattr(p,'batch_mode',False) or not paths):
                raise ValueError('Load and segment a batch folder first.')
            if scope=='current' and getattr(p,'current_image_array',None) is None:
                raise ValueError('Load and segment an image first.')
            selected = set(paths if scope=='batch' else [image])
            for row in getattr(p,'batch_results',[]):
                if row.get('image_path') in selected:
                    name=row['image_path']
                    add(row,name,row.get('prompt',''))
                    for category,prefix in PREFIXES.items():
                        add(row,name,category,prefix+'_masks',prefix+'_boxes','_mask_cleanup_'+prefix)
            for i, result in enumerate(getattr(m,'batch_multi_results',None) or []):
                if getattr(p,'batch_mode',False) and i<len(paths) and paths[i] in selected:
                    grouped(result, paths[i])
            if not displayed_fov:
                for category,attr in CATEGORY_ATTRS.items():
                    add(getattr(m,attr,None),image,category)
            active = not displayed_fov
        else:
            raise ValueError('Unknown cleanup source.')
        if active:
            if scope!='fov':
                for category,prefix in PREFIXES.items():
                    if len(getattr(p,prefix+'_masks',[])):
                        add(vars(p),image,category,prefix+'_masks',prefix+'_boxes','_mask_cleanup_'+prefix)
            if len(getattr(p,'instance_masks',[])):
                add(vars(p),image,getattr(p,'current_prompt',''),'instance_masks','instance_boxes','_mask_cleanup_instance')
        if not any(len(b.data[b.masks_key]) for b in bindings):
            raise ValueError('No instance masks in the selected source. Complete segmentation first.')
        return bindings

    def prepare(self, scope, policies=None, restore=False):
        plan = build_plan(self.bindings(scope),policies,restore)
        plan.scope = scope
        return plan

    def commit(self, plan):
        # Validate the complete transaction before touching any dataset.
        if plan.scope:
            keys = frozenset((id(b.data),b.masks_key,b.image,b.category) for b in self.bindings(plan.scope))
            if keys != plan.binding_keys:
                raise ValueError('The selected image or result dataset changed. Generate a new preview first.')
        for b, identity, old, masks, boxes, backup in plan.entries:
            if mask_identity(b.data.get(b.masks_key,[])) != identity:
                raise ValueError('Segmentation changed after preview. Generate a new preview first.')
        for b, identity, old, masks, boxes, backup in plan.entries:
            context=getattr(old,'context',None)
            if context is not None:
                from core.analysis_policy import AnalysisMasks
                masks=AnalysisMasks(masks,context)
            b.data[b.masks_key] = masks
            b.data[b.boxes_key] = boxes
            if backup is None:
                b.data.pop(b.metadata_key,None)
            else:
                b.data[b.metadata_key] = backup

    def active_audit(self):
        p=self.parent
        current=getattr(p,'instance_masks',[])
        identity=mask_identity(current)
        own=valid_backup(vars(p),'instance_masks','_mask_cleanup_instance')
        if own: return own['audit']
        # Navigation can rebind the active list without copying its cleanup metadata.
        for scope in ('current','fov'):
            try:
                bindings=self.bindings(scope)
            except (ValueError,AttributeError):
                continue
            for binding in bindings:
                if mask_identity(binding.data.get(binding.masks_key,[]))==identity:
                    backup=valid_backup(binding.data,binding.masks_key,binding.metadata_key)
                    if backup: return backup['audit']
        return []
