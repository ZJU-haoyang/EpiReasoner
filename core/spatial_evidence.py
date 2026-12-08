# Adapted from the user-provided fig3c_vector.py; original rendering preserved.
# -*- coding: utf-8 -*-
"""
Global Plant Phenotype Spatial Visualizer (Pure White Vector-Style Edition)
-----------------------------------------
功能: 
1. 提取视场级别的群体生态图式与多细胞拓扑约束网络。
2. 【视觉重构】彻底移除显微背景，构建纯白矢量画布，使用莫兰迪色系填充细胞。
3. 【高对比配色】采用 Nature 级高对比度暗色系线条，精准表达拓扑关系。
4. 【无损输出】全量输出 PNG 格式，确保出版级线条质量。
5. 【增强版】红色线（违规簇生）采用加粗+鲜艳红色，确保视觉突出。
"""

import cv2
import numpy as np
import os
from scipy.spatial import Delaunay, QhullError

def _write_png(path, image):
    ok, encoded = cv2.imencode('.png', image)
    if not ok:
        raise IOError(f'Cannot encode PNG: {path}')
    encoded.tofile(path)


class SpatialEvidenceRenderer:
    def __init__(self, shape, annotations, output_dir, check_cancel=lambda: None, background_image=None):
        self.h, self.w = shape
        self.annotations = annotations
        self.output_dir = str(output_dir)
        os.makedirs(self.output_dir, exist_ok=True)
        self.scale_factor = max(self.h, self.w) / 1000.0
        self.base_line_width = max(2, int(2.0 * self.scale_factor))
        self.background_image = background_image
        self.white_canvas = (np.full((self.h, self.w, 3), 255, np.uint8)
                             if background_image is None else background_image.copy())
        self.check_cancel = check_cancel
        self.summary = {'violation_pairs': 0, 'normal_pairs': 0, 'loose_pairs': 0,
                        'unconnected_pairs': 0, 'spacing_pairs': 0, 'junction_count': 0,
                        'matched_apertures': 0}
        self.spacing_pairs = []
        self.junctions = []
        self.matches = []
        self._load_annotations()

    def _load_annotations(self):
        data = self.annotations
            
        self.stomata = []
        self.pavement_cells = []
        self.apertures = []
        
        for obj in data.get('objects', []):
            cat = obj.get('category', '').lower()
            seg = obj.get('segmentation', [])
            if not seg: continue
            
            pts = np.array(seg, dtype=np.int32).reshape((-1, 1, 2))
            M = cv2.moments(pts)
            if M['m00'] == 0: continue
            cx = int(M['m10'] / M['m00'])
            cy = int(M['m01'] / M['m00'])
            item = {'points': pts, 'centroid': obj.get('centroid', (cx, cy)),
                    'contours': [np.asarray(p, np.int32).reshape(-1, 1, 2) for p in obj.get('contours', [pts])],
                    'instance_id': obj.get('instance_id', len(self.stomata) + len(self.pavement_cells) + len(self.apertures) + 1),
                    'area_px': obj.get('area_px', cv2.contourArea(pts))}
            
            if cat in ['stoma', 'stomatal']:
                self.stomata.append(item)
            elif cat in ['pavement-cell', 'pavement_cell', 'pavement']:
                self.pavement_cells.append(item)
            elif cat in ['area', 'aperture', 'pore']:
                self.apertures.append(item)

        print(f"Data loaded: pavement cells ({len(self.pavement_cells)}), stomata ({len(self.stomata)})")

    def _get_odd_kernel_size(self, base_size):
        size = int(base_size * self.scale_factor)
        size = max(3, size)
        return size if size % 2 != 0 else size + 1

    def _draw_dashed_line(self, img, pt1, pt2, color, thickness=1, gap=10):
        dist = np.linalg.norm(np.array(pt1) - np.array(pt2))
        if dist == 0: return
        points = []
        for i in np.arange(0, dist, gap):
            r = i / dist
            x = int(pt1[0] * (1 - r) + pt2[0] * r)
            y = int(pt1[1] * (1 - r) + pt2[1] * r)
            points.append((x, y))
        points.append((int(pt2[0]), int(pt2[1])))
        for i in range(0, len(points) - 1, 2):
            cv2.line(img, points[i], points[i+1], color, thickness, cv2.LINE_AA)

    def _draw_line_with_glow(self, img, pt1, pt2, color, thickness, glow_radius=2):
        """绘制带光晕效果的线条，增强与背景的分离度（矢量风格使用灰色光晕）"""
        # 先绘制较粗的光晕层（浅灰色）
        glow_color = (220, 220, 220)
        cv2.line(img, pt1, pt2, glow_color, thickness + glow_radius * 2, cv2.LINE_AA)
        # 再绘制主线条
        cv2.line(img, pt1, pt2, color, thickness, cv2.LINE_AA)

    def _build_cellular_adjacency_graph(self):
        print("Building the cell adjacency graph...")
        label_map = np.zeros((self.h, self.w), dtype=np.int32)
        
        current_id = 1
        self.stoma_ids = []
        self.pavement_ids = set()
        
        for s in self.stomata:
            cv2.fillPoly(label_map, s.get('contours', [s['points']]), current_id)
            self.stoma_ids.append(current_id)
            current_id += 1
            
        for p in self.pavement_cells:
            cv2.fillPoly(label_map, p.get('contours', [p['points']]), current_id)
            self.pavement_ids.add(current_id)
            current_id += 1
            
        kernel_size = self._get_odd_kernel_size(15) 
        kernel = np.ones((kernel_size, kernel_size), np.uint8)
        self.adjacency_graph = {i: set() for i in range(1, current_id)}
        
        for cid, cell in enumerate(self.stomata + self.pavement_cells, 1):
            self.check_cancel()
            x0, y0, x1, y1 = self._cell_window(cell, kernel_size // 2)
            region = label_map[y0:y1, x0:x1]
            cell_mask = (region == cid).astype(np.uint8)
            dilated = cv2.dilate(cell_mask, kernel)
            neighbors = np.unique(region[dilated > 0])
            for n in neighbors:
                if n != 0 and n != cid:
                    self.adjacency_graph[cid].add(n)

    def _cell_window(self, cell, padding):
        """Limit morphology to the exact support plus its kernel halo."""
        points = np.concatenate(cell.get('contours', [cell['points']]), axis=0)
        x, y, w, h = cv2.boundingRect(points)
        return max(0, x-padding), max(0, y-padding), min(self.w, x+w+padding), min(self.h, y+h+padding)

    def _get_pavement_cell_distance(self, stoma_id_A, stoma_id_B):
        queue = [(stoma_id_A, 0)]
        visited = set([stoma_id_A])
        while queue:
            curr, count = queue.pop(0)
            for neighbor in self.adjacency_graph[curr]:
                if neighbor == stoma_id_B:
                    return count
                if neighbor in self.pavement_ids and neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, count + 1))
        return -1 

    def _draw_base_cells(self, canvas):
        """在白底上绘制细胞的基础填充与轮廓"""
        # 铺板细胞：淡灰蓝填充，深灰边框
        for p in self.pavement_cells:
            self._fill_cell(canvas, p.get('contours', [p['points']]), (245, 240, 235))
            cv2.drawContours(canvas, p.get('contours', [p['points']]), -1, (180, 180, 180), max(1, self.base_line_width - 1), cv2.LINE_AA)
        
        # 气孔：极淡的绿色填充，深森林绿边框
        for s in self.stomata:
            self._fill_cell(canvas, s.get('contours', [s['points']]), (230, 245, 230))
            cv2.drawContours(canvas, s.get('contours', [s['points']]), -1, (34, 139, 34), self.base_line_width, cv2.LINE_AA)

    def _fill_cell(self, canvas, contours, color):
        if self.background_image is None:
            cv2.fillPoly(canvas, contours, color)
        else:
            support = np.zeros(canvas.shape[:2], np.uint8)
            cv2.fillPoly(support, contours, 1)
            inside = support.astype(bool)
            canvas[inside] = (canvas[inside]*.8 + np.array(color)*.2).astype(np.uint8)

    def generate_stomatal_voronoi(self):
        """生成基于单细胞间隔规则的图谱 (Pure Vector Style - 增强版)"""
        if len(self.stomata) < 1: 
            print("No stomata detected. Skipping spacing analysis.")
            return
        self._build_cellular_adjacency_graph()
        print("\nMeasuring stomatal spacing and rendering...")
        
        canvas = self.white_canvas.copy()
        self._draw_base_cells(canvas)
        
        centroids = np.array([s['centroid'] for s in self.stomata])
        
        # 气孔中心锚点：深灰色实心点（增强版：添加光晕）
        for s in self.stomata:
            pt = tuple(s['centroid'])
            core_r = max(4, int(4 * self.scale_factor))
            halo_r = core_r + max(2, int(2 * self.scale_factor))
            # 浅灰色光晕
            cv2.circle(canvas, pt, halo_r, (220, 220, 220), -1, cv2.LINE_AA)
            # 核心点（深灰色）
            cv2.circle(canvas, pt, core_r, (50, 50, 50), -1, cv2.LINE_AA)
            # 外圈浅边
            cv2.circle(canvas, pt, core_r + 1, (200, 200, 200), 1, cv2.LINE_AA)

        try:
            tri = Delaunay(centroids)
            edges = set()
            for simplex in tri.simplices:
                edges.add(tuple(sorted([simplex[0], simplex[1]])))
                edges.add(tuple(sorted([simplex[1], simplex[2]])))
                edges.add(tuple(sorted([simplex[2], simplex[0]])))
        except QhullError:
            # Delaunay is undefined for two points / collinear centers: use adjacent centers.
            order = np.argsort(centroids[:, np.argmax(np.ptp(centroids, axis=0))], kind='stable')
            edges = {tuple(sorted((int(a), int(b)))) for a, b in zip(order[:-1], order[1:])}
        except ValueError:
            edges = set()

        edge_lengths = [np.linalg.norm(centroids[e[0]] - centroids[e[1]]) for e in edges]
        max_valid_length = np.mean(edge_lengths) + 2.0 * np.std(edge_lengths) if edge_lengths else float('inf')
        
        cluster_violations = 0 
        normal_spacing = 0     
        loose_spacing = 0      
        dash_gap = max(6, int(15 * self.scale_factor)) 
        
        # 白底高对比度配色 (BGR格式)
        COLOR_VIOLATION = (30, 30, 200)           # 深红色（备用）
        COLOR_VIOLATION_INTENSE = (20, 20, 255)   # 鲜艳红色，用于违规簇生
        COLOR_NORMAL = (0, 100, 220)              # 深橙色/金色
        COLOR_LOOSE = (180, 100, 0)               # 深天蓝
        
        # 光晕半径（增强线条分离度）
        glow_radius = max(2, int(2 * self.scale_factor))
        
        for e in edges:
            self.check_cancel()
            idxA, idxB = e[0], e[1]
            pt1, pt2 = tuple(centroids[idxA]), tuple(centroids[idxB])
            
            if np.linalg.norm(np.array(pt1) - np.array(pt2)) > max_valid_length:
                continue
                
            stoma_id_A = self.stoma_ids[idxA]
            stoma_id_B = self.stoma_ids[idxB]
            pavement_count = self._get_pavement_cell_distance(stoma_id_A, stoma_id_B)
            
            self.spacing_pairs.append({'stoma_a': self.stomata[idxA]['instance_id'],
                                       'stoma_b': self.stomata[idxB]['instance_id'],
                                       'pavement_cells_between': pavement_count,
                                       'distance_px': float(np.linalg.norm(centroids[idxA] - centroids[idxB]))})
            if pavement_count == 0:
                # 红色线：加粗 + 更饱和的红色 + 光晕，突出违规簇生
                line_width = self.base_line_width + 2
                # 使用更鲜艳的红色
                self._draw_line_with_glow(canvas, pt1, pt2, COLOR_VIOLATION_INTENSE, line_width, glow_radius)
                cluster_violations += 1
            elif pavement_count == 1:
                # 金色线：正常线宽
                line_width = self.base_line_width
                cv2.line(canvas, pt1, pt2, COLOR_NORMAL, line_width, cv2.LINE_AA)
                normal_spacing += 1
            elif pavement_count >= 2:
                # 蓝色虚线：正常线宽
                line_width = self.base_line_width
                self._draw_dashed_line(canvas, pt1, pt2, COLOR_LOOSE, line_width, dash_gap)
                loose_spacing += 1

        self.summary.update(violation_pairs=cluster_violations, normal_pairs=normal_spacing,
                            loose_pairs=loose_spacing,
                            unconnected_pairs=sum(p['pavement_cells_between'] < 0 for p in self.spacing_pairs),
                            spacing_pairs=len(self.spacing_pairs))
        base_name = "01_Global_Stomatal_Spacing_Rule"
        # 强制保存为无损 PNG
        _write_png(os.path.join(self.output_dir, f"{base_name}.png"), canvas)
        print(f"  -> Spacing map saved to: {self.output_dir}/{base_name}.png")
        
        connected = cluster_violations + normal_spacing + loose_spacing
        self.summary['violation_rate'] = cluster_violations / connected if connected else None
        report = (
            "One-cell spacing analysis (segmentation-derived topology)\n"
            f"Contact / zero intervening cells: {cluster_violations}\n"
            f"One intervening pavement cell: {normal_spacing}\n"
            f"Two or more intervening cells: {loose_spacing}\n"
            f"No pavement-only path: {self.summary['unconnected_pairs']}\n"
            "Candidate pairs: Delaunay edges, excluding lengths above mean + 2 SD.\n"
            "Adjacency uses the reference script's resolution-scaled dilation.\n"
            "Counts depend on segmentation quality; they do not establish a genotype.\n"
        )
        with open(os.path.join(self.output_dir, '00_Developmental_Rule_Report.txt'), 'w', encoding='utf-8') as f:
            f.write(report)

    def generate_tricellular_junctions(self):
        """提取与渲染铺板细胞的三叉力学连接点 (纯白背景渲染)"""
        if not self.pavement_cells: 
            print("No pavement cells detected. Skipping junction rendering.")
            return
        print("\nComputing pavement cell junctions...")
        
        grad_kernel = np.ones((self._get_odd_kernel_size(3), self._get_odd_kernel_size(3)), np.uint8)
        dilate_kernel = np.ones((self._get_odd_kernel_size(5), self._get_odd_kernel_size(5)), np.uint8)
        boundary_accumulator = np.zeros((self.h, self.w), dtype=np.uint16)
        
        for pc in self.pavement_cells:
            self.check_cancel()
            halo = grad_kernel.shape[0]//2 + dilate_kernel.shape[0]//2
            x0, y0, x1, y1 = self._cell_window(pc, halo)
            cell_mask = np.zeros((y1-y0, x1-x0), dtype=np.uint8)
            local_contours = [c - [x0, y0] for c in pc.get('contours', [pc['points']])]
            cv2.fillPoly(cell_mask, local_contours, 1)
            boundary = cv2.morphologyEx(cell_mask, cv2.MORPH_GRADIENT, grad_kernel)
            boundary_accumulator[y0:y1, x0:x1] += cv2.dilate(boundary, dilate_kernel, iterations=1)
            
        junction_mask = (boundary_accumulator >= 3).astype(np.uint8)
        num_labels, _, stats, centroids = cv2.connectedComponentsWithStats(junction_mask, connectivity=8)
        
        canvas = self.white_canvas.copy()
        self._draw_base_cells(canvas)
        
        core_r = max(3, int(4 * self.scale_factor))
        halo_r = core_r + max(2, int(2 * self.scale_factor))
        
        area_min, area_max = 5 * (self.scale_factor ** 2), 1500 * (self.scale_factor ** 2)
        junction_count = 0
        
        for i in range(1, num_labels):
            if area_min < stats[i, cv2.CC_STAT_AREA] < area_max:
                junction_count += 1
                self.junctions.append({'x_px': float(centroids[i][0]), 'y_px': float(centroids[i][1]), 'region_area_px': int(stats[i, cv2.CC_STAT_AREA])})
                pt = (int(centroids[i][0]), int(centroids[i][1]))
                # 浅灰色光晕
                cv2.circle(canvas, pt, halo_r, (220, 220, 220), -1, cv2.LINE_AA)
                # 绘制连接点：暗紫红色，增强力学枢纽的视觉重量
                cv2.circle(canvas, pt, core_r, (139, 0, 139), -1, cv2.LINE_AA)
                # 外圈浅边
                cv2.circle(canvas, pt, core_r + 1, (200, 200, 200), 1, cv2.LINE_AA)
                
        self.summary["junction_count"] = junction_count
        _write_png(os.path.join(self.output_dir, "02_Tricellular_Junctions.png"), canvas)
        print(f"  -> Detected and rendered {junction_count} junctions.")

    def generate_aperture_stoma_overlay(self):
        """保卫细胞与气孔开口的嵌套匹配 (局部无损切片)"""
        if not self.stomata or not self.apertures: 
            print("No stomata or apertures available. Skipping matched crops.")
            return
        padding = int(50 * self.scale_factor)
        
        for i, stoma in enumerate(self.stomata):
            self.check_cancel()
            stoma_poly = stoma['points']
            matched_aperture = next((ap for ap in self.apertures if cv2.pointPolygonTest(stoma_poly, ap['centroid'], False) >= 0), None)
            if not matched_aperture: continue
                
            self.matches.append({'stoma_id': stoma['instance_id'],
                                 'aperture_id': matched_aperture['instance_id'],
                                 'stoma_area_px': stoma['area_px'],
                                 'aperture_area_px': matched_aperture['area_px'],
                                 'aperture_ratio': matched_aperture['area_px'] / stoma['area_px']})
            self.summary['matched_apertures'] = len(self.matches)
            ap_poly = matched_aperture['points']
            x, y, w, h = cv2.boundingRect(stoma_poly)
            x_min, y_min = max(0, x - padding), max(0, y - padding)
            x_max, y_max = min(self.w, x + w + padding), min(self.h, y + h + padding)
            
            roi_h, roi_w = y_max - y_min, x_max - x_min
            # 构建局部的白色画布
            roi_canvas = (np.full((roi_h, roi_w, 3), 255, np.uint8) if self.background_image is None
                          else self.background_image[y_min:y_max, x_min:x_max].copy())
            
            stoma_poly_roi = stoma_poly - [x_min, y_min]
            ap_poly_roi = ap_poly - [x_min, y_min]
            
            # 气孔复合体：淡绿色填充，森林绿轮廓
            self._fill_cell(roi_canvas, [stoma_poly_roi], (230, 245, 230))
            cv2.drawContours(roi_canvas, [stoma_poly_roi], -1, (34, 139, 34), self.base_line_width + 1, cv2.LINE_AA)
            
            # 气孔开口：淡黄色填充，深橙色轮廓
            self._fill_cell(roi_canvas, [ap_poly_roi], (255, 230, 200))
            cv2.drawContours(roi_canvas, [ap_poly_roi], -1, (200, 100, 0), self.base_line_width, cv2.LINE_AA)
            
            # 可选：绘制等效拟合椭圆
            if len(ap_poly_roi) >= 5:
                cv2.ellipse(roi_canvas, cv2.fitEllipse(ap_poly_roi), (150, 150, 150), max(1, self.base_line_width-1), cv2.LINE_AA)
                
            _write_png(os.path.join(self.output_dir, f"03_Aperture_Overlay_Stoma_{i:03d}.png"), roi_canvas)

