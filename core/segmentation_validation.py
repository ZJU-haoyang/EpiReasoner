"""Ground-truth import and one-to-one instance evaluation; never trains models."""
from pathlib import Path
import json
import cv2
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from core.mask_cleanup import binary_mask
from core.measurement_registry import measure_mask,MEASUREMENT_VERSION


def load_ground_truth(path,shape,category,image_name=''):
    path=Path(path);shape=tuple(shape)
    if path.suffix.lower()!='.json':
        with Image.open(path) as im:labels=np.asarray(im)
        if labels.ndim!=2 or not np.issubdtype(labels.dtype,np.integer):raise ValueError('Use a two-dimensional integer instance label image, not an RGB overlay.')
        if labels.shape!=shape:raise ValueError('Ground truth and source image dimensions differ. Automatic resizing is disabled.')
        if labels.min(initial=0)<0:raise ValueError('Instance labels must be non-negative integers.')
        ids=np.unique(labels);ids=ids[ids>0]
        return {'masks':[(labels==i).astype(np.uint8) for i in ids],'ids':[int(i) for i in ids],'source':str(path)}
    doc=json.loads(path.read_text(encoding='utf-8-sig'))
    images=doc.get('images',[])
    selected=[im for im in images if Path(im.get('file_name','')).name==Path(image_name).name]
    if not selected and len(images)==1:selected=images
    if len(selected)!=1:raise ValueError('Select a COCO JSON containing exactly one matching image filename.')
    image=selected[0]
    if (image.get('height'),image.get('width'))!=shape:raise ValueError('COCO image dimensions do not match the source image.')
    aliases={'stomata':'stoma','stomatal aperture':'area','aperture':'area','pore':'area',
             'pavement cells':'pavement-cell','pavement_cell':'pavement-cell','pavement cell':'pavement-cell'}
    categories={c['id']:aliases.get(c['name'].lower().strip(),c['name'].lower().strip()) for c in doc.get('categories',[])}
    if category not in categories.values():raise ValueError('COCO JSON does not define the selected class: '+category)
    masks=[];ids=[]
    for ann in doc.get('annotations',[]):
        if ann.get('image_id')!=image['id'] or categories.get(ann.get('category_id'))!=category:continue
        if ann.get('iscrowd',0):raise ValueError('Crowd annotations are not individual-cell ground truth. Use per-instance labels.')
        segmentation=ann.get('segmentation',[]);mask=np.zeros(shape,np.uint8)
        if isinstance(segmentation,dict):
            counts=segmentation.get('counts')
            if not isinstance(counts,list):raise ValueError('Compressed COCO RLE is not supported here. Use polygon JSON or an integer TIFF label map.')
            if tuple(segmentation.get('size',[]))!=shape:raise ValueError('Invalid COCO RLE dimensions.')
            flat=np.zeros(int(np.prod(shape)),np.uint8);offset=0;value=0
            for run in counts:
                if not isinstance(run,int) or run<0 or offset+run>flat.size:raise ValueError('Invalid COCO RLE run.')
                flat[offset:offset+run]=value;offset+=run;value=1-value
            if offset!=flat.size:raise ValueError('Incomplete COCO RLE mask.')
            mask=flat.reshape(shape,order='F')
        else:
            for polygon in segmentation:
                points=np.asarray(polygon,float)
                if points.size<6 or points.size%2 or not np.isfinite(points).all():raise ValueError('Invalid COCO polygon.')
                cv2.fillPoly(mask,[np.rint(points.reshape(-1,2)).astype(np.int32)],1)
        if mask.any():masks.append(mask);ids.append(int(ann['id']))
    return {'masks':masks,'ids':ids,'source':str(path)}


