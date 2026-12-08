#!/usr/bin/env python3
"""
最小摄像头示例 - 验证基本功能（兼容旧Pillow版本）
"""

import cv2
import tkinter as tk
from PIL import Image, ImageTk
import threading
import time

class MinimalCameraApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("最小摄像头示例")
        self.root.geometry("640x480")
        
        # 摄像头
        self.camera = None
        self.is_running = False
        self.current_frame = None
        
        # 界面
        self.label = tk.Label(self.root, text="正在初始化...", bg='black', fg='white')
        self.label.pack(fill=tk.BOTH, expand=True)
        
        # 启动
        self.start_camera()
        self.update_display()
        
        # 关闭时清理
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
    
    def start_camera(self):
        """启动摄像头"""
        self.camera = cv2.VideoCapture(0)
        
        if not self.camera.isOpened():
            self.label.config(text="无法打开摄像头")
            return
        
        self.is_running = True
        
        # 在新的线程中读取帧
        def camera_thread():
            while self.is_running:
                ret, frame = self.camera.read()
                if ret:
                    self.current_frame = frame
                time.sleep(0.03)
        
        threading.Thread(target=camera_thread, daemon=True).start()
    
    def update_display(self):
        """更新显示"""
        if self.current_frame is not None:
            # 转换为RGB
            frame_rgb = cv2.cvtColor(self.current_frame, cv2.COLOR_BGR2RGB)
            
            # 转换为PIL图像
            pil_image = Image.fromarray(frame_rgb)
            # 使用旧Pillow版本的常量
            pil_image.thumbnail((620, 460), Image.LANCZOS)
            
            # 转换为Tkinter图像
            tk_image = ImageTk.PhotoImage(pil_image)
            
            # 更新显示
            self.label.config(image=tk_image, text="")
            self.label.image = tk_image
        
        # 继续更新
        self.root.after(50, self.update_display)
    
    def on_close(self):
        """关闭窗口"""
        self.is_running = False
        if self.camera is not None:
            self.camera.release()
        self.root.destroy()
    
    def run(self):
        """运行应用"""
        self.root.mainloop()

if __name__ == "__main__":
    app = MinimalCameraApp()
    app.run()