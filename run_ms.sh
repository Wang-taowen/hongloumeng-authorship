#!/bin/bash
pip install -q modelscope 2>&1 | tail -2
python -c "from modelscope import snapshot_download; p=snapshot_download('Qwen/Qwen2.5-1.5B', local_dir='/root/hlm/models/Qwen2.5-1.5B'); print('MS_OK', p)"