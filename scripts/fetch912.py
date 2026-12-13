"""Perluasan core/train di luar rentang fase 9.10."""
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import json
import shutil

from scripts.fetch910 import HOST, OUT, fetch, read

EXTRA = OUT.parent / 'phase912'


def page(offset, size):
    url = (f'https://{HOST}/rows?dataset=ComplexDataLab%2FOpenFake'
           f'&config=core&split=train&offset={offset}&length={size}')
    raw = read(url, 4 << 20)
    if not raw:
        if size == 100:
            return [r for i in range(offset, offset+100, 25) for r in page(i, 25)]
        print('Halaman gagal', offset, flush=True)
        return []
    return [r for r in json.loads(raw)['rows'] if offset <= r['row_idx'] < offset + size]


def main():
    EXTRA.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(EXTRA).free < 24 << 30:
        raise RuntimeError('Ruang kurang')
    with ThreadPoolExecutor(10) as pool:
        total = 0
        for offset in range(2600, 13100, 100):
            rows = page(offset, 100)
            total += sum(pool.map(partial(fetch, folder=EXTRA), rows))
            print(offset, total, flush=True)
            if total >= 8250:
                break


if __name__ == '__main__':
    main()
