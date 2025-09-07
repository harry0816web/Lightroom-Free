#!/usr/bin/env python3
"""
LR-Free GUI 啟動腳本
"""

import os
import sys

# 設置環境變數
os.environ['TK_SILENCE_DEPRECATION'] = '1'

# 導入並啟動 GUI
from lrfree_gui_final_solution import main

if __name__ == "__main__":
    main()




