from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from PyQt5.QtCore import Qt, pyqtSignal, QThread, QObject
from PyQt5.QtGui import QCursor
# [修改点] 确保引入 Figure 和 backend_agg
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg 
from matplotlib.patches import Rectangle, Circle, Polygon as MplPolygon
from threading import Thread
from transformers import TextIteratorStreamer
import torch
from PIL import Image
import os
import numpy as np
import pandas as pd
import json
import cv2
from datetime import datetime
import traceback

# 引入科研解释器和颜色生成工具
from core.evidence_explainer import VisualExplainer
from skimage.color import lab2rgb, rgb2lab
from sklearn.cluster import KMeans

# 独立的颜色生成器，避免线程冲突
def generate_colors_batch(n_colors=128):
    np.random.seed(42)
    rgb = np.random.rand(5000, 3)
    lab = rgb2lab(rgb.reshape(1, -1, 3)).reshape(-1, 3)
    kmeans = KMeans(n_clusters=n_colors, n_init=10, random_state=42)
    kmeans.fit(lab)
    centers_lab = kmeans.cluster_centers_
    colors_rgb = lab2rgb(centers_lab.reshape(1, -1, 3)).reshape(-1, 3)
    return np.clip(colors_rgb, 0, 1)

class MplCanvas(FigureCanvas):
    def __init__(self, parent=None, width=12, height=8, dpi=100):
        self.figure = Figure(figsize=(width, height), dpi=dpi)
        self.ax = self.figure.add_subplot(111)
        self.ax.axis('off')
        self.figure.subplots_adjust(left=0, right=1, top=1, bottom=0)
        self.figure.patch.set_facecolor('#f5f7fa')
        super().__init__(self.figure)
        self.setParent(parent)
        self.setCursor(QCursor(Qt.CrossCursor))
        self.instance_annotations = []
        self.drawn_boxes = []
        self.current_rect = None

class ImageProcessor(QThread):
    finished = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(self, processor, func, *args, **kwargs):
        super().__init__()
        self.processor = processor
        self.func = func
        self.args = args
        self.kwargs = kwargs

    def run(self):
        try:
            result = self.func(*self.args, **self.kwargs)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))

class LLMGenerator(QThread):
    new_token = pyqtSignal(str)
    finished = pyqtSignal()
    error = pyqtSignal(str)

    def __init__(self, model, tokenizer, prompt):
        super().__init__()
        self.model = model
        self.tokenizer = tokenizer
        self.prompt = prompt

    def run(self):
        try:
            messages = [{"role": "user", "content": self.prompt}]
            text = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            model_inputs = self.tokenizer([text], return_tensors="pt").to(self.model.device)
            streamer = TextIteratorStreamer(self.tokenizer, skip_prompt=True, skip_special_tokens=True)
            generation_kwargs = {
                **model_inputs,
                "max_new_tokens": 2048,
                "do_sample": True,
                "temperature": 0.7,
                "top_p": 0.95,
                "streamer": streamer
            }
            thread = Thread(target=self.model.generate, kwargs=generation_kwargs)
            thread.start()
            for new_text in streamer:
                self.new_token.emit(new_text)
            self.finished.emit()
        except Exception as e:
            self.error.emit(str(e))

