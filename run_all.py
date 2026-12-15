# -*- coding: utf-8 -*-
"""一键复现全部分析。用法: python run_all.py"""
import subprocess, sys, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
STEPS = ["prepare", "features", "stylo", "tests", "attrib",
         "words", "overlap", "lm", "figures", "report"]
for s in STEPS:
    print(f"\n===== {s} =====", flush=True)
    r = subprocess.run([sys.executable, f"src/{s}.py"])
    if r.returncode != 0:
        print(f"[失败] {s} 退出码 {r.returncode}", flush=True)
        sys.exit(r.returncode)
print("\n全部完成。报告: 红楼梦癸酉本程高本文体测量报告.html")