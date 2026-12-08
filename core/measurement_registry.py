"""One versioned quantitative kernel and transparent definitions for the UI."""
import cv2
import numpy as np
from scipy.spatial.distance import pdist
from skimage.morphology import convex_hull_image
from core.mask_cleanup import binary_mask

MEASUREMENT_VERSION='epireasoner-measurements-2'


def measure_mask(mask,scale_factor=1.):
    if not np.isfinite(scale_factor) or scale_factor<=0:raise ValueError('Calibration must be positive.')
    b=binary_mask(mask);y,x=np.where(b)
    if not len(x):return {'area_px':0,'area_um2':0,'center_x':0.,'center_y':0.}
    contours,_=cv2.findContours(b,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
    perimeter=sum(cv2.arcLength(c,True) for c in contours)
    coords=np.column_stack((x,y)).astype(np.float64)
    major=minor=angle=0.
    if len(coords)>=3:
        values,vectors=np.linalg.eigh(np.cov(coords.T));values=np.maximum(values,0)
        major,minor=4*np.sqrt(values[1]),4*np.sqrt(values[0])
        angle=float(np.degrees(np.arctan2(vectors[1,1],vectors[0,1])))
    hull=cv2.convexHull(coords.astype(np.float32)).reshape(-1,2)
    feret=float(pdist(hull).max()) if len(hull)>1 else 0.
    area=len(x);convex_area=int(convex_hull_image(b.astype(bool)).sum())
    hull_contours,_=cv2.findContours(convex_hull_image(b.astype(bool)).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    convex_perimeter=sum(cv2.arcLength(c,True) for c in hull_contours)
    rect=cv2.minAreaRect(coords.astype(np.float32));rect_area=rect[1][0]*rect[1][1]
    return {'area_px':area,'area_um2':area/scale_factor**2,'center_x':float(x.mean()),'center_y':float(y.mean()),
        'perimeter_um':perimeter/scale_factor,'feret_diameter_um':feret/scale_factor,
        'major_axis_um':major/scale_factor,'minor_axis_um':minor/scale_factor,'pca_angle':angle,
        'aspect_ratio':major/minor if minor else 0.,'circularity':4*np.pi*area/perimeter**2 if perimeter else 0.,
        'solidity':area/convex_area if convex_area else 0.,'convexity':convex_perimeter/perimeter if perimeter else 0.,
        'rectangularity':area/rect_area if rect_area else 0.,
        'undulation_index':perimeter/(2*np.sqrt(np.pi*area)),
        'width_um':(int(x.max())-int(x.min())+1)/scale_factor,'height_um':(int(y.max())-int(y.min())+1)/scale_factor}


def metric_definitions():
    from core.phenotype_catalog import GEOMETRY_METRICS,METRIC_COLUMNS
    definitions={}
    def add(key,title,unit,formula,notes=''):
        definitions[key]={'key':key,'title':title,'unit':unit,'definition':formula,'limitations':notes,'version':MEASUREMENT_VERSION}
    add('area_um2','Area','um²','Number of foreground pixels / (pixels per um)². Holes are excluded.')
    add('perimeter_um','Perimeter','um','Sum of closed OpenCV contour lengths over all components and hole boundaries / scale.','Pixel-grid estimator; very small shapes can have biased circularity.')
    add('circularity','Circularity','1','4 pi Area / Perimeter².','Digitization can yield values above 1; values are not clipped.')
    add('solidity','Solidity','1','Foreground pixel area / raster convex-hull pixel area.')
    add('convexity','Convexity','1','Convex-hull contour perimeter / object contour perimeter.')
    add('rectangularity','Rectangularity','1','Pixel area / minimum rotated rectangle area of pixel centers.','Discrete pixel area and continuous rectangle area differ for tiny objects.')
    add('feret_diameter_um','Feret diameter','um','Exact maximum pairwise distance between convex-hull pixel centers / scale.')
    add('major_axis_um','PCA major axis','um','4 sqrt(largest sample covariance eigenvalue of foreground pixel centers) / scale.','A statistical axis; it can extend beyond a deeply lobed contour.')
    add('minor_axis_um','PCA minor axis','um','4 sqrt(smallest sample covariance eigenvalue of foreground pixel centers) / scale.')
    add('aspect_ratio','Aspect ratio','1','PCA major axis / PCA minor axis.')
    add('undulation_index','Undulation index','1','Perimeter / (2 sqrt(pi Area)).')
    specifics={
        'lobe_count':('count','Convexity defects deeper than 2 pixels on the selected outer contour.'),
        'lobe_count_multi':('count','Mean accepted convexity-defect count across the configured depth thresholds (2, 4, 8 pixels).'),
        'ect_mean':('count','Mean row-run count over 36 nearest-neighbor rotations from 0 to <180 degrees on the fixed image canvas.','A slice-run proxy, not a hole-aware cumulative Euler transform; rotation may clip objects at image boundaries.'),
        'thickness_mean_um':('um','Mean of 2 × Euclidean distance-to-background over foreground pixels / scale.'),
        'curvature_mean':('radian proxy','Mean absolute wrapped heading difference between consecutive edges of the selected outer contour; sampling is pixel-based.'),
        'lec_coverage':('1','pi × maximum distance-transform radius² / foreground pixel area.'),
        'lobeyness':('1','Object contour perimeter / convex-hull contour perimeter.'),
        'vg_avg_degree':('count','Mean degree of the boundary visibility graph.'),
        'vg_density':('1','2 E / (N (N − 1)) of the undirected visibility graph.'),
        'vg_closeness_mean':('1','Mean NetworkX closeness centrality of the sampled visibility graph.'),
        'vg_betweenness_mean':('1','Mean normalized NetworkX betweenness centrality of the sampled visibility graph.'),
        'vg_degree_skew':('1','Third standardized moment of visibility-graph node degrees.'),
        'lobe_count_vg':('count','Accepted local extrema of the sampled closeness-centrality profile.'),
        'neck_count_vg':('count','Complementary extrema of the sampled closeness-centrality profile.'),
        'voronoi_entropy':('1','−sum(p_n ln(p_n)), where p_n is the frequency of n-sided finite Voronoi regions lying entirely within the image.','Requires more than five valid finite regions; unbounded regions are omitted. Unavailable for custom ROI.'),
        'ripley_L_max':('um','max(sqrt(K(r)/pi) − r); K(r)=A × ordered point-pair count below r / n², on 20 radii from 1 um to half the shorter image dimension.','Exploratory, without edge correction; at least ten count-included points and a radius range >1 um are required. Unavailable for custom ROI.')}
    for title,key in METRIC_COLUMNS.items():
        if key not in definitions:
            spec=specifics[key];unit,formula=spec[:2]
            notes=spec[2] if len(spec)>2 else 'Graph/contour descriptors depend on sampling. The canonical table and evidence illustration record their respective sampling parameters.'
            add(key,title,unit,formula,notes)
    for key,title,method in GEOMETRY_METRICS:
        if key=='16_Stress_Heatmap':
            add(key,'Geometric stress proxy','arbitrary units','Absolute discrete contour turning angle / local distance-transform thickness, followed by maximum filtering and Gaussian smoothing.','A geometry-derived proxy; not measured mechanical stress, force or pressure.')
        else:
            add(key,title,'evidence view',method+'; quantitative values use the versioned measurement table.','White-background vector-style raster evidence. Sampling details are recorded in the method and quantitative catalog.')
    extra={
        'instance_id':('Instance ID','identifier','Stable one-based slot within an image and class. Deleted slots are retained; IDs are never compacted.'),
        'center_x':('Centroid X','pixel','Mean foreground pixel-center x coordinate; image origin is top left.'),
        'center_y':('Centroid Y','pixel','Mean foreground pixel-center y coordinate; image origin is top left.'),
        'area_px':('Foreground pixels','pixel²','Number of foreground pixels before analysis inclusion rules; this diagnostic remains available for boundary masks.'),
        'width_um':('Bounding width','um','Axis-aligned foreground pixel extent (max x − min x + 1) / scale.'),
        'height_um':('Bounding height','um','Axis-aligned foreground pixel extent (max y − min y + 1) / scale.'),
        'pca_angle':('PCA orientation','degree','Orientation of the major covariance eigenvector relative to the image x axis. Equivalent modulo 180 degrees.'),
        'max_inscribed_width_um':('Maximum inscribed diameter','um','2 × maximum foreground Euclidean distance transform / scale.'),
        'skeleton_len_um':('Skeleton length proxy','um','Number of foreground pixels in the skimage binary skeleton / scale; diagonal steps are not weighted by sqrt(2).'),
        'vg_degree_kurt':('VG degree kurtosis','1','Pandas unbiased excess kurtosis of graph node degrees.'),
        'vg_closeness_skew':('VG closeness skewness','1','Pandas sample skewness of node closeness centralities.'),
        'vg_closeness_kurt':('VG closeness kurtosis','1','Pandas unbiased excess kurtosis of node closeness centralities.'),
        'vg_clustering_mean':('VG mean clustering','1','Mean NetworkX local clustering coefficient.'),
        'ect_var':('Slice-run variance','count²','Population variance of the 36-angle row-run matrix used by ect_mean.'),
        'ect_max_amp':('Slice-run amplitude','count','Maximum minus minimum entry of the 36-angle row-run matrix.'),
        'ect_fourier_low':('Slice-run DC amplitude','count','Magnitude of FFT coefficient zero of the angle-averaged row-run profile; this is the DC component, not an oscillatory low-frequency descriptor.'),
        'thickness_std_um':('Thickness standard deviation','um','Population standard deviation of 2 × foreground Euclidean distance transform / scale.'),
        'thickness_cv':('Thickness CV','1','Population standard deviation / mean of foreground Euclidean distance-transform values.'),
        'curvature_std':('Turning-angle standard deviation','radian proxy','Sample standard deviation of wrapped absolute heading differences on the outer contour.'),
        'curvature_skew':('Turning-angle skewness','1','Pandas sample skewness of wrapped absolute heading differences.'),
        'curvature_kurt':('Turning-angle kurtosis','1','Pandas unbiased excess kurtosis of wrapped absolute heading differences.'),
        'lobe_area_mean':('Defect triangle area','um²','Mean(depth × hull-chord width / 2) for accepted convexity defects across thresholds 2, 4 and 8 px, divided by scale². Repeated detections across thresholds are retained.'),
        'lobe_width_mean':('Defect chord width','um','Mean convexity-defect hull-chord width over the same accepted multi-threshold detections / scale.'),
        'lobe_autocorr':('Defect-spacing proxy','pixel⁻¹','Mean inverse pairwise defect-triangle-centroid distance / mean(1 / [1..n]); repeated identical positions contribute zero. Requires more than five detections. This is not Moran’s I.'),
        'gs_capacity_mol_s':('Idealized conductance capacity','mol s⁻¹','D × a_max / (V_m × (depth + pi/2 × sqrt(a_max/pi))); D=2.49e−5 m²/s, V_m=0.0244 m³/mol, depth=PCA minor axis, a_max=pi × (major/2) × (major/4) with lengths converted to meters. Only interpret for stomatal complexes; it is an assumed physiological proxy.'),
        'confidence':('Prediction confidence','1','Original model confidence. Newly drawn masks use 1 as an editing sentinel, not an estimated prediction probability.'),
        'include_shape':('Shape inclusion','boolean','Passes review status, confidence, ROI intersection and chosen boundary rule. Boundary shape values are NaN when excluded.'),
        'include_count':('Count inclusion','boolean','Passes review status, confidence and chosen centroid / full-inside rule. Density uses effective ROI area.'),
        'inclusion_reason':('Inclusion reason','text','Reason for ROI / boundary exclusion; empty means no spatial exclusion. Fully excluded masks are listed in the separate review audit.'),
        'measurement_version':('Measurement version','identifier',MEASUREMENT_VERSION),
        'cleanup_status':('Cleanup decision','text','Conservative component-cleanup decision: unchanged, cleaned, review or empty. See the quality/cleanup audit for details.'),
        'cleanup_removed_pixels':('Cleanup removed pixels','pixel²','Number of disconnected foreground pixels removed from this instance by the accepted cleanup operation.'),
        'voronoi_area_um2':('Finite Voronoi area','um²','Area of the finite Voronoi polygon intersected with the rectangular image / scale². Unbounded cells are unavailable; custom ROI is unsupported.'),
        'pcf_g_max':('Pair-correlation maximum','1','Maximum finite-difference derivative K′(r)/(2 pi r) over the Ripley radius grid; no edge correction.'),
        'csr_deviation':('CSR deviation proxy','um²','Mean squared (sqrt(K(r)/pi) − r) across the Ripley radius grid. Not a significance test.'),
        'theoretical_gsmax_mol_m2_s':('Idealized maximum conductance','mol m⁻² s⁻¹','Sum of shape-included stomatal conductance capacities / effective image area in m²; assumed geometry and 25°C, 101.325 kPa constants, not measured gas exchange.'),
        'aperture_ratio_mean':('Matched aperture area ratio','1','Mean aperture area / nearest stomatal-complex area when centroid distance is below 50 um. Both shapes must have finite area; proximity association can be ambiguous.'),
        'stomatal_distribution_uniformity':('Nearest-neighbor uniformity proxy','1','1/(1+CV) of count-included stomatal nearest-neighbor centroid distances. Not a test against complete spatial randomness.')}
    for key,(title,unit,formula) in extra.items():add(key,title,unit,formula)
    graph_note=' Quantitative graph: largest outer contour, approxPolyDP tolerance 0.5% perimeter, at most 50 nodes; adjacent nodes always connected, other edges use a midpoint-inside test. Holes are ignored. Reference illustrations use their original graph sampling and segment test; graph values can differ.'
    for key,item in definitions.items():
        if key.startswith('vg_') or key in ('lobe_count_vg','neck_count_vg'):item['limitations']+=graph_note
        if key.startswith('ect_'):item['limitations']+=' Slice-run proxy, not a full hole-aware Euler characteristic transform; fixed-canvas rotations can clip shapes.'
        if key.endswith('_um') or key.endswith('_um2'):item['limitations']+=' Physical units require a valid px/um calibration.'
    add('stomatal_density_per_mm2','Stomatal density','mm⁻²','Count-included stomatal instances / effective analysis area in mm².','One stoma means one stomatal complex, not two guard cells.')
    add('stomatal_index_percent','Stomatal index','%','100 × count-included stomata / (count-included stomata + pavement cells).','This software denominator uses the two defined categories; subsidiary-cell conventions must be consistent across comparisons.')
    return definitions


def apply_dataframe_state(parent,df):
    n=len(parent.instance_masks)
    areas=[float('nan')]*n;centers=[(float('nan'),float('nan')) for _ in range(n)]
    major=[None]*n;minor=[None]*n;indices=[]
    if df is not None:
        for _,row in df.iterrows():
            index=int(row['instance_id'])-1
            if not 0<=index<n:continue
            indices.append(index);areas[index]=row['area_um2'];centers[index]=(row['center_x'],row['center_y'])
            if not np.isfinite([row['major_axis_um'],row['minor_axis_um'],row['pca_angle']]).all():continue
            cx,cy=centers[index];theta=np.deg2rad(row['pca_angle']);scale=parent.scale_factor
            a=row['major_axis_um']*scale;b=row['minor_axis_um']*scale
            dx,dy=a/2*np.cos(theta),a/2*np.sin(theta)
            major[index]=(a,(cx-dx,cy-dy),(cx+dx,cy+dy))
            dx,dy=b/2*np.cos(theta+np.pi/2),b/2*np.sin(theta+np.pi/2)
            minor[index]=(b,(cx-dx,cy-dy),(cx+dx,cy+dy))
    parent.instance_areas_um2=areas;parent.instance_centers=centers;parent.instance_indices=indices
    parent.instance_major_axes=major;parent.instance_minor_axes=minor


def geometry_dataframe(masks,scale_factor=1.,confidences=None,threshold=.5):
    """Fast canonical geometry for axis toggles, without running graph descriptors."""
    import pandas as pd
    from core.analysis_policy import context_of,eligible
    context=context_of(masks);rows=[]
    if context is not None:scale_factor=context.scale_factor;threshold=getattr(context,'confidence_threshold',threshold)
    for i,mask in enumerate(masks):
        score=float(confidences[i]) if confidences is not None and i<len(confidences) else 1.
        if not np.isfinite(score) or score<threshold:continue
        shape_ok,count_ok,reason=eligible(mask,context,i+1)
        if not shape_ok and not count_ok:continue
        value=measure_mask(mask,scale_factor)
        if not value['area_px']:continue
        if not shape_ok:
            for key in value:
                if key not in ('center_x','center_y','area_px'):value[key]=np.nan
        rows.append(dict(value,instance_id=i+1,include_shape=shape_ok,include_count=count_ok,inclusion_reason=reason))
    return pd.DataFrame(rows)
