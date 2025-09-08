# LR-Free v0.2.0

> 基於 Python 的非破壞性照片處理引擎，支援 RAW/JPEG 和全域調整功能

LR-Free 是一個專業的照片處理工具，提供完整的 CLI 介面和豐富的調整功能。所有調整都是非破壞性的，參數儲存在 JSON 檔案中，原始照片永不修改。

## 🚀 快速開始

### 安裝
```bash
# 建立虛擬環境
python3 -m venv .venv
source .venv/bin/activate  # Linux/macOS
# 或 .venv\Scripts\activate  # Windows

# 安裝依賴
pip install -e .
```

### 使用方式

#### 1. 圖形界面 (推薦)
```bash
# 啟動 GUI
python lrfree_gui.py

# 或使用啟動腳本
python start_gui.py
```
- 直觀的滑桿和按鈕控制
- 實時預覽調整效果
- 左右對比顯示原始和調整後照片
- 支援載入/儲存調整參數
- 使用基本 Tkinter 元件，確保在 macOS 上正常顯示

#### 2. 命令列介面
```bash
# 預覽照片
lrfree preview photo.jpg

# 套用調整並匯出
lrfree export photo.jpg --sidecar adjustments.json --out result.jpg

# 建立調整模板
lrfree make-sidecar photo.jpg --out my_edits.json
```

## 🎛️ 完整功能列表

| 功能 | 用途 | 主要參數 | 調整範圍 |
|------|------|----------|----------|
| **白平衡** | 修正色溫和色調 | `temp`, `tint` | 2000-8000K, ±100 |
| **曝光** | 整體亮度調整 | `ev` | -5.0 到 +5.0 |
| **對比度** | 明暗對比控制 | `contrast` | -100 到 +100 |
| **色階** | 陰影/高光調整 | `blacks`, `whites` | -100 到 +100 |
| **伽馬** | 中間調調整 | `gamma` | 0.1 到 3.0 |
| **色調曲線** | 精確色調控制 | `points` | 0.0 到 1.0 |
| **HSL 混色器** | 特定顏色調整 | `hue`, `sat`, `lum` | 9 個顏色區間 |
| **三向分級** | 陰影/中間調/高光獨立調整 | `shadows`, `midtones`, `highlights` | 色相/飽和度 |
| **去霧** | 增加照片清晰度 | `strength` | 0.0 到 1.0 |
| **鮮豔度** | 色彩鮮豔度控制 | `vibrance`, `saturation` | -100 到 +100 |

## 📖 CLI 詳細操作教學

### 基本命令

#### 1. 預覽照片 (`preview`)
```bash
# 基本預覽
lrfree preview photo.jpg

# 套用調整檔案預覽
lrfree preview photo.jpg --sidecar my_edits.json

# 指定輸出檔案
lrfree preview photo.jpg --out preview.jpg

# 顯示處理時間
lrfree preview photo.jpg --verbose
```

#### 2. 匯出照片 (`export`)
```bash
# 基本匯出
lrfree export photo.jpg --out result.jpg

# 套用調整檔案匯出
lrfree export photo.jpg --sidecar my_edits.json --out result.jpg

# 指定 JPEG 品質
lrfree export photo.jpg --out result.jpg --quality 95

# 批次處理多張照片
lrfree export *.jpg --out-dir processed/
```

#### 3. 建立調整模板 (`make-sidecar`)
```bash
# 建立基本模板
lrfree make-sidecar photo.jpg --out template.json

# 建立包含預設值的模板
lrfree make-sidecar photo.jpg --with-defaults --out template.json

# 從預設檔建立
lrfree make-sidecar photo.jpg --preset vintage --out my_vintage.json
```

#### 4. 分析照片 (`analyze`)
```bash
# 顯示照片資訊
lrfree analyze photo.jpg

# 顯示詳細 EXIF 資料
lrfree analyze photo.jpg --detailed

# 分析 RAW 檔案
lrfree analyze photo.CR3 --raw-info
```

#### 5. 啟動伺服器 (`serve`)
```bash
# 啟動 FastAPI 伺服器
lrfree serve

# 指定埠號
lrfree serve --port 8080

# 指定主機
lrfree serve --host 0.0.0.0 --port 8080
```

### 進階操作

#### 使用預設檔
```bash
# 列出所有預設檔
ls lrfree/presets/examples/

# 套用預設檔
lrfree preview photo.jpg --sidecar lrfree/presets/examples/vintage.json

# 建立自訂預設檔
cp lrfree/presets/examples/vintage.json my_preset.json
# 編輯 my_preset.json
lrfree preview photo.jpg --sidecar my_preset.json
```

