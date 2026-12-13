#!/usr/bin/env python3
"""Картинки-превью (Open Graph) 1200×630 для монстров, локаций и предметов.

Запуск из корня репозитория:  python3 _build/og.py [папка_со_шрифтами]
Нужны: Pillow, cairocffi и шрифты Manrope 600/800 и Press Start 2P в формате TTF
(кириллица и латиница в одном файле: manrope-all-800-normal.ttf и т. д.).
Пишет img/og/<раздел>/<slug>.jpg и прописывает og:image на страницах монстров и локаций.
Для предметов после этого запустите _build/items.py — он подхватит картинки сам.
"""
import io, json, os, re, sys
import cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, '_build/fonts')
SITE = 'https://arena2d-fans.ru'
W, H = 1200, 630
BG = (13, 26, 23)
INK = (238, 246, 244)
MUTED = (159, 184, 178)
RED = (255, 90, 69)
RED2 = (255, 123, 82)

D = json.load(open(os.path.join(ROOT, 'assets/db.json'), encoding='utf-8'))
sys.path.insert(0, os.path.join(ROOT, '_build'))
import items as IT  # noqa: E402  (slug, plural, pct, cat, сбор предметов)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


F_TITLE = lambda s: font('manrope-all-800-normal.ttf', s)
F_TEXT = lambda s: font('manrope-all-600-normal.ttf', s)
F_PIX = lambda s: font('press-start-2p-all-400-normal.ttf', s)

# ---------- фон: зимняя картинка с затемнением слева (рисуется один раз) ----------
def make_bg():
    src = Image.open(os.path.join(ROOT, 'img/hero-winter.jpg')).convert('RGB')
    sc = max(W / src.width, H / src.height)
    src = src.resize((round(src.width * sc), round(src.height * sc)), Image.LANCZOS)
    x0 = (src.width - W) // 2; y0 = (src.height - H) // 2
    src = src.crop((x0, y0, x0 + W, y0 + H))
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, W, 0)
    r, gg, b = [v / 255 for v in BG]
    g.add_color_stop_rgba(0, r, gg, b, .97)
    g.add_color_stop_rgba(.55, r, gg, b, .86)
    g.add_color_stop_rgba(1, r, gg, b, .45)
    c.set_source(g); c.paint()
    ov = Image.frombuffer('RGBA', (W, H), bytes(s.get_data()), 'raw', 'BGRA', 0, 1)
    base = src.convert('RGBA')
    base.alpha_composite(ov)
    return base


BASE = make_bg()
SPR = {k: Image.open(os.path.join(ROOT, 'img/mobs/%s.png' % k)).convert('RGBA') for k in ['bear', 'goblin', 'golem', 'wolf']}


def sprite_for(name):
    n = name.lower()
    for key, k in [('медвед', 'bear'), ('гоблин', 'goblin'), ('голем', 'golem'), ('волк', 'wolf'), ('волчон', 'wolf'), ('вожак волков', 'wolf')]:
        if key in n:
            return SPR[k]
    return None