# [修改点] BatchProcessor 类大幅更新以支持后台绘图
class BatchProcessor(QThread):
    progress = pyqtSignal(int, str)  # 进度值，当前处理的文件名
    finished = pyqtSignal(list)      # 完成信号，返回结果列表
    error = pyqtSignal(str)          # 错误信号
    
    def __init__(self, processor, image_paths, prompt, scale_factor=1.0, 
                 save_vis=False, vis_output_dir=None, vis_settings=None):
        super().__init__()
        self.processor = processor
        self.image_paths = image_paths
        self.prompt = prompt
        self.scale_factor = scale_factor
        self.cancel_flag = False
        
        # 可视化配置
        self.save_vis = save_vis
        self.vis_output_dir = vis_output_dir
        self.vis_settings = vis_settings or {}
        
        # 初始化绘图资源 (如果需要保存图片)
        if self.save_vis:
            self.colors = generate_colors_batch()
            self.visual_explainer = VisualExplainer(scale_factor)
    
    def run(self):
        try:
            results = []
            
            for idx, image_path in enumerate(self.image_paths):
                if self.cancel_flag:
                    break
                
                # 更新进度
                self.progress.emit(idx, os.path.basename(image_path))
                
                try:
                    # 处理单张图片
                    image = Image.open(image_path).convert("RGB")
                    state = self.processor.set_image(image)
                    self.processor.reset_all_prompts(state)
                    state = self.processor.set_text_prompt(self.prompt, state)
                    
                    # 提取结果
                    masks = state.get("masks", [])
                    boxes = state.get("boxes", [])
                    scores = state.get("scores", [])
                    
                    # 处理结果
                    processed_masks = []
                    processed_boxes = []
                    processed_confidences = []
                    instance_areas_um2 = []
                    instance_centers = []
                    
                    for mask, box, score in zip(masks, boxes, scores):
                        # 处理mask
                        mask_np = mask[0].cpu().numpy() if torch.is_tensor(mask[0]) else mask[0]
                        processed_masks.append(mask_np)
                        
                        # 处理box
                        if box is not None:
                            box_list = box.cpu().tolist() if torch.is_tensor(box) else box
                            processed_boxes.append(box_list)
                        else:
                            processed_boxes.append([])
                        
                        # 处理score
                        score_value = score.item() if torch.is_tensor(score) else score
                        processed_confidences.append(score_value)
                        
                        # 计算面积
                        area_pixels = np.sum(mask_np > 0.5)
                        pixel_to_um = 1.0 / self.scale_factor
                        area_um2 = area_pixels * (pixel_to_um ** 2)
                        instance_areas_um2.append(area_um2)
                        
                        # 计算中心点 (用于可视化标签定位)
                        if box is not None and len(box) >= 4:
                            # 假设 SAM3 返回的 box 是 [x0, y0, x1, y1] 格式 (绝对坐标)
                            # 如果是归一化坐标，需根据 state["original_width"] 还原，这里假设已还原或后续处理
                            # 通常 SAM3 的 box 输出与 mask 对应
                            # 这里简化处理，直接取 mask 重心
                            ys, xs = np.where(mask_np > 0.5)
                            center_x = np.mean(xs) if len(xs) > 0 else 0
                            center_y = np.mean(ys) if len(ys) > 0 else 0
                        else:
                            ys, xs = np.where(mask_np > 0.5)
                            center_x = np.mean(xs) if len(xs) > 0 else 0
                            center_y = np.mean(ys) if len(ys) > 0 else 0
                        instance_centers.append((center_x, center_y))
                    
                    # [新增：保存可视化图像]
                    if self.save_vis and self.vis_output_dir:
                        self.save_visualization(
                            image, processed_masks, processed_boxes, processed_confidences, 
                            instance_areas_um2, os.path.basename(image_path)
                        )

                    # 计算统计信息
                    if instance_areas_um2:
                        areas = instance_areas_um2
                        avg_area = np.mean(areas)
                        total_area = np.sum(areas)
                        min_area = np.min(areas)
                        max_area = np.max(areas)
                        std_area = np.std(areas)
                    else:
                        avg_area = total_area = min_area = max_area = std_area = 0
                    
                    results.append({
                        'image_path': image_path,
                        'image_name': os.path.basename(image_path),
                        'prompt': self.prompt,
                        'masks': processed_masks,
                        'boxes': processed_boxes,
                        'confidences': processed_confidences,
                        'instance_count': len(processed_masks),
                        'instance_areas_um2': instance_areas_um2,
                        'instance_centers': instance_centers,
                        'stats': {
                            'avg_area': avg_area,
                            'total_area': total_area,
                            'min_area': min_area,
                            'max_area': max_area,
                            'std_area': std_area
                        }
                    })
                    
                except Exception as e:
                    print(f"Error processing {image_path}: {str(e)}")
                    # 即使出错，也添加一个空的结果记录
                    results.append({
                        'image_path': image_path,
                        'image_name': os.path.basename(image_path),
                        'prompt': self.prompt,
                        'masks': [],
                        'boxes': [],
                        'confidences': [],
                        'instance_count': 0,
                        'instance_areas_um2': [],
                        'instance_centers': [],
                        'stats': {
                            'avg_area': 0,
                            'total_area': 0,
                            'min_area': 0,
                            'max_area': 0,
                            'std_area': 0
                        },
                        'error': str(e)
                    })
                    continue
            
            self.finished.emit(results)
            
        except Exception as e:
            self.error.emit(str(e))
    
    def cancel(self):
        self.cancel_flag = True

    # [新增方法：后台绘图逻辑]
    def save_visualization(self, pil_image, masks, boxes, confidences, areas, filename):
        try:
            dpi = 100
            w, h = pil_image.size
            fig = Figure(figsize=(w/dpi, h/dpi), dpi=dpi)
            canvas = FigureCanvasAgg(fig)
            ax = fig.add_subplot(111)
            
            # 绘制原图
            ax.imshow(pil_image)
            ax.axis('off')
            
            # 准备覆盖层
            mask_overlay = np.zeros((h, w, 4), dtype=np.float32)
            
            # 获取配置
            threshold = self.vis_settings.get('confidence_threshold', 0.5)
            label_mode = self.vis_settings.get('label_mode', 2)
            show_boxes = self.vis_settings.get('show_boxes', False)
            explain_mode = self.vis_settings.get('explain_mode', "None")
            font_size = self.vis_settings.get('font_size', 10)
            
            for i, mask_np in enumerate(masks):
                score = confidences[i]
                if score < threshold: continue
                
                binary_mask = mask_np > 0.5
                if not np.any(binary_mask): continue
                
                color = self.colors[i % len(self.colors)]
                
                # Mask
                mask_overlay[binary_mask, :3] = color
                mask_overlay[binary_mask, 3] = 0.5
                
                # Box
                if show_boxes and i < len(boxes):
                    b = boxes[i]
                    if len(b) >= 4:
                        rect = Rectangle((b[0], b[1]), b[2]-b[0], b[3]-b[1], 
                                         edgecolor=color, facecolor='none', lw=2, linestyle='--')
                        ax.add_patch(rect)
                
                # Scientific Validation
                if explain_mode != "None":
                    self.draw_metric_explanation_batch(mask_np, ax, explain_mode)
                
                # Label
                if label_mode != 2:
                    ys, xs = np.where(binary_mask)
                    if len(xs) > 0:
                        cx, cy = np.mean(xs), np.mean(ys)
                        txt = f"#{i+1}"
                        if label_mode == 1: # Index & Area
                            txt += f"\n{areas[i]:.1f}"
                        
                        ax.text(cx, cy, txt, color='white', fontsize=font_size, 
                                ha='center', va='center', fontweight='bold',
                                bbox=dict(boxstyle='round,pad=0.2', facecolor=color, alpha=0.8))
            
            # 叠加 Mask
            ax.imshow(mask_overlay, alpha=mask_overlay[..., 3])
            
            # 保存
            base_name = os.path.splitext(filename)[0]
            save_path = os.path.join(self.vis_output_dir, f"{base_name}_vis.png")
            fig.savefig(save_path, bbox_inches='tight', pad_inches=0, dpi=dpi)
            
            # 清理
            import matplotlib.pyplot as plt
            plt.close(fig)
            
        except Exception as e:
            print(f"Batch vis save error for {filename}: {e}")
            import traceback
            traceback.print_exc()

    # [新增方法：复用科学解释绘图逻辑]
    def draw_metric_explanation_batch(self, mask_np, ax, explanation_type):
        from core.phenotype_overlay import draw_metric_overlay
        draw_metric_overlay(mask_np, ax, explanation_type, self.scale_factor)