def evaluate_instances(predictions,references,scale_factor=1.,iou_threshold=.5,reference_ids=None,shape=None,cancelled=lambda:False):
    if not 0<iou_threshold<=1:raise ValueError('Matching IoU threshold must be >0 and <=1.')
    if scale_factor<=0 or not np.isfinite(scale_factor):raise ValueError('Calibration must be positive.')
    shape=tuple(shape) if shape is not None else None
    def prepare(values):
        nonlocal shape
        items=[]
        for index,value in enumerate(values):
            if cancelled():raise InterruptedError('Validation cancelled.')
            mask=binary_mask(value)
            if shape is None:shape=mask.shape
            if mask.shape!=shape:raise ValueError('Prediction and ground-truth dimensions must match exactly.')
            if mask.any():items.append((index,mask,cv2.boundingRect(mask),int(mask.sum())))
        return items
    pred=prepare(predictions);gt=prepare(references)
    if shape is None:raise ValueError('Provide an image shape when both annotation sets are empty.')
    ious=np.zeros((len(pred),len(gt)),float);intersections=np.zeros_like(ious)
    for i,(_,a,(ax,ay,aw,ah),aa) in enumerate(pred):
        if cancelled():raise InterruptedError('Validation cancelled.')
        for j,(_,b,(bx,by,bw,bh),ba) in enumerate(gt):
            x,y=max(ax,bx),max(ay,by);x1,y1=min(ax+aw,bx+bw),min(ay+ah,by+bh)
            if x>=x1 or y>=y1:continue
            intersection=int(np.count_nonzero(a[y:y1,x:x1]&b[y:y1,x:x1]));intersections[i,j]=intersection
            ious[i,j]=intersection/(aa+ba-intersection)
    pairs=[]
    if len(pred) and len(gt):
        # Maximize above-threshold match count first, then total IoU.
        score=(ious>=iou_threshold)*(min(ious.shape)+1)+ious
        rows,columns=linear_sum_assignment(-score)
        pairs=[(int(i),int(j)) for i,j in zip(rows,columns) if ious[i,j]>=iou_threshold]
    matches=[];errors={key:[] for key in ('area_um2','perimeter_um','major_axis_um','minor_axis_um')}
    for i,j in pairs:
        if cancelled():raise InterruptedError('Validation cancelled.')
        pi,pm,_,pa=pred[i];gi,gm,_,ga=gt[j]
        measured,truth=measure_mask(pm,scale_factor),measure_mask(gm,scale_factor)
        row={'prediction_id':pi+1,'reference_id':reference_ids[gi] if reference_ids is not None else gi+1,
             'iou':float(ious[i,j]),'dice':2*float(intersections[i,j])/(pa+ga)}
        kernel=np.ones((3,3),np.uint8)
        pb=pm-cv2.erode(pm,kernel,borderType=cv2.BORDER_CONSTANT,borderValue=0)
        gb=gm-cv2.erode(gm,kernel,borderType=cv2.BORDER_CONSTANT,borderValue=0)
        # A fixed two-pixel tolerance, reported explicitly rather than scale-dependent.
        dp=cv2.distanceTransform(1-pb,cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
        dg=cv2.distanceTransform(1-gb,cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
        precision=float(np.mean(dg[pb>0]<=2));recall=float(np.mean(dp[gb>0]<=2))
        row['boundary_f1_2px']=2*precision*recall/(precision+recall) if precision+recall else 0.
        for key in errors:
            error=measured[key]-truth[key];row[key+'_error']=float(error);errors[key].append(float(error))
        matches.append(row)
    union_pred=np.zeros(shape,np.uint8);union_gt=np.zeros(shape,np.uint8)
    for _,mask,_,_ in pred:union_pred|=mask
    for _,mask,_,_ in gt:union_gt|=mask
    intersection=int(np.count_nonzero(union_pred&union_gt));union=int(np.count_nonzero(union_pred|union_gt))
    denominator=int(union_pred.sum())+int(union_gt.sum());tp=len(pairs);fp=len(pred)-tp;fn=len(gt)-tp
    summary={'predicted_instances':len(pred),'reference_instances':len(gt),'tp':tp,'fp':fp,'fn':fn,
        'precision':tp/(tp+fp) if tp+fp else None,'recall':tp/(tp+fn) if tp+fn else None,
        'f1':2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,
        'pixel_iou':intersection/union if union else None,'pixel_dice':2*intersection/denominator if denominator else None,
        'matched_mean_iou':float(np.mean([r['iou'] for r in matches])) if matches else None,
        'matched_boundary_f1_2px':float(np.mean([r['boundary_f1_2px'] for r in matches])) if matches else None,
        'iou_threshold':iou_threshold,'measurement_version':MEASUREMENT_VERSION,
        'reference_overlapping_multiple_predictions':int(sum(np.count_nonzero(intersections[:,j]/g[3]>=.1)>1 for j,g in enumerate(gt))),
        'prediction_overlapping_multiple_references':int(sum(np.count_nonzero(intersections[i,:]/p[3]>=.1)>1 for i,p in enumerate(pred)))}
    for key,values in errors.items():
        unit_key=key.replace('_um2','').replace('_um','')
        unit='um2' if key.endswith('um2') else 'um'
        summary[unit_key+'_mae_'+unit]=float(np.mean(np.abs(values))) if values else None
        summary[unit_key+'_bias_'+unit]=float(np.mean(values)) if values else None
    return {'summary':summary,'matches':matches,
        'unmatched_predictions':[p[0]+1 for i,p in enumerate(pred) if i not in {a for a,b in pairs}],
        'unmatched_references':[reference_ids[g[0]] if reference_ids is not None else g[0]+1 for j,g in enumerate(gt) if j not in {b for a,b in pairs}]}
