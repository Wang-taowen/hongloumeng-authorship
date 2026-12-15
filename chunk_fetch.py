# -*- coding: utf-8 -*-
"""分块拉取源实例大模型文件（源为无卡模式0.5核2GB，大base64会失败）。
16MB块 -> contents base64 -> 按序拼接 -> 校验总字节数。"""
import os, sys, json, base64, time, urllib.request, urllib.parse, urllib.error
from concurrent.futures import ThreadPoolExecutor

SRC = os.environ["SRC"]
TOK = os.environ["TOK"]
DST = os.environ.get("DST", "/root/hlm/models")
CDIR = os.environ.get("CDIR", "/root/chunks")
WORKERS = int(os.environ.get("WORKERS", "10"))

EXPECT = {
    "bert-base-chinese/model.safetensors": 411553788,
    "guwen-dapt-lm/model.safetensors": 415844968,
    "guwenbert-base/pytorch_model.bin": 418326249,
    "small_scratch.pt": 35180581,
}

os.makedirs(CDIR, exist_ok=True)


def api(path, tries=5):
    url = SRC + "/jupyter/api/contents/" + urllib.parse.quote(path) + "?token=" + TOK + "&format=base64&content=1"
    last = None
    for a in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                b = r.read()
            if not b:
                raise ValueError("EMPTY_BODY")
            return json.loads(b)
        except Exception as e:
            last = e
            print("RETRY", path, repr(e)[:120], flush=True)
            time.sleep(2 + 3 * a)
    raise RuntimeError("FAILED " + path + " " + repr(last))


def listing():
    url = SRC + "/jupyter/api/contents/hlm/chunks?token=" + TOK
    with urllib.request.urlopen(url, timeout=120) as r:
        d = json.loads(r.read())
    return [it["name"] for it in d["content"] if it["type"] == "file"]


def get_chunk(name):
    lp = os.path.join(CDIR, name)
    if os.path.exists(lp) and os.path.getsize(lp) > 0:
        return name, os.path.getsize(lp)
    d = api("hlm/chunks/" + name)
    raw = base64.b64decode(d["content"])
    tmp = lp + ".tmp"
    with open(tmp, "wb") as f:
        f.write(raw)
    os.replace(tmp, lp)
    return name, len(raw)


def main():
    t = time.time()
    only = [x for x in os.environ.get("ONLY", "").split(",") if x]
    names = listing()
    if only:
        names = [n for n in names if any(n.startswith(p + ".") for p in only)]
    print("CHUNKS", len(names), flush=True)
    todo = [n for n in names if not (os.path.exists(os.path.join(CDIR, n)) and os.path.getsize(os.path.join(CDIR, n)) > 0)]
    print("TODO", len(todo), flush=True)
    done = 0
    total = 0
    with ThreadPoolExecutor(WORKERS) as ex:
        for name, sz in ex.map(get_chunk, todo):
            done += 1
            total += sz
            if done % 10 == 0 or done == len(todo):
                print("PROGRESS %d/%d %.1fMB %.0fs" % (done, len(todo), total / 1e6, time.time() - t), flush=True)
    bad = []
    for rel, exp in EXPECT.items():
        prefix = rel.replace("/", "__")
        if only and prefix not in only:
            continue
        parts = sorted([n for n in names if n.startswith(prefix + ".")])
        if not parts:
            bad.append((rel, "NO_CHUNKS"))
            continue
        tgt = os.path.join(DST, rel)
        os.makedirs(os.path.dirname(tgt), exist_ok=True)
        tmp = tgt + ".asm"
        with open(tmp, "wb") as out:
            for p in parts:
                with open(os.path.join(CDIR, p), "rb") as f:
                    while True:
                        b = f.read(1 << 22)
                        if not b:
                            break
                        out.write(b)
        got = os.path.getsize(tmp)
        if got != exp:
            bad.append((rel, "%d != %d" % (got, exp)))
            continue
        if os.path.exists(tgt):
            os.remove(tgt)
        os.replace(tmp, tgt)
        print("OK", rel, got, len(parts), "chunks", flush=True)
    if bad:
        print("BAD", bad, flush=True)
        sys.exit(1)
    print("CHUNK_FETCH_DONE %.0fs" % (time.time() - t), flush=True)


if __name__ == "__main__":
    main()