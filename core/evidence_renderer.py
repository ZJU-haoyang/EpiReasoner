"""Original Fig. 3b OpenCV palette, strokes, glyphs and PNG rendering."""
import cv2
import numpy as np

class ComprehensiveRenderer:
    """全量几何图元渲染引擎 (支持自适应物理尺度与增强色彩)"""

    @staticmethod
    def _to_bgr(color_tuple):
        """颜色空间标准化"""
        if isinstance(color_tuple, str):
            cmap = {
                'red': (30, 30, 220), 'green': (34, 139, 34), 'blue': (220, 50, 50),
                'yellow': (0, 200, 255), 'cyan': (180, 105, 0), 'magenta': (139, 0, 139),
                'orange': (0, 100, 255), 'purple': (128, 0, 128), 'white': (50, 50, 50),
                'black': (0, 0, 0), 'gray': (128, 128, 128), 'lightblue': (200, 150, 100),
                'pink': (147, 20, 255), 'brown': (42, 42, 165)
            }
            return cmap.get(color_tuple.lower(), (34, 139, 34))
        if len(color_tuple) >= 3:
            if isinstance(color_tuple[0], float) and color_tuple[0] <= 1.0:
                return (int(color_tuple[2] * 255), int(color_tuple[1] * 255), int(color_tuple[0] * 255))
            return (int(color_tuple[2]), int(color_tuple[1]), int(color_tuple[0]))
        return (34, 139, 34)

    @staticmethod
    def draw_dashed_line(img, pt1, pt2, color, thickness=1, gap=8):
        """自定义虚线绘制函数"""
        dist = np.linalg.norm(np.array(pt1) - np.array(pt2))
        if dist == 0:
            return img
        
        pts = []
        for i in np.arange(0, dist, gap):
            r = i / dist
            x = int((pt1[0] * (1 - r) + pt2[0] * r) + 0.5)
            y = int((pt1[1] * (1 - r) + pt2[1] * r) + 0.5)
            pts.append((x, y))
            
        for i in range(0, len(pts) - 1, 2):
            cv2.line(img, pts[i], pts[i+1], color, thickness, cv2.LINE_AA)
            
        return img

    @staticmethod
    def render(canvas, data, offset, raw_mask_shape=None):
        """图元渲染路由分发器，融合极度克制的自适应尺度推演"""
        if not isinstance(data, dict) or 'type' not in data:
            return canvas

        ox, oy = offset
        ctype = data['type']

        h_canvas, w_canvas = canvas.shape[:2]
        max_dim = max(h_canvas, w_canvas)
        
        # 【核心调优】：大幅降低乘数系数，确保小目标线条极细 (1px)，大目标适度加粗
        t_line = max(1, int(max_dim * 0.0025))       
        t_thick = max(1, int(max_dim * 0.0050))      
        r_point = max(1, int(max_dim * 0.0080))      
        r_focus = max(2, int(max_dim * 0.0150))      
        gap_dash = max(4, int(max_dim * 0.0200))     
        
        try:
            if ctype == 'line':
                if data.get('start') is None or data.get('end') is None: return canvas
                p1 = (int(data['start'][0]) - ox, int(data['start'][1]) - oy)
                p2 = (int(data['end'][0]) - ox, int(data['end'][1]) - oy)
                cv2.line(canvas, p1, p2, ComprehensiveRenderer._to_bgr('magenta'), t_line, cv2.LINE_AA) 
                cv2.circle(canvas, p1, r_point, ComprehensiveRenderer._to_bgr('yellow'), -1)           
                cv2.circle(canvas, p2, r_point, ComprehensiveRenderer._to_bgr('yellow'), -1)

            elif ctype == 'circle_overlay':
                if data.get('center') is None: return canvas
                center = (int(data['center'][0]) - ox, int(data['center'][1]) - oy)
                radius = int(data['radius'])
                color = ComprehensiveRenderer._to_bgr(data.get('color', 'yellow'))
                linestyle = data.get('linestyle', 'solid')
                
                if linestyle == 'dashed':
                    # 【核心算法优化】：基于真实周长的圆弧虚线，50/50 留白比，杜绝粗糙粘连
                    circumference = 2 * np.pi * radius
                    dash_len = max(3, int(max_dim * 0.012))
                    n_dashes = max(8, int(circumference / (dash_len * 2)))
                    if n_dashes > 0:
                        angle_step = 360.0 / n_dashes
                        for i in range(n_dashes):
                            start_angle = i * angle_step
                            end_angle = start_angle + angle_step * 0.5 
                            cv2.ellipse(canvas, center, (radius, radius), 0, start_angle, end_angle, color, t_line, cv2.LINE_AA)
                    else:
                        cv2.circle(canvas, center, radius, color, t_line, cv2.LINE_AA)
                else:
                    cv2.circle(canvas, center, radius, color, t_line, cv2.LINE_AA)
                    
                cv2.circle(canvas, center, max(1, r_point), ComprehensiveRenderer._to_bgr('red'), -1) 

            elif ctype == 'polygon_comparison':
                if data.get('hull') is None or data.get('contour') is None: return canvas
                if len(data['hull']) == 0 or len(data['contour']) == 0: return canvas
                hull = np.array(data['hull']) - [ox, oy]
                contour = np.array(data['contour']) - [ox, oy]
                cv2.drawContours(canvas, [hull.astype(np.int32)], -1, (200, 200, 200), t_thick, cv2.LINE_AA)
                cv2.drawContours(canvas, [contour.astype(np.int32)], -1, ComprehensiveRenderer._to_bgr('green'), t_line, cv2.LINE_AA)

            elif ctype == 'polygon_overlay':
                if data.get('points') is None or len(data['points']) == 0: return canvas
                pts = np.array(data['points']) - [ox, oy]
                color = ComprehensiveRenderer._to_bgr(data.get('color', 'cyan'))
                cv2.polylines(canvas, [pts.astype(np.int32)], True, color, t_line, cv2.LINE_AA)

            elif ctype == 'pca_axes':
                centroid = (int(data['centroid'][0]) - ox, int(data['centroid'][1]) - oy)
                
                maj_p1 = (int(data['major_axis'][0][0]) - ox, int(data['major_axis'][0][1]) - oy)
                maj_p2 = (int(data['major_axis'][1][0]) - ox, int(data['major_axis'][1][1]) - oy)
                ComprehensiveRenderer.draw_dashed_line(canvas, maj_p1, maj_p2, ComprehensiveRenderer._to_bgr('magenta'), thickness=t_thick, gap=gap_dash)
                for pt in [maj_p1, maj_p2]: cv2.circle(canvas, pt, r_focus, ComprehensiveRenderer._to_bgr('yellow'), -1)
                
                min_p1 = (int(data['minor_axis'][0][0]) - ox, int(data['minor_axis'][0][1]) - oy)
                min_p2 = (int(data['minor_axis'][1][0]) - ox, int(data['minor_axis'][1][1]) - oy)
                ComprehensiveRenderer.draw_dashed_line(canvas, min_p1, min_p2, ComprehensiveRenderer._to_bgr('cyan'), thickness=t_thick, gap=gap_dash)
                for pt in [min_p1, min_p2]: cv2.circle(canvas, pt, r_point, ComprehensiveRenderer._to_bgr('white'), -1)
                
                cv2.circle(canvas, centroid, int(r_focus*1.2), ComprehensiveRenderer._to_bgr('white'), -1)
                cv2.circle(canvas, centroid, r_point, ComprehensiveRenderer._to_bgr('red'), -1)

            elif ctype == 'points':
                raw_pts = data.get('points')
                if raw_pts is None or len(raw_pts) == 0: return canvas
                pts = np.array(raw_pts) - [ox, oy]
                color = ComprehensiveRenderer._to_bgr(data.get('color', 'red'))
                marker = data.get('marker', 'circle')

                for pt in pts:
                    if marker == 'x' or marker == 'cross':
                        cv2.drawMarker(canvas, (int(pt[0]), int(pt[1])), color, cv2.MARKER_CROSS, r_focus * 2, t_line)
                    else:
                        cv2.circle(canvas, (int(pt[0]), int(pt[1])), r_point, color, -1)

            elif ctype == 'points_cloud':
                raw_pts = data.get('points')
                if raw_pts is None or len(raw_pts) == 0: return canvas
                pts = np.array(raw_pts) - [ox, oy]
                color = ComprehensiveRenderer._to_bgr(data.get('color', 'magenta'))
                for pt in pts:
                    cv2.circle(canvas, (int(pt[0]), int(pt[1])), max(1, r_point//2), color, -1)

            elif ctype == 'multi_points':
                for thresh, pts in data.get('points_dict', {}).items():
                    if pts is None or len(pts) == 0: continue
                    color = ComprehensiveRenderer._to_bgr(data.get('colors', {}).get(thresh, 'red'))
                    for pt in pts:
                        p = (int(pt[0]) - ox, int(pt[1]) - oy)
                        cv2.drawMarker(canvas, p, color, cv2.MARKER_CROSS, r_focus*2, t_line)

            elif ctype == 'network_overlay_single_source':
                raw_nodes = data.get('nodes')
                if raw_nodes is None or len(raw_nodes) == 0: return canvas
                nodes = np.array(raw_nodes) - [ox, oy]
                focus_node = np.array(data.get('focus_node')) - [ox, oy]
                
                for p1, p2 in data.get('invisible_edges', []):
                    pt1, pt2 = (int(p1[0] - ox), int(p1[1] - oy)), (int(p2[0] - ox), int(p2[1] - oy))
                    ComprehensiveRenderer.draw_dashed_line(canvas, pt1, pt2, (200, 200, 200), max(1, t_line//2), gap=gap_dash)

                for p1, p2 in data.get('visible_edges', []):
                    pt1, pt2 = (int(p1[0] - ox), int(p1[1] - oy)), (int(p2[0] - ox), int(p2[1] - oy))
                    cv2.line(canvas, pt1, pt2, ComprehensiveRenderer._to_bgr('orange'), t_line, cv2.LINE_AA)

                for i in range(len(nodes)):
                    p1, p2 = (int(nodes[i][0]), int(nodes[i][1])), (int(nodes[(i + 1) % len(nodes)][0]), int(nodes[(i + 1) % len(nodes)][1]))
                    cv2.line(canvas, p1, p2, ComprehensiveRenderer._to_bgr('gray'), max(1, t_line//2), cv2.LINE_AA)

                for node in nodes: cv2.circle(canvas, (int(node[0]), int(node[1])), r_point, ComprehensiveRenderer._to_bgr('green'), -1)
                
                fx, fy = int(focus_node[0]), int(focus_node[1])
                cv2.circle(canvas, (fx, fy), int(r_focus*1.5), ComprehensiveRenderer._to_bgr('orange'), t_line, cv2.LINE_AA)
                cv2.circle(canvas, (fx, fy), r_focus, ComprehensiveRenderer._to_bgr('red'), -1)

            elif ctype == 'weighted_graph_nodes':
                raw_nodes = data.get('points')
                if raw_nodes is None or len(raw_nodes) == 0: return canvas
                nodes = np.array(raw_nodes) - [ox, oy]
                colors = data.get('colors', [])

                for i, node in enumerate(nodes):
                    if i < len(colors):
                        color_bgr = ComprehensiveRenderer._to_bgr(colors[i])
                        cv2.circle(canvas, (int(node[0]), int(node[1])), r_point, color_bgr, -1)

                for idx in data.get('lobe_indices', []):
                    if idx < len(nodes):
                        cv2.circle(canvas, (int(nodes[idx][0]), int(nodes[idx][1])), int(r_focus*1.2), ComprehensiveRenderer._to_bgr('blue'), t_line, cv2.LINE_AA)

                for idx in data.get('neck_indices', []):
                    if idx < len(nodes):
                        cv2.circle(canvas, (int(nodes[idx][0]), int(nodes[idx][1])), int(r_focus*1.2), ComprehensiveRenderer._to_bgr('magenta'), t_line, cv2.LINE_AA)

                for pt in np.asarray(data.get('highlight_points', [])).reshape(-1, 2) - [ox, oy]:
                    cv2.circle(canvas, (int(pt[0]), int(pt[1])), int(r_focus*1.2), ComprehensiveRenderer._to_bgr('red'), t_line, cv2.LINE_AA)

            elif ctype == 'lobe_neck_structure':
                contour = np.array(data.get('contour', [])) - [ox, oy]
                if len(contour) > 0:
                    cv2.drawContours(canvas, [contour.astype(np.int32)], -1, ComprehensiveRenderer._to_bgr('gray'), max(1, t_line//2), cv2.LINE_AA)

                for p1, p2 in data.get('neck_width_lines', []):
                    pt1, pt2 = (int(p1[0]) - ox, int(p1[1]) - oy), (int(p2[0]) - ox, int(p2[1]) - oy)
                    ComprehensiveRenderer.draw_dashed_line(canvas, pt1, pt2, ComprehensiveRenderer._to_bgr('green'), thickness=t_line, gap=gap_dash)

                for p1, p2 in data.get('lobe_length_lines', []):
                    pt1, pt2 = (int(p1[0]) - ox, int(p1[1]) - oy), (int(p2[0]) - ox, int(p2[1]) - oy)
                    ComprehensiveRenderer.draw_dashed_line(canvas, pt1, pt2, ComprehensiveRenderer._to_bgr('orange'), thickness=t_line, gap=gap_dash)

                for pt in np.asarray(data.get('lobe_points', [])).reshape(-1, 2) - [ox, oy]: cv2.circle(canvas, (int(pt[0]), int(pt[1])), r_focus, (255, 150, 0), -1)
                for pt in np.asarray(data.get('neck_points', [])).reshape(-1, 2) - [ox, oy]: cv2.circle(canvas, (int(pt[0]), int(pt[1])), r_focus, (200, 0, 255), -1)

            elif ctype == 'protrusion_analysis':
                contour = np.array(data.get('contour', [])) - [ox, oy]
                if len(contour) > 0:
                    cv2.drawContours(canvas, [contour.astype(np.int32)], -1, ComprehensiveRenderer._to_bgr('gray'), max(1, t_line//2), cv2.LINE_AA)

                for pt in data.get('depth_points', []):
                    cv2.circle(canvas, (int(pt[0]) - ox, int(pt[1]) - oy), r_point, ComprehensiveRenderer._to_bgr('red'), -1)

                for p1, p2 in data.get('width_lines', []):
                    pt1, pt2 = (int(p1[0]) - ox, int(p1[1]) - oy), (int(p2[0]) - ox, int(p2[1]) - oy)
                    ComprehensiveRenderer.draw_dashed_line(canvas, pt1, pt2, ComprehensiveRenderer._to_bgr('green'), thickness=t_line, gap=gap_dash)

            elif ctype == 'multi_line':
                raw_lines = data.get('lines')
                if raw_lines is None or len(raw_lines) == 0: return canvas
                color = ComprehensiveRenderer._to_bgr(data.get('color', 'orange'))
                for p1, p2 in raw_lines:
                    pt1, pt2 = (int(p1[0]) - ox, int(p1[1]) - oy), (int(p2[0]) - ox, int(p2[1]) - oy)
                    cv2.line(canvas, pt1, pt2, color, max(1, t_line//2), cv2.LINE_AA)

            elif ctype == 'colored_contour':
                raw_pts = data.get('points')
                if raw_pts is None or len(raw_pts) == 0: return canvas
                pts = np.array(raw_pts) - [ox, oy]
                colors = data.get('colors', [])
                for i in range(len(pts) - 1):
                    if i < len(colors):
                        p1, p2 = (int(pts[i][0]), int(pts[i][1])), (int(pts[i + 1][0]), int(pts[i + 1][1]))
                        cv2.line(canvas, p1, p2, ComprehensiveRenderer._to_bgr(colors[i]), t_thick, cv2.LINE_AA)

            elif ctype == 'heatmap_overlay':
                heatmap_rgb = data.get('heatmap')
                if heatmap_rgb is None: return canvas
                if heatmap_rgb.dtype != np.uint8: heatmap_rgb = (heatmap_rgb * 255).astype(np.uint8)
                heatmap_bgr = cv2.cvtColor(heatmap_rgb, cv2.COLOR_RGB2BGR)
                h_roi, w_roi = canvas.shape[:2]
                
                if heatmap_bgr.shape[:2] != (h_roi, w_roi):
                    if heatmap_bgr.shape[0] >= oy + h_roi and heatmap_bgr.shape[1] >= ox + w_roi:
                        heatmap_bgr = heatmap_bgr[oy:oy+h_roi, ox:ox+w_roi]
                    else:
                        heatmap_bgr = cv2.resize(heatmap_bgr, (w_roi, h_roi))

                mask_roi = np.zeros((h_roi, w_roi), dtype=np.uint8)
                mask_roi[np.sum(heatmap_bgr, axis=2) > 0] = 1
                for c in range(3):
                    canvas[:, :, c] = np.where(mask_roi == 1, canvas[:, :, c] * 0.5 + heatmap_bgr[:, :, c] * 0.5, canvas[:, :, c])

            elif ctype == 'fingerprint_heatmap':
                matrix_rgb = data.get('matrix')
                if matrix_rgb is None: return canvas
                if matrix_rgb.dtype != np.uint8: matrix_rgb = (matrix_rgb * 255).astype(np.uint8)
                canvas = cv2.resize(cv2.cvtColor(matrix_rgb, cv2.COLOR_RGB2BGR), (500, 500), interpolation=cv2.INTER_NEAREST)

        except Exception as e:
            raise RuntimeError(f"Cannot render {ctype}: {e}") from e

        return canvas

