"""Sampel validasi terpisah dari direktori latih. Hanya OpenFake core/train."""
from scripts.fetch910 import fetch
from scripts.fetch912 import EXTRA, page
from scripts.fetch913 import collect

DATA = EXTRA.parent / 'phase915'
PHONES = {
    'Google Pixel 6': ('Pixel 6',),
    'Samsung Galaxy S23 Ultra': ('Galaxy S23 Ultra', 'SM-S918B', 'SM-S918U'),
    'iPhone 11': ('iPhone 11', 'iPhone12,1'),
    'Samsung Galaxy S20 FE': ('SM-G780F', 'SM-G780G', 'SM-G781B'),
}


def main():
    folder = DATA / 'ai'
    folder.mkdir(exist_ok=True, parents=True)
    seen = set()
    for entry in page(15000, 100):
        row = entry['row']
        if row['label'] == 'fake' and row['model'] and row['model'] not in seen:
            seen.add(row['model'])
            fetch(entry, folder)
            if len(seen) == 24:
                break
    print('OpenFake', len(list(folder.glob('*.json'))), flush=True)
    collect(PHONES, DATA / 'phones', PHONES)


if __name__ == '__main__':
    main()
