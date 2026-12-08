"""Shared phenotype names and calculations for live overlays and evidence galleries."""

GEOMETRY_METRICS = (
    ('01_Solidity', 'Solidity', 'explain_solidity'),
    ('02_Circularity', 'Circularity', 'explain_circularity'),
    ('03_Feret_Diameter', 'Feret Diameter', 'explain_feret_diameter'),
    ('03b_PCA_Axes', 'PCA Axes', 'explain_pca_axes'),
    ('04_Rectangularity', 'Rectangularity', 'explain_rectangularity'),
    ('05_Skeleton', 'Skeleton', 'explain_skeleton'),
    ('06_Inscribed_Circle', 'Inscribed Circle', 'explain_inscribed_circle'),
    ('07_Convexity_Defects', 'Convexity Defects (Lobes)', 'explain_convexity_defects'),
    ('08_Multi_Scale_Lobes', 'Multi-Scale Lobes', 'explain_multi_scale_lobes'),
    ('09_Visibility_Graph', 'Visibility Graph', 'explain_visibility_graph'),
    ('10_Centrality_Closeness', 'Closeness Centrality', 'explain_centrality_lobes'),
    ('11_Centrality_Betweenness', 'Betweenness Centrality', 'explain_betweenness_bottlenecks'),
    ('12_Lobe_Neck_Structure', 'Lobe-Neck Structure', 'explain_lobe_neck_structure'),
    ('13_Protrusion_Analysis', 'Protrusion Depth and Width', 'explain_protrusion_properties'),
    ('14_Thickness_Heatmap', 'Thickness Heatmap', 'explain_thickness_heatmap'),
    ('15_Curvature_Heatmap', 'Curvature Heatmap', 'explain_curvature_heatmap'),
    ('16_Stress_Heatmap', 'Geometric Stress Proxy', 'explain_mechanical_stress_heatmap'),
    ('17_ECT_Scan_45deg', 'ECT Scan 45 deg', 'explain_ect_scan'),
    ('18_ECT_Scan_90deg', 'ECT Scan 90 deg', 'explain_ect_scan'),
    ('19_ECT_Fingerprint', 'ECT Fingerprint', 'explain_full_ect_fingerprint'),
)

METRIC_COLUMNS = {
    'Lobe Count (Basic)': 'lobe_count', 'Lobe Count (Multi-Scale)': 'lobe_count_multi',
    'ECT Complexity': 'ect_mean', 'Thickness Mean': 'thickness_mean_um',
    'Curvature Mean': 'curvature_mean', 'VG Betweenness': 'vg_betweenness_mean',
    'Ripley L_max': 'ripley_L_max', 'Circularity': 'circularity', 'Solidity': 'solidity',
    'Convexity': 'convexity', 'Aspect Ratio': 'aspect_ratio',
    'Undulation Index': 'undulation_index', 'Lobeyness': 'lobeyness',
    'VG Lobe Count': 'lobe_count_vg', 'VG Neck Count': 'neck_count_vg',
    'Perimeter': 'perimeter_um', 'Feret Diameter': 'feret_diameter_um',
    'LEC Coverage': 'lec_coverage', 'VG Avg Degree': 'vg_avg_degree',
    'VG Density': 'vg_density', 'VG Closeness': 'vg_closeness_mean',
    'VG Degree Skew': 'vg_degree_skew', 'Voronoi Entropy': 'voronoi_entropy',
}

_ALIASES = {'Centrality Profile': '10_Centrality_Closeness', 'ECT Scan': '17_ECT_Scan_45deg', 'Mechanical Stress Map':'16_Stress_Heatmap'}


def geometry_metric(selection):
    selection = _ALIASES.get(selection, selection)
    return next((m for m in GEOMETRY_METRICS if selection in m[:2]), None)


def explain_geometry(explainer, selection, mask):
    metric = geometry_metric(selection)
    if metric is None:
        return None
    key, _, method = metric
    if key == '18_ECT_Scan_90deg':
        data = getattr(explainer, method)(mask, angle=90)
    else:
        data = getattr(explainer, method)(mask)
    if data and key in ('02_Circularity', '06_Inscribed_Circle'):
        data['color'] = 'orange' if key == '02_Circularity' else 'magenta'
        data['linestyle'] = 'dashed'
    return data


def geometry_insight_key(selection):
    metric = geometry_metric(selection)
    if metric is None:
        return selection
    return {'03b_PCA_Axes': 'Aspect Ratio', '10_Centrality_Closeness': 'VG Closeness',
            '11_Centrality_Betweenness': 'VG Betweenness',
            '12_Lobe_Neck_Structure': 'Lobe Length',
            '13_Protrusion_Analysis': 'Protrusion Depth',
            '17_ECT_Scan_45deg': 'ECT Complexity',
            '18_ECT_Scan_90deg': 'ECT Complexity',
            '19_ECT_Fingerprint': 'ECT Complexity'}.get(metric[0], metric[1])
