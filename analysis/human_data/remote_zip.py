#!/usr/bin/env python3
"""Read single files out of the 11.7 GB world_emBODY.zip on Zenodo without downloading all of it.

The archive of Volynets et al. (2019, Zenodo record 2645846, CC BY 4.0) is read
with HTTP range requests: first the file list at the end of the archive, then
only the members that are asked for.

Usage:
  python3 analysis/human_data/remote_zip.py             list what the archive holds
  python3 analysis/human_data/remote_zip.py pheno.csv   also save the first member with this name

TLS uses Python's default certificate store. Behind a proxy with its own
certificate, set the SSL_CERT_FILE environment variable.
"""
import collections
import io
import ssl
import sys
import urllib.request
import zipfile

URL = 'https://zenodo.org/api/records/2645846/files/world_emBODY.zip/content'
ARCHIVE_SIZE = 11651171442   # bytes, as on 8 December 2026
CTX = ssl.create_default_context()


class HttpRange(io.RawIOBase):
    """A read-only, seekable file object backed by HTTP range requests, with a block cache."""

    def __init__(self, url, size, block=1 << 20):
        self.url, self.size, self.block, self.pos = url, size, block, 0
        self.cache = collections.OrderedDict()
        self.fetched = 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else (self.pos + off if whence == 1 else self.size + off)
        return self.pos

    def _get(self, a, b):
        req = urllib.request.Request(self.url, headers={'Range': f'bytes={a}-{b}'})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, context=CTX, timeout=120) as r:
                    data = r.read()
                self.fetched += len(data)
                return data
            except Exception:
                if attempt == 3:
                    raise

    def _block(self, i):
        if i in self.cache:
            self.cache.move_to_end(i)
            return self.cache[i]
        a = i * self.block
        b = min(self.size, a + self.block) - 1
        d = self._get(a, b)
        self.cache[i] = d
        if len(self.cache) > 64:
            self.cache.popitem(last=False)
        return d

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        n = min(n, self.size - self.pos)
        if n <= 0:
            return b''
        if n > 4 * self.block:   # a large read goes straight through
            d = self._get(self.pos, self.pos + n - 1)
            self.pos += len(d)
            return d
        out = bytearray()
        while n > 0:
            i, o = divmod(self.pos, self.block)
            b = self._block(i)[o:o + n]
            if not b:
                break
            out += b
            self.pos += len(b)
            n -= len(b)
        return bytes(out)

    def readinto(self, b):
        d = self.read(len(b))
        b[:len(d)] = d
        return len(d)


def open_archive():
    """Return (HttpRange, ZipFile) for the remote archive."""
    f = HttpRange(URL, ARCHIVE_SIZE)
    return f, zipfile.ZipFile(io.BufferedReader(f, buffer_size=1 << 20))


if __name__ == '__main__':
    f, z = open_archive()
    infos = z.infolist()
    print('members', len(infos), 'bytes fetched', f.fetched)
    folders = collections.Counter()
    sizes = collections.Counter()
    for i in infos:
        k = '/'.join(i.filename.split('/')[:2])
        folders[k] += 1
        sizes[k] += i.compress_size
    for k, n in folders.most_common(15):
        print(f'{n:6d} {sizes[k] / 1e9:7.2f} GB  {k}')
    small = [i for i in infos if not i.filename.endswith('.mat') and not i.is_dir()]
    for i in small[:20]:
        print('OTHER', i.filename, i.file_size)
    if len(sys.argv) > 1:
        wanted = sys.argv[1]
        hit = next((i for i in infos if i.filename.split('/')[-1] == wanted), None)
        if hit is None:
            sys.exit(f'no member named {wanted}')
        with open(wanted, 'wb') as out:
            out.write(z.read(hit))
        print('saved', wanted, hit.file_size, 'bytes')