#### 批次處理
```bash
# 處理整個資料夾
lrfree export photos/*.jpg --out-dir processed/

# 使用調整檔案批次處理
lrfree export photos/*.jpg --sidecar my_edits.json --out-dir processed/

# 建立批次處理腳本
#!/bin/bash
for photo in photos/*.jpg; do
    lrfree export "$photo" --sidecar my_edits.json --out-dir processed/
done
```

## 🎨 修圖操作指南

### 1. 白平衡調整
```json
{
  "color": {
    "wb": {
      "temp": 5500,    // 色溫 (2000-8000K)
      "tint": 0        // 色調 (-100 到 +100)
    }
  }
}
```

**調整建議**：
- **日光**: temp: 5500, tint: 0
- **陰天**: temp: 6500, tint: 10
- **鎢絲燈**: temp: 3200, tint: -10
- **螢光燈**: temp: 4000, tint: -20

### 2. 曝光調整
```json
{
  "basic": {
    "ev": 1.0    // 曝光值 (-5.0 到 +5.0)
  }
}
```

**調整建議**：
- **過暗**: ev: +1.0 到 +2.0
- **過亮**: ev: -1.0 到 -2.0
- **HDR 效果**: ev: +3.0 到 +5.0

### 3. 對比度調整
```json
{
  "basic": {
    "contrast": 25    // 對比度 (-100 到 +100)
  }
}
```

**調整建議**：
- **低對比**: contrast: -25 到 -50
- **高對比**: contrast: +25 到 +50
- **戲劇效果**: contrast: +75 到 +100

### 4. 色階調整
```json
{
  "basic": {
    "blacks": 10,    // 黑色點 (-100 到 +100)
    "whites": -10    // 白色點 (-100 到 +100)
  }
}
```

**調整建議**：
- **提升陰影**: blacks: +10 到 +20
- **降低高光**: whites: -10 到 -20
- **增強對比**: blacks: +15, whites: -15

### 5. 色調曲線
```json
{
  "tone_curve": {
    "points": [
      [0, 0.1],      // 陰影提升
      [0.5, 0.5],    // 中點
      [1, 0.9]       // 高光壓縮
    ]
  }
}
```

**曲線類型**：
- **S 曲線**: 增強對比度
- **反 S 曲線**: 降低對比度
- **線性**: 無變化

### 6. HSL 混色器
```json
{
  "hsl": {
    "mode": "oklab",
    "hue": [0, 0, 0, 0, 0, 0, 0, 0, 0],      // 色相調整
    "sat": [20, 20, 20, 20, 20, 20, 20, 20, 20],  // 飽和度調整
    "lum": [0, 0, 0, 0, 0, 0, 0, 0, 0]       // 亮度調整
  }
}
```

**顏色區間**：
- 0: 紅色, 1: 橙色, 2: 黃色, 3: 綠色, 4: 青色
- 5: 藍色, 6: 紫色, 7: 洋紅, 8: 膚色

### 7. 三向色彩分級
```json
{
  "grading": {
    "shadows": {"hue": 210, "sat": 0.1},     // 陰影偏藍
    "midtones": {"hue": 45, "sat": 0.08},    // 中間調偏暖
    "highlights": {"hue": 15, "sat": 0.1},   // 高光偏暖
    "balance": 0.0
  }
}
```

### 8. 去霧
```json
{
  "dehaze": {
    "strength": 0.5    // 去霧強度 (0.0 到 1.0)
  }
}
```

### 9. 鮮豔度/飽和度
```json
{
  "vibrance": {
    "vibrance": 20,      // 鮮豔度 (-100 到 +100)
    "saturation": 10     // 飽和度 (-100 到 +100)
  }
}
```

## 🎯 實際修圖範例

### 人像修圖
```json
{
  "color": {"wb": {"temp": 5500, "tint": 5}},
  "basic": {"ev": 0.5, "contrast": 15, "blacks": 5, "whites": -5},
  "hsl": {
    "mode": "oklab",
    "hue": [0, 0, 0, 0, 0, 0, 0, 0, 0],
    "sat": [0, 0, 0, 0, 0, 0, 0, 0, 15],
    "lum": [0, 0, 0, 0, 0, 0, 0, 0, 5]
  },
  "vibrance": {"vibrance": 15, "saturation": 5}
}
```

### 風景修圖
```json
{
  "color": {"wb": {"temp": 6000, "tint": 0}},
  "basic": {"ev": 0, "contrast": 25, "blacks": 10, "whites": -10},
  "grading": {
    "shadows": {"hue": 210, "sat": 0.1},
    "midtones": {"hue": 0, "sat": 0},
    "highlights": {"hue": 15, "sat": 0.1},
    "balance": 0.0
  },
  "dehaze": {"strength": 0.3},
  "vibrance": {"vibrance": 25, "saturation": 10}
}
```

