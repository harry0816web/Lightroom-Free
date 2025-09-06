#!/usr/bin/env python3
"""
LR-Free GUI - 最終解決方案
使用 Canvas 替代 Label 來解決 macOS 圖片顯示問題
"""

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox
import numpy as np
from PIL import Image, ImageTk
import cv2

# 設置環境變數
os.environ['TK_SILENCE_DEPRECATION'] = '1'

# 導入 LR-Free core 模組
try:
    from lrfree.core.color_adapter import read_image_to_linear, save_linear_to_image
    from lrfree.core.exposure import exposure_adjustment
    from lrfree.core.contrast import contrast_adjustment
    from lrfree.core.wb import white_balance
    print("成功載入 LR-Free core 模組")
except ImportError as e:
    print(f"載入 LR-Free core 模組失敗: {e}")
    print("使用備用函數...")
    
    # 備用函數
    def read_image_to_linear(file_path):
        """備用函數：直接讀取圖片"""
        img = cv2.imread(file_path)
        if img is None:
            raise ValueError(f"無法讀取圖片: {file_path}")
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        return img_rgb.astype(np.float32) / 255.0, {}

    def save_linear_to_image(image, output_path):
        """備用函數：保存圖片"""
        img_bgr = cv2.cvtColor((image * 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
        cv2.imwrite(output_path, img_bgr)

    def exposure_adjustment(image, params):
        """備用函數：曝光調整"""
        ev = params.get('ev', 0.0)
        return image * (2.0 ** ev)

    def contrast_adjustment(image, params):
        """備用函數：對比度調整"""
        contrast = params.get('contrast', 0.0)
        return np.clip(image + contrast * (image - 0.5), 0, 1)

    def white_balance(image, params):
        """備用函數：白平衡"""
        return image


class LRFreeGUIFinalSolution:
    def __init__(self, root):
        self.root = root
        self.root.title("LR-Free")
        self.root.geometry("1200x800")
        self.root.configure(bg='white')
        
        # 初始化變數
        self.original_image = None
        self.current_image = None
        self.image_path = None
        
        print("初始化最終解決方案 GUI...")
        
        # 創建界面
        self.create_widgets()
        
        # 立即顯示測試
        self.root.after(500, self.show_test)
        
        print("最終解決方案 GUI 初始化完成")
    
    def create_widgets(self):
        """創建界面元件"""
        print("創建界面元件...")
        
        # 標題
        title_label = tk.Label(self.root, text="LR-Free", 
                              font=("Arial", 18, "bold"), bg='white', fg='black')
        title_label.pack(pady=20)
        
        # 主框架
        main_frame = tk.Frame(self.root, bg='white')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # 左側控制面板
        control_frame = tk.Frame(main_frame, bg='lightblue', relief=tk.RAISED, bd=2)
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 20))
        
        # 右側圖片顯示
        image_frame = tk.Frame(main_frame, bg='lightgreen', relief=tk.RAISED, bd=2)
        image_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 創建控制面板
        self.create_control_panel(control_frame)
        
        # 創建圖片顯示區域
        self.create_image_display(image_frame)
        
        print("界面元件創建完成")
    
    def create_control_panel(self, parent):
        """創建控制面板"""
        print("創建控制面板...")
        
        # 控制面板標題
        control_title = tk.Label(parent, text="控制面板", 
                                font=("Arial", 14, "bold"), bg='lightblue', fg='black')
        control_title.pack(pady=10)
        
        # 檔案操作
        file_title = tk.Label(parent, text="檔案操作", 
                             font=("Arial", 12, "bold"), bg='lightblue', fg='black')
        file_title.pack(pady=(20, 5))
        
        tk.Button(parent, text="開啟照片", command=self.open_image, 
                 width=15, height=2, font=("Arial", 10, "bold"),
                 bg='green', fg='white').pack(pady=5)
        tk.Button(parent, text="匯出照片", command=self.export_image, 
                 width=15, height=2, font=("Arial", 10, "bold"),
                 bg='blue', fg='white').pack(pady=5)
        tk.Button(parent, text="重置", command=self.reset_params, 
                 width=15, height=2, font=("Arial", 10, "bold"),
                 bg='orange', fg='white').pack(pady=5)
        
        # 測試按鈕
        test_title = tk.Label(parent, text="測試功能", 
                             font=("Arial", 12, "bold"), bg='lightblue', fg='black')
        test_title.pack(pady=(30, 5))
        
        tk.Button(parent, text="測試純色", command=self.test_pure_color, 
                 width=15, height=2, font=("Arial", 10, "bold"),
                 bg='purple', fg='white').pack(pady=5)
        
        tk.Button(parent, text="測試文字", command=self.test_text, 
                 width=15, height=2, font=("Arial", 10, "bold"),
                 bg='brown', fg='white').pack(pady=5)
        
        # 曝光調整
        exposure_title = tk.Label(parent, text="曝光調整", 
                                 font=("Arial", 12, "bold"), bg='lightblue', fg='black')
        exposure_title.pack(pady=(30, 5))
        
        tk.Label(parent, text="曝光 (EV)", bg='lightblue', 
                font=("Arial", 10, "bold")).pack(anchor=tk.W, padx=10)
        self.exposure_var = tk.DoubleVar(value=0.0)
        self.exposure_scale = tk.Scale(
            parent, from_=-5.0, to=5.0, variable=self.exposure_var,
            command=self.update_image, orient=tk.HORIZONTAL, length=200,
            resolution=0.1, showvalue=1, bg='lightblue'
        )
        self.exposure_scale.pack(pady=5, padx=10)
        self.exposure_label = tk.Label(parent, text="0.0", bg='lightblue', 
                                      font=("Arial", 10, "bold"))
        self.exposure_label.pack(anchor=tk.W, padx=10)
        
        # 對比度調整
        contrast_title = tk.Label(parent, text="對比度調整", 
                                 font=("Arial", 12, "bold"), bg='lightblue', fg='black')
        contrast_title.pack(pady=(30, 5))
        
        tk.Label(parent, text="對比度", bg='lightblue', 
                font=("Arial", 10, "bold")).pack(anchor=tk.W, padx=10)
        self.contrast_var = tk.DoubleVar(value=0.0)
        self.contrast_scale = tk.Scale(
            parent, from_=-1.0, to=1.0, variable=self.contrast_var,
            command=self.update_image, orient=tk.HORIZONTAL, length=200,
            resolution=0.01, showvalue=1, bg='lightblue'
        )
        self.contrast_scale.pack(pady=5, padx=10)
        self.contrast_label = tk.Label(parent, text="0.00", bg='lightblue', 
                                      font=("Arial", 10, "bold"))
        self.contrast_label.pack(anchor=tk.W, padx=10)
        
        print("控制面板創建完成")
    
    def create_image_display(self, parent):
        """創建圖片顯示區域 - 使用 Canvas 替代 Label"""
        print("創建圖片顯示區域...")
        
        # 圖片顯示標題
        image_title = tk.Label(parent, text="圖片預覽", 
                              font=("Arial", 14, "bold"), bg='lightgreen', fg='black')
        image_title.pack(pady=10)
        
        # 創建圖片容器
        image_container = tk.Frame(parent, bg='lightgreen')
        image_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 配置 grid 權重
        image_container.columnconfigure(0, weight=1)
        image_container.columnconfigure(1, weight=1)
        image_container.rowconfigure(0, weight=1)
        
        # 原始圖片
        original_frame = tk.Frame(image_container, bg='white', relief=tk.SUNKEN, bd=2)
        original_frame.grid(row=0, column=0, padx=8, pady=8, sticky="nsew")
        
        tk.Label(original_frame, text="原始照片", font=("Arial", 12, "bold"), 
                bg='white', fg='black').pack(pady=10)
        
        # 使用 Canvas 顯示圖片
        self.original_canvas = tk.Canvas(original_frame, bg='lightgray')
        self.original_canvas.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 調整後圖片
        processed_frame = tk.Frame(image_container, bg='white', relief=tk.SUNKEN, bd=2)
        processed_frame.grid(row=0, column=1, padx=8, pady=8, sticky="nsew")
        
        tk.Label(processed_frame, text="調整後照片", font=("Arial", 12, "bold"), 
                bg='white', fg='black').pack(pady=10)
        
        # 使用 Canvas 顯示圖片
        self.processed_canvas = tk.Canvas(processed_frame, bg='lightgray')
        self.processed_canvas.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        print("圖片顯示區域創建完成")
    
    def show_test(self):
        """顯示測試"""
        print("執行顯示測試...")
        self.test_text()
        self.test_pure_color()
    
    def test_text(self):
        """測試文字顯示"""
        print("測試文字顯示...")
        try:
            # 在 Canvas 上顯示文字
            self.original_canvas.delete("all")
            self.original_canvas.create_text(150, 100, text="文字測試成功！", 
                                           font=('Arial', 16, 'bold'), fill='red')
            
            self.processed_canvas.delete("all")
            self.processed_canvas.create_text(150, 100, text="文字測試成功！", 
                                            font=('Arial', 16, 'bold'), fill='blue')
            
            print("文字測試完成")
        except Exception as e:
            print(f"文字測試錯誤: {e}")
    
    def fix_image_orientation(self, img):
        """修復圖片方向 - 處理 EXIF 方向信息"""
        try:
            # 檢查是否有 EXIF 數據
            if hasattr(img, '_getexif'):
                exif = img._getexif()
                if exif is not None:
                    # 獲取方向標籤 (Orientation tag)
                    orientation = exif.get(274)  # 0x0112
                    if orientation == 3:
                        img = img.rotate(180, expand=True)
                    elif orientation == 6:
                        img = img.rotate(270, expand=True)
                    elif orientation == 8:
                        img = img.rotate(90, expand=True)
        except Exception as e:
            print(f"處理 EXIF 方向時出錯: {e}")
        return img

    def resize_with_aspect_ratio(self, img, max_size=300):
        """保持原始比例調整圖片大小"""
        width, height = img.size
        
        # 計算縮放比例
        if width > height:
            new_width = max_size
            new_height = int(height * max_size / width)
        else:
            new_height = max_size
            new_width = int(width * max_size / height)
        
        print(f"調整圖片大小: {width}x{height} -> {new_width}x{new_height}")
        return img.resize((new_width, new_height), Image.Resampling.LANCZOS)

    def test_pure_color(self):
        """測試純色圖片"""
        print("測試純色圖片...")
        try:
            from PIL import ImageDraw
            
            # 創建純色圖片
            img_open = Image.new("RGB", (200, 150), (255, 0, 0))  # 紅色背景
            ImageDraw.Draw(img_open).text((5, 5), "TEST", fill=(255, 255, 255))  # 白色文字
            
            # 創建 PhotoImage
            img_png = ImageTk.PhotoImage(img_open, master=self.root)
            
            # 在 Canvas 上顯示圖片
            self.processed_canvas.delete("all")
            self.processed_canvas.create_image(100, 75, image=img_png)
            
            # 保存引用
            self.processed_canvas.image = img_png
            
            print("純色測試圖已顯示")
        except Exception as e:
            print(f"純色測試圖錯誤: {e}")
            import traceback
            traceback.print_exc()
    
    def open_image(self):
        """開啟照片"""
        print("開啟照片...")
        file_path = filedialog.askopenfilename(
            title="選擇照片",
            filetypes=[
                ("圖片檔案", "*.jpg *.jpeg *.png *.tiff *.tif *.bmp"),
                ("所有檔案", "*.*")
            ]
        )
        
        if file_path:
            try:
                print(f"載入照片: {file_path}")
                self.image_path = file_path
                
                # 載入原始圖片
                print("載入原始圖片...")
                img_open = Image.open(file_path)
                # 修復：處理 EXIF 方向信息
                img_open = self.fix_image_orientation(img_open)
                # 修復：保持原始比例調整大小
                img_open = self.resize_with_aspect_ratio(img_open, max_size=300)
                
                # 創建 PhotoImage
                img_png = ImageTk.PhotoImage(img_open, master=self.root)
                
                # 在 Canvas 上顯示圖片
                self.original_canvas.delete("all")
                # 獲取 Canvas 尺寸並居中顯示
                canvas_width = self.original_canvas.winfo_width()
                canvas_height = self.original_canvas.winfo_height()
                if canvas_width <= 1:  # 如果 Canvas 還沒初始化
                    canvas_width, canvas_height = 300, 200
                self.original_canvas.create_image(canvas_width//2, canvas_height//2, image=img_png)
                
                # 保存引用
                self.original_canvas.image = img_png
                
                print("原始圖片顯示成功")
                
                # 載入 LR-Free 格式
                print("載入 LR-Free 格式...")
                self.original_image, _ = read_image_to_linear(file_path)
                self.current_image = self.original_image.copy()
                print(f"LR-Free 圖片載入成功: {self.original_image.shape}")
                
                # 顯示處理後的圖片
                self.display_image(self.current_image, self.processed_canvas)
                
                print("照片載入成功")
            except Exception as e:
                print(f"載入照片錯誤: {e}")
                import traceback
                traceback.print_exc()
    
    def display_image(self, image_array, canvas_widget):
        """顯示圖片"""
        if image_array is None:
            print("圖片陣列為空")
            return
        
        try:
            print("轉換圖片格式...")
            
            # 轉換為顯示格式
            display_bgr = self.linear_to_display(image_array)
            
            # 調整圖片大小
            height, width = display_bgr.shape[:2]
            max_size = 300
            
            if width > height:
                new_width = max_size
                new_height = int(height * max_size / width)
            else:
                new_height = max_size
                new_width = int(width * max_size / height)
            
            print(f"調整圖片大小: {width}x{height} -> {new_width}x{new_height}")
            
            # 創建圖片
            img_open = Image.fromarray(display_bgr)
            img_open = img_open.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # 創建 PhotoImage
            img_png = ImageTk.PhotoImage(img_open, master=self.root)
            
            # 在 Canvas 上顯示圖片
            canvas_widget.delete("all")
            # 獲取 Canvas 尺寸並居中顯示
            canvas_width = canvas_widget.winfo_width()
            canvas_height = canvas_widget.winfo_height()
            if canvas_width <= 1:  # 如果 Canvas 還沒初始化
                canvas_width, canvas_height = 300, 200
            canvas_widget.create_image(canvas_width//2, canvas_height//2, image=img_png)
            
            # 保存引用
            canvas_widget.image = img_png
            
            print("圖片顯示成功")
            
        except Exception as e:
            print(f"顯示圖片錯誤: {e}")
            import traceback
            traceback.print_exc()
    
    def linear_to_display(self, image_array):
        """將線性圖片轉換為顯示格式"""
        # 簡單的線性到 sRGB 轉換
        def linear_to_srgb(x):
            a = 0.055
            return np.where(x <= 0.0031308, 12.92*x, (1+a)*np.power(x, 1/2.4)-a)
        
        # 轉換並限制範圍
        srgb = np.clip(linear_to_srgb(image_array), 0, 1)
        
        # 轉換為 uint8
        display = (srgb * 255).astype(np.uint8)
        
        return display
    
    def update_image(self, event=None):
        """更新圖片 - 使用 LR-Free core 模組"""
        if self.original_image is None:
            print("沒有原始圖片，跳過更新")
            return
        
        print("更新圖片...")
        # 複製原始圖片
        processed = self.original_image.copy()
        
        # 應用曝光調整 - 使用 LR-Free core 模組
        if self.exposure_var.get() != 0:
            print(f"應用曝光調整: EV = {self.exposure_var.get()}")
            processed = exposure_adjustment(processed, {"ev": self.exposure_var.get()})
        
        # 應用對比度調整 - 使用 LR-Free core 模組
        if self.contrast_var.get() != 0:
            print(f"應用對比度調整: {self.contrast_var.get()}")
            processed = contrast_adjustment(processed, {"contrast": self.contrast_var.get()})
        
        # 更新當前圖片
        self.current_image = processed
        
        # 顯示處理後的圖片
        self.display_image(self.current_image, self.processed_canvas)
        
        # 更新標籤
        self.update_labels()
    
    def update_labels(self):
        """更新標籤顯示"""
        self.exposure_label.config(text=f"{self.exposure_var.get():.1f}")
        self.contrast_label.config(text=f"{self.contrast_var.get():.2f}")
    
    def export_image(self):
        """匯出照片"""
        if self.current_image is None:
            messagebox.showwarning("警告", "沒有可匯出的照片")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="匯出照片",
            defaultextension=".jpg",
            filetypes=[
                ("JPEG 檔案", "*.jpg"),
                ("PNG 檔案", "*.png"),
                ("所有檔案", "*.*")
            ]
        )
        
        if file_path:
            try:
                save_linear_to_image(self.current_image, file_path)
                messagebox.showinfo("成功", f"已匯出照片: {os.path.basename(file_path)}")
            except Exception as e:
                messagebox.showerror("錯誤", f"無法匯出照片: {str(e)}")
    
    def reset_params(self):
        """重置參數"""
        self.exposure_var.set(0.0)
        self.contrast_var.set(0.0)
        
        # 更新標籤
        self.update_labels()
        
        # 更新圖片
        if self.original_image is not None:
            self.current_image = self.original_image.copy()
            self.display_image(self.current_image, self.processed_canvas)


def main():
    """主函數"""
    print("啟動 LR-Free GUI (最終解決方案)...")
    root = tk.Tk()
    app = LRFreeGUIFinalSolution(root)
    print("最終解決方案 GUI 已啟動，請檢查視窗")
    root.mainloop()


if __name__ == "__main__":
    main()
