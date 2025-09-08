#!/usr/bin/env python3
"""
LR-Free GUI - 最終解決方案
使用 Canvas 替代 Label 來解決 macOS 圖片顯示問題
"""

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import ttk
import numpy as np
from PIL import Image, ImageTk
import cv2
import threading
import time

# 設置環境變數
os.environ['TK_SILENCE_DEPRECATION'] = '1'

# 導入 LR-Free core 模組（GUI 僅負責 UI；核心計算全部在 core）
try:
    from lrfree.core.color_adapter import read_image_to_linear, save_linear_to_image, linear_rgb_to_pil
    from lrfree.core.exposure import exposure_adjustment
    from lrfree.core.contrast import contrast_adjustment
    from lrfree.core.wb import white_balance
    from lrfree.core.vibrance import vibrance_saturation
    from lrfree.core.hsl import hsl_mixer
    from lrfree.core.grading import three_way_grading
    print("成功載入 LR-Free core 模組")
except ImportError as e:
    print(f"載入 LR-Free core 模組失敗: {e}")
    sys.exit(1)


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
        
        # 性能優化變數
        self.preview_quality = 0.5  # 預覽品質 (0.1-1.0)
        self.update_timer = None
        self.update_delay = 50  # 防抖動延遲 (毫秒)
        self.is_updating = False
        self.cached_preview = None
        self.last_params = None
        self.update_thread = None
        self.stop_update = False
        self.in_control_area = False  # 是否在左側可滾動區域
        
        print("初始化最終解決方案 GUI...")
        
        # 創建界面
        self._init_styles()
        self.create_widgets()
        
        # 移除啟動測試顯示
        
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
        
        # 左側控制面板 - 添加滾動條
        control_container = tk.Frame(main_frame, bg='lightblue', relief=tk.RAISED, bd=2)
        control_container.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 20))
        # 固定左側工具列寬度，使其比例更合理
        control_container.configure(width=320)
        control_container.pack_propagate(False)
        
        # 使用 Text + Scrollbar（原生可滾動，macOS 觸控板支援佳）
        control_canvas = tk.Text(control_container, bg='lightblue', highlightthickness=0, wrap='none')
        control_scrollbar = tk.Scrollbar(control_container, orient="vertical", command=control_canvas.yview)
        control_canvas.configure(yscrollcommand=control_scrollbar.set)
        control_frame = tk.Frame(control_canvas, bg='lightblue')
        
        # 配置滾動區域
        control_canvas.pack(side="left", fill="both", expand=True)
        control_scrollbar.pack(side="right", fill="y")
        
        # 將控制面板放入 Text 中（作為內嵌視窗）
        control_canvas.window_create('end', window=control_frame)
        control_canvas.insert('end', "\n")  # 確保有內容可供滾動
        
        # 滾動事件處理函數
        def _on_scroll(event):
            """統一的滾動事件處理 - 支援滑鼠滾輪和觸控板兩指滑動 (含 macOS)"""
            if hasattr(event, 'delta') and event.delta != 0:
                if sys.platform == 'darwin':
                    # macOS: 放大滾動係數，確保兩指滑動有明顯滾動
                    base = -1 if event.delta > 0 else 1
                    scroll_amount = base * 3
                else:
                    # Windows/Linux 通常以 120 為一個單位
                    scroll_amount = int(-1 * (event.delta / 120))
                control_canvas.yview_scroll(scroll_amount, "units")

        def _is_descendant(widget, ancestor):
            try:
                w = widget
                while w is not None:
                    if w == ancestor:
                        return True
                    w = getattr(w, 'master', None)
            except Exception:
                return False
            return False

        def _on_global_scroll(event):
            """全局滾動事件處理，僅在事件來源位於左側控制容器內時生效"""
            if not _is_descendant(getattr(event, 'widget', None), control_container):
                return
            # 重用平台差異處理
            try:
                _on_scroll(event)
            except Exception:
                pass
        
        def _on_button_scroll(event):
            """處理Linux滾輪按鈕事件"""
            if event.num == 4:  # 向上
                control_canvas.yview_scroll(-1, "units")
                print("Linux滾輪向上")
            elif event.num == 5:  # 向下
                control_canvas.yview_scroll(1, "units")
                print("Linux滾輪向下")

        def _on_global_button_scroll(event):
            """全局 Linux 按鈕滾動，僅在事件來源位於左側控制容器內時生效"""
            if not _is_descendant(getattr(event, 'widget', None), control_container):
                return
            _on_button_scroll(event)
        
        def _on_key_scroll(event):
            """處理鍵盤滾動"""
            if event.keysym == 'Up':
                control_canvas.yview_scroll(-1, "units")
                print("鍵盤向上")
            elif event.keysym == 'Down':
                control_canvas.yview_scroll(1, "units")
                print("鍵盤向下")
            elif event.keysym == 'Page_Up':
                control_canvas.yview_scroll(-5, "units")
                print("Page Up")
            elif event.keysym == 'Page_Down':
                control_canvas.yview_scroll(5, "units")
                print("Page Down")
        
        # 直接綁定全局滾動事件到整個控制區域
        def _bind_global_scroll(event):
            """當滑鼠進入左側控制區域時，記錄狀態並將焦點設到 Canvas (macOS 需要焦點)"""
            try:
                control_canvas.focus_set()
            except Exception:
                pass
            self.in_control_area = True
            print("左側區域獲取焦點，可滾動")
        
        def _unbind_global_scroll(event):
            """當滑鼠離開左側控制區域時釋放焦點並關閉左側滾動狀態"""
            try:
                self.root.focus_set()
            except Exception:
                pass
            self.in_control_area = False
            print("左側區域失去焦點")
        
        # 當滑鼠進入/離開控制區域時綁定/解綁全局滾動事件
        control_container.bind('<Enter>', _bind_global_scroll)
        control_container.bind('<Leave>', _unbind_global_scroll)
        control_canvas.bind('<Enter>', _bind_global_scroll)
        control_canvas.bind('<Leave>', _unbind_global_scroll)
        control_frame.bind('<Enter>', _bind_global_scroll)
        control_frame.bind('<Leave>', _unbind_global_scroll)

        # 直接在整個左側區域綁定滾動事件（確保不必靠近滾動條也能滾動）
        for w in (control_container, control_canvas, control_frame):
            w.bind("<MouseWheel>", _on_scroll)
            w.bind("<Shift-MouseWheel>", _on_scroll)
            w.bind("<Button-4>", _on_button_scroll)
            w.bind("<Button-5>", _on_button_scroll)

        # 綁定全局滾動（配合 in_control_area 旗標，只在左側區域時響應）
        self.root.bind_all("<MouseWheel>", _on_global_scroll)
        self.root.bind_all("<Shift-MouseWheel>", _on_global_scroll)
        self.root.bind_all("<Button-4>", _on_global_button_scroll)
        self.root.bind_all("<Button-5>", _on_global_button_scroll)

        # 額外：類別綁定，提升 macOS 觸控板事件捕捉成功率
        try:
            self.root.bind_class("all", "<MouseWheel>", _on_global_scroll)
            self.root.bind_class("all", "<Shift-MouseWheel>", _on_global_scroll)
        except Exception:
            pass
        
        # 綁定鍵盤事件到控制容器
        control_container.bind("<KeyPress>", _on_key_scroll)
        control_container.focus_set()
        
        # 配置滾動區域大小
        # Text 自身會處理內容高度與滾動，無需手動 scrollregion
        # 仍可在內容變化後強制滾到頂或保持位置（視需要）
        
        # 右側圖片顯示
        image_frame = tk.Frame(main_frame, bg='lightgreen', relief=tk.RAISED, bd=2)
        image_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # 允許在整個左側區域以拖曳方式滾動（觸控板事件不可用時的後備方案）
        self._pan_start_y = None
        def _on_pan_start(event):
            self._pan_start_y = event.y
            try:
                control_canvas.configure(cursor='sb_v_double_arrow')
            except Exception:
                pass

        def _on_pan_move(event):
            if self._pan_start_y is None:
                return
            dy = event.y - self._pan_start_y
            # 將像素位移轉換為滾動單位；每 20px 視為 1 單位
            units = int(-dy / 20)
            if units != 0:
                control_canvas.yview_scroll(units, "units")
                self._pan_start_y = event.y

        def _on_pan_end(event):
            self._pan_start_y = None
            try:
                control_canvas.configure(cursor='')
            except Exception:
                pass

        for w in (control_container, control_canvas, control_frame):
            w.bind("<ButtonPress-1>", _on_pan_start)
            w.bind("<B1-Motion>", _on_pan_move)
            w.bind("<ButtonRelease-1>", _on_pan_end)
        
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
        
        ttk.Button(parent, text="開啟照片", command=self.open_image, style="Primary.TButton", width=16).pack(pady=6)
        ttk.Button(parent, text="匯出照片", command=self.export_image, style="Success.TButton", width=16).pack(pady=6)
        ttk.Button(parent, text="重置", command=self.reset_params, style="Warn.TButton", width=16).pack(pady=6)
        
        # 移除測試按鈕區塊
        
        # 曝光調整
        exposure_bar = tk.Frame(parent, bg='lightblue')
        exposure_bar.pack(fill=tk.X, pady=(30, 5))
        tk.Label(exposure_bar, text="曝光調整", font=("Arial", 12, "bold"), bg='lightblue', fg='black').pack(side=tk.LEFT)
        ttk.Button(exposure_bar, text="重置", command=self.reset_exposure, style="MiniReset.TButton", width=6).pack(side=tk.RIGHT, padx=10)
        
        tk.Label(parent, text="曝光 (EV)", bg='lightblue', 
                font=("Arial", 10, "bold")).pack(anchor=tk.W, padx=10)
        self.exposure_var = tk.DoubleVar(value=0.0)
        self.exposure_scale = tk.Scale(
            parent, from_=-3.0, to=3.0, variable=self.exposure_var,
            command=self.update_image, orient=tk.HORIZONTAL, length=200,
            resolution=0.05, showvalue=1, bg='lightblue'
        )
        self.exposure_scale.pack(pady=5, padx=10)
        self.exposure_label = tk.Label(parent, text="0.0", bg='lightblue', 
                                      font=("Arial", 10, "bold"))
        self.exposure_label.pack(anchor=tk.W, padx=10)
        
        # 對比度調整
        contrast_bar = tk.Frame(parent, bg='lightblue')
        contrast_bar.pack(fill=tk.X, pady=(30, 5))
        tk.Label(contrast_bar, text="對比度調整", font=("Arial", 12, "bold"), bg='lightblue', fg='black').pack(side=tk.LEFT)
        ttk.Button(contrast_bar, text="重置", command=self.reset_contrast, style="MiniReset.TButton", width=6).pack(side=tk.RIGHT, padx=10)
        
        tk.Label(parent, text="對比度", bg='lightblue', 
                font=("Arial", 10, "bold")).pack(anchor=tk.W, padx=10)
        self.contrast_var = tk.DoubleVar(value=0.0)
        self.contrast_scale = tk.Scale(
            parent, from_=-0.5, to=0.5, variable=self.contrast_var,
            command=self.update_image, orient=tk.HORIZONTAL, length=200,
            resolution=0.005, showvalue=1, bg='lightblue'
        )
        self.contrast_scale.pack(pady=5, padx=10)
        self.contrast_label = tk.Label(parent, text="0.00", bg='lightblue', 
                                      font=("Arial", 10, "bold"))
        self.contrast_label.pack(anchor=tk.W, padx=10)
        
        # 白平衡調整
        wb_bar = tk.Frame(parent, bg='lightblue')
        wb_bar.pack(fill=tk.X, pady=(30, 5))
        tk.Label(wb_bar, text="白平衡調整", font=("Arial", 12, "bold"), bg='lightblue', fg='black').pack(side=tk.LEFT)
        ttk.Button(wb_bar, text="重置", command=self.reset_wb, style="MiniReset.TButton", width=6).pack(side=tk.RIGHT, padx=10)
        
        # 色溫調整
        tk.Label(parent, text="色溫 (K)", bg='lightblue', 
                font=("Arial", 10, "bold")).pack(anchor=tk.W, padx=10)
        self.temp_var = tk.DoubleVar(value=5500.0)
        self.temp_scale = tk.Scale(
            parent, from_=2000, to=10000, variable=self.temp_var,
            command=self.update_image, orient=tk.HORIZONTAL, length=200,
            resolution=50, showvalue=1, bg='lightblue'
        )
        self.temp_scale.pack(pady=5, padx=10)
        self.temp_label = tk.Label(parent, text="5500", bg='lightblue', 
                                  font=("Arial", 10, "bold"))
        self.temp_label.pack(anchor=tk.W, padx=10)
        
        # 色調調整
        tk.Label(parent, text="色調", bg='lightblue', 
                font=("Arial", 10, "bold")).pack(anchor=tk.W, padx=10)
        self.tint_var = tk.DoubleVar(value=0.0)
        self.tint_scale = tk.Scale(
            parent, from_=-100, to=100, variable=self.tint_var,
            command=self.update_image, orient=tk.HORIZONTAL, length=200,
            resolution=1, showvalue=1, bg='lightblue'
        )
        self.tint_scale.pack(pady=5, padx=10)
        self.tint_label = tk.Label(parent, text="0", bg='lightblue', 
                                  font=("Arial", 10, "bold"))
        self.tint_label.pack(anchor=tk.W, padx=10)
        
        # 飽和度調整
        saturation_bar = tk.Frame(parent, bg='lightblue')
        saturation_bar.pack(fill=tk.X, pady=(30, 5))
        tk.Label(saturation_bar, text="飽和度調整", font=("Arial", 12, "bold"), bg='lightblue', fg='black').pack(side=tk.LEFT)
        ttk.Button(saturation_bar, text="重置", command=self.reset_saturation_block, style="MiniReset.TButton", width=6).pack(side=tk.RIGHT, padx=10)
        
        # 自然飽和度調整
        tk.Label(parent, text="自然飽和度", bg='lightblue', 
                font=("Arial", 10, "bold")).pack(anchor=tk.W, padx=10)
        self.vibrance_var = tk.DoubleVar(value=0.0)
        self.vibrance_scale = tk.Scale(
            parent, from_=-100, to=100, variable=self.vibrance_var,
            command=self.update_image, orient=tk.HORIZONTAL, length=200,
            resolution=1, showvalue=1, bg='lightblue'
        )
        self.vibrance_scale.pack(pady=5, padx=10)
        self.vibrance_label = tk.Label(parent, text="0", bg='lightblue', 
                                      font=("Arial", 10, "bold"))
        self.vibrance_label.pack(anchor=tk.W, padx=10)
        
        # 飽和度調整
        tk.Label(parent, text="飽和度", bg='lightblue', 
                font=("Arial", 10, "bold")).pack(anchor=tk.W, padx=10)
        self.saturation_var = tk.DoubleVar(value=0.0)
        self.saturation_scale = tk.Scale(
            parent, from_=-100, to=100, variable=self.saturation_var,
            command=self.update_image, orient=tk.HORIZONTAL, length=200,
            resolution=1, showvalue=1, bg='lightblue'
        )
        self.saturation_scale.pack(pady=5, padx=10)
        self.saturation_label = tk.Label(parent, text="0", bg='lightblue', 
                                        font=("Arial", 10, "bold"))
        self.saturation_label.pack(anchor=tk.W, padx=10)

        # 三向色彩分級
        grading_bar = tk.Frame(parent, bg='lightblue')
        grading_bar.pack(fill=tk.X, pady=(30, 5))
        tk.Label(grading_bar, text="三向色彩分級", font=("Arial", 12, "bold"), bg='lightblue', fg='black').pack(side=tk.LEFT)
        ttk.Button(grading_bar, text="重置", command=self.reset_grading, style="MiniReset.TButton", width=6).pack(side=tk.RIGHT, padx=10)

        # 平衡
        tk.Label(parent, text="平衡 (Shadows ↔ Highlights)", bg='lightblue', 
                font=("Arial", 10, "bold")).pack(anchor=tk.W, padx=10)
        self.grading_balance_var = tk.DoubleVar(value=0.0)
        self.grad_balance_scale = tk.Scale(parent, from_=-100, to=100, variable=self.grading_balance_var, command=self.update_image,
                 orient=tk.HORIZONTAL, length=200, resolution=1, bg='lightblue')
        self.grad_balance_scale.pack(anchor=tk.W, padx=10, pady=5)

        # 陰影
        shadows_section = tk.LabelFrame(parent, text='Shadows', bg='lightblue', fg='black')
        shadows_section.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(shadows_section, text="Hue (°)", bg='lightblue', font=("Arial", 9, "bold")).pack(anchor=tk.W)
        self.grad_shadows_hue_var = tk.DoubleVar(value=0.0)
        self.grad_shadows_hue_scale = tk.Scale(shadows_section, from_=-180, to=180, variable=self.grad_shadows_hue_var, command=self.update_image,
                 orient=tk.HORIZONTAL, length=200, resolution=1, bg='lightblue')
        self.grad_shadows_hue_scale.pack(anchor=tk.W)
        tk.Label(shadows_section, text="Sat (%)", bg='lightblue', font=("Arial", 9, "bold")).pack(anchor=tk.W)
        self.grad_shadows_sat_var = tk.DoubleVar(value=0.0)
        self.grad_shadows_sat_scale = tk.Scale(shadows_section, from_=-100, to=100, variable=self.grad_shadows_sat_var, command=self.update_image,
                 orient=tk.HORIZONTAL, length=200, resolution=1, bg='lightblue')
        self.grad_shadows_sat_scale.pack(anchor=tk.W)

        # 中間調
        mid_section = tk.LabelFrame(parent, text='Midtones', bg='lightblue', fg='black')
        mid_section.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(mid_section, text="Hue (°)", bg='lightblue', font=("Arial", 9, "bold")).pack(anchor=tk.W)
        self.grad_mid_hue_var = tk.DoubleVar(value=0.0)
        self.grad_mid_hue_scale = tk.Scale(mid_section, from_=-180, to=180, variable=self.grad_mid_hue_var, command=self.update_image,
                 orient=tk.HORIZONTAL, length=200, resolution=1, bg='lightblue')
        self.grad_mid_hue_scale.pack(anchor=tk.W)
        tk.Label(mid_section, text="Sat (%)", bg='lightblue', font=("Arial", 9, "bold")).pack(anchor=tk.W)
        self.grad_mid_sat_var = tk.DoubleVar(value=0.0)
        self.grad_mid_sat_scale = tk.Scale(mid_section, from_=-100, to=100, variable=self.grad_mid_sat_var, command=self.update_image,
                 orient=tk.HORIZONTAL, length=200, resolution=1, bg='lightblue')
        self.grad_mid_sat_scale.pack(anchor=tk.W)

        # 高光
        hi_section = tk.LabelFrame(parent, text='Highlights', bg='lightblue', fg='black')
        hi_section.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(hi_section, text="Hue (°)", bg='lightblue', font=("Arial", 9, "bold")).pack(anchor=tk.W)
        self.grad_high_hue_var = tk.DoubleVar(value=0.0)
        self.grad_high_hue_scale = tk.Scale(hi_section, from_=-180, to=180, variable=self.grad_high_hue_var, command=self.update_image,
                 orient=tk.HORIZONTAL, length=200, resolution=1, bg='lightblue')
        self.grad_high_hue_scale.pack(anchor=tk.W)
        tk.Label(hi_section, text="Sat (%)", bg='lightblue', font=("Arial", 9, "bold")).pack(anchor=tk.W)
        self.grad_high_sat_var = tk.DoubleVar(value=0.0)
        self.grad_high_sat_scale = tk.Scale(hi_section, from_=-100, to=100, variable=self.grad_high_sat_var, command=self.update_image,
                 orient=tk.HORIZONTAL, length=200, resolution=1, bg='lightblue')
        self.grad_high_sat_scale.pack(anchor=tk.W)

        # 在拖曳分級相關滑桿時，暫時降低預覽品質以提升即時性
        def _grading_drag_start(event=None):
            try:
                self._prev_quality = self.preview_quality
                # 降到 0.3 以提升速度
                self.preview_quality = 0.3
                # 清除快取，確保即時重算
                self.cached_preview = None
                self.last_params = None
            except Exception:
                pass

        def _grading_drag_end(event=None):
            try:
                # 還原使用者設定
                if hasattr(self, '_prev_quality') and self._prev_quality:
                    self.preview_quality = self._prev_quality
                # 觸發一次更新
                self.update_image()
            except Exception:
                pass

        for scale in (
            self.grad_balance_scale,
            self.grad_shadows_hue_scale, self.grad_shadows_sat_scale,
            self.grad_mid_hue_scale, self.grad_mid_sat_scale,
            self.grad_high_hue_scale, self.grad_high_sat_scale
        ):
            scale.bind('<ButtonPress-1>', _grading_drag_start)
            scale.bind('<ButtonRelease-1>', _grading_drag_end)

        # HSL/色彩混合器
        hsl_bar = tk.Frame(parent, bg='lightblue')
        hsl_bar.pack(fill=tk.X, pady=(30, 5))
        tk.Label(hsl_bar, text="HSL/色彩混合器", font=("Arial", 12, "bold"), bg='lightblue', fg='black').pack(side=tk.LEFT)
        ttk.Button(hsl_bar, text="重置", command=self.reset_hsl, style="MiniReset.TButton", width=6).pack(side=tk.RIGHT, padx=10)

        # 模式選擇（OKLab/HSV）
        tk.Label(parent, text="模式", bg='lightblue', 
                font=("Arial", 10, "bold")).pack(anchor=tk.W, padx=10)
        self.hsl_mode_var = tk.StringVar(value='oklab')
        mode_frame = tk.Frame(parent, bg='lightblue')
        mode_frame.pack(anchor=tk.W, padx=10)
        tk.Radiobutton(mode_frame, text='OKLab', variable=self.hsl_mode_var, value='oklab', 
                       command=self.update_image, bg='lightblue').pack(side=tk.LEFT, padx=(0,10))
        tk.Radiobutton(mode_frame, text='HSV', variable=self.hsl_mode_var, value='hsv', 
                       command=self.update_image, bg='lightblue').pack(side=tk.LEFT)

        # 9 個色彩區間：Hue / Sat / Lum 滑桿
        self.hsl_hue_vars = []
        self.hsl_sat_vars = []
        self.hsl_lum_vars = []
        color_labels = [
            'Red','Orange','Yellow','Green','Cyan','Blue','Purple','Magenta','Pink'
        ]

        for idx, label in enumerate(color_labels):
            section = tk.LabelFrame(parent, text=label, bg='lightblue', fg='black')
            section.pack(fill=tk.X, padx=10, pady=5)

            # Hue
            tk.Label(section, text="Hue", bg='lightblue', font=("Arial", 9, "bold")).pack(anchor=tk.W)
            var_h = tk.DoubleVar(value=0.0)
            tk.Scale(section, from_=-100, to=100, variable=var_h, command=self.update_image,
                     orient=tk.HORIZONTAL, length=200, resolution=1, bg='lightblue').pack(anchor=tk.W)
            self.hsl_hue_vars.append(var_h)

            # Sat
            tk.Label(section, text="Sat", bg='lightblue', font=("Arial", 9, "bold")).pack(anchor=tk.W)
            var_s = tk.DoubleVar(value=0.0)
            tk.Scale(section, from_=-100, to=100, variable=var_s, command=self.update_image,
                     orient=tk.HORIZONTAL, length=200, resolution=1, bg='lightblue').pack(anchor=tk.W)
            self.hsl_sat_vars.append(var_s)

            # Lum
            tk.Label(section, text="Lum", bg='lightblue', font=("Arial", 9, "bold")).pack(anchor=tk.W)
            var_l = tk.DoubleVar(value=0.0)
            tk.Scale(section, from_=-100, to=100, variable=var_l, command=self.update_image,
                     orient=tk.HORIZONTAL, length=200, resolution=1, bg='lightblue').pack(anchor=tk.W)
            self.hsl_lum_vars.append(var_l)
        
        # 預覽品質控制
        quality_title = tk.Label(parent, text="預覽設定", 
                                font=("Arial", 12, "bold"), bg='lightblue', fg='black')
        quality_title.pack(pady=(30, 5))
        
        tk.Label(parent, text="預覽品質", bg='lightblue', 
                font=("Arial", 10, "bold")).pack(anchor=tk.W, padx=10)
        self.quality_var = tk.DoubleVar(value=0.5)
        self.quality_scale = tk.Scale(
            parent, from_=0.1, to=1.0, variable=self.quality_var,
            command=self.update_preview_quality, orient=tk.HORIZONTAL, length=200,
            resolution=0.1, showvalue=1, bg='lightblue'
        )
        self.quality_scale.pack(pady=5, padx=10)
        self.quality_label = tk.Label(parent, text="0.5", bg='lightblue', 
                                     font=("Arial", 10, "bold"))
        self.quality_label.pack(anchor=tk.W, padx=10)
        
        print("控制面板創建完成")

    def _init_styles(self):
        try:
            style = ttk.Style()
            # 選擇可用主題（如 'clam' 在 macOS 表現較一致）
            try:
                style.theme_use('clam')
            except Exception:
                pass

            style.configure('Primary.TButton', padding=8, font=("Arial", 10, "bold"))
            style.configure('Success.TButton', padding=8, font=("Arial", 10, "bold"))
            style.configure('Warn.TButton', padding=8, font=("Arial", 10, "bold"))
            style.configure('MiniReset.TButton', padding=(6, 4), font=("Arial", 9, "bold"))

            # 顏色設定
            style.map('Primary.TButton', foreground=[('!disabled', 'white')], background=[('!disabled', '#2563eb')])
            style.map('Success.TButton', foreground=[('!disabled', 'white')], background=[('!disabled', '#16a34a')])
            style.map('Warn.TButton', foreground=[('!disabled', 'white')], background=[('!disabled', '#f59e0b')])
            style.map('MiniReset.TButton', foreground=[('!disabled', '#111827')], background=[('!disabled', '#e5e7eb')])
        except Exception:
            pass
    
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
        original_frame = tk.Frame(
            image_container,
            bg='white',
            relief=tk.FLAT,
            bd=0,
            highlightthickness=0
        )
        original_frame.grid(row=0, column=0, padx=8, pady=8, sticky="nsew")
        
        tk.Label(original_frame, text="原始照片", font=("Arial", 12, "bold"), 
                bg='white', fg='black').pack(pady=10)
        # 與右側保持高度一致的占位狀態列
        try:
            spacer = tk.Label(original_frame, text="", font=("Arial", 10), bg='white', fg='white')
            spacer.pack(pady=(0, 5))
        except Exception:
            pass
        
        # 使用 Canvas 顯示圖片
        self.original_canvas = tk.Canvas(
            original_frame,
            bg='lightgray',
            borderwidth=0,
            highlightthickness=2,
            highlightbackground='#A3A3A3',
            highlightcolor='#A3A3A3'
        )
        self.original_canvas.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 調整後圖片
        processed_frame = tk.Frame(
            image_container,
            bg='white',
            relief=tk.FLAT,
            bd=0,
            highlightthickness=0
        )
        processed_frame.grid(row=0, column=1, padx=8, pady=8, sticky="nsew")
        
        tk.Label(processed_frame, text="調整後照片", font=("Arial", 12, "bold"), 
                bg='white', fg='black').pack(pady=10)
        
        # 處理中狀態顯示
        self.process_status_label = tk.Label(processed_frame, text="", 
                                            font=("Arial", 10), bg='white', fg='red')
        self.process_status_label.pack(pady=(0, 5))
        
        # 使用 Canvas 顯示圖片
        self.processed_canvas = tk.Canvas(
            processed_frame,
            bg='lightgray',
            borderwidth=0,
            highlightthickness=2,
            highlightbackground='#A3A3A3',
            highlightcolor='#A3A3A3'
        )
        self.processed_canvas.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 視窗縮放時，依 Canvas 尺寸重繪，保持比例
        def _redraw_original(event=None):
            if self.original_image is not None:
                self.display_image(self.original_image, self.original_canvas)
        def _redraw_processed(event=None):
            if self.current_image is not None:
                self.display_image(self.current_image, self.processed_canvas)
        self.original_canvas.bind('<Configure>', _redraw_original)
        self.processed_canvas.bind('<Configure>', _redraw_processed)
        # 在任何滑桿改變時，也請求重繪（避免畫面不更新）
        try:
            for scale in (
                self.exposure_scale, self.contrast_scale, self.temp_scale,
                self.tint_scale, self.vibrance_scale, self.saturation_scale,
            ):
                scale.configure(command=lambda v: (self.update_image(),))
        except Exception:
            pass
        
        print("圖片顯示區域創建完成")
    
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
                
                # 載入 LR-Free 格式
                print("載入 LR-Free 格式...")
                self.original_image, _ = read_image_to_linear(file_path)
                self.current_image = self.original_image.copy()
                print(f"LR-Free 圖片載入成功: {self.original_image.shape}")
                
                # 清除緩存
                self.cached_preview = None
                self.last_params = None
                
                # 顯示原始與處理後的圖片（依 Canvas 尺寸自適應）
                self.display_image(self.original_image, self.original_canvas)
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
            
            # 轉換為顯示格式（委派到 core 生成 PIL Image）
            try:
                pil_img = linear_rgb_to_pil(np.clip(image_array, 0.0, 1.0))
            except Exception:
                # 後備：本地近似轉換
                srgb = np.clip(np.power(np.clip(image_array, 0.0, 1.0), 1/2.2), 0, 1)
                display_bgr = (srgb * 255).astype(np.uint8)
                pil_img = Image.fromarray(display_bgr)
            
            # 調整圖片大小，依 Canvas 尺寸等比縮放
            width, height = pil_img.size
            canvas_width = canvas_widget.winfo_width()
            canvas_height = canvas_widget.winfo_height()
            if canvas_width <= 1 or canvas_height <= 1:
                canvas_width, canvas_height = 600, 400
            max_size = max(50, min(canvas_width - 20, canvas_height - 20))
            if width > height:
                new_width = int(max_size)
                new_height = max(1, int(height * max_size / width))
            else:
                new_height = int(max_size)
                new_width = max(1, int(width * max_size / height))
            print(f"調整圖片大小: {width}x{height} -> {new_width}x{new_height} (canvas {canvas_width}x{canvas_height})")
            
            # 創建圖片
            img_open = pil_img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # 創建 PhotoImage
            img_png = ImageTk.PhotoImage(img_open, master=self.root)
            
            # 在 Canvas 上顯示圖片
            canvas_widget.delete("all")
            # 獲取 Canvas 尺寸並居中顯示
            canvas_width = canvas_widget.winfo_width()
            canvas_height = canvas_widget.winfo_height()
            if canvas_width <= 1:  # 如果 Canvas 還沒初始化
                canvas_width, canvas_height = 300, 200
            
            # 計算圖片在Canvas中的位置，確保居中
            img_x = canvas_width // 2
            img_y = canvas_height // 2
            canvas_widget.create_image(img_x, img_y, image=img_png, anchor=tk.CENTER)
            
            # 保存引用
            canvas_widget.image = img_png
            
            print("圖片顯示成功")
            
        except Exception as e:
            print(f"顯示圖片錯誤: {e}")
            import traceback
            traceback.print_exc()
    
    # 已委派到 core.color_adapter.linear_rgb_to_pil，保留占位避免外部引用報錯
    def linear_to_display(self, image_array):
        if image_array is None:
            return None
        srgb = np.clip(np.power(np.clip(image_array, 0.0, 1.0), 1/2.2), 0, 1)
        return (srgb * 255).astype(np.uint8)
    
    def update_image(self, event=None):
        """更新圖片 - 使用防抖動機制"""
        if self.original_image is None:
            print("沒有原始圖片，跳過更新")
            return
        
        # 取消之前的定時器
        if self.update_timer:
            self.root.after_cancel(self.update_timer)
        
        # 設置新的定時器
        self.update_timer = self.root.after(self.update_delay, self._perform_update)
    
    def _perform_update(self):
        """實際執行圖片更新 - 使用多線程"""
        if self.is_updating:
            return
        
        # 停止之前的更新線程
        self.stop_update = True
        if self.update_thread and self.update_thread.is_alive():
            self.update_thread.join(timeout=0.1)
        
        # 啟動新的更新線程
        self.stop_update = False
        # 顯示處理中
        try:
            self.process_status_label.config(text="處理中...")
        except Exception:
            pass
        self.update_thread = threading.Thread(target=self._update_image_thread)
        self.update_thread.daemon = True
        self.update_thread.start()
    
    def _update_image_thread(self):
        """在背景線程中更新圖片"""
        try:
            # 獲取當前參數
            hsl_params_local = self._collect_hsl_params()
            current_params = {
                'ev': self.exposure_var.get(),
                'contrast': self.contrast_var.get(),
                'temp': self.temp_var.get(),
                'tint': self.tint_var.get(),
                'vibrance': self.vibrance_var.get(),
                'saturation': self.saturation_var.get(),
                'hsl_mode': hsl_params_local.get('mode'),
                'hsl_hue': tuple(hsl_params_local.get('hue', [])),
                'hsl_sat': tuple(hsl_params_local.get('sat', [])),
                'hsl_lum': tuple(hsl_params_local.get('lum', [])),
                'grading': tuple(self._collect_grading_params().items()) if hasattr(self, 'grading_balance_var') else None,
            }
            
            # 檢查參數是否改變
            if self.last_params == current_params and self.cached_preview is not None:
                print("使用緩存的預覽")
                # 更新current_image用於匯出
                self.current_image = self.cached_preview.copy()
                # 在主線程中更新UI
                try:
                    self.root.after(0, lambda: self.display_image(self.cached_preview, self.processed_canvas))
                    self.root.after(0, self.update_labels)
                    self.root.after(0, lambda: self.process_status_label.config(text=""))
                except tk.TclError:
                    # 如果主線程已經關閉，忽略錯誤
                    pass
                return
            
            if self.stop_update:
                return
            
            print("更新圖片...")
            
            # 創建預覽品質的圖片
            preview_image = self._create_preview_image()
            
            if self.stop_update or preview_image is None:
                return
            
            # 應用曝光調整（防止函數改動原陣列，先複製）
            if current_params['ev'] != 0:
                preview_image = exposure_adjustment(preview_image.copy(), {"ev": current_params['ev']})
            
            if self.stop_update:
                return
            
            # 應用對比度調整（防止原地改動）
            if current_params['contrast'] != 0:
                preview_image = contrast_adjustment(preview_image.copy(), {"contrast": current_params['contrast']})
            
            if self.stop_update:
                return
            
            # 應用白平衡調整（防止原地改動）
            if current_params['temp'] != 5500.0 or current_params['tint'] != 0.0:
                preview_image = white_balance(preview_image.copy(), {
                    "temp": current_params['temp'],
                    "tint": current_params['tint']
                })
            
            if self.stop_update:
                return
            
            # 應用飽和度調整（防止原地改動）
            if current_params['vibrance'] != 0.0 or current_params['saturation'] != 0.0:
                preview_image = vibrance_saturation(preview_image.copy(), {
                    "vibrance": current_params['vibrance'],
                    "saturation": current_params['saturation']
                })

            if self.stop_update:
                return

            # 應用 HSL 混色器（總是呼叫，零參數時內部會列印診斷並原樣返回）
            preview_image = hsl_mixer(preview_image.copy(), hsl_params_local)
            
            if self.stop_update:
                return
            
            # 三向色彩分級
            if hasattr(self, 'grading_balance_var') and self._grading_is_effective():
                grading_params = self._collect_grading_params()
                preview_image = three_way_grading(preview_image.copy(), grading_params)

            if self.stop_update:
                return

            # 緩存預覽（僅在最新參數集下快取）
            self.cached_preview = preview_image
            self.last_params = current_params.copy()
            
            # 更新current_image用於匯出
            self.current_image = preview_image.copy()
            
            # 在主線程中更新UI（每次都強制重繪，避免快取造成不更新）
            try:
                self.root.after(0, lambda: self.display_image(preview_image.copy(), self.processed_canvas))
                self.root.after(0, self.update_labels)
                self.root.after(0, lambda: self.process_status_label.config(text=""))
            except tk.TclError:
                # 如果主線程已經關閉，忽略錯誤
                pass
            
        except Exception as e:
            print(f"更新圖片錯誤: {e}")
        finally:
            self.is_updating = False
    
    def _create_preview_image(self):
        """創建預覽品質的圖片"""
        if self.original_image is None:
            return None
        
        # 根據預覽品質調整圖片大小
        height, width = self.original_image.shape[:2]
        scale = self.preview_quality
        
        if scale < 1.0:
            new_height = int(height * scale)
            new_width = int(width * scale)
            
            # 使用 OpenCV 進行快速縮放
            preview = cv2.resize(self.original_image, (new_width, new_height), 
                               interpolation=cv2.INTER_LINEAR)
        else:
            preview = self.original_image.copy()
        
        return preview

    def _collect_hsl_params(self):
        """收集 HSL 混色器參數"""
        mode = 'oklab'
        hue = [0]*9
        sat = [0]*9
        lum = [0]*9
        try:
            mode = self.hsl_mode_var.get()
            hue = [v.get() for v in self.hsl_hue_vars]
            sat = [v.get() for v in self.hsl_sat_vars]
            lum = [v.get() for v in self.hsl_lum_vars]
        except Exception:
            pass
        return {
            'mode': mode,
            'hue': hue,
            'sat': sat,
            'lum': lum,
        }

    def _collect_grading_params(self):
        """收集 三向色彩分級 參數"""
        shadows = {'hue': 0.0, 'sat': 0.0}
        midtones = {'hue': 0.0, 'sat': 0.0}
        highlights = {'hue': 0.0, 'sat': 0.0}
        balance = 0.0
        try:
            shadows['hue'] = float(self.grad_shadows_hue_var.get())
            shadows['sat'] = float(self.grad_shadows_sat_var.get())
            midtones['hue'] = float(self.grad_mid_hue_var.get())
            midtones['sat'] = float(self.grad_mid_sat_var.get())
            highlights['hue'] = float(self.grad_high_hue_var.get())
            highlights['sat'] = float(self.grad_high_sat_var.get())
            balance = float(self.grading_balance_var.get())
        except Exception:
            pass
        return {
            'shadows': shadows,
            'midtones': midtones,
            'highlights': highlights,
            'balance': balance,
        }

    def _grading_is_effective(self):
        """檢查分級參數是否非零，避免不必要計算"""
        try:
            if abs(self.grading_balance_var.get()) > 0.0001:
                return True
            if any(abs(v.get()) > 0.0001 for v in (
                self.grad_shadows_hue_var, self.grad_shadows_sat_var,
                self.grad_mid_hue_var, self.grad_mid_sat_var,
                self.grad_high_hue_var, self.grad_high_sat_var
            )):
                return True
        except Exception:
            return False
        return False

    def _has_nonzero_hsl(self, hsl_params):
        """檢查 HSL 是否有任何非零調整"""
        if not hsl_params:
            return False
        if any(abs(x) > 0.0001 for x in hsl_params.get('hue', [])):
            return True
        if any(abs(x) > 0.0001 for x in hsl_params.get('sat', [])):
            return True
        if any(abs(x) > 0.0001 for x in hsl_params.get('lum', [])):
            return True
        return False
    
    def update_labels(self):
        """更新標籤顯示"""
        self.exposure_label.config(text=f"{self.exposure_var.get():.1f}")
        self.contrast_label.config(text=f"{self.contrast_var.get():.2f}")
        self.temp_label.config(text=f"{self.temp_var.get():.0f}")
        self.tint_label.config(text=f"{self.tint_var.get():.0f}")
        self.vibrance_label.config(text=f"{self.vibrance_var.get():.0f}")
        self.saturation_label.config(text=f"{self.saturation_var.get():.0f}")
        self.quality_label.config(text=f"{self.quality_var.get():.1f}")
    
    def update_preview_quality(self, event=None):
        """更新預覽品質"""
        self.preview_quality = self.quality_var.get()
        print(f"預覽品質更新為: {self.preview_quality}")
        
        # 清除緩存，強制重新計算
        self.cached_preview = None
        self.last_params = None
        
        # 如果已經載入圖片，立即更新
        if self.original_image is not None:
            self.update_image()
    
    def cleanup(self):
        """清理資源"""
        self.stop_update = True
        if self.update_thread and self.update_thread.is_alive():
            self.update_thread.join(timeout=1.0)
    
    def export_image(self):
        """匯出照片 - 使用原始解析度"""
        if self.original_image is None:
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
                # 顯示匯出進度
                print(f"開始匯出照片: {file_path}")
                print(f"原始圖片尺寸: {self.original_image.shape}")
                
                # 使用原始解析度處理圖片
                export_image = self._process_image_for_export()
                print(f"處理後圖片尺寸: {export_image.shape}")
                
                # 使用最高品質保存
                save_linear_to_image(export_image, file_path, quality=100)
                print(f"匯出完成: {file_path}")
                
                messagebox.showinfo("成功", f"已匯出照片: {os.path.basename(file_path)}\n解析度: {export_image.shape[1]}x{export_image.shape[0]}\n品質: 100%")
            except Exception as e:
                print(f"匯出錯誤: {e}")
                messagebox.showerror("錯誤", f"無法匯出照片: {str(e)}")
    
    def _process_image_for_export(self):
        """為匯出處理圖片 - 使用原始解析度"""
        if self.original_image is None:
            return None
        
        print("處理匯出圖片 (原始解析度)...")
        
        # 使用原始圖片進行處理
        processed = self.original_image.copy()
        
        # 獲取當前參數
        current_params = {
            'ev': self.exposure_var.get(),
            'contrast': self.contrast_var.get(),
            'temp': self.temp_var.get(),
            'tint': self.tint_var.get(),
            'vibrance': self.vibrance_var.get(),
            'saturation': self.saturation_var.get()
        }
        
        # 應用曝光調整（複製以避免原地修改）
        if current_params['ev'] != 0:
            processed = exposure_adjustment(processed.copy(), {"ev": current_params['ev']})
        
        # 應用對比度調整（複製以避免原地修改）
        if current_params['contrast'] != 0:
            processed = contrast_adjustment(processed.copy(), {"contrast": current_params['contrast']})
        
        # 應用白平衡調整（複製以避免原地修改）
        if current_params['temp'] != 5500.0 or current_params['tint'] != 0.0:
            processed = white_balance(processed.copy(), {
                "temp": current_params['temp'],
                "tint": current_params['tint']
            })
        
        # 應用飽和度調整（複製以避免原地修改）
        if current_params['vibrance'] != 0.0 or current_params['saturation'] != 0.0:
            processed = vibrance_saturation(processed.copy(), {
                "vibrance": current_params['vibrance'],
                "saturation": current_params['saturation']
            })

        # 應用 HSL 混色器（總是呼叫，零參數時會做 no-op 診斷印出）
        hsl_params = self._collect_hsl_params()
        processed = hsl_mixer(processed.copy(), hsl_params)
        
        # 應用 三向色彩分級
        if hasattr(self, 'grading_balance_var') and self._grading_is_effective():
            grading_params = self._collect_grading_params()
            processed = three_way_grading(processed.copy(), grading_params)
        
        return processed
    
    def reset_params(self):
        """重置參數"""
        self.exposure_var.set(0.0)
        self.contrast_var.set(0.0)
        self.temp_var.set(5500.0)
        self.tint_var.set(0.0)
        self.vibrance_var.set(0.0)
        self.saturation_var.set(0.0)
        
        # 重置 三向色彩分級
        if hasattr(self, 'grading_balance_var'):
            self.grading_balance_var.set(0.0)
        if hasattr(self, 'grad_shadows_hue_var'):
            self.grad_shadows_hue_var.set(0.0)
        if hasattr(self, 'grad_shadows_sat_var'):
            self.grad_shadows_sat_var.set(0.0)
        if hasattr(self, 'grad_mid_hue_var'):
            self.grad_mid_hue_var.set(0.0)
        if hasattr(self, 'grad_mid_sat_var'):
            self.grad_mid_sat_var.set(0.0)
        if hasattr(self, 'grad_high_hue_var'):
            self.grad_high_hue_var.set(0.0)
        if hasattr(self, 'grad_high_sat_var'):
            self.grad_high_sat_var.set(0.0)

        # 重置 HSL 混色器
        if hasattr(self, 'hsl_mode_var'):
            self.hsl_mode_var.set('oklab')
        if hasattr(self, 'hsl_hue_vars'):
            for v in self.hsl_hue_vars:
                v.set(0.0)
        if hasattr(self, 'hsl_sat_vars'):
            for v in self.hsl_sat_vars:
                v.set(0.0)
        if hasattr(self, 'hsl_lum_vars'):
            for v in self.hsl_lum_vars:
                v.set(0.0)
        
        # 清除緩存
        self.cached_preview = None
        self.last_params = None
        
        # 更新標籤
        self.update_labels()
        
        # 更新圖片
        if self.original_image is not None:
            self.current_image = self.original_image.copy()
            self.display_image(self.current_image, self.processed_canvas)

    def reset_exposure(self):
        self.exposure_var.set(0.0)
        self.update_labels()
        self.update_image()

    def reset_contrast(self):
        self.contrast_var.set(0.0)
        self.update_labels()
        self.update_image()

    def reset_wb(self):
        self.temp_var.set(5500.0)
        self.tint_var.set(0.0)
        self.update_labels()
        self.update_image()

    def reset_saturation_block(self):
        self.vibrance_var.set(0.0)
        self.saturation_var.set(0.0)
        self.update_labels()
        self.update_image()

    def reset_hsl(self):
        if hasattr(self, 'hsl_mode_var'):
            self.hsl_mode_var.set('oklab')
        if hasattr(self, 'hsl_hue_vars'):
            for v in self.hsl_hue_vars:
                v.set(0.0)
        if hasattr(self, 'hsl_sat_vars'):
            for v in self.hsl_sat_vars:
                v.set(0.0)
        if hasattr(self, 'hsl_lum_vars'):
            for v in self.hsl_lum_vars:
                v.set(0.0)
        self.update_labels()
        self.update_image()

    def reset_grading(self):
        if hasattr(self, 'grading_balance_var'):
            self.grading_balance_var.set(0.0)
        if hasattr(self, 'grad_shadows_hue_var'):
            self.grad_shadows_hue_var.set(0.0)
        if hasattr(self, 'grad_shadows_sat_var'):
            self.grad_shadows_sat_var.set(0.0)
        if hasattr(self, 'grad_mid_hue_var'):
            self.grad_mid_hue_var.set(0.0)
        if hasattr(self, 'grad_mid_sat_var'):
            self.grad_mid_sat_var.set(0.0)
        if hasattr(self, 'grad_high_hue_var'):
            self.grad_high_hue_var.set(0.0)
        if hasattr(self, 'grad_high_sat_var'):
            self.grad_high_sat_var.set(0.0)
        self.update_labels()
        self.update_image()


def main():
    """主函數"""
    print("啟動 LR-Free GUI (最終解決方案)...")
    root = tk.Tk()
    app = LRFreeGUIFinalSolution(root)
    
    # 設置關閉事件處理
    def on_closing():
        app.cleanup()
        root.destroy()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    
    print("最終解決方案 GUI 已啟動，請檢查視窗")
    root.mainloop()


if __name__ == "__main__":
    main()
