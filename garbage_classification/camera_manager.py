#!/usr/bin/env python3
"""
树莓派摄像头管理模块 - 强制V4L2版本
"""

import cv2
import os
import threading
import time
import queue
from datetime import datetime
import logging

# 强制使用V4L2，禁用GStreamer
os.environ['OPENCV_VIDEOIO_PREFER_V4L'] = '1'
os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'

logger = logging.getLogger(__name__)

class CameraManager:
    def __init__(self, config_file='config.ini'):
        """初始化摄像头管理器"""
        # 摄像头参数
        self.camera_index = 0  # /dev/video0
        self.display_width = 640
        self.display_height = 480
        self.target_fps = 15
        
        # 线程控制
        self.is_capturing = False
        self.camera_thread = None
        self.lock = threading.Lock()
        
        # 帧缓存
        self.frame_queue = queue.Queue(maxsize=1)
        self.last_frame_time = 0
        
        # 保存路径
        self.save_path = 'captures'
        os.makedirs(self.save_path, exist_ok=True)
        
        logger.info("摄像头管理器初始化完成（强制V4L2）")
    
    def start_camera(self):
        """启动摄像头"""
        if self.is_capturing:
            logger.warning("摄像头已在运行中")
            return True
        
        try:
            # 清空队列
            while not self.frame_queue.empty():
                try:
                    self.frame_queue.get_nowait()
                except:
                    break
            
            # 启动线程
            self.is_capturing = True
            self.camera_thread = threading.Thread(target=self._camera_worker, daemon=True)
            self.camera_thread.start()
            
            # 等待摄像头初始化
            logger.info("等待摄像头初始化...")
            
            # 等待第一帧
            timeout = time.time() + 10
            while time.time() < timeout and self.is_capturing:
                if not self.frame_queue.empty():
                    logger.info("摄像头初始化成功")
                    return True
                time.sleep(0.1)
            
            if self.is_capturing:
                logger.warning("摄像头初始化超时，但继续运行...")
                return True
            else:
                return False
                
        except Exception as e:
            logger.error(f"启动摄像头失败: {e}")
            self.is_capturing = False
            return False
    
    def _camera_worker(self):
        """摄像头工作线程"""
        logger.info("摄像头工作线程启动")
        camera = None
        
        try:
            # 使用V4L2打开摄像头
            camera = cv2.VideoCapture(self.camera_index, cv2.CAP_V4L2)
            
            if not camera.isOpened():
                logger.error("无法使用V4L2打开摄像头，尝试默认方式")
                camera = cv2.VideoCapture(self.camera_index)
            
            if not camera.isOpened():
                logger.error("无法打开摄像头")
                return
            
            # 设置摄像头参数
            camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.display_width)
            camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.display_height)
            camera.set(cv2.CAP_PROP_FPS, self.target_fps)
            
            logger.info(f"摄像头已打开，分辨率: {self.display_width}x{self.display_height}")
            
            # 主循环
            while self.is_capturing:
                ret, frame = camera.read()
                
                if ret and frame is not None:
                    # 转换为RGB格式
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    
                    # 放入队列（如果队列满则丢弃旧帧）
                    if self.frame_queue.full():
                        try:
                            self.frame_queue.get_nowait()
                        except queue.Empty:
                            pass
                    
                    try:
                        self.frame_queue.put_nowait(frame_rgb)
                        self.last_frame_time = time.time()
                    except queue.Full:
                        pass
                    
                else:
                    logger.warning("读取帧失败")
                    time.sleep(0.1)
                
                # 控制帧率
                time.sleep(0.033)  # 约30fps
        
        except Exception as e:
            logger.error(f"摄像头工作线程错误: {e}")
        finally:
            if camera is not None:
                camera.release()
            logger.info("摄像头工作线程结束")
    
    def stop_camera(self):
        """停止摄像头"""
        if not self.is_capturing:
            return
        
        self.is_capturing = False
        
        if self.camera_thread and self.camera_thread.is_alive():
            self.camera_thread.join(timeout=3)
        
        # 清空队列
        while not self.frame_queue.empty():
            try:
                self.frame_queue.get_nowait()
            except:
                break
        
        logger.info("摄像头已停止")
    
    def get_current_frame(self):
        """获取当前帧"""
        try:
            if not self.frame_queue.empty():
                return self.frame_queue.get_nowait()
            else:
                return None
        except queue.Empty:
            return None
    
    def capture_image(self, filename=None):
        """捕获当前帧并保存为图片"""
        if not self.is_capturing:
            logger.error("摄像头未启动")
            return None
        
        # 获取当前帧
        frame = self.get_current_frame()
        if frame is None:
            logger.error("无法获取摄像头帧")
            return None
        
        # 生成文件名
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"capture_{timestamp}.jpg"
        
        if not os.path.isabs(filename):
            filename = os.path.join(self.save_path, filename)
        
        try:
            # 转换为BGR保存
            frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            cv2.imwrite(filename, frame_bgr, [cv2.IMWRITE_JPEG_QUALITY, 90])
            logger.info(f"图片已保存: {filename}")
            return filename
        except Exception as e:
            logger.error(f"保存图片失败: {e}")
            return None
    
    def is_ready(self):
        """检查摄像头是否就绪"""
        return self.is_capturing and not self.frame_queue.empty()
    
    def __del__(self):
        """析构函数"""
        self.stop_camera()