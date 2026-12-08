# Adapted from the user-provided paper_writing/visual_explainer.py (v2.5.2).
# Kept separate from core.visual_explainer to preserve existing canvas behavior.
# file: core/visual_explainer.py
# -*- coding: utf-8 -*-

"""
Phenotype Visual Explainer (Pro Version)
----------------------------------------
Version: 2.5.2 (Added Exact Geometric Line Segments for Lobe & Neck metrics)
Description: 
    表型可视化解释器。
    该模块旨在通过几何图元（Geometric Primitives）直观展示高维表型指标的计算原理。
    它将抽象的数学特征（如形状熵、拓扑不变量、力学张量代理）转化为
    可被人类理解的视觉证据（Visual Evidence）。

Features:
    - Basic: Contour, Solidity, Circularity, Feret Diameter
    - Advanced: Skeleton (Topological Axis), Convexity Defects (Lobes)
    - Physics-based: Max Inscribed Circle (Mechanical Stress)
    - Network Theory: Visibility Graph, Closeness (Lobes), Betweenness (Bottlenecks)
    - TDA: Euler Characteristic Scan (Topology)
    - Pavement Cell Specific: Lobe-Neck-Junction Correlation, Multi-scale Lobes
    - Curvature heatmap, Thickness heatmap, Multi-angle ECT

Citations:
    - Visibility Graph for Shape Analysis: Vetter et al. (2019)
    - Betweenness Centrality in Spatial Networks: Barthelemy (2011)
    - GraVis: Nowak et al. (2021)
"""

import numpy as np
import cv2
from scipy.spatial import ConvexHull, distance_matrix
from scipy.ndimage import distance_transform_edt
from skimage import morphology
import warnings
from matplotlib import colormaps
import scipy.ndimage as ndimage

try:
    from shapely.geometry import Polygon, LineString, Point, LinearRing
    from shapely.ops import polygonize
    HAS_SHAPELY = True
except ImportError:
    HAS_SHAPELY = False
    print("Warning: Shapely not found. Visibility Graph visualization will be approximated.")

try:
    import networkx as nx
    HAS_NETWORKX = True
except ImportError:
    HAS_NETWORKX = False
    print("Warning: NetworkX not found. Centrality visualization will be skipped.")


