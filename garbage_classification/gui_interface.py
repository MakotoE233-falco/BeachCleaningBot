import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from PIL import Image, ImageTk
import threading
import time
import os
from datetime import datetime
import configparser
import cv2
import numpy as np
import logging

logger = logging.getLogger(__name__)

class GarbageRecognitionGUI:
    def __init__(self, root, camera_manager, recognition_processor, garbage_classifier):
        """初始化GUI界面（完全修复版）"""
        self.root = root
        self.camera_manager = camera_manager
        self.recognition_processor = recognition_processor
        self.garbage_classifier = garbage_classifier

        # 加载配置
        self.config = configparser.ConfigParser()
        self.config.read('config.ini', encoding='utf-8')

        # 界面配置
        self.window_width = int(self.config['UI'].get('window_width', '1200'))
        self.window_height = int(self.config['UI'].get('window_height', '700'))
        self.font_family = self.config['UI'].get('font_family', '微软雅黑')
        self.font_size = int(self.config['UI'].get('font_size', '10'))
        self.title_font_size = int(self.config['UI'].get('title_font_size', '16'))
        self.theme = self.config['UI'].get('theme', 'default')

        # 显示区域固定尺寸
        self.display_width = 640
        self.display_height = 480

        # 状态变量
        self.captured_image_path = None
        self.current_photo = None
        self.recognition_results = None
        self.is_processing = False
        self.last_frame_time = 0

        # 颜色方案
        self.colors = self._get_color_scheme()

        # 设置窗口
        self.setup_window()

        # 创建界面
        self.create_widgets()

        # 启动摄像头状态检查
        self.check_camera_status()

        # 调试标志
        self.debug_mode = True

    def _get_color_scheme(self):
        """获取颜色方案"""
        schemes = {
            'default': {
                'bg': '#F0F0F0',
                'fg': '#333333',
                'button_bg': '#4CAF50',
                'button_fg': 'white',
                'frame_bg': '#FFFFFF',
                'title_bg': '#2E8B57',
                'title_fg': 'white',
                'result_bg': '#FFFFFF',
                'result_fg': '#333333',
                'status_bg': '#E8E8E8',
                'status_fg': '#666666',
                'category_colors': {
                    '可回收物': '#2196F3',
                    '有害垃圾': '#F44336',
                    '厨余垃圾': '#4CAF50',
                    '其他垃圾': '#FF9800',
                    '未知': '#9E9E9E'
                }
            },
            'dark': {
                'bg': '#2B2B2B',
                'fg': '#CCCCCC',
                'button_bg': '#4CAF50',
                'button_fg': 'white',
                'frame_bg': '#3C3F41',
                'title_bg': '#2E8B57',
                'title_fg': 'white',
                'result_bg': '#3C3F41',
                'result_fg': '#CCCCCC',
                'status_bg': '#2B2B2B',
                'status_fg': '#888888',
                'category_colors': {
                    '可回收物': '#2196F3',
                    '有害垃圾': '#F44336',
                    '厨余垃圾': '#4CAF50',
                    '其他垃圾': '#FF9800',
                    '未知': '#757575'
                }
            }
        }

        return schemes.get(self.theme, schemes['default'])

    def setup_window(self):
        """设置窗口属性"""
        self.root.title("智能垃圾分类识别系统 v1.0 (修复版)")
        self.root.geometry(f"{self.window_width}x{self.window_height}")
        self.root.configure(bg=self.colors['bg'])

        # 居中显示
        self.root.update_idletasks()
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width - self.window_width) // 2
        y = (screen_height - self.window_height) // 2
        self.root.geometry(f"+{x}+{y}")

        # 设置图标（如果有）
        try:
            icon_path = os.path.join(os.path.dirname(__file__), 'icon.ico')
            if os.path.exists(icon_path):
                self.root.iconbitmap(icon_path)
        except:
            pass

    def create_widgets(self):
        """创建所有界面组件"""
        # 标题栏
        self.create_title_bar()

        # 主内容区域
        self.create_main_content()

        # 控制按钮区域
        self.create_control_buttons()

        # 状态栏
        self.create_status_bar()

    def create_title_bar(self):
        """创建标题栏"""
        title_frame = tk.Frame(
            self.root,
            height=50,
            bg=self.colors['title_bg'],
            relief=tk.FLAT
        )
        title_frame.pack(fill=tk.X, side=tk.TOP)
        title_frame.pack_propagate(False)

        title_label = tk.Label(
            title_frame,
            text="智能垃圾分类识别系统 v1.0 (修复版)",
            font=(self.font_family, self.title_font_size, 'bold'),
            fg=self.colors['title_fg'],
            bg=self.colors['title_bg']
        )
        title_label.pack(side=tk.LEFT, padx=20, pady=10)

        # 添加使用统计标签
        self.usage_label = tk.Label(
            title_frame,
            text="今日已用: 0/500 次",
            font=(self.font_family, self.font_size),
            fg=self.colors['title_fg'],
            bg=self.colors['title_bg']
        )
        self.usage_label.pack(side=tk.RIGHT, padx=20, pady=10)

    def create_main_content(self):
        """创建主内容区域"""
        main_frame = tk.Frame(self.root, bg=self.colors['bg'])
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 左侧：摄像头/图片显示区域
        left_frame = tk.Frame(
            main_frame,
            bg=self.colors['frame_bg'],
            relief=tk.RAISED,
            bd=2,
            width=self.display_width + 20,
            height=self.display_height + 20
        )
        left_frame.pack(side=tk.LEFT, padx=(0, 5))
        left_frame.pack_propagate(False)

        # 摄像头画面标签
        self.camera_label = tk.Label(
            left_frame,
            text="摄像头未启动\n\n点击'打开摄像头'按钮开始",
            font=(self.font_family, 12),
            fg=self.colors['fg'],
            bg=self.colors['frame_bg'],
            justify=tk.CENTER
        )
        self.camera_label.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 右侧：识别结果显示区域
        right_frame = tk.Frame(main_frame, bg=self.colors['frame_bg'], relief=tk.RAISED, bd=2)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))

        # 结果标题
        result_title = tk.Label(
            right_frame,
            text="识别结果",
            font=(self.font_family, 14, 'bold'),
            fg=self.colors['fg'],
            bg=self.colors['frame_bg']
        )
        result_title.pack(anchor=tk.W, padx=10, pady=(10, 5))

        # 创建可滚动的结果文本框
        result_frame = tk.Frame(right_frame, bg=self.colors['result_bg'])
        result_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        # 使用Text widget并添加滚动条
        text_frame = tk.Frame(result_frame)
        text_frame.pack(fill=tk.BOTH, expand=True)

        self.result_text = tk.Text(
            text_frame,
            font=(self.font_family, self.font_size),
            fg=self.colors['result_fg'],
            bg=self.colors['result_bg'],
            wrap=tk.WORD,
            state=tk.DISABLED
        )

        scrollbar = tk.Scrollbar(text_frame, command=self.result_text.yview)
        self.result_text.configure(yscrollcommand=scrollbar.set)

        self.result_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 配置文本标签
        self.configure_text_tags()

        # 底部统计信息
        stats_frame = tk.Frame(right_frame, bg=self.colors['frame_bg'])
        stats_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

        self.stats_label = tk.Label(
            stats_frame,
            text="识别统计: 0个物体 | 0次识别",
            font=(self.font_family, self.font_size),
            fg=self.colors['fg'],
            bg=self.colors['frame_bg']
        )
        self.stats_label.pack(anchor=tk.W)

    def create_control_buttons(self):
        """创建控制按钮"""
        button_frame = tk.Frame(self.root, bg=self.colors['bg'], height=60)
        button_frame.pack(fill=tk.X, side=tk.BOTTOM, padx=10, pady=(0, 10))
        button_frame.pack_propagate(False)

        # 按钮列表
        buttons = [
            ("打开摄像头", self.on_camera_toggle, '#4CAF50'),
            ("拍照", self.on_capture, '#2196F3'),
            ("识别", self.on_recognize, '#FF9800'),
            ("保存结果", self.on_save, '#9C27B0'),
            ("重新拍照", self.on_recapture, '#607D8B'),
            ("上传图片", self.on_upload, '#009688'),
            ("退出系统", self.on_exit, '#F44336')
        ]

        # 创建按钮
        for text, command, color in buttons:
            btn = tk.Button(
                button_frame,
                text=text,
                command=command,
                font=(self.font_family, self.font_size, 'bold'),
                bg=color,
                fg='white',
                activebackground=color,
                activeforeground='white',
                relief=tk.RAISED,
                bd=2,
                padx=20,
                pady=8
            )
            btn.pack(side=tk.LEFT, padx=5)

            # 保存按钮引用以便后续禁用/启用
            if text == "拍照":
                self.capture_btn = btn
                btn.config(state=tk.DISABLED)
            elif text == "识别":
                self.recognize_btn = btn
                btn.config(state=tk.DISABLED)
            elif text == "重新拍照":
                self.recapture_btn = btn
                btn.config(state=tk.DISABLED)
            elif text == "打开摄像头":
                self.camera_btn = btn

    def create_status_bar(self):
        """创建状态栏"""
        self.status_frame = tk.Frame(
            self.root,
            height=30,
            bg=self.colors['status_bg'],
            relief=tk.SUNKEN,
            bd=1
        )
        self.status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        self.status_frame.pack_propagate(False)

        self.status_label = tk.Label(
            self.status_frame,
            text="就绪",
            font=(self.font_family, self.font_size),
            fg=self.colors['status_fg'],
            bg=self.colors['status_bg'],
            anchor=tk.W
        )
        self.status_label.pack(side=tk.LEFT, padx=10)

        # 添加时间显示
        self.time_label = tk.Label(
            self.status_frame,
            text="",
            font=(self.font_family, self.font_size),
            fg=self.colors['status_fg'],
            bg=self.colors['status_bg'],
            anchor=tk.E
        )
        self.time_label.pack(side=tk.RIGHT, padx=10)

        # 启动时间更新
        self.update_time()

    def update_time(self):
        """更新时间显示"""
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.time_label.config(text=current_time)
        self.root.after(1000, self.update_time)

    def check_camera_status(self):
        """检查摄像头状态并更新显示 - 修复版"""
        if self.camera_manager.is_capturing:
            try:
                # 获取摄像头帧
                frame = self.camera_manager.get_current_frame()
                
                if frame is not None:
                    # 显示帧
                    self.display_camera_frame(frame)
                    
                    # 设置下一次检查（15fps）
                    self.root.after(66, self.check_camera_status)
                else:
                    # 显示等待信息
                    current_time = time.time()
                    if current_time - self.last_frame_time > 2.0:
                        self.camera_label.config(
                            image=None,
                            text="等待摄像头数据...",
                            bg='black',
                            fg='white'
                        )
                    
                    # 降低检查频率
                    self.root.after(200, self.check_camera_status)
                
                # 更新按钮状态
                self.camera_btn.config(text="关闭摄像头", bg='#F44336')
                self.capture_btn.config(state=tk.NORMAL)
                
            except Exception as e:
                if self.debug_mode:
                    print(f"[ERROR] check_camera_status出错: {e}")
                # 出错后继续检查
                self.root.after(1000, self.check_camera_status)
        else:
            # 摄像头未启动状态
            self.camera_label.config(
                image=None,
                text="摄像头未启动\n\n点击'打开摄像头'按钮开始",
                bg=self.colors['frame_bg'],
                fg=self.colors['fg']
            )
            
            # 更新按钮状态
            self.camera_btn.config(text="打开摄像头", bg='#4CAF50')
            self.capture_btn.config(state=tk.DISABLED)
            
            # 设置下一次检查
            self.root.after(2000, self.check_camera_status)

    def display_camera_frame(self, frame):
        """显示摄像头帧 - 修复版"""
        try:
            if frame is None:
                if self.debug_mode:
                    print("[WARN] display_camera_frame: 帧为None")
                return
            
            # 记录最后帧时间
            self.last_frame_time = time.time()
            
            # 调试信息
            if self.debug_mode:
                print(f"[DEBUG] display_camera_frame: 帧形状={frame.shape}, 类型={type(frame)}")
            
            # 确保帧是numpy数组
            if not isinstance(frame, np.ndarray):
                if self.debug_mode:
                    print(f"[ERROR] 帧不是numpy数组: {type(frame)}")
                return
            
            # 检查帧维度
            if len(frame.shape) != 3:
                if self.debug_mode:
                    print(f"[ERROR] 帧维度不正确: {frame.shape}")
                return
            
            # 确保是RGB格式（OpenCV通常是BGR）
            try:
                # 如果帧是BGR格式（OpenCV默认），转换为RGB
                if frame.shape[2] == 3:
                    # 简单检测是否为BGR：检查第一个像素的B和R值
                    if frame[0, 0, 0] > frame[0, 0, 2]:  # B > R，可能是BGR
                        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        if self.debug_mode:
                            print("[DEBUG] 转换BGR到RGB")
                    else:
                        frame_rgb = frame
                else:
                    if self.debug_mode:
                        print(f"[WARN] 帧通道数不为3: {frame.shape[2]}")
                    frame_rgb = frame
            except Exception as e:
                if self.debug_mode:
                    print(f"[ERROR] 帧格式转换失败: {e}")
                frame_rgb = frame
            
            # 转换为PIL图像
            try:
                pil_image = Image.fromarray(frame_rgb)
            except Exception as e:
                if self.debug_mode:
                    print(f"[ERROR] PIL图像创建失败: {e}")
                return
            
            # 获取标签实际大小
            label_width = self.camera_label.winfo_width()
            label_height = self.camera_label.winfo_height()
            
            # 如果标签大小未知，使用默认大小
            if label_width <= 1 or label_height <= 1:
                label_width = self.display_width
                label_height = self.display_height
            
            # 调整图像大小
            try:
                # 计算缩放比例
                img_width, img_height = pil_image.size
                scale = min(label_width / img_width, label_height / img_height)
                new_width = int(img_width * scale * 0.95)  # 留出边距
                new_height = int(img_height * scale * 0.95)
                
                # 调整大小（兼容旧版Pillow）
                try:
                    # 尝试新版本的Resampling
                    pil_image = pil_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
                except AttributeError:
                    # 回退到旧版本
                    pil_image = pil_image.resize((new_width, new_height), Image.LANCZOS)
                    
            except Exception as e:
                if self.debug_mode:
                    print(f"[ERROR] 调整图像大小时出错: {e}")
                # 如果调整大小失败，使用原图
            
            # 转换为Tkinter PhotoImage
            try:
                tk_image = ImageTk.PhotoImage(pil_image)
            except Exception as e:
                if self.debug_mode:
                    print(f"[ERROR] 创建Tkinter图像失败: {e}")
                return
            
            # 更新显示
            self.camera_label.config(
                image=tk_image,
                text="",
                bg='black'
            )
            
            # 关键：保持引用，避免被垃圾回收
            self.current_photo = tk_image
            
        except Exception as e:
            if self.debug_mode:
                print(f"[ERROR] display_camera_frame出错: {e}")
                import traceback
                traceback.print_exc()
            
            # 显示错误信息
            self.camera_label.config(
                image=None,
                text=f"显示错误",
                bg='red',
                fg='white'
            )

    def display_image(self, image_path):
        """显示图片"""
        try:
            if not os.path.exists(image_path):
                if self.debug_mode:
                    print(f"[ERROR] 图片不存在: {image_path}")
                return False
            
            # 使用PIL打开图片
            pil_image = Image.open(image_path)
            
            # 获取标签实际大小
            label_width = self.camera_label.winfo_width()
            label_height = self.camera_label.winfo_height()
            
            # 如果标签大小未知，使用默认大小
            if label_width <= 1 or label_height <= 1:
                label_width = self.display_width
                label_height = self.display_height
            
            # 调整图像大小
            try:
                # 计算缩放比例
                img_width, img_height = pil_image.size
                scale = min(label_width / img_width, label_height / img_height)
                new_width = int(img_width * scale * 0.95)
                new_height = int(img_height * scale * 0.95)
                
                # 调整大小（兼容旧版Pillow）
                try:
                    pil_image = pil_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
                except AttributeError:
                    pil_image = pil_image.resize((new_width, new_height), Image.LANCZOS)
                    
            except Exception as e:
                if self.debug_mode:
                    print(f"[WARN] 调整图片大小失败: {e}")
            
            # 转换为Tkinter PhotoImage
            tk_image = ImageTk.PhotoImage(pil_image)
            
            # 更新显示
            self.camera_label.config(
                image=tk_image,
                text="",
                bg='black'
            )
            
            # 保存当前图片引用
            self.current_photo = tk_image
            
            return True
            
        except Exception as e:
            if self.debug_mode:
                print(f"[ERROR] 显示图片失败: {e}")
            
            self.camera_label.config(
                image=None,
                text=f"无法显示图片\n{os.path.basename(image_path)}",
                bg=self.colors['frame_bg']
            )
            
            return False

    def update_status(self, message):
        """更新状态栏消息"""
        self.status_label.config(text=message)
        self.root.update_idletasks()

    def update_usage(self):
        """更新使用统计"""
        try:
            stats = self.recognition_processor.get_usage_statistics()
            self.usage_label.config(text=f"今日已用: {stats['today_usage']}/{stats['max_daily_free']} 次")
        except:
            self.usage_label.config(text="今日已用: 0/500 次")

    def clear_results(self):
        """清空结果区域"""
        self.result_text.config(state=tk.NORMAL)
        self.result_text.delete(1.0, tk.END)
        self.result_text.config(state=tk.DISABLED)
        self.recognition_results = None

    def display_results(self, results):
        """显示识别结果"""
        self.clear_results()
        self.recognition_results = results

        # 检查是否有错误
        if 'error' in results:
            self._display_error(results)
            return

        self.result_text.config(state=tk.NORMAL)

        # 添加标题
        self.result_text.insert(tk.END, "识别结果\n", "title")
        self.result_text.insert(tk.END, "=" * 40 + "\n\n")

        if 'result' in results and results['result']:
            items = results['result']

            for i, item in enumerate(items, 1):
                item_name = item.get('keyword', '未知物体')
                confidence = item.get('score', 0) * 100

                # 垃圾分类
                category, match_score = self.garbage_classifier.classify(item_name, item.get('score', 0))
                category_color = self.colors['category_colors'].get(category, '#9E9E9E')

                # 显示物品信息
                self.result_text.insert(tk.END, f"{i}. {item_name}\n", "item_name")
                self.result_text.insert(tk.END, f"   置信度: {confidence:.1f}%\n", "confidence")
                self.result_text.insert(tk.END, f"   垃圾分类: ", "category_label")

                # 使用标签显示分类，以便着色
                self.result_text.insert(tk.END, category + "\n", f"category_{category}")

                # 显示描述信息
                if 'baike_info' in item:
                    baike = item['baike_info']
                    description = baike.get('description', '')
                    if description:
                        self.result_text.insert(tk.END, f"   描述: {description[:100]}...\n\n", "description")
                    else:
                        self.result_text.insert(tk.END, "\n", "description")
                else:
                    self.result_text.insert(tk.END, "\n", "description")

            # 添加统计信息
            total_items = len(items)
            elapsed_time = results.get('elapsed_time', 0)
            today_usage = results.get('today_usage', 0)

            self.result_text.insert(tk.END, "\n" + "=" * 40 + "\n")
            self.result_text.insert(tk.END, f"统计信息:\n", "stats_title")
            self.result_text.insert(tk.END, f"识别物体数: {total_items}个\n")
            self.result_text.insert(tk.END, f"识别耗时: {elapsed_time:.2f}秒\n")
            self.result_text.insert(tk.END, f"今日API使用: {today_usage}次\n")

            # 更新按钮状态
            self.recognize_btn.config(state=tk.DISABLED)
            self.recapture_btn.config(state=tk.NORMAL)

        else:
            self.result_text.insert(tk.END, "未识别到任何物体\n")

        self.result_text.config(state=tk.DISABLED)

        # 滚动到顶部
        self.result_text.see(1.0)

        # 更新统计标签
        try:
            stats = self.garbage_classifier.get_statistics()
            self.stats_label.config(text=f"识别统计: {stats['total']}个物体 | {today_usage}次识别")
        except:
            self.stats_label.config(text=f"识别统计: {len(items) if 'result' in results else 0}个物体 | {today_usage}次识别")

        # 更新使用统计
        self.update_usage()

    def _display_error(self, results):
        """显示错误信息"""
        error_msg = results.get('error', '未知错误')
        error_code = results.get('code', 0)

        self.result_text.config(state=tk.NORMAL)
        self.result_text.insert(tk.END, "识别失败\n", "error_title")
        self.result_text.insert(tk.END, "=" * 40 + "\n\n")
        self.result_text.insert(tk.END, f"错误代码: {error_code}\n")
        self.result_text.insert(tk.END, f"错误信息: {error_msg}\n\n")
        self.result_text.insert(tk.END, "建议:\n")

        if error_code == 1003:  # 额度用完
            self.result_text.insert(tk.END, "- 今日免费额度已用完，请明天再试\n")
            self.result_text.insert(tk.END, "- 或联系管理员增加额度\n")
        elif error_code == 1004:  # Token获取失败
            self.result_text.insert(tk.END, "- 检查API Key和Secret Key配置\n")
            self.result_text.insert(tk.END, "- 检查网络连接\n")
        elif error_code == 1005:  # 超时
            self.result_text.insert(tk.END, "- 网络连接较慢，请稍后重试\n")
            self.result_text.insert(tk.END, "- 检查网络连接\n")
        elif error_code == 1006:  # 网络错误
            self.result_text.insert(tk.END, "- 检查网络连接\n")
            self.result_text.insert(tk.END, "- 尝试重新连接\n")
        else:
            self.result_text.insert(tk.END, "- 请稍后重试\n")
            self.result_text.insert(tk.END, "- 如问题持续，请联系技术支持\n")

        self.result_text.config(state=tk.DISABLED)

    def configure_text_tags(self):
        """配置文本标签样式"""
        # 清除现有标签
        for tag in self.result_text.tag_names():
            self.result_text.tag_delete(tag)

        # 配置新标签
        self.result_text.tag_configure("title",
                                       font=(self.font_family, 14, 'bold'),
                                       foreground=self.colors['fg']
                                       )

        self.result_text.tag_configure("item_name",
                                       font=(self.font_family, self.font_size, 'bold'),
                                       foreground='#333333'
                                       )

        self.result_text.tag_configure("confidence",
                                       font=(self.font_family, self.font_size),
                                       foreground='#666666'
                                       )

        self.result_text.tag_configure("category_label",
                                       font=(self.font_family, self.font_size),
                                       foreground='#666666'
                                       )

        self.result_text.tag_configure("description",
                                       font=(self.font_family, self.font_size - 1),
                                       foreground='#888888'
                                       )

        self.result_text.tag_configure("stats_title",
                                       font=(self.font_family, self.font_size, 'bold'),
                                       foreground=self.colors['fg']
                                       )

        self.result_text.tag_configure("error_title",
                                       font=(self.font_family, 14, 'bold'),
                                       foreground='#F44336'
                                       )

        # 为每个分类创建颜色标签
        for category, color in self.colors['category_colors'].items():
            self.result_text.tag_configure(f"category_{category}",
                                           font=(self.font_family, self.font_size, 'bold'),
                                           foreground=color
                                           )

    def on_camera_toggle(self):
        """摄像头开关按钮事件"""
        if self.camera_manager.is_capturing:
            # 关闭摄像头
            self.camera_manager.stop_camera()
            self.camera_label.config(
                image=None,
                text="摄像头已关闭\n\n点击'打开摄像头'按钮开始",
                bg=self.colors['frame_bg']
            )
            self.capture_btn.config(state=tk.DISABLED)
            self.update_status("摄像头已关闭")
        else:
            # 打开摄像头
            if self.camera_manager.start_camera():
                # 清空当前显示的图片
                self.camera_label.config(
                    image=None,
                    text="正在启动摄像头...",
                    bg='black'
                )

                self.capture_btn.config(state=tk.NORMAL)
                self.update_status("摄像头已开启")

                # 短暂延迟后开始检查状态
                self.root.after(500, self.check_camera_status)
            else:
                messagebox.showerror("错误", "无法打开摄像头，请检查摄像头连接")
                self.update_status("摄像头打开失败")

    def on_capture(self):
        """拍照按钮事件"""
        if not self.camera_manager.is_capturing:
            messagebox.showwarning("警告", "请先打开摄像头")
            return

        # 拍照
        self.update_status("正在拍照...")
        image_path = self.camera_manager.capture_image()

        if image_path:
            self.captured_image_path = image_path

            # 显示拍摄的图片
            self.display_image(image_path)

            # 更新按钮状态
            self.recognize_btn.config(state=tk.NORMAL)
            self.recapture_btn.config(state=tk.NORMAL)

            self.update_status(f"拍照成功: {os.path.basename(image_path)}")

            # 清空之前的结果
            self.clear_results()
        else:
            messagebox.showerror("错误", "拍照失败")
            self.update_status("拍照失败")

    def on_recapture(self):
        """重新拍照按钮事件"""
        self.captured_image_path = None

        if self.camera_manager.is_capturing:
            self.camera_label.config(
                image=None,
                text="摄像头画面",
                bg='black'
            )
            self.recognize_btn.config(state=tk.DISABLED)
            self.recapture_btn.config(state=tk.DISABLED)
            self.clear_results()
            self.update_status("已重置，可重新拍照")
        else:
            self.camera_label.config(
                image=None,
                text="摄像头未启动\n\n点击'打开摄像头'按钮开始",
                bg=self.colors['frame_bg']
            )
            self.update_status("请先打开摄像头")

    def on_recognize(self):
        """识别按钮事件"""
        if not self.captured_image_path:
            messagebox.showwarning("警告", "请先拍照或上传图片")
            return

        if self.is_processing:
            return

        # 在后台线程中进行识别
        self.is_processing = True
        self.recognize_btn.config(state=tk.DISABLED, text="识别中...")
        self.update_status("正在识别图片...")

        threading.Thread(target=self._recognize_thread, daemon=True).start()

    def _recognize_thread(self):
        """识别线程"""
        try:
            # 调用识别处理器
            results = self.recognition_processor.recognize_image(self.captured_image_path)

            # 在主线程中更新UI
            self.root.after(0, self._update_after_recognition, results)
        except Exception as e:
            self.root.after(0, self._recognition_error, str(e))

    def _update_after_recognition(self, results):
        """识别完成后更新UI"""
        self.is_processing = False
        self.recognize_btn.config(state=tk.DISABLED, text="识别")

        # 显示结果
        self.display_results(results)

        if 'error' in results:
            self.update_status(f"识别失败: {results['error']}")
        else:
            self.update_status("识别完成")

    def _recognition_error(self, error_msg):
        """识别错误处理"""
        self.is_processing = False
        self.recognize_btn.config(state=tk.NORMAL, text="识别")
        messagebox.showerror("识别错误", f"识别过程中发生错误:\n{error_msg}")
        self.update_status("识别失败")

    def on_save(self):
        """保存结果按钮事件"""
        if not self.recognition_results:
            messagebox.showwarning("警告", "没有可保存的结果")
            return

        # 选择保存位置
        filename = filedialog.asksaveasfilename(
            title="保存识别结果",
            defaultextension=".json",
            filetypes=[
                ("JSON文件", "*.json"),
                ("文本文件", "*.txt"),
                ("所有文件", "*.*")
            ]
        )

        if filename:
            try:
                # 保存结果
                self.recognition_processor.save_result_to_file(
                    self.recognition_results,
                    filename
                )
                messagebox.showinfo("成功", f"结果已保存到:\n{filename}")
                self.update_status(f"结果已保存: {os.path.basename(filename)}")
            except Exception as e:
                messagebox.showerror("错误", f"保存失败:\n{str(e)}")
                self.update_status("保存失败")

    def on_upload(self):
        """上传图片按钮事件"""
        # 选择图片文件
        filetypes = [
            ("图片文件", "*.jpg *.jpeg *.png *.bmp *.gif"),
            ("所有文件", "*.*")
        ]

        filename = filedialog.askopenfilename(
            title="选择垃圾图片",
            filetypes=filetypes
        )

        if filename:
            # 显示图片
            if self.display_image(filename):
                self.captured_image_path = filename

                # 更新按钮状态
                self.recognize_btn.config(state=tk.NORMAL)
                self.recapture_btn.config(state=tk.NORMAL)

                # 清空之前的结果
                self.clear_results()

                self.update_status(f"已加载图片: {os.path.basename(filename)}")
            else:
                messagebox.showerror("错误", "无法加载图片")
                self.update_status("图片加载失败")

    def on_exit(self):
        """退出系统按钮事件"""
        if messagebox.askyesno("确认", "确定要退出系统吗？"):
            # 关闭摄像头
            self.camera_manager.stop_camera()
            # 关闭窗口
            self.root.quit()
            self.root.destroy()