def shapes(boxes, pill):
    """Скруглённые плашки сглаженно через cairo, возвращает RGBA-слой."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)

    def rr(x, y, w, h, r):
        c.new_sub_path()
        c.arc(x + w - r, y + r, r, -1.5708, 0); c.arc(x + w - r, y + h - r, r, 0, 1.5708)
        c.arc(x + r, y + h - r, r, 1.5708, 3.1416); c.arc(x + r, y + r, r, 3.1416, 4.7124); c.close_path()
    for (x, y, w, h) in boxes:
        rr(x, y, w, h, 22); c.set_source_rgba(18 / 255, 36 / 255, 31 / 255, .88); c.fill_preserve()
        c.set_source_rgba(214 / 255, 238 / 255, 245 / 255, .16); c.set_line_width(1.5); c.stroke()
    x, y, w, h = pill
    rr(x, y, w, h, h / 2); c.set_source_rgb(*[v / 255 for v in RED]); c.fill()
    return Image.frombuffer('RGBA', (W, H), bytes(s.get_data()), 'raw', 'BGRA', 0, 1)


def wrap(draw, text, f, maxw):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if draw.textlength(t, font=f) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def fit_title(draw, text, maxw, sizes=(88, 78, 70, 62, 56, 50, 44)):
    for sz in sizes:
        f = F_TITLE(sz)
        ls = wrap(draw, text, f, maxw)
        if len(ls) <= 2 and all(draw.textlength(l, font=f) <= maxw for l in ls):
            return f, ls, sz
    f = F_TITLE(sizes[-1])
    ls = wrap(draw, text, f, maxw)[:2]
    while draw.textlength(ls[-1] + '…', font=f) > maxw:
        ls[-1] = ls[-1][:-1]
    ls[-1] += '…'
    return f, ls, sizes[-1]


def card(eyebrow, title, sub, stats, spr, out):
    img = BASE.copy()
    d0 = ImageDraw.Draw(img)
    maxw = 700 if spr is not None else 900
    # блоки статистики
    sw = []
    fl, fv = F_TEXT(22), F_TITLE(40)
    for lab, val in stats:
        sw.append(max(d0.textlength(lab, font=fl), d0.textlength(val, font=fv)) + 52)
    sx, sy, sh = 70, 392, 104
    boxes, x = [], sx
    for wdt in sw:
        boxes.append((x, sy, wdt, sh)); x += wdt + 16
    pill_txt = 'arena2d-fans.ru'
    pf = F_TEXT(28)
    pw = d0.textlength(pill_txt, font=pf) + 56
    pill = (70, 538, pw, 56)
    img.alpha_composite(shapes(boxes, pill))
    if spr is not None:
        k = min(330 / spr.height, 380 / spr.width)
        sp = spr.resize((round(spr.width * k), round(spr.height * k)), Image.LANCZOS)
        img.alpha_composite(sp, (W - 90 - sp.width, (H - sp.height) // 2 + 10))
    d = ImageDraw.Draw(img)
    d.text((72, 62), eyebrow.upper(), font=F_PIX(22), fill=RED2)
    f, ls, sz = fit_title(d, title, maxw)
    y = 118
    for l in ls:
        d.text((68, y), l, font=f, fill=INK); y += int(sz * 1.12)
    if sub:
        sf = F_TEXT(28)
        sl = wrap(d, sub, sf, maxw)[:2 if len(ls) == 1 else 1]
        y += 22
        for l in sl:
            if d.textlength(l, font=sf) > maxw:
                while d.textlength(l + '…', font=sf) > maxw:
                    l = l[:-1]
                l += '…'
            d.text((70, y), l, font=sf, fill=MUTED); y += 38
    for (bx, by, bw, bh), (lab, val) in zip(boxes, stats):
        d.text((bx + 26, by + 16), lab, font=fl, fill=MUTED)
        d.text((bx + 26, by + 44), val, font=fv, fill=INK)
    d.text((pill[0] + 28, pill[1] + 10), pill_txt, font=pf, fill=(255, 255, 255))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img.convert('RGB').save(out, 'JPEG', quality=84, progressive=True)


def num(n):
    return '{:,}'.format(n).replace(',', ' ')


def set_og(page_rel, url):
    p = os.path.join(ROOT, page_rel)
    s = open(p, encoding='utf-8').read()
    s2 = re.sub(r'(<meta property="og:image" content=")[^"]*(")', r'\g<1>' + url + r'\2', s, count=1)
    if s2 != s:
        open(p, 'w', encoding='utf-8').write(s2)


def run(only=None):
    n = 0
    # монстры
    for m in D['m']:
        name, sl, lvl, agr, hp, exp, locs = m[0], m[1], m[2], m[3], m[4], m[5], m[6]
        sub = ('Агрессивный' if agr else 'Мирный') + ' монстр' + (' · ' + ', '.join(l[0] for l in locs[:2]) if locs else '')
        card('Бестиарий', name, sub, [('Уровень', str(lvl)), ('Здоровье', num(hp)), ('Опыт', num(exp))], None,
             os.path.join(ROOT, 'img/og/mobs/%s.jpg' % sl))
        set_og('mobs/%s/index.html' % sl, SITE + '/img/og/mobs/%s.jpg' % sl); n += 1
    # локации
    for l in D['l']:
        name, sl, typ = l[0], l[1], l[2]
        mobs = [m for m in D['m'] if any(x[1] == sl for x in m[6])]
        trees = sum(x[2] for r in D['r'] if r[1] == 'Дерево' for x in r[3] if x[1] == sl)
        ores = sum(x[2] for r in D['r'] if r[1] != 'Дерево' for x in r[3] if x[1] == sl)
        lv = (str(min(m[2] for m in mobs)) + (('–' + str(max(m[2] for m in mobs))) if max(m[2] for m in mobs) != min(m[2] for m in mobs) else '')) if mobs else '—'
        sub = ('Монстры: ' + ', '.join(m[0] for m in sorted(mobs, key=lambda m: m[2])[:3])) if mobs else 'Мирная локация без монстров'
        card(typ if typ == 'Локация' else 'Локация · ' + typ, name, sub, [('Уровни монстров', lv), ('Деревьев', num(trees)), ('Рудников', num(ores))], None,
             os.path.join(ROOT, 'img/og/locations/%s.jpg' % sl))
        set_og('locations/%s/index.html' % sl, SITE + '/img/og/locations/%s.jpg' % sl); n += 1
    # предметы
    for name, rows in IT.items.items():
        b = IT.best(rows)
        lo = min(r[0][2] for r in rows)
        cnt = len(rows)
        srt = IT.sort_rows(rows)
        sub = 'Падает с: ' + ', '.join(r[0][0] for r in srt[:3]) + (' и ещё %d' % (cnt - 3) if cnt > 3 else '')
        card(IT.cat(name)[2], IT.cap(name), sub, [('Лучший шанс', IT.pct(b[1][2]) if b else '—'), ('Монстров', str(cnt)), ('С уровня', str(lo))],
             None, os.path.join(ROOT, 'img/og/items/%s.jpg' % IT.ITEM_SLUG[name])); n += 1
    # предметы, которые делаются крафтом, и ресурсы для крафта
    for name, kind in IT.CRAFT.items():
        key = IT._n(name)
        if kind == 'made':
            r = IT.RECIPES[IT.BY_RESULT[key]]
            sub = 'Делается по рецепту: ' + ', '.join('%s × %s' % (a, b) for a, b in r['ingredients'][:3]) + ('…' if len(r['ingredients']) > 3 else '')
            st = [('Ремесло', r.get('skill') or '—'), ('Мастерство', str(r.get('level') if r.get('level') is not None else '—'))]
            eb = IT.cat(name)[2]
        elif kind == 'tool':
            tin = IT.TOOL_IN.get(key, [])
            sub = 'Инструмент для крафта: ' + ', '.join(re.sub(r'^рецепт:\s*', '', k, flags=re.I) for k in tin[:3]) + (' и др.' if len(tin) > 3 else '')
            st = [('Нужен в рецептах', str(len(tin)))]
            eb = 'Инструмент'
        else:
            uses = IT.USED_IN.get(key, [])
            sub = 'Нужен для крафта: ' + ', '.join(re.sub(r'^рецепт:\s*', '', k, flags=re.I) for k, _ in uses[:3]) + (' и др.' if len(uses) > 3 else '')
            st = [('Нужен в рецептах', str(len(uses)))]
            eb = 'Ресурс для крафта'
        card(eb, IT.cap(name), sub, st, None, os.path.join(ROOT, 'img/og/items/%s.jpg' % IT.ITEM_SLUG[name])); n += 1
    print('картинок:', n)


if __name__ == '__main__':
    run()
