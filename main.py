#!/usr/bin/env python3
"""
برنامه جستجوگر کلمات کلیدی در فایل‌های ورد
"""

import tkinter as tk
from gui import WordKeywordSearchApp

def main():
    """اجرای برنامه اصلی"""
    root = tk.Tk()
    app = WordKeywordSearchApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