### 復古風格
```json
{
  "color": {"wb": {"temp": 4500, "tint": 15}},
  "basic": {"ev": 0.5, "contrast": 20, "blacks": 15, "whites": -5},
  "tone_curve": {
    "points": [[0, 0.1], [0.3, 0.4], [0.7, 0.6], [1, 0.9]]
  },
  "hsl": {
    "mode": "oklab",
    "hue": [0, 0, 0, 0, 0, 0, 0, 0, 0],
    "sat": [30, 30, 30, 30, 30, 30, 30, 30, 0],
    "lum": [0, 0, 0, 0, 0, 0, 0, 0, 0]
  }
}
```

## 🔧 故障排除

### 常見問題

1. **照片過度曝光**
   - 檢查曝光值是否過高
   - 調整色階的白色點

2. **照片太暗**
   - 增加曝光值
   - 調整色階的黑色點

3. **色彩不自然**
   - 檢查白平衡設定
   - 調整 HSL 混色器

4. **處理速度慢**
   - 使用較小的照片進行測試
   - 檢查系統記憶體使用量

### 效能優化

- 使用 SSD 硬碟提升 I/O 速度
- 確保有足夠的記憶體處理大照片
- 批次處理時避免同時處理太多照片

## 📁 專案結構

```
lrfree/
├── core/           # 核心處理模組
├── engine/         # 圖形引擎
├── api/           # FastAPI 服務器
├── cli/           # CLI 介面
├── presets/       # 預設檔
└── tests/         # 測試檔案
```

## 📄 授權

MIT License

## 🤝 貢獻

歡迎提交 Issue 和 Pull Request！

---

**LR-Free** - 讓照片處理變得簡單而強大！

## 📜 Changelog

### 2025-09-08

- GUI/Grading
  - 新增「三向色彩分級」到 GUI：陰影/中間調/高光的 Hue/Sat 與 Balance 控制，採用 OKLab 空間與精確亮度遮罩。
  - Balance 行為調整：直接偏移陰影/高光的亮度閾值（預設 0.3/0.7，±0.1 內動態調整），讓滑桿有明確可見的影響。
  - 效能優化：
    - 拖曳分級滑桿時自動降低預覽解析度，放開滑桿恢復，改善互動流暢度。
    - 當分級參數全為 0 時跳過處理，避免不必要計算。
  - 穩定性：修正分級 balance 計算在不同影像尺寸下的遮罩廣播錯誤（shape mismatch）。
  - 視覺一致：統一預覽 Canvas 灰色邊框與外框樣式。

### 2025-09-07

- UI/UX
  - 左側控制面板改為 Text + Scrollbar，macOS 觸控板可在整塊區域流暢捲動；並加入滑鼠拖曳滾動後備方案。
  - 原始/調整後預覽改為隨視窗縮放並維持比例，兩側同步重繪。
  - 調整後預覽上方新增「處理中…」提示，背景更新時顯示。
  - 各功能區加入「重置」按鈕：曝光、對比度、白平衡、飽和/自然飽和、HSL。
  - 使用 ttk 風格美化主要操作按鈕與區塊重置按鈕。

- HSL/色彩
  - 修正 OKLab 轉換為官方矩陣（線性 sRGB / D65），往返誤差 ~1e-6。
  - HSL 混色改為在 OKLCH 上操作：Δh 旋轉、ΔC 比例、ΔL 加性，搭配平滑色相權重與亮度/彩度權重。
  - 新增保守色域保護：像素層級最大通道等比壓縮，避免高彩區炸白。
  - HSV 路徑改在 sRGB gamma 空間處理，再轉回線性以符合管線。

- 架構
  - GUI 僅負責 UI 與參數傳遞；所有影像處理委派至 `lrfree.core`。
  - 移除 GUI 備援處理；核心模組載入失敗時直接提示並退出。
  - 顯示轉換委派至 core 的 `linear_rgb_to_pil`（異常時才使用本地後備）。

- 清理
  - 移除多餘測試與除錯檔案，精簡專案。

## 🗓️ 每次更新總結（Daily Update Summary）

今日重點：嚴格化「GUI 只負責 UI」、修正 OKLab 使可逆、將 HSL 轉為 OKLCH 並加入色域保護、預覽可隨視窗等比縮放、加入處理中提示與分區重置按鈕，並美化整體按鈕樣式與互動體驗。