class ImageNavigationProcessor(QThread):
    finished = pyqtSignal(object)
    error = pyqtSignal(str)
    
    def __init__(self, processor, image_path, scale_factor=1.0):
        super().__init__()
        self.processor = processor
        self.image_path = image_path
        self.scale_factor = scale_factor
    
    def run(self):
        try:
            # 加载图片
            image = Image.open(self.image_path).convert("RGB")
            image_array = np.array(image)
            
            # 设置图像到处理器
            state = self.processor.set_image(image)
            
            result = {
                'image': image,
                'image_array': image_array,
                'state': state,
                'image_path': self.image_path,
                'image_name': os.path.basename(self.image_path)
            }
            
            self.finished.emit(result)
            
        except Exception as e:
            self.error.emit(str(e))

class BatchExportProcessor(QThread):
    progress = pyqtSignal(int, str)
    finished = pyqtSignal(str)
    error = pyqtSignal(str)
    
    def __init__(self, results, scale_factor, export_path):
        super().__init__()
        self.results = results
        self.scale_factor = scale_factor
        self.export_path = export_path
    
    def run(self):
        import csv
        from core.mask_cleanup import binary_mask
        from core.analysis_policy import context_of,eligible
        from core.measurement_registry import MEASUREMENT_VERSION
        try:
            with open(self.export_path,'w',newline='',encoding='utf-8-sig') as stream:
                fields=['Image_Index','Image_Name','Image_Path','Instance_Index','Area_um2','Center_X','Center_Y','Class','Confidence','Include_Shape','Include_Count','Inclusion_Reason','Effective_Area_um2','Measurement_Version']
                writer=csv.writer(stream);writer.writerow(fields)
                for index,result in enumerate(self.results):
                    self.progress.emit(index,result.get('image_name',''))
                    masks=result.get('masks',[]);context=context_of(masks)
                    scale=context.scale_factor if context is not None else self.scale_factor
                    for i,raw in enumerate(masks):
                        binary=binary_mask(raw);area=int(binary.sum())
                        if not area:continue
                        shape_ok,count_ok,reason=eligible(binary,context,i+1)
                        score=float(result.get('confidences',[1.]*len(masks))[i])
                        if context is not None and score<getattr(context,'confidence_threshold',0.):
                            shape_ok=count_ok=False;reason='below_confidence'
                        moments=cv2.moments(binary,True)
                        writer.writerow([index+1,result.get('image_name',''),result.get('image_path',''),i+1,area/scale**2 if shape_ok else '',moments['m10']/area,moments['m01']/area,result.get('prompt',''),score,shape_ok,count_ok,reason,context.area_um2 if context else '',MEASUREMENT_VERSION])
            self.finished.emit(self.export_path)
        except Exception as error:self.error.emit(str(error))

