"""Sampel tambahan khusus latih dari OpenFake core/train."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import json
import shutil

from scripts.fetch910 import fetch
from scripts.fetch912 import EXTRA, page

DATA = EXTRA.parent / 'phase917'
TARGET = 2500


def main():
    DATA.mkdir(exist_ok=True, parents=True)
    if shutil.disk_usage(DATA).free < 18 << 30:
        raise RuntimeError('Periksa ruang disk')
    counts = Counter(json.loads(p.read_bytes())['label'] for p in DATA.glob('*.json'))
    with ThreadPoolExecutor(10) as pool:
        for offset in range(16000, 26000, 100):
            if min(counts['real'], counts['fake']) >= TARGET + 90:
                break
            entries = []
            room = {k: TARGET + 90 - counts[k] for k in ('real', 'fake')}
            for item in page(offset, 100):
                label = item['row']['label']
                if room.get(label, 0) > 0 and not (DATA / f"{item['row_idx']}.json").exists():
                    entries.append(item)
                    room[label] -= 1
            for item, ok in zip(entries, pool.map(partial(fetch, folder=DATA), entries)):
                counts[item['row']['label']] += ok
            print(offset, counts, flush=True)


if __name__ == '__main__':
    main()