class VisualExplainer:
    """
    表型可视化解释器 (Phenotype Visual Explainer)
    """

    def __init__(self, scale_factor=1.0):
        self.scale_factor = scale_factor
        self.pixel_ratio = 1.0 / scale_factor if scale_factor > 0 else 1.0
        self.check_cancel = lambda: None

    def get_contour(self, binary_mask):
        mask_u8 = binary_mask.astype(np.uint8)
        contours, _ = cv2.findContours(mask_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None
        return max(contours, key=len)

    def _get_insight(self, metric_type):
        insights = {
            'Solidity': (
                "📉 [Solidity] Ratio of Area to Convex Hull.\n"
                "• Biology: Indicates the degree of interdigitation in pavement cells.\n"
                "• High (≈1): Simple shapes (e.g., young cells, stomata).\n"
                "• Low (<0.8): Highly lobed cells, suggesting active ROP-GTPase signaling."
            ),
            'Circularity': (
                "🔄 [Circularity] 4π × Area / Perimeter².\n"
                "• Biology: A measure of compactness. Stomata are typically high (>0.9).\n"
                "• Pavement Cells: Decreases as cells expand and form lobes to reduce mechanical stress."
            ),
            'Aspect Ratio': (
                "📏 [Aspect Ratio] Major Axis / Minor Axis.\n"
                "• Biology: Indicates cell elongation direction.\n"
                "• Significance: Oriented elongation often aligns with tissue growth axes or microtubule arrays."
            ),
            'Feret Diameter': (
                "📏 [Feret Diameter] The 'Max Caliper' distance.\n"
                "• Biology: Defines the maximum spatial extent of a cell.\n"
                "• Utility: More robust than 'Major Axis' for irregular, crescent-shaped guard cells."
            ),
            'Undulation Index': (
                "〰️ [Undulation Index] Perimeter / Circumference of eq. circle.\n"
                "• Biology: Directly quantifies the 'waviness' of cell walls.\n"
                "• Function: Enhances mechanical adhesion between cells, preventing tissue tearing under turgor pressure."
            ),
            'Lobeyness': (
                "🧩 [Lobeyness] Pavement Cell Shape Factor.\n"
                "• Biology: Characterizes the puzzle-piece shape.\n"
                "• Mechanism: Driven by localized auxin accumulation and actin cytoskeleton reorganization."
            ),
            'Lobe Count': (
                "🔢 [Lobe Count] Number of protrusions.\n"
                "• Biology: Correlates with cell ploidy levels (DNA content) and developmental stage in many species."
            ),
            'Skeleton': (
                "🦴 [Skeleton] Topological Medial Axis.\n"
                "• Biology: Represents the true 'growth path' or branching structure of complex cells better than simple width/length."
            ),
            'Convexity Defects (Lobes)': (
                "🧬 [Convexity Defects] Deep invaginations (Necks).\n"
                "• Mechanics: These are regions of high mechanical stress accumulation, often reinforced by microtubule bundles."
            ),
            'Voronoi Entropy': (
                "🎲 [Voronoi Entropy] Disorder of spatial arrangement.\n"
                "• Biology: Measures the regularity of stomatal spacing.\n"
                "• Insight: Low entropy implies a strict 'one-cell-spacing' rule; High entropy suggests random distribution or clustering mutants."
            ),
            'Ripley L_max': (
                "📍 [Ripley's L] Clustering Deviation.\n"
                "• Ecology: Quantifies deviation from Random (CSR).\n"
                "• Positive: Clustered (e.g., clustering mutants).\n"
                "• Negative: Dispersed/Regular (typical wild-type stomata)."
            ),
            'LEC Coverage': (
                "💥 [LEC Coverage] Largest Empty Circle / Area.\n"
                "• Mechanics: Proxy for maximum cell wall stress.\n"
                "• Insight: Large open areas (high LEC) are mechanically vulnerable; lobes reduce this value."
            ),
            'Visibility Graph': (
                "🕸️ [Visibility Graph] Shape connectivity.\n"
                "• Math: Maps shape boundary to a network.\n"
                "• Insight: Dense networks correlate with fractal boundaries and high surface-area-to-volume ratios."
            ),
            'VG Betweenness': (
                "🚦 [Betweenness Centrality] Network bottlenecks.\n"
                "• Insight: Highlights 'Neck' regions that act as transport bottlenecks or structural hinges in the cell shape."
            ),
            'VG Closeness': (
                "🎯 [Closeness Centrality] Global visibility.\n"
                "• Insight: Identifies 'Lobe Tips' (high values) which have the most direct line-of-sight to the rest of the cell."
            ),
            'Lobe Length': (
                "📐 [Lobe Length] Distance from lobe tip to neck line.\n"
                "• Biology: Indicates the depth of lobe protrusion.\n"
                "• Significance: Longer lobes suggest more aggressive interdigitation between neighboring cells."
            ),
            'Neck Width': (
                "↔️ [Neck Width] Distance between two adjacent necks.\n"
                "• Biology: Represents the 'gateway' between lobes.\n"
                "• Significance: Narrow necks may indicate sites of mechanical stress concentration."
            ),
            'Protrusion Depth': (
                "⤵️ [Protrusion Depth] Distance from cell wall to lobe tip.\n"
                "• Biology: Measures how far a lobe extends into neighboring cell.\n"
                "• Insight: Deeper protrusions increase cell-cell adhesion surface area."
            ),
            'Protrusion Width at Half Height': (
                "↔️ [Protrusion Width at Half Height] Width at 50% depth.\n"
                "• Biology: Characterizes lobe shape (pointed vs. rounded).\n"
                "• Significance: Pointed lobes may focus mechanical stress; rounded lobes distribute it."
            ),
            'Junction Correlation': (
                "🔗 [Junction Correlation] Association between lobes and tri-cellular junctions.\n"
                "• Biology: Lobes often form at junctions where three cells meet.\n"
                "• Insight: High correlation suggests coordinated growth between neighboring cells."
            ),
            'Curvature Mean': (
                "↩️ [Curvature] Rate of direction change.\n"
                "• Biology: High curvature peaks mark sites of active lobe initiation or outgrowth."
            ),
            'Thickness Mean': (
                "↔️ [Thickness] Local width.\n"
                "• Biology: Uniform thickness is crucial for guard cell function; variation indicates pavement cell heterogeneity."
            ),
            'ECT Complexity': (
                "📶 [ECT] Euler Characteristic Transform.\n"
                "• Math: A topological fingerprint.\n"
                "• Utility: Captures subtle shape features lost by scalar metrics, useful for distinguishing mutant phenotypes."
            )
        }

        key_map = {
            "Lobe Count (Basic)": "Lobe Count",
            "Lobe Count (Multi-Scale)": "Lobe Count",
            "VG Lobe Count": "Lobe Count",
            "Convexity": "Solidity",
            "Mechanical Stress Map": "LEC Coverage",
            "Curvature Heatmap": "Curvature Mean",
            "Thickness Heatmap": "Thickness Mean",
            "Centrality Profile": "VG Closeness",
            "Visibility Graph Betweenness": "VG Betweenness",
            "Multi-Scale Lobes": "Convexity Defects (Lobes)"
        }

        search_key = key_map.get(metric_type, metric_type)
        return insights.get(search_key, f"🔍 Visualizing {metric_type} geometry.")


    def explain_solidity(self, binary_mask):
        cnt = self.get_contour(binary_mask)
        if cnt is None:
            return None

        hull = cv2.convexHull(cnt)
        return {
            'type': 'polygon_comparison',
            'contour': cnt.reshape(-1, 2),
            'hull': hull.reshape(-1, 2),
            'label': 'Solidity: Object Area vs Convex Area',
            'insight': self._get_insight('Solidity')
        }

    def explain_circularity(self, binary_mask):
        cnt = self.get_contour(binary_mask)
        if cnt is None:
            return None

        M = cv2.moments(cnt)
        if M['m00'] == 0:
            return None
        cx = int(M['m10'] / M['m00'])
        cy = int(M['m01'] / M['m00'])

        area = cv2.contourArea(cnt)
        radius = np.sqrt(area / np.pi)

        return {
            'type': 'circle_overlay',
            'center': (cx, cy),
            'radius': radius,
            'contour': cnt.reshape(-1, 2),
            'label': 'Circularity: Deviation from Equivalent Circle',
            'insight': self._get_insight('Circularity')
        }

    def explain_feret_diameter(self, binary_mask):
        cnt = self.get_contour(binary_mask)
        if cnt is None:
            return None

        hull = cv2.convexHull(cnt).reshape(-1, 2)
        if len(hull) < 2:
            return None

        dists = distance_matrix(hull, hull)
        i, j = np.unravel_index(np.argmax(dists), dists.shape)

        p1, p2 = hull[i], hull[j]
        max_dist = dists[i, j]

        return {
            'type': 'line',
            'start': p1,
            'end': p2,
            'value': max_dist / self.scale_factor,
            'label': 'Feret Diameter (Max Caliper)',
            'insight': self._get_insight('Feret Diameter')
        }

    def explain_pca_axes(self, binary_mask):
        """
        提取并可视化 PCA 主成分正交十字轴 (长轴与短轴)
        """
        y_indices, x_indices = np.where(binary_mask)
        if len(x_indices) < 3:
            return None
            
        coords = np.column_stack((x_indices, y_indices))
        centroid = np.mean(coords, axis=0)
        
        try:
            cov = np.cov(coords.T)
            eigenvalues, eigenvectors = np.linalg.eigh(cov)
        except np.linalg.LinAlgError:
            return None
            
        eigenvalues = np.maximum(eigenvalues, 0)
        
        # 4 * sqrt(eigenvalue) 覆盖了约 95% 的空间方差 (2个标准差)
        major_len = 4 * np.sqrt(eigenvalues[1])
        minor_len = 4 * np.sqrt(eigenvalues[0])
        
        v_major = eigenvectors[:, 1]
        v_minor = eigenvectors[:, 0]
        
        # 计算长短轴在图像上的物理投影端点
        major_p1 = centroid + (major_len / 2) * v_major
        major_p2 = centroid - (major_len / 2) * v_major
        
        minor_p1 = centroid + (minor_len / 2) * v_minor
        minor_p2 = centroid - (minor_len / 2) * v_minor
        
        return {
            'type': 'pca_axes',
            'centroid': centroid,
            'major_axis': (major_p1, major_p2),
            'minor_axis': (minor_p1, minor_p2),
            'major_len_um': major_len * self.pixel_ratio,
            'minor_len_um': minor_len * self.pixel_ratio,
            'label': 'PCA Axes (Red=Major, Cyan=Minor)',
            'insight': self._get_insight('Aspect Ratio')
        }

    def explain_visibility_graph(self, binary_mask, num_nodes=36):
        if not HAS_SHAPELY or not HAS_NETWORKX:
            return None

        G, points = self._build_visibility_graph_nx(binary_mask, num_nodes)
        if G is None:
            return None

        try:
            n = len(points)
            degrees = dict(G.degree())
            focus_idx = min(degrees, key=degrees.get)
            focus_point = points[focus_idx]

            visible_edges = []
            invisible_edges = []

            for j in range(n):
                if j == focus_idx:
                    continue
                if G.has_edge(focus_idx, j):
                    visible_edges.append((focus_point, points[j]))
                else:
                    invisible_edges.append((focus_point, points[j]))

            return {
                'type': 'network_overlay_single_source',
                'nodes': points,
                'focus_node': focus_point,
                'visible_edges': visible_edges,
                'invisible_edges': invisible_edges,
                'label': 'Visibility Graph Principle (Single-Source)'
            }
        except Exception as e:
            return None

    def explain_convexity_defects(self, binary_mask, min_depth=2.0):
        cnt = self.get_contour(binary_mask)
        if cnt is None:
            return None

        hull_indices = cv2.convexHull(cnt, returnPoints=False)
        if hull_indices is None or len(hull_indices) < 3:
            return None

        try:
            defects = cv2.convexityDefects(cnt, hull_indices)
            visual_points = []

            if defects is not None:
                for i in range(defects.shape[0]):
                    s, e, f, d = defects[i, 0]
                    far = tuple(cnt[f][0])
                    depth = d / 256.0
                    if depth > min_depth:
                        visual_points.append(far)

            return {
                'type': 'points',
                'points': visual_points,
                'hull_contour': self.get_contour(binary_mask).reshape(-1, 2),
                'marker': 'x',
                'color': 'red',
                'label': f'Convexity Defects (Necks) depth>{min_depth}',
                'insight': self._get_insight('Convexity Defects (Lobes)')
            }
        except:
            return None

    def explain_centrality_lobes(self, binary_mask, num_nodes=60):
        if not HAS_SHAPELY or not HAS_NETWORKX:
            return None

        G, points = self._build_visibility_graph_nx(binary_mask, num_nodes)
        if G is None:
            return None

        try:
            closeness = nx.closeness_centrality(G, distance='length')
            centrality_values = np.array([closeness[i] for i in range(len(points))])

            norm_values = centrality_values / np.max(centrality_values) if np.max(
                centrality_values) > 0 else centrality_values
            colormap = colormaps['viridis']
            colors = colormap(norm_values)[:, :3]

            lobe_indices, neck_indices = self._find_local_extrema_cyclic(centrality_values)

            return {
                'type': 'weighted_graph_nodes',
                'points': points,
                'colors': colors,
                'values': centrality_values,
                'lobe_indices': lobe_indices,
                'neck_indices': neck_indices,
                'label': 'Closeness Centrality (Yellow=High Visibility)',
                'insight': self._get_insight('VG Closeness')
            }
        except Exception as e:
            return None

    def explain_betweenness_bottlenecks(self, binary_mask, num_nodes=60):
        if not HAS_SHAPELY or not HAS_NETWORKX:
            return None

        G, points = self._build_visibility_graph_nx(binary_mask, num_nodes)
        if G is None:
            return None

        try:
            betweenness = nx.betweenness_centrality(G, normalized=True, weight='length')
            bet_values = np.array([betweenness[i] for i in range(len(points))])

            bet_norm = bet_values / np.max(bet_values) if np.max(bet_values) > 0 else bet_values
            colormap = colormaps['magma']
            colors = colormap(bet_norm)[:, :3]

            threshold = np.percentile(bet_values, 90) if len(bet_values) > 0 else 0
            bottleneck_indices = [i for i, v in enumerate(bet_values) if v >= threshold]
            bottleneck_points = points[bottleneck_indices]

            return {
                'type': 'weighted_graph_nodes',
                'points': points,
                'colors': colors,
                'values': bet_values,
                'highlight_points': bottleneck_points,
                'label': 'Betweenness Centrality (Yellow=Bottlenecks)',
                'insight': self._get_insight('VG Betweenness')
            }
        except Exception as e:
            return None

    # =================================================================================
    # 【核心升级区】 修正几何投影与线段返回，供外部渲染器绘制精确坐标线
    # =================================================================================

    def explain_lobe_neck_structure(self, binary_mask, num_nodes=60):
        if not HAS_SHAPELY or not HAS_NETWORKX or cv2 is None:
            return None

        try:
            cnt = self.get_contour(binary_mask)
            if cnt is None:
                return None

            G, points = self._build_visibility_graph_nx(binary_mask, num_nodes)
            if G is None or len(points) < 10:
                return None

            closeness = nx.closeness_centrality(G, distance='length')
            closeness_values = np.array([closeness[i] for i in range(len(points))])

            lobe_indices, neck_indices = self._find_local_extrema_cyclic(closeness_values)

            lobe_points = points[lobe_indices] if len(lobe_indices) > 0 else []
            neck_points = points[neck_indices] if len(neck_indices) > 0 else []

            lobe_length_lines = []   # 用于保存裂片到颈部连线的垂直投影线段
            neck_width_lines = []    # 用于保存相邻颈部之间的连线
            lobe_lengths = []
            neck_widths = []

            for i, neck_idx in enumerate(neck_indices):
                if i == len(neck_indices) - 1:
                    neck1, neck2 = neck_indices[i], neck_indices[0]
                else:
                    neck1, neck2 = neck_indices[i], neck_indices[i + 1]

                # 记录颈宽的线段坐标
                neck_width = np.linalg.norm(points[neck1] - points[neck2])
                neck_widths.append(neck_width * self.pixel_ratio)
                neck_width_lines.append((points[neck1], points[neck2]))

                if neck2 > neck1:
                    between_nodes = list(range(neck1, neck2 + 1))
                else:
                    between_nodes = list(range(neck1, len(points))) + list(range(0, neck2 + 1))

                lobe_in_between = [l for l in lobe_indices if l in between_nodes]

                for lobe_idx in lobe_in_between:
                    # 计算垂直投影和真实距离
                    lobe_length, proj_point = self._calculate_lobe_length(
                        points[neck1], points[neck2], points[lobe_idx]
                    )
                    lobe_lengths.append(lobe_length * self.pixel_ratio)
                    # 记录真实长度垂直投影线用于绘图
                    lobe_length_lines.append((points[lobe_idx], proj_point))

            return {
                'type': 'lobe_neck_structure',
                'contour': cnt.reshape(-1, 2),
                'lobe_points': lobe_points,
                'neck_points': neck_points,
                'lobe_length_lines': lobe_length_lines,  # 注入投影线段
                'neck_width_lines': neck_width_lines,    # 注入颈宽线段
                'lobe_lengths': lobe_lengths,
                'neck_widths': neck_widths,
                'lobe_length_mean': np.mean(lobe_lengths) if lobe_lengths else 0,
                'neck_width_mean': np.mean(neck_widths) if neck_widths else 0,
                'label': 'Lobe-Neck Structure (Blue=Lobes, Red=Necks)',
                'insight': self._get_insight('Lobe Length') + "\n" + self._get_insight('Neck Width')
            }

        except Exception as e:
            return None

    def _calculate_lobe_length(self, neck1_pos, neck2_pos, lobe_pos):
        """同时返回投影长度值与投影点（垂足）物理坐标"""
        neck1 = np.array(neck1_pos)
        neck2 = np.array(neck2_pos)
        lobe = np.array(lobe_pos)

        line_vec = neck2 - neck1
        line_len = np.linalg.norm(line_vec)

        if line_len == 0:
            return 0, neck1

        point_vec = lobe - neck1
        proj_len = np.dot(point_vec, line_vec) / line_len
        proj_len = np.clip(proj_len, 0, line_len)
        proj_point = neck1 + (proj_len / line_len) * line_vec

        length = np.linalg.norm(lobe - proj_point)
        return length, proj_point

    def explain_protrusion_properties(self, binary_mask, num_nodes=60):
        if not HAS_SHAPELY or not HAS_NETWORKX or cv2 is None:
            return None

        try:
            G, points = self._build_visibility_graph_nx(binary_mask, num_nodes)
            if G is None:
                return None

            closeness = nx.closeness_centrality(G, distance='length')
            closeness_values = np.array([closeness[i] for i in range(len(points))])
            lobe_indices, neck_indices = self._find_local_extrema_cyclic(closeness_values)

            dist_map = distance_transform_edt(binary_mask)

            protrusion_depths = []
            protrusion_widths = []
            depth_points = []
            width_lines = []

            for lobe_idx in lobe_indices:
                lobe_point = points[lobe_idx].astype(int)
                if 0 <= lobe_point[0] < dist_map.shape[0] and 0 <= lobe_point[1] < dist_map.shape[1]:
                    depth = dist_map[lobe_point[0], lobe_point[1]]
                    protrusion_depths.append(depth * self.pixel_ratio)

                    for i, neck_idx in enumerate(neck_indices):
                        if i == len(neck_indices) - 1:
                            neck1, neck2 = neck_indices[i], neck_indices[0]
                        else:
                            neck1, neck2 = neck_indices[i], neck_indices[i + 1]

                        if neck2 > neck1:
                            between_nodes = list(range(neck1, neck2 + 1))
                        else:
                            between_nodes = list(range(neck1, len(points))) + list(range(0, neck2 + 1))

                        if lobe_idx in between_nodes and depth > 0:
                            neck_vec = points[neck2] - points[neck1]
                            if np.linalg.norm(neck_vec) > 0:
                                perp_vec = np.array([-neck_vec[1], neck_vec[0]])
                                perp_vec = perp_vec / np.linalg.norm(perp_vec)

                                half_depth_point = lobe_point - (perp_vec * depth / 2).astype(int)
                                if 0 <= half_depth_point[0] < dist_map.shape[0] and 0 <= half_depth_point[1] < dist_map.shape[1]:
                                    width = dist_map[half_depth_point[0], half_depth_point[1]] * 2
                                    protrusion_widths.append(width * self.pixel_ratio)
                                    depth_points.append(lobe_point)
                                    width_lines.append((lobe_point, half_depth_point))
                            break

            return {
                'type': 'protrusion_analysis',
                'contour': self.get_contour(binary_mask).reshape(-1, 2),
                'depth_points': depth_points,
                'depth_values': protrusion_depths,
                'width_lines': width_lines,
                'width_values': protrusion_widths,
                'depth_mean': np.mean(protrusion_depths) if protrusion_depths else 0,
                'width_mean': np.mean(protrusion_widths) if protrusion_widths else 0,
                'label': 'Protrusion Depth (Red) & Width at Half Height (Green)',
                'insight': self._get_insight('Protrusion Depth') + "\n" + self._get_insight('Protrusion Width at Half Height')
            }

        except Exception as e:
            return None

    def _find_local_extrema_cyclic(self, values):
        n = len(values)
        if n < 4:
            return [], []

        extended = np.concatenate([values[-2:], values, values[:2]])
        minima = []
        maxima = []

        for i in range(2, n + 2):
            if extended[i] < extended[i - 1] and extended[i] < extended[i + 1]:
                minima.append(i - 2)
            if extended[i] > extended[i - 1] and extended[i] > extended[i + 1]:
                maxima.append(i - 2)

        return np.array(minima), np.array(maxima)

    def _build_visibility_graph_nx(self, binary_mask, num_nodes=60):
        contours, _ = cv2.findContours(binary_mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        if not contours:
            return None, None

        cnt = max(contours, key=len).squeeze()
        if len(cnt.shape) != 2 or len(cnt) < 3:
            return None, None

        contour_length = len(cnt)
        if contour_length > num_nodes:
            indices = np.round(np.linspace(0, contour_length - 1, num_nodes)).astype(int)
            indices = np.unique(indices)
            points = cnt[indices].reshape(-1, 2)
        else:
            points = cnt.reshape(-1, 2)

        n = len(points)
        if n < 3:
            return None, None

        if HAS_SHAPELY:
            poly_geom = Polygon(points.astype(float))
            if not poly_geom.is_valid:
                poly_geom = poly_geom.buffer(0)
            boundary = poly_geom.boundary

            G = nx.Graph()
            for i in range(n):
                G.add_node(i, pos=(points[i][0], points[i][1]))

            cases = ['FFFF0F212', '0FFF0F212', '1FFF0F212', 'F0FF0F212',
                     '00FF0F212', '10FF0F212', 'F1FF0F212']

            for i in range(n):
                for j in range(i + 1, n):
                    p1, p2 = points[i], points[j]
                    dist = np.linalg.norm(p1 - p2)

                    if abs(i - j) == 1 or abs(i - j) == n - 1:
                        G.add_edge(i, j, length=dist)
                        continue

                    line = LineString([p1, p2])
                    de9im = line.relate(poly_geom)

                    if de9im in cases:
                        intersection = boundary.intersection(line)

                        def _intersection_len_safe(inter):
                            if hasattr(inter, 'geoms'):
                                return len(inter.geoms)
                            if hasattr(inter, 'coords'):
                                return len(inter.coords)
                            return 1

                        if de9im == '10FF0F212' and _intersection_len_safe(intersection) <= 3:
                            G.add_edge(i, j, length=dist)
                        elif de9im == 'F1FF0F212' and intersection.geom_type == 'LineString':
                            G.add_edge(i, j, length=dist)
                        elif de9im in cases[:5]:
                            G.add_edge(i, j, length=dist)

            return G, points
        else:
            G = nx.Graph()
            for i in range(n):
                G.add_node(i, pos=(points[i][0], points[i][1]))

            for i in range(n):
                j = (i + 1) % n
                dist = np.linalg.norm(points[i] - points[j])
                G.add_edge(i, j, length=dist)

            return G, points

    def explain_ect_scan(self, binary_mask, angle=45):
        cnt = self.get_contour(binary_mask)
        if cnt is None:
            return None

        try:
            h, w = binary_mask.shape
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            rotated_mask = cv2.warpAffine(binary_mask.astype(np.uint8), M, (w, h))

            scan_lines = []
            grid_spacing = 15

            y_idxs, x_idxs = np.where(rotated_mask > 0)
            if len(y_idxs) == 0:
                return None
            min_y, max_y = np.min(y_idxs), np.max(y_idxs)

            for y in range(min_y, max_y, grid_spacing):
                row = rotated_mask[y, :]
                padded = np.pad(row, (1, 1), mode='constant')
                diff = np.diff(padded.astype(int))
                starts = np.where(diff == 1)[0]
                ends = np.where(diff == -1)[0]

                for s, e in zip(starts, ends):
                    p1_rot = np.array([s, y])
                    p2_rot = np.array([e, y])
                    scan_lines.append((p1_rot, p2_rot))

            inv_M = cv2.getRotationMatrix2D(center, -angle, 1.0)
            segments_original_space = []

            if scan_lines:
                points_rot = np.array(scan_lines).reshape(-1, 1, 2)
                points_original = cv2.transform(points_rot.astype(np.float32), inv_M)
                points_flat = points_original.reshape(-1, 2)
                for i in range(0, len(points_flat), 2):
                    segments_original_space.append((points_flat[i], points_flat[i + 1]))

            return {
                'type': 'multi_line',
                'lines': segments_original_space,
                'color': (1.0, 0.65, 0.0, 0.8),
                'label': f'ECT Scan @ {angle}°'
            }
        except Exception as e:
            return None

    def explain_curvature_heatmap(self, binary_mask):
        if cv2 is None:
            return None
        try:
            contours, _ = cv2.findContours(binary_mask.astype(np.uint8),
                                           cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            if not contours:
                return None

            cnt = max(contours, key=len).squeeze()
            if len(cnt) < 5:
                return None

            curvatures = []
            for i in range(len(cnt)):
                p1 = cnt[i - 2]
                p2 = cnt[i - 1]
                p3 = cnt[i % len(cnt)]
                v1 = p2 - p1
                v2 = p3 - p2
                angle = np.arctan2(v2[1], v2[0]) - np.arctan2(v1[1], v1[0])
                curvatures.append(np.abs(angle))

            curv_norm = np.array(curvatures) / np.max(curvatures) if np.max(
                curvatures) > 0 else np.zeros_like(curvatures)
            colormap = colormaps['jet']
            colors = colormap(curv_norm)[:, :3]

            return {
                'type': 'colored_contour',
                'points': cnt,
                'colors': colors,
                'label': 'Curvature Heatmap (Red=High, Blue=Low)'
            }
        except:
            return None

    def explain_thickness_heatmap(self, binary_mask):
        """可视化内部厚度分布（恢复稳定版）"""
        try:
            dist_map = distance_transform_edt(binary_mask)
            max_d = np.max(dist_map)
            dist_norm = dist_map / max_d if max_d > 0 else dist_map
            
            colormap = colormaps['viridis']
            heatmap = colormap(dist_norm)[:, :, :3]
            heatmap[binary_mask == 0] = [0, 0, 0]

            return {
                'type': 'heatmap_overlay',
                'heatmap': heatmap,
                'label': 'Thickness Heatmap'
            }
        except: return None

    def explain_full_ect_fingerprint(self, binary_mask, num_angles=36):
        if cv2 is None:
            return None
        try:
            ect_curves = []
            angles = np.linspace(0, 180, num_angles, endpoint=False)
            img_uint8 = binary_mask.astype(np.uint8)

            for angle in angles:
                self.check_cancel()
                M = cv2.getRotationMatrix2D(
                    (img_uint8.shape[1] / 2, img_uint8.shape[0] / 2), angle, 1)
                rotated = cv2.warpAffine(img_uint8, M, (img_uint8.shape[1],
                                                         img_uint8.shape[0]),
                                          flags=cv2.INTER_NEAREST)
                ec_profile = []
                for row in rotated:
                    runs = np.count_nonzero(
                        np.diff(np.concatenate(([0], row, [0]))) != 0) // 2
                    ec_profile.append(runs)
                ect_curves.append(ec_profile)

            max_len = max(len(p) for p in ect_curves)
            ect_matrix = np.array([p + [0] * (max_len - len(p)) for p in ect_curves])

            ect_norm = ect_matrix / np.max(ect_matrix) if np.max(ect_matrix) > 0 else ect_matrix
            colormap = colormaps['plasma']
            fingerprint = colormap(ect_norm)[:, :, :3]

            return {
                'type': 'fingerprint_heatmap',
                'matrix': fingerprint,
                'axes': {'x': 'Scan Position', 'y': 'Angle (deg)'},
                'label': 'ECT Fingerprint (High χ = Complex)'
            }
        except:
            return None

    def explain_multi_scale_lobes(self, binary_mask, thresholds=[2, 4, 8]):
        if cv2 is None:
            return None
        try:
            contours, _ = cv2.findContours(binary_mask.astype(np.uint8),
                                           cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not contours:
                return None

            cnt = max(contours, key=len)
            hull_indices = cv2.convexHull(cnt, returnPoints=False)
            if hull_indices is None or len(hull_indices) < 3:
                return None

            defects = cv2.convexityDefects(cnt, hull_indices)
            lobe_points_multi = {thresh: [] for thresh in thresholds}

            if defects is not None:
                for thresh in thresholds:
                    for i in range(defects.shape[0]):
                        s, e, f, d = defects[i, 0]
                        depth = d / 256.0
                        if depth > thresh:
                            far = tuple(cnt[f][0])
                            lobe_points_multi[thresh].append(far)

            return {
                'type': 'multi_points',
                'points_dict': lobe_points_multi,
                'colors': {2: 'green', 4: 'yellow', 8: 'red'},
                'label': 'Multi-Scale Lobes (Green=Shallow, Red=Deep)',
                'insight': self._get_insight('Multi-Scale Lobes')
            }
        except:
            return None

    def explain_mechanical_stress_heatmap(self, binary_mask):
        """可视化机械应力代理热图（恢复基础掩码形态，平滑边缘热点）"""
        try:
            dist_map = distance_transform_edt(binary_mask)
            contours, _ = cv2.findContours(binary_mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            if not contours: return None
            cnt = max(contours, key=len).squeeze()
            
            curvatures = []
            for i in range(len(cnt)):
                p1, p2, p3 = cnt[i - 2], cnt[i - 1], cnt[i % len(cnt)]
                v1, v2 = p2 - p1, p3 - p2
                angle = np.arctan2(v2[1], v2[0]) - np.arctan2(v1[1], v1[0])
                curvatures.append(np.abs(angle))

            stress_map = np.zeros_like(dist_map, dtype=np.float32)
            
            # 将应力赋予细胞边缘
            for idx, point in enumerate(cnt):
                x, y = point
                thickness = dist_map[y, x] if dist_map[y, x] > 0 else 1
                stress_map[y, x] = curvatures[idx] / thickness

            # 适度膨胀和模糊，让边缘热点向内发散，不至于只是细线
            stress_map = ndimage.maximum_filter(stress_map, size=7)
            stress_map = ndimage.gaussian_filter(stress_map, sigma=3)
            
            stress_map[binary_mask == 0] = 0

            max_stress = np.max(stress_map)
            if max_stress > 0:
                # 幂次平滑：提亮中低应力过渡区，避免视觉断层
                stress_norm = (stress_map / max_stress) ** 0.6
            else:
                stress_norm = stress_map

            # 采用 'jet' 色带：内部无应力区会被渲染为深蓝色，从而完整勾勒出细胞的整体几何轮廓
            colormap = colormaps['jet']
            heatmap = colormap(stress_norm)[:, :, :3]
            
            # 严格清除细胞外部的颜色
            heatmap[binary_mask == 0] = [0, 0, 0]

            return {
                'type': 'heatmap_overlay',
                'heatmap': heatmap,
                'label': 'Stress Heatmap',
                'insight': self._get_insight('Mechanical Stress Map')
            }
        except: return None

    def explain_skeleton(self, binary_mask):
        try:
            skeleton = morphology.skeletonize(binary_mask)
            y_idxs, x_idxs = np.where(skeleton)
            if len(x_idxs) == 0:
                return None
            points = np.column_stack((x_idxs, y_idxs))

            return {
                'type': 'points_cloud',
                'points': points,
                'color': 'magenta',
                'marker_size': 1,
                'label': 'Skeleton: Topological Structure'
            }
        except:
            return None

    def explain_inscribed_circle(self, binary_mask):
        try:
            dist_map = distance_transform_edt(binary_mask)
            max_dist = np.max(dist_map)
            if max_dist <= 0:
                return None
            cy, cx = np.unravel_index(np.argmax(dist_map), dist_map.shape)

            return {
                'type': 'circle_overlay',
                'center': (cx, cy),
                'radius': max_dist,
                'color': 'yellow',
                'linestyle': 'dashed',
                'label': 'Max Inscribed Circle (Stress Hotspot)',
                'insight': self._get_insight('LEC Coverage')
            }
        except:
            return None

    def explain_rectangularity(self, binary_mask):
        cnt = self.get_contour(binary_mask)
        if cnt is None:
            return None
        try:
            rect = cv2.minAreaRect(cnt)
            box = cv2.boxPoints(rect)
            box = np.asarray(box, dtype=np.intp)
            return {
                'type': 'polygon_overlay',
                'points': box,
                'color': 'cyan',
                'label': 'Min Area Rectangle'
            }
        except:
            return None
