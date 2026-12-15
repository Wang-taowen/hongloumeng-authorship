# -*- coding: utf-8 -*-
"""修复后串行重跑：逐层(顺便缓存块向量) → 探针/CKA/微调(复用缓存) → 对比验证。"""
import os, sys, subprocess
ROOT = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
FLAGS = 0x00000008 | 0x00000200 if os.name == "nt" else 0

def run(mod, threads, log):
    with open(os.path.join(ROOT, log), "w") as f:
        p = subprocess.Popen([PY, os.path.join(ROOT, "run_one.py"), mod, str(threads)],
                             stdout=f, stderr=subprocess.STDOUT, cwd=ROOT, creationflags=FLAGS)
        p.wait()
    print(f"{mod} EXIT {p.returncode}", flush=True)
    return p.returncode

if __name__ == "__main__":
    th = sys.argv[1] if len(sys.argv) > 1 else "10"
    run("deep_layers", th, "log_layers.txt")
    run("deep_cls", th, "log_cls.txt")
    run("deep_contrast", th, "log_contrast.txt")
    print("FIX_ALL_DONE", flush=True)