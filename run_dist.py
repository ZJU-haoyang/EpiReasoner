import sys
import os
import multiprocessing
import ctypes

# 1. 环境变量配置
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
# 移除 Triton 缓存配置，不再需要
# 禁用 PyTorch JIT 编译，避免打包环境下的路径问题
os.environ["PYTORCH_JIT"] = "0"
os.environ["TORCH_JIT_DISABLE_SOURCE_RANGE_TRACKING"] = "1"

def _setup_runtime_env():
    """
    针对 PyTorch 的环境初始化。
    已彻底移除 Triton 相关的所有路径注入和 DLL 加载。
    """
    if not getattr(sys, 'frozen', False):
        return

    base_path = os.path.dirname(sys.executable)
    internal_path = getattr(sys, '_MEIPASS', os.path.join(base_path, '_internal'))
    
    # --- 关键路径定义 ---
    conda_bin_path = os.path.join(internal_path, 'conda_bin')
    torch_lib_path = os.path.join(internal_path, 'torch', 'lib')
    
    # 确保 Python 能引用到内部模块
    if internal_path not in sys.path:
        sys.path.insert(0, internal_path)

    # --- DLL 搜索路径优先级 ---
    # 仅保留 Torch 和 Conda 基础库
    dll_paths = [
        torch_lib_path,     
        conda_bin_path,
        internal_path,
        base_path,
    ]
    
    # 将路径写入 PATH 环境变量
    os.environ['PATH'] = os.pathsep.join(dll_paths) + os.pathsep + os.environ['PATH']

    # 注册 DLL 目录
    if hasattr(os, 'add_dll_directory'):
        for p in dll_paths:
            if os.path.exists(p):
                try: os.add_dll_directory(p)
                except Exception as e: print(f"[Debug] Add DLL dir failed: {e}")

    # --- 关键 DLL 预加载 ---
    
    # 锁定 PyTorch 的 OpenMP (防止与 Conda 冲突)
    print("--- Locking PyTorch OpenMP ---")
    omp_path = os.path.join(torch_lib_path, "libiomp5md.dll")
    if os.path.exists(omp_path):
        try:
            ctypes.CDLL(omp_path)
            print("[Info] Locked libiomp5md.dll from Torch Lib")
        except Exception as e:
            print(f"[Warning] Failed to lock Torch OpenMP: {e}")

_setup_runtime_env()

if __name__ == '__main__':
    multiprocessing.freeze_support()

from PyQt5.QtWidgets import QApplication

def main():
    print("--- Starting Application ---")
    try:
        from ui.main_window import EpiReasonerApp
    except ImportError as e:
        import traceback
        traceback.print_exc()
        print("\n" + "="*60)
        print("CRITICAL IMPORT ERROR")
        print(f"Details: {e}")
        print("="*60)
        input("Press Enter to exit...")
        return
    except Exception as e:
        import traceback
        traceback.print_exc()
        input("Runtime Error. Press Enter to exit...")
        return

    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setApplicationName('EpiReasoner')
    app.setOrganizationName('EpiReasoner')
    
    window = EpiReasonerApp()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()