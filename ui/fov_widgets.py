from PyQt5.QtCore import QThread, pyqtSignal
import numpy as np
from PIL import Image

class TileProcessingThread(QThread):
    """分块处理线程"""
    progress = pyqtSignal(int, int)  # current, total
    tile_finished = pyqtSignal(int, dict)  # tile_index, result
    finished = pyqtSignal(list)  # all results
    error = pyqtSignal(str)
    
    def __init__(self, processor, tiles, prompt):
        super().__init__()
        self.processor = processor
        self.tiles = tiles
        self.prompt = prompt
        self.results = []
    
    def run(self):
        try:
            total_tiles = len(self.tiles)
            
            for i, tile in enumerate(self.tiles):
                self.progress.emit(i + 1, total_tiles)
                
                try:
                    # 处理单个分块
                    result = self.process_single_tile(tile, i)
                    self.results.append(result)
                    self.tile_finished.emit(i, result)
                    
                except Exception as e:
                    print(f"Error processing tile {i}: {e}")
                    continue
            
            self.finished.emit(self.results)
            
        except Exception as e:
            self.error.emit(str(e))
    
    def process_single_tile(self, tile, tile_index):
        """处理单个分块"""
        # 设置图像
        tile_state = self.processor.set_image(tile['image'])
        
        # 使用文本提示
        self.processor.reset_all_prompts(tile_state)
        tile_state = self.processor.set_text_prompt(self.prompt, tile_state)
        
        # 提取结果
        masks = tile_state.get("masks", [])
        boxes = tile_state.get("boxes", [])
        scores = tile_state.get("scores", [])
        
        # 处理结果...
        result = {
            'tile_index': tile_index,
            'tile_image': tile['image'],
            'tile_position': tile['position'],
            'masks': masks,
            'boxes': boxes,
            'scores': scores
        }
        
        return result