#!/usr/bin/env python3
"""Turn the body maps of world_emBODY.zip into region averages, straight from Zenodo.

Each person's file is fetched, reduced to a 14 x 13 table (14 emotions, 13 body
regions) and dropped. No individual map is stored as an image, and the output
holds only the region averages.

Usage:
  python3 analysis/human_data/extract_maps.py OUT.npz [at most N people] [threads]

Run it from anywhere: the region labels (embody_regions.npy) are read from this
script's own folder. The output has "ids" (subject ids) and "kartat" (maps:
N x 14 x 13, emotions in the order of pheno.csv). Failed downloads are listed
in OUT.npz.errors.json. The whole dataset is about 11.7 GB of traffic.
"""
import io
import json
import os
import struct
import sys
import time
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np
import scipy.io

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from remote_zip import open_archive, URL, CTX  # noqa: E402

LABELS = np.load(os.path.join(HERE, 'embody_regions.npy'))   # 522 x 171, region index 0-12, -1 outside the body
INSIDE = LABELS.ravel() >= 0
LAB = LABELS.ravel()[INSIDE].astype(np.int64)
COUNT = np.bincount(LAB, minlength=13).astype(float)


def fetch(a, b):
    req = urllib.request.Request(URL, headers={'Range': f'bytes={a}-{b}'})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, context=CTX, timeout=180) as r:
                return r.read()
        except Exception:
            if attempt == 4:
                raise
            time.sleep(2 * (attempt + 1))


def region_means(info):
    """Fetch one member of the archive and return (subject id, 14 x 13 means, bytes fetched)."""
    off, cs = info.header_offset, info.compress_size
    buf = fetch(off, off + 30 + len(info.filename) + 256 + cs - 1)
    assert buf[:4] == b'PK\x03\x04'
    n, m = struct.unpack('<HH', buf[26:30])
    start = 30 + n + m
    if len(buf) < start + cs:
        buf += fetch(off + len(buf), off + start + cs - 1)
    raw = buf[start:start + cs]
    data = zlib.decompressobj(-15).decompress(raw) if info.compress_type == 8 else raw
    mat = scipy.io.loadmat(io.BytesIO(data), variable_names=['resmat2'])['resmat2']   # 522 x 171 x 14, pheno order
    flat = mat.reshape(-1, 14)[INSIDE]
    out = np.zeros((14, 13))
    for e in range(14):
        out[e] = np.bincount(LAB, weights=flat[:, e], minlength=13) / COUNT
    return int(info.filename.split('/')[1].split('.')[0]), out, len(buf)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out_path = sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 10**9
    threads = int(sys.argv[3]) if len(sys.argv) > 3 else 16
    f, z = open_archive()
    infos = [i for i in z.infolist() if i.filename.startswith('bodymaps/') and i.filename.endswith('.mat')][:limit]
    result, nbytes, t0, errors = {}, 0, time.time(), []
    with ThreadPoolExecutor(threads) as ex:
        futures = {ex.submit(region_means, i): i.filename for i in infos}
        for k, fu in enumerate(as_completed(futures), 1):
            try:
                sid, arr, nb = fu.result()
                result[sid] = arr
                nbytes += nb
            except Exception as e:
                errors.append((futures[fu], repr(e)[:200]))
            if k % 100 == 0 or k == len(infos):
                dt = time.time() - t0
                print(f'{k}/{len(infos)} {nbytes / 1e9:.2f} GB {nbytes / 1e6 / dt:.1f} MB/s {dt:.0f} s errors {len(errors)}', flush=True)
    ids = sorted(result)
    np.savez(out_path, ids=np.array(ids), kartat=np.stack([result[i] for i in ids]))
    json.dump(errors, open(out_path + '.errors.json', 'w'))
    print('done', len(ids), 'errors', len(errors))