class MultiPromptProcessor(QThread):
    """多提示分割处理器"""
    progress = pyqtSignal(int, str, str)  # index, prompt, description
    finished = pyqtSignal(dict)  # results dict
    error = pyqtSignal(str)  # error message
    
    def __init__(self, processor, state, prompts, scale_factor):
        super().__init__()
        self.processor = processor
        self.state = state
        self.prompts = prompts
        self.scale_factor = scale_factor
        self.prompt_descriptions = {
            "stoma": "Stomata",
            "pavement-cell": "Pavement Cells", 
            "area": "Stomatal Apertures"
        }
    
    def run(self):
        try:
            results = {}
            
            for i, prompt in enumerate(self.prompts):
                # 发送进度信号
                description = self.prompt_descriptions.get(prompt, prompt)
                self.progress.emit(i, prompt, description)
                
                # 重置处理器提示
                self.processor.reset_all_prompts(self.state)
                
                # 设置文本提示
                self.state = self.processor.set_text_prompt(prompt, self.state)
                
                # 提取结果
                masks = self.state.get("masks", [])
                boxes = self.state.get("boxes", [])
                scores = self.state.get("scores", [])
                
                # 转换为numpy数组
                masks_np = []
                boxes_list = []
                scores_list = []
                
                for mask, box, score in zip(masks, boxes, scores):
                    # 处理mask
                    mask_np = mask[0].cpu().numpy() if torch.is_tensor(mask[0]) else mask[0]
                    masks_np.append(mask_np)
                    
                    # 处理box
                    if box is not None:
                        box_val = box.cpu().tolist() if torch.is_tensor(box) else box
                        boxes_list.append(box_val)
                    else:
                        boxes_list.append([])
                    
                    # 处理score
                    score_val = score.item() if torch.is_tensor(score) else score
                    scores_list.append(score_val)
                
                results[prompt] = {
                    "masks": masks_np,
                    "boxes": boxes_list,
                    "confidences": scores_list,
                    "instance_count": len(masks_np)
                }
            
            self.finished.emit(results)
            
        except Exception as e:
            self.error.emit(str(e))

