"""Versioned, atomic project archives. JSON + cropped numeric NPY; no pickle."""
import io,json,os,tempfile,zipfile
from pathlib import Path
import numpy as np
import cv2
from core.review_document import ReviewFrame

FORMAT='EpiReasoner Project';SCHEMA=1


def save_project(path,frames,settings=None,cancelled=lambda:False,progress=lambda *_:None):
    path=Path(path);temporary=None
    try:
        with tempfile.NamedTemporaryFile(prefix=path.name+'.',suffix='.tmp',dir=path.parent,delete=False) as stream:
            temporary=Path(stream.name)
        with zipfile.ZipFile(temporary,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as archive:
            memo={};arrays={}
            def encode(value):
                if cancelled():raise InterruptedError('Project save cancelled; the previous file is unchanged.')
                if isinstance(value,np.ndarray):
                    if value.dtype.hasobject:raise ValueError('Object arrays are not supported in project files.')
                    identity=id(value)
                    if identity in memo:return {'$array':memo[identity]}
                    key=str(len(arrays));memo[identity]=key
                    data=value;metadata={'shape':list(value.shape),'dtype':value.dtype.str}
                    if value.ndim==2:
                        x,y,w,h=cv2.boundingRect((value!=0).astype(np.uint8))
                        data=value[y:y+h,x:x+w];metadata['crop']=[x,y,w,h]
                    name='arrays/'+key+'.npy';metadata['file']=name;arrays[key]=metadata
                    with archive.open(name,'w') as target:np.save(target,data,allow_pickle=False)
                    progress(len(arrays),'Saving numeric data')
                    return {'$array':key}
                if isinstance(value,np.generic):return encode(value.item())
                if isinstance(value,float) and not np.isfinite(value):return {'$float':str(value)}
                if isinstance(value,dict):return {str(key):encode(item) for key,item in value.items()}
                if isinstance(value,(list,tuple)):return [encode(item) for item in value]
                if value is None or isinstance(value,(str,int,float,bool)):return value
                raise ValueError('Unsupported project value: '+type(value).__name__)
            documents={key:encode(vars(frame)) for key,frame in frames.items()}
            manifest={'format':FORMAT,'schema':SCHEMA,'settings':encode(settings or {}),'frames':documents,'arrays':arrays}
            archive.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False,allow_nan=False))
        if cancelled():raise InterruptedError('Project save cancelled; the previous file is unchanged.')
        os.replace(temporary,path);temporary=None
    finally:
        if temporary is not None and temporary.exists():temporary.unlink()


def load_project(path,cancelled=lambda:False,progress=lambda *_:None):
    with zipfile.ZipFile(path) as archive:
        if archive.getinfo('manifest.json').file_size>32*1024**2:raise ValueError('Project manifest is too large.')
        manifest=json.loads(archive.read('manifest.json'))
        if manifest.get('format')!=FORMAT or manifest.get('schema')!=SCHEMA:raise ValueError('Unsupported project format or version.')
        cache={};catalog=manifest['arrays']
        def decode(value):
            if cancelled():raise InterruptedError('Project loading cancelled; current results are unchanged.')
            if isinstance(value,dict) and set(value)=={'$array'}:
                key=value['$array']
                if key in cache:return cache[key]
                item=catalog[key];name=item['file']
                if name!='arrays/'+str(key)+'.npy':raise ValueError('Invalid array path in project.')
                shape=tuple(item['shape']);dtype=np.dtype(item['dtype'])
                if dtype.hasobject or len(shape) not in (1,2,3) or any(not isinstance(v,int) or v<0 for v in shape):raise ValueError('Invalid project array.')
                if int(np.prod(shape,dtype=object))*dtype.itemsize>8*1024**3:raise ValueError('A project array exceeds the supported memory limit.')
                data=np.load(io.BytesIO(archive.read(name)),allow_pickle=False)
                if data.dtype!=dtype:raise ValueError('Project array type mismatch.')
                if 'crop' in item:
                    x,y,w,h=item['crop']
                    if len(shape)!=2 or min(x,y,w,h)<0 or x+w>shape[1] or y+h>shape[0] or data.shape!=(h,w):raise ValueError('Invalid mask crop.')
                    full=np.zeros(shape,dtype);full[y:y+h,x:x+w]=data;data=full
                elif data.shape!=shape:raise ValueError('Project image dimensions do not match its manifest.')
                data.setflags(write=False);cache[key]=data;progress(len(cache),'Reading numeric data');return data
            if isinstance(value,dict) and set(value)=={'$float'}:return float(value['$float'])
            if isinstance(value,dict):return {key:decode(item) for key,item in value.items()}
            if isinstance(value,list):return [decode(item) for item in value]
            return value
        frames={}
        for key,state in manifest['frames'].items():
            values=decode(state)
            frame=ReviewFrame(values['name'],values['image'],values['scale_factor'],values['source'],values['kind'])
            frame.__dict__.update(values)
            for category,layer in frame.layers.items():
                if category not in ('stoma','pavement-cell','area'):raise ValueError('Unknown project class.')
                if any(mask.shape!=frame.shape for mask in layer['masks']+layer['raw']):raise ValueError('Project masks do not match their image.')
                if len(layer['scores'])!=len(layer['masks']) or len(layer['uids'])!=len(layer['masks']):raise ValueError('Invalid instance metadata in project.')
            if frame.roi is not None and (frame.roi.shape!=frame.shape or not frame.roi.any()):raise ValueError('Invalid analysis region in project.')
            if not 0<=frame.cursor<=len(frame.history):raise ValueError('Invalid project history cursor.')
            frames[key]=frame
        return frames,decode(manifest.get('settings',{}))
