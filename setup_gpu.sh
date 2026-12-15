#!/bin/bash
# AutoDL 实例端：装依赖 -> 从 hf-mirror 下载两个 base 模型 -> 跑 GPU 全量实验
set -e
cd "$(dirname "$0")"
pip install -q "transformers==4.57.1" datasets scikit-learn opencc-python-reimplemented huggingface_hub jieba
export HF_ENDPOINT=https://hf-mirror.com
python - <<'EOF'
from huggingface_hub import snapshot_download
import os
os.makedirs("models", exist_ok=True)
for repo, dst in [("ethanyt/guwenbert-base", "models/guwenbert-base"),
                  ("google-bert/bert-base-chinese", "models/bert-base-chinese"),
                  ("Qwen/Qwen2.5-1.5B", "models/Qwen2.5-1.5B")]:
    if not os.path.exists(os.path.join(dst, "config.json")):
        snapshot_download(repo, local_dir=dst)
        print("downloaded", repo)
EOF
export HLM_DEVICE=cuda
nohup python run_gpu.py > results_gpu_log.txt 2>&1 &
echo "started, log: results_gpu_log.txt"