class BatchMultiPromptProcessor(QThread):
    """批量多提示分割处理器"""
    progress = pyqtSignal(int, int, int, int)  # image_index, prompt_index, total_images, total_prompts
    finished = pyqtSignal(list)  # list of results for all images
    error = pyqtSignal(str)  # error message
    
    def __init__(self, processor, image_paths, prompts, scale_factor):
        super().__init__()
        self.processor = processor
        self.image_paths = image_paths
        self.prompts = prompts
        self.scale_factor = scale_factor
    
    def run(self):
        try:
            all_results = []
            
            for img_idx, image_path in enumerate(self.image_paths):
                try:
                    # 加载图像
                    image = Image.open(image_path).convert("RGB")
                    state = self.processor.set_image(image)
                    
                    image_results = {}
                    
                    for prompt_idx, prompt in enumerate(self.prompts):
                        # 发送进度信号
                        self.progress.emit(img_idx, prompt_idx, len(self.image_paths), len(self.prompts))
                        
                        # 重置处理器提示
                        self.processor.reset_all_prompts(state)
                        
                        # 设置文本提示
                        state = self.processor.set_text_prompt(prompt, state)
                        
                        # 提取结果
                        masks = state.get("masks", [])
                        boxes = state.get("boxes", [])
                        scores = state.get("scores", [])
                        
                        # 转换为numpy数组
                        masks_np = []
                        boxes_list = []
                        scores_list = []
                        
                        for mask, box, score in zip(masks, boxes, scores):
                            mask_np = mask[0].cpu().numpy() if torch.is_tensor(mask[0]) else mask[0]
                            masks_np.append(mask_np)
                            
                            if box is not None:
                                box_val = box.cpu().tolist() if torch.is_tensor(box) else box
                                boxes_list.append(box_val)
                            else:
                                boxes_list.append([])
                            
                            score_val = score.item() if torch.is_tensor(score) else score
                            scores_list.append(score_val)
                        
                        image_results[prompt] = {
                            "masks": masks_np,
                            "boxes": boxes_list,
                            "confidences": scores_list,
                            "instance_count": len(masks_np),
                            "image_path": image_path
                        }
                    
                    all_results.append(image_results)
                    
                except Exception as e:
                    print(f"Error processing image {image_path}: {e}")
                    # 添加空结果以保持索引一致
                    all_results.append({})
            
            self.finished.emit(all_results)
            
        except Exception as e:
            self.error.emit(str(e))

