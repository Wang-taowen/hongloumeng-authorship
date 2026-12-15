# -*- coding: utf-8 -*-
"""跨实例拉取 /root/hlm 全量文件（源实例 Jupyter API）。
SRC / TOK 由环境变量传入，不写入文件。
小文件走 contents(base64)，大文件走 /files/ 原始流式下载；逐文件校验字节数，支持断点续传。"""
import os, json, base64, time, urllib.request, urllib.parse
import concurrent.futures as cf

SRC = os.environ["SRC"].rstrip("/")
TOK = os.environ["TOK"]
DST = os.environ.get("DST", "/root/hlm")
PREFIX = os.environ.get("PREFIX", "hlm")
WORKERS = int(os.environ.get("WORKERS", "6"))
BIG = 50 * 1024 * 1024
SKIP = [s for s in os.environ.get("SKIP", "").split(",") if s]

def url_for(path, api=True, fmt=None):
    base = "/jupyter/api/contents/" if api else "/jupyter/files/"
    u = SRC + base + urllib.parse.quote(path) + "?token=" + urllib.parse.quote(TOK)
    if fmt:
        u += "&format=" + fmt
    return u

def api(path, fmt=None):
    u = url_for(path, True, fmt)
    for a in range(4):
        try:
            with urllib.request.urlopen(u, timeout=600) as r:
                txt = r.read().decode("utf-8", "replace")
            if not txt.strip():
                raise ValueError("EMPTY_BODY path=%s" % path)
            return json.loads(txt)
        except Exception as e:
            print("API_RETRY", a, path, repr(e)[:160], flush=True)
            if a == 3:
                raise
            time.sleep(2 * (a + 1))

files = []
def walk(path, rel):
    j = api(path)
    print("DIR", path, len(j["content"]), flush=True)
    os.makedirs(os.path.join(DST, rel), exist_ok=True)
    for it in j["content"]:
        if any(it["path"] == s or it["path"].startswith(s + "/") for s in SKIP):
            print("SKIP", it["path"], flush=True)
            continue
        lp = os.path.join(DST, rel, it["name"]) if rel else os.path.join(DST, it["name"])
        rp = os.path.join(rel, it["name"]) if rel else it["name"]
        if it["type"] == "directory":
            walk(it["path"], rp)
        else:
            files.append((it["path"], lp, it.get("size")))

t0 = time.time()
walk(PREFIX, "")
print("LISTED", len(files), "files", sum(f[2] or 0 for f in files) / 1e9, "GB", flush=True)

def fetch(item):
    path, local, size = item
    if os.path.exists(local) and size and os.path.getsize(local) == size:
        return ("skip", 0)
    os.makedirs(os.path.dirname(local), exist_ok=True)
    if size and size > BIG:
        tmp = local + ".part"
        for a in range(15):
            have = os.path.getsize(tmp) if os.path.exists(tmp) else 0
            if have >= size:
                break
            req = urllib.request.Request(url_for(path, False))
            if have:
                req.add_header("Range", "bytes=%d-" % have)
            try:
                with urllib.request.urlopen(req, timeout=900) as r:
                    mode = "ab" if (have and r.status == 206) else "wb"
                    with open(tmp, mode) as f:
                        while True:
                            chunk = r.read(1024 * 1024)
                            if not chunk:
                                break
                            f.write(chunk)
            except Exception as e:
                print("BIG_RETRY", a, path, repr(e)[:120], flush=True)
                time.sleep(1)
        n = os.path.getsize(tmp) if os.path.exists(tmp) else 0
        if n != size:
            return ("BIG_FAIL " + path, n)
        os.replace(tmp, local)
    else:
        j = api(path, "base64")
        raw = base64.b64decode(j["content"])
        with open(local, "wb") as f:
            f.write(raw)
        n = len(raw)
    if size and n != size:
        return ("SIZE_MISMATCH " + path, n)
    return ("ok", n)

done = 0; total = 0; bad = []
with cf.ThreadPoolExecutor(WORKERS) as ex:
    for st, n in ex.map(fetch, files):
        done += 1; total += n
        if st not in ("ok", "skip"):
            bad.append(st)
        if done % 20 == 0 or done == len(files):
            print(f"PROGRESS {done}/{len(files)} {total/1e6:.1f}MB {time.time()-t0:.0f}s", flush=True)
print("BAD", bad, flush=True)
print("FETCH_DONE", total, "bytes", f"{time.time()-t0:.0f}s", flush=True)