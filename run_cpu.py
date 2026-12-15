# -*- coding: utf-8 -*-
"""CPU 续算编排：cls / layers / llm 三进程并行（32核拆分），contrast 依赖 cls 的 emb 故串行其后。
device=cpu，fp32（比 GPU 的 TF32/fp16 更精确）；并行与线程数仅为吞吐，不改变任何计算口径。
LM 阶段已在 GPU 完成并存盘 lm.json，本脚本不重训。全部结束后立即关机停止计费。"""
import os, sys, subprocess, time

ROOT = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable


def spawn(mod, threads, log):
    f = open(os.path.join(ROOT, log), "w")
    # 子进程脱离父进程进程组：父进程被外部超时杀掉时，计算不致中断丢失
    flags = 0x00000008 | 0x00000200 if os.name == "nt" else 0
    p = subprocess.Popen([PY, os.path.join(ROOT, "run_one.py"), mod, str(threads)],
                         stdout=f, stderr=subprocess.STDOUT, cwd=ROOT, creationflags=flags)
    print("SPAWN", mod, "threads", threads, "pid", p.pid, flush=True)
    return p, f


def main():
    t = time.time()
    jobs = [spawn("deep_cls", 5, "log_cls.txt"),
            spawn("deep_layers", 5, "log_layers.txt"),
            spawn("deep_llm", 5, "log_llm.txt")]
    pc, fc = jobs[0]
    rc = pc.wait()
    print("CLS_EXIT", rc, "%.0fs" % (time.time() - t), flush=True)
    pcon, fcon = spawn("deep_contrast", 5, "log_contrast.txt")
    codes = {"deep_cls": rc}
    for mod, (p, f) in zip(["deep_layers", "deep_llm"], jobs[1:]):
        codes[mod] = p.wait()
        print(mod.upper() + "_EXIT", codes[mod], "%.0fs" % (time.time() - t), flush=True)
    codes["deep_contrast"] = pcon.wait()
    print("CONTRAST_EXIT", codes["deep_contrast"], "%.0fs" % (time.time() - t), flush=True)
    for _, f in jobs + [(pcon, fcon)]:
        f.close()
    print("EXITS", codes, flush=True)
    print("CPU_ALL_DONE %.0fs" % (time.time() - t), flush=True)


if __name__ == "__main__":
    main()