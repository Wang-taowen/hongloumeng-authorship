# -*- coding: utf-8 -*-
"""一键复现深度模型补充分析（本机CPU）。用法: python run_deep.py
前置: models/ 下已有 guwenbert-base 与 bert-base-chinese（见 deep_report 第7节下载说明）。"""
import subprocess, sys, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
for s in ["deep_lm", "deep_cls", "deep_contrast", "deep_figures", "deep_report"]:
    print(f"\n===== {s} =====", flush=True)
    r = subprocess.run([sys.executable, f"src/{s}.py"])
    if r.returncode != 0:
        print(f"[失败] {s} 退出码 {r.returncode}", flush=True); sys.exit(r.returncode)
print("\n深度分析完成。报告: 深度模型补充报告.html")