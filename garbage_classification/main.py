#!/usr/bin/env python3
"""
树莓派垃圾分类识别系统 - 主程序
环境：树莓派4 + Ubuntu 20.04 + Python 3.8.10
"""

import os
import sys
import logging
from datetime import datetime
import tkinter as tk

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 配置日志
log_dir = 'logs'
os.makedirs(log_dir, exist_ok=True)
log_file = os.path.join(log_dir, f'app_{datetime.now().strftime("%Y%m%d")}.log')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

def main():
    """主函数"""
    try:
        logger.info("启动树莓派垃圾分类识别系统...")
        
        # 导入模块
        from camera_manager import CameraManager
        from recognition_processor import RecognitionProcessor
        from garbage_classifier import GarbageClassifier
        from gui_interface import GarbageRecognitionGUI
        
        # 初始化模块
        logger.info("初始化摄像头管理器...")
        camera_manager = CameraManager()
        
        logger.info("初始化识别处理器...")
        recognition_processor = RecognitionProcessor()
        
        logger.info("初始化垃圾分类器...")
        garbage_classifier = GarbageClassifier()
        
        # 创建GUI
        logger.info("创建GUI界面...")
        root = tk.Tk()
        app = GarbageRecognitionGUI(root, camera_manager, recognition_processor, garbage_classifier)
        
        # 启动主循环
        logger.info("启动主循环...")
        root.mainloop()
        
    except KeyboardInterrupt:
        logger.info("程序被用户中断")
    except Exception as e:
        logger.error(f"程序运行出错: {e}", exc_info=True)
        print(f"错误: {e}")
        input("按Enter键退出...")
    finally:
        logger.info("程序退出")

if __name__ == "__main__":
    main()