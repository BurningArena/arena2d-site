#!/usr/bin/env python3
"""Скачивает иконки предметов из игры в img/icons/<номер>.png по списку assets/item_ids.json.

Запускается в GitHub Action (там есть доступ к arena2d.ru). Качает только недостающие файлы.
Номер иконки в игре совпадает с номером предмета в базе знаний kb.arena.ru.
"""
import json, os, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDS = json.load(open(os.path.join(ROOT, 'assets/item_ids.json'), encoding='utf-8'))
OUT = os.path.join(ROOT, 'img/icons')
os.makedirs(OUT, exist_ok=True)
got = fail = 0
for name, i in sorted(IDS.items(), key=lambda x: x[1]):
    p = os.path.join(OUT, '%d.png' % i)
    if os.path.exists(p):
        continue
    url = 'https://arena2d.ru/assets/items/icons/%d.png' % i
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'arena2d-fans.ru icon sync (+https://arena2d-fans.ru)'})
        data = urllib.request.urlopen(req, timeout=20).read()
        if not data.startswith(b'\x89PNG'):
            raise ValueError('не PNG')
        open(p, 'wb').write(data)
        got += 1
        time.sleep(0.2)
    except Exception as ex:
        fail += 1
        print('не удалось:', name, i, ex, file=sys.stderr)
print('иконок скачано:', got, '; ошибок:', fail, '; всего в папке:', len(os.listdir(OUT)))