class BatchComprehensiveExportProcessor(QThread):
    """
    [Updated] 批量综合数据导出处理器 - Tidy Data 格式
    1. Summary Sheet: 每张图一行，包含所有统计指标。
    2. Detail Sheets: 所有图片的所有细胞合并在一起，通过 Image_Name 区分。
    """
    progress = pyqtSignal(int, str)  # index, filename
    finished = pyqtSignal(str)  # export path
    error = pyqtSignal(str)  # error message
    
    def __init__(self, batch_results, image_paths, scale_factor, output_path):
        super().__init__()
        self.batch_results = batch_results
        self.image_paths = image_paths
        self.scale_factor = scale_factor
        self.output_path = output_path
    
    def run(self):
        try:
            # 引入核心计算模块
            from core.phenotype_calculator import PhenotypeCalculator
            
            # 初始化计算器
            calculator = PhenotypeCalculator(self.scale_factor)
            
            # 容器：用于收集所有图片的详细数据，最后一次性合并
            all_stomata_details = []
            all_pavement_details = []
            all_aperture_details = []
            summary_rows = []
            
            total_images = len(self.batch_results)
            
            for img_idx, image_results in enumerate(self.batch_results):
                if not image_results:
                    continue
                
                # 1. 获取图片名称和路径
                if img_idx < len(self.image_paths):
                    image_name = os.path.basename(self.image_paths[img_idx])
                    image_path = self.image_paths[img_idx]
                else:
                    image_name = f"image_{img_idx+1}"
                    image_path = "N/A"

                # 发送进度
                self.progress.emit(img_idx, image_name)
                
                # 2. 提取不同类别的数据 (兼容单/多 Prompt 模式)
                stoma_data = None
                pavement_data = None
                aperture_data = None
                
                # 逻辑：解析 batch_results 结构
                if isinstance(image_results, dict):
                    # 检查是否包含子键 (Multi-Prompt 模式)
                    if 'stoma' in image_results or 'pavement-cell' in image_results:
                        if 'stoma' in image_results:
                            r = image_results['stoma']
                            stoma_data = (r.get('masks', []), r.get('boxes', []), r.get('confidences', []))
                        if 'pavement-cell' in image_results:
                            r = image_results['pavement-cell']
                            pavement_data = (r.get('masks', []), r.get('boxes', []), r.get('confidences', []))
                        if 'area' in image_results:
                            r = image_results['area']
                            aperture_data = (r.get('masks', []), r.get('boxes', []), r.get('confidences', []))
                    
                    # 检查是否为直属结构 (Single Prompt 模式)
                    elif 'masks' in image_results:
                        prompt = image_results.get('prompt', '').lower()
                        data_tuple = (image_results.get('masks', []), image_results.get('boxes', []), image_results.get('confidences', []))
                        
                        if 'pavement' in prompt:
                            pavement_data = data_tuple
                        elif 'aperture' in prompt or 'pore' in prompt:
                            aperture_data = data_tuple
                        else:
                            stoma_data = data_tuple # 默认

                # 3. 计算并收集详细数据
                
                # --- 气孔 (Stomata) ---
                stoma_df = pd.DataFrame()
                if stoma_data:
                    m, b, c = stoma_data
                    # 计算所有复杂指标
                    stoma_df = calculator.calculate_basic_properties(m,b,c)
                    if stoma_df.empty and hasattr(calculator, 'calculate_basic_properties'):
                        stoma_df = calculator.calculate_basic_properties(m, b, c)
                    
                    if not stoma_df.empty:
                        # 添加元数据列，确保合并后能区分来源
                        stoma_df.insert(0, 'Image_Name', image_name)
                        stoma_df.insert(1, 'Image_Index', img_idx + 1)
                        all_stomata_details.append(stoma_df)

                # --- 表皮细胞 (Pavement) ---
                pavement_df = pd.DataFrame()
                if pavement_data:
                    m, b, c = pavement_data
                    pavement_df = calculator.calculate_basic_properties(m,b,c)
                    
                    if not pavement_df.empty:
                        pavement_df.insert(0, 'Image_Name', image_name)
                        pavement_df.insert(1, 'Image_Index', img_idx + 1)
                        all_pavement_details.append(pavement_df)

                # --- 开口 (Aperture) ---
                aperture_df = pd.DataFrame()
                if aperture_data:
                    m, b, c = aperture_data
                    aperture_df = calculator.calculate_basic_properties(m, b, c)
                    
                    if not aperture_df.empty:
                        aperture_df.insert(0, 'Image_Name', image_name)
                        aperture_df.insert(1, 'Image_Index', img_idx + 1)
                        all_aperture_details.append(aperture_df)

                # 4. 生成汇总行 (Summary Row)
                # 我们需要在 Summary 中把复杂指标的 Mean/Std 展平放到同一行
                
                summary_row = {
                    'Image_Index': img_idx + 1,
                    'Image_Name': image_name,
                    'Processing_Date': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
                
                # 辅助函数：计算 DF 的统计值并扁平化
                def flatten_stats(df, prefix):
                    stats = {}
                    if df is None or df.empty:
                        stats[f'{prefix}_Count'] = 0
                        return stats
                    
                    # 计数
                    from core.analysis_policy import count_instances
                    stats[f'{prefix}_Count'] = count_instances(df)
                    
                    # 遍历所有数值列
                    for col in df.columns:
                        if col in ['Image_Name', 'Image_Index', 'ID', 'Instance_ID', 'Center_X', 'Center_Y']:
                            continue
                        if pd.api.types.is_numeric_dtype(df[col]):
                            # 计算均值和标准差
                            mean_val = df[col].mean()
                            std_val = df[col].std()
                            # 写入列名，例如 Stomata_Area_Mean
                            stats[f'{prefix}_{col}_Mean'] = mean_val
                            stats[f'{prefix}_{col}_Std'] = std_val
                    return stats

                # 汇总各类别
                summary_row.update(flatten_stats(stoma_df, 'Stomata'))
                summary_row.update(flatten_stats(pavement_df, 'Pavement'))
                summary_row.update(flatten_stats(aperture_df, 'Aperture'))
                
                # 计算密度 (如果有尺寸信息)
                # 这里简单处理，如果后续有图片物理尺寸输入，可在这里除以面积
                # summary_row['Stomatal_Density'] = ... 

                report=calculator.generate_comprehensive_report(stoma_df,pavement_df,aperture_df,image_name=image_name,image_path=image_path)
                summary_row.update(report['composite_indices'])
                summary_row.update(report['image_info'])
                summary_rows.append(summary_row)

            # 5. 写入 Excel 文件
            with pd.ExcelWriter(self.output_path, engine='openpyxl') as writer:
                from core.measurement_registry import metric_definitions
                pd.DataFrame(metric_definitions().values()).to_excel(writer,sheet_name='Measurement_Definitions',index=False)
                # A. 写入 Summary Sheet (最重要的一张表)
                if summary_rows:
                    summary_df = pd.DataFrame(summary_rows)
                    # 调整列顺序：把 Name, Count 放前面，Mean/Std 放后面
                    first_cols = ['Image_Index', 'Image_Name', 'Stomata_Count', 'Pavement_Count']
                    cols = first_cols + [c for c in summary_df.columns if c not in first_cols]
                    # 过滤掉不存在的列（防止某些 Count 不在数据中）
                    cols = [c for c in cols if c in summary_df.columns]
                    summary_df = summary_df[cols]
                    
                    summary_df.to_excel(writer, sheet_name="Summary_Overview", index=False)
                
                # B. 写入详细合并表 (Tidy Data)
                # 只有当列表不为空时才写入
                if all_stomata_details:
                    # concat 将列表中的 DataFrame 上下拼接
                    combined_stomata = pd.concat(all_stomata_details, ignore_index=True)
                    combined_stomata.to_excel(writer, sheet_name="Detail_Stomata_All", index=False)
                
                if all_pavement_details:
                    combined_pavement = pd.concat(all_pavement_details, ignore_index=True)
                    combined_pavement.to_excel(writer, sheet_name="Detail_Pavement_All", index=False)
                    
                if all_aperture_details:
                    combined_aperture = pd.concat(all_aperture_details, ignore_index=True)
                    combined_aperture.to_excel(writer, sheet_name="Detail_Aperture_All", index=False)
            
            self.finished.emit(self.output_path)
            
        except Exception as e:
            print(f"Batch Export Error: {e}")
            import traceback
            traceback.print_exc()
            self.error.emit(str(e))
