"""Shared non-destructive inclusion rules for measurements and counts."""
from dataclasses import dataclass,field
import cv2
import numpy as np
from core.mask_cleanup import binary_mask


@dataclass
class AnalysisContext:
    shape: tuple
    scale_factor: float = 1.
    roi: object = None
    shape_rule: str = 'fully_inside'
    count_rule: str = 'centroid'
    states: dict = field(default_factory=dict)
    version: str = 'epireasoner-measurements-2'

    def region(self):
        if not hasattr(self,'_region'):
            roi=np.ones(self.shape,np.uint8) if self.roi is None else np.asarray(self.roi,np.uint8)
            self._region=(roi,cv2.erode(roi,np.ones((3,3),np.uint8),borderType=cv2.BORDER_CONSTANT,borderValue=0)>0)
        return self._region

    @property
    def area_um2(self):
        pixels=np.count_nonzero(self.roi) if self.roi is not None else np.prod(self.shape)
        return float(pixels)/self.scale_factor**2


class AnalysisMasks(list):
    def __init__(self,values=(),context=None):
        super().__init__(values)
        self.context=context


def eligible(mask,context,instance_id):
    b=binary_mask(mask)
    if not b.any():return False,False,'deleted_or_empty'
    if context is None:return True,True,''
    if context.states.get(str(instance_id))=='excluded':return False,False,'excluded'
    if tuple(b.shape)!=tuple(context.shape):raise ValueError('Analysis region dimensions do not match the mask.')
    roi,inside=context.region()
    touches=bool(np.any((b>0)&~inside))
    moments=cv2.moments(b,binaryImage=True)
    cx=int(np.floor(moments['m10']/moments['m00']+.5));cy=int(np.floor(moments['m01']/moments['m00']+.5))
    center_inside=0<=cx<b.shape[1] and 0<=cy<b.shape[0] and bool(roi[cy,cx])
    intersects=bool(np.any((b>0)&(roi>0)))
    shape_ok=intersects and (context.shape_rule=='all' or not touches)
    count_ok=(not touches if context.count_rule=='fully_inside' else center_inside)
    return bool(shape_ok),bool(count_ok),'outside_roi' if not intersects else ('boundary' if touches else '')


def count_instances(df):
    if df is None or df.empty:return 0
    return int(df['include_count'].sum()) if 'include_count' in df else len(df)


def context_of(masks):return getattr(masks,'context',None)
