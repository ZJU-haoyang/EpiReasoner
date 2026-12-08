"""Editable image documents with stable instance slots and copy-on-write history."""
from datetime import datetime,timezone
import copy,uuid
import cv2
import numpy as np
from core.mask_cleanup import binary_mask
from core.analysis_policy import AnalysisContext,AnalysisMasks,eligible

CATEGORIES=('stoma','pavement-cell','area')


class ReviewFrame:
    def __init__(self,name,image,scale_factor=1.,source='',kind='image'):
        self.name=str(name);self.image=np.asarray(image);self.image.setflags(write=False);self.scale_factor=float(scale_factor)
        if self.image.ndim!=3 or self.image.shape[2]!=3:raise ValueError('A review image must be RGB.')
        if not np.isfinite(scale_factor) or scale_factor<=0:raise ValueError('Calibration must be positive.')
        self.source=str(source);self.kind=kind;self.layers={};self.roi=None
        self.shape_rule='fully_inside';self.count_rule='centroid'
        self.history=[];self.cursor=0;self.next_ids={};self.revision=0
        self.validation_results=[];self.ground_truth={};self.confidence_threshold=.5

    @property
    def shape(self):return tuple(self.image.shape[:2])
    @property
    def effective_area_um2(self):return self.context('stoma').area_um2

    def context(self,category):
        context=AnalysisContext(self.shape,self.scale_factor,self.roi,self.shape_rule,self.count_rule,
            dict(self.layers.get(category,{}).get('states',{})))
        context.confidence_threshold=self.confidence_threshold
        return context

    def checked_mask(self,mask):
        b=binary_mask(mask)
        if b.shape!=self.shape:raise ValueError('Mask and original image dimensions must match; no rescaling is applied.')
        b.setflags(write=False);return b

    def import_layer(self,category,masks,scores=None,raw=None,cleanup=None):
        if category not in CATEGORIES:raise ValueError('Unknown instance class.')
        values=[self.checked_mask(mask) for mask in masks]
        originals=[self.checked_mask(mask) for mask in raw] if raw is not None else list(values)
        self.layers[category]={'masks':values,'raw':originals,'scores':list(scores) if scores is not None else [1.]*len(values),
            'states':{},'uids':[str(uuid.uuid4()) for _ in values],'cleanup':cleanup or [],'cleanup_raw':list(originals) if cleanup else []}
        self.next_ids[category]=max(self.next_ids.get(category,0),len(values))

    def state(self):
        return {'layers':{key:{**value,'masks':list(value['masks']),'raw':list(value['raw']),
                    'scores':list(value['scores']),'states':dict(value['states']),'uids':list(value['uids']),
                    'cleanup_raw':list(value.get('cleanup_raw',[])),
                    'cleanup':copy.deepcopy(value.get('cleanup',[]))} for key,value in self.layers.items()},
                'roi':self.roi,'shape_rule':self.shape_rule,'count_rule':self.count_rule,'scale_factor':self.scale_factor,
                'confidence_threshold':self.confidence_threshold}

    def frozen_copy(self):
        # Arrays are immutable. Copy containers so an asynchronous save sees one revision.
        def freeze(value):
            if isinstance(value,dict):return {key:freeze(item) for key,item in value.items()}
            if isinstance(value,list):return [freeze(item) for item in value]
            if isinstance(value,tuple):return tuple(freeze(item) for item in value)
            return value
        frame=object.__new__(ReviewFrame);frame.__dict__.update(freeze(vars(self)))
        return frame

    def restore_state(self,state):
        self.layers=state['layers'];self.layers=self.state()['layers']
        self.roi=state['roi'];self.shape_rule=state['shape_rule']
        self.count_rule=state['count_rule'];self.scale_factor=state['scale_factor'];self.revision+=1
        self.confidence_threshold=state.get('confidence_threshold',.5)
        for category,layer in self.layers.items():self.next_ids[category]=max(self.next_ids.get(category,0),len(layer['masks']))

    def command(self,title,change):
        before=self.state()
        try:change()
        except Exception:
            self.restore_state(before);raise
        after=self.state()
        self.history=self.history[:self.cursor]
        self.history.append({'action':title,'time':datetime.now(timezone.utc).isoformat(),'before':before,'after':after})
        self.cursor+=1;self.revision+=1

    def undo(self):
        if not self.cursor:return False
        self.cursor-=1;self.restore_state(self.history[self.cursor]['before']);return True

    def redo(self):
        if self.cursor>=len(self.history):return False
        self.restore_state(self.history[self.cursor]['after']);self.cursor+=1;return True

    def _layer(self,category):
        if category not in self.layers:self.import_layer(category,[])
        return self.layers[category]

    def _append(self,category,mask,uid=None):
        layer=self._layer(category);slot=self.next_ids.get(category,0)
        while len(layer['masks'])<slot:
            layer['masks'].append(np.broadcast_to(np.uint8(0),self.shape));layer['scores'].append(0.);layer['uids'].append(str(uuid.uuid4()))
        layer['masks'].append(self.checked_mask(mask));layer['scores'].append(1.)
        layer['uids'].append(uid or str(uuid.uuid4()));layer['states'][str(slot+1)]='corrected'
        self.next_ids[category]=slot+1;return slot+1

    def add(self,category,mask):
        if not binary_mask(mask).any():raise ValueError('Cannot add an empty instance.')
        holder=[];self.command('Add instance',lambda:holder.append(self._append(category,mask)))
        return holder[0]

    def replace(self,category,instance_id,mask,title='Edit mask'):
        def change():
            layer=self.layers[category];layer['masks'][instance_id-1]=self.checked_mask(mask)
            layer['states'][str(instance_id)]='corrected';layer['cleanup']=[]
        self.command(title,change)

    def delete(self,category,ids):
        def change():
            for i in ids:
                self.layers[category]['masks'][i-1]=np.broadcast_to(np.uint8(0),self.shape)
                self.layers[category]['states'][str(i)]='deleted'
            self.layers[category]['cleanup']=[]
        self.command('Delete instances',change)

    def merge(self,category,ids):
        ids=sorted(set(ids))
        if len(ids)<2:raise ValueError('Select at least two instances of the same class.')
        def change():
            layer=self.layers[category];merged=np.zeros(self.shape,np.uint8)
            for i in ids:merged|=binary_mask(layer['masks'][i-1])
            layer['masks'][ids[0]-1]=self.checked_mask(merged)
            layer['states'][str(ids[0])]='corrected'
            for i in ids[1:]:
                layer['masks'][i-1]=np.broadcast_to(np.uint8(0),self.shape);layer['states'][str(i)]='deleted'
            layer['cleanup']=[]
        self.command('Merge instances '+','.join(map(str,ids)),change)

    def split(self,category,instance_id,points,width=1):
        original=binary_mask(self.layers[category]['masks'][instance_id-1])
        cut=original.copy();cv2.polylines(cut,[np.asarray(points,np.int32)],False,0,max(1,int(width)))
        n,labels,stats,_=cv2.connectedComponentsWithStats(cut,connectivity=8)
        prior_count=cv2.connectedComponents(original,connectivity=8)[0]
        if n<3 or n<=prior_count:raise ValueError('The line must divide the selected mask into at least two new regions.')
        order=np.argsort(stats[1:,cv2.CC_STAT_AREA])[::-1]+1
        def change():
            layer=self.layers[category];layer['masks'][instance_id-1]=self.checked_mask(labels==order[0])
            layer['states'][str(instance_id)]='corrected';layer['cleanup']=[]
            for component in order[1:]:self._append(category,labels==component)
        self.command('Split instance '+str(instance_id),change)

    def reclassify(self,category,instance_id,target):
        if target==category:return
        def change():
            layer=self.layers[category];self._append(target,layer['masks'][instance_id-1],layer['uids'][instance_id-1])
            layer['masks'][instance_id-1]=np.broadcast_to(np.uint8(0),self.shape)
            layer['states'][str(instance_id)]='deleted';layer['cleanup']=[]
        self.command('Change class '+category+' -> '+target,change)

    def set_status(self,category,ids,status):
        if status not in ('unreviewed','accepted','corrected','excluded'):raise ValueError('Invalid review state.')
        def change():
            for i in ids:self.layers[category]['states'][str(i)]=status
        self.command('Review: '+status,change)

    def set_roi(self,mask):
        roi=None if mask is None else self.checked_mask(mask).astype(bool)
        if roi is not None and not roi.any():raise ValueError('The effective analysis region cannot be empty.')
        if roi is not None:roi.setflags(write=False)
        self.command('Change analysis region',lambda:setattr(self,'roi',roi))

    def set_rules(self,shape_rule,count_rule):
        if shape_rule not in ('all','fully_inside') or count_rule not in ('centroid','fully_inside'):raise ValueError('Invalid boundary rule.')
        def change():self.shape_rule=shape_rule;self.count_rule=count_rule
        self.command('Change boundary rules',change)

    def to_result(self,category):
        layer=self.layers[category];masks=AnalysisMasks(layer['masks'],self.context(category))
        boxes=[]
        for mask in masks:
            x,y,w,h=cv2.boundingRect(binary_mask(mask));boxes.append([x,y,x+w,y+h])
        data={'masks':masks,'boxes':boxes,'scores':list(layer['scores']),'confidences':list(layer['scores']),
              'instance_count':sum(bool(binary_mask(mask).any()) for mask in masks)}
        if layer.get('cleanup') and len(layer['cleanup'])==len(masks):
            raw=layer.get('cleanup_raw') or layer['raw'];raw_boxes=[]
            for mask in raw:
                x,y,w,h=cv2.boundingRect(binary_mask(mask));raw_boxes.append([x,y,x+w,y+h])
            data['_mask_cleanup']={'raw':raw,'boxes':raw_boxes,'applied':masks,'audit':layer['cleanup']}
        return data

    def quality_rows(self,confidence=.5):
        rows=[]
        parent_ids={};child_counts={}
        stomata=[]
        for i,mask in enumerate(self.layers.get('stoma',{}).get('masks',[]),1):
            contours,_=cv2.findContours(binary_mask(mask),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
            stomata.append((i,contours));child_counts[i]=0
        for i,mask in enumerate(self.layers.get('area',{}).get('masks',[]),1):
            moments=cv2.moments(binary_mask(mask))
            if not moments['m00']:continue
            point=(moments['m10']/moments['m00'],moments['m01']/moments['m00'])
            parents=[sid for sid,contours in stomata if any(cv2.pointPolygonTest(c,point,False)>=0 for c in contours)]
            parent_ids[i]=parents
            for sid in parents:child_counts[sid]+=1
        for category,layer in self.layers.items():
            masks=layer['masks']  # Document masks are already immutable binary uint8.
            areas=[int(mask.sum()) for mask in masks]
            positive=[a for a in areas if a]
            median=float(np.median(positive)) if positive else 0.
            context=self.context(category)
            boxes=[cv2.boundingRect(mask) for mask in masks]
            def overlaps(i,j):
                x,y,w,h=boxes[i];a,b,c,d=boxes[j]
                left,top=max(x,a),max(y,b);right,bottom=min(x+w,a+c),min(y+h,b+d)
                return left<right and top<bottom and np.any(masks[i][top:bottom,left:right]&masks[j][top:bottom,left:right])
            for i,mask in enumerate(masks):
                if not areas[i]:continue
                flags=[];score=layer['scores'][i] if i<len(layer['scores']) else 1.
                if not np.isfinite(score):flags.append('invalid_confidence')
                elif score<confidence:flags.append('low_confidence')
                x,y,w,h=boxes[i]
                n,_,_,_=cv2.connectedComponentsWithStats(mask[y:y+h,x:x+w],connectivity=8)
                if n>2:flags.append('disconnected')
                shape_ok,count_ok,reason=eligible(mask,context,i+1)
                if reason:flags.append(reason)
                if median and (areas[i]<median*.2 or areas[i]>median*5):flags.append('area_outlier')
                if any(j!=i and a and overlaps(i,j) for j,a in enumerate(areas)):flags.append('same_class_overlap')
                if category=='area' and 'stoma' in self.layers and len(parent_ids.get(i+1,[]))!=1:flags.append('aperture_pairing')
                if category=='stoma' and 'area' in self.layers and child_counts.get(i+1,0)!=1:flags.append('aperture_pairing')
                rows.append({'category':category,'instance_id':i+1,'uid':layer['uids'][i],
                    'state':layer['states'].get(str(i+1),'unreviewed'),'confidence':float(score),
                    'area_px':areas[i],'include_shape':shape_ok,'include_count':count_ok,'flags':'; '.join(flags)})
        return rows
