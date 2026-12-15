# -*- coding: utf-8 -*-
"""续算第二段：LM 已完成（lm.json 已存盘），只跑 cls/contrast/layers/llm。
deep_contrast.py 第95/96行括号语法错误已修复。逐模块导入并执行，前一模块结果先存盘。
用法：HLM_DEVICE=cuda python run_rest.py
"""
import os, sys
os.environ.setdefault("HLM_DEVICE", "cuda")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
import torch
from deep_common import seed_all, DEVICE

def main():
    seed_all(0)
    print("DEVICE:", DEVICE, torch.cuda.get_device_name(0) if DEVICE.type == "cuda" else "", flush=True)
    import deep_cls; deep_cls.main()
    import deep_contrast; deep_contrast.main()
    import deep_layers; deep_layers.main()
    import deep_llm; deep_llm.main()
    print("GPU_ALL_DONE", flush=True)

if __name__ == "__main__":
    main()