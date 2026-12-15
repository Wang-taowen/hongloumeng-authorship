# -*- coding: utf-8 -*-
"""单模块子进程：device=cpu，fp32。线程数必须在 import 之后设置——
deep_common 在 import 时会把线程数设成16，先设会被覆盖导致多进程严重超订。"""
import os, sys
os.environ["HLM_DEVICE"] = "cpu"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
import torch
import importlib
mod = importlib.import_module(sys.argv[1])
torch.set_num_threads(int(sys.argv[2]))
print("MODULE", sys.argv[1], "threads", torch.get_num_threads(), flush=True)
mod.main()
print("MODULE_DONE", sys.argv[1], flush=True)