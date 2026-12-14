"""Sumber tambahan ponsel Commons untuk fase 9.17."""
from scripts.fetch913 import collect
from scripts.fetch917 import DATA

PHONES = {
    'Google Pixel 5': ('Pixel 5',),
    'iPhone 12': ('iPhone 12',),
    'Samsung Galaxy S22': ('SM-S901B', 'SM-S901U', 'SM-S901E'),
    'Google Pixel 7 Pro': ('Pixel 7 Pro',),
    'iPhone 14 Pro': ('iPhone 14 Pro',),
    'Samsung Galaxy A53 5G': ('SM-A536B', 'SM-A536E', 'SM-A536U'),
    'Xiaomi Mi 11': ('M2011K2G', 'M2011K2C', 'Mi 11'),
    'OnePlus 7 Pro': ('GM1913', 'GM1917', 'GM1910', 'OnePlus 7 Pro'),
}

if __name__ == '__main__':
    collect(PHONES, DATA / 'phones', PHONES)
