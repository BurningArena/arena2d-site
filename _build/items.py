#!/usr/bin/env python3
"""Генератор страниц предметов /items/ из assets/db.json.

Запуск из корня репозитория:  python3 _build/items.py
Создаёт /items/<slug>/index.html и каталог /items/index.html,
проставляет ссылки на предметы в таблицах добычи монстров и на странице редкой добычи,
добавляет пункт «Предметы» в меню и адреса в sitemap.xml.
Папка _build не публикуется на GitHub Pages.
"""
import html, json, os, re, datetime
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://arena2d-fans.ru'
D = json.load(open(os.path.join(ROOT, 'assets/db.json'), encoding='utf-8'))

TR = dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',
              ['a', 'b', 'v', 'g', 'd', 'e', 'e', 'zh', 'z', 'i', 'y', 'k', 'l', 'm', 'n', 'o', 'p', 'r', 's', 't', 'u', 'f', 'h', 'ts', 'ch', 'sh', 'sch', '', 'y', '', 'e', 'yu', 'ya']))


def slug(s):
    s = ''.join(TR.get(c, c) for c in s.lower())
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def e(s):
    return html.escape(str(s), quote=True)


def cap(s):
    return s[:1].upper() + s[1:]


def plural(n, one, few, many):
    n = abs(n)
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def pct(v):
    if v is None:
        return 'для задания'
    s = ('%g' % v).replace('.', ',')
    return s + '%'


def num(n):
    return '{:,}'.format(n).replace(',', ' ')


def one_in(v):
    if not v:
        return ''
    k = round(100 / v)
    return '1 из ' + num(k) if k > 1 else ''


CATS = [
    ('recipe', 'Рецепты', 'Рецепт', lambda n: n.lower().startswith('рецепт')),
    ('tool', 'Инструменты', 'Инструмент', lambda n: re.search(r'(^|\s)(пила|кирка|тигель|скребок|топор)', n.lower())),
    ('elixir', 'Эликсиры', 'Эликсир', lambda n: n.lower().startswith('эликсир')),
    ('gear', 'Оружие и снаряжение', 'Снаряжение', lambda n: re.search(r'меч|щит|шлем|штаны|сапоги|ботинки|боты|накидка|плащ|броня|доспех|куртка|жакет|панцирь|потрошитель|громовержец', n.lower())),
    ('res', 'Ресурсы и трофеи', 'Ресурс', lambda n: re.search(r'руда|шкура|кост|коготь|клык|хвост|мясо|уголь|слиток|доска|кожа|ниток', n.lower())),
    ('misc', 'Прочее', 'Предмет', lambda n: True),
]


def cat(n):
    for c in CATS:
        if c[3](n):
            return c
    return CATS[-1]


# ---------- сбор данных ----------
items = {}
for m in D['m']:
    for it in m[7]:
        items.setdefault(it[0], []).append((m, it))
ITEM_SLUG = {n: slug(n) for n in items}
_RP = os.path.join(ROOT, 'assets/recipes.json')
RECIPES = json.load(open(_RP, encoding='utf-8')) if os.path.exists(_RP) else {}
_ID = os.path.join(ROOT, 'assets/item_ids.json')
ICON_IDS = json.load(open(_ID, encoding='utf-8')) if os.path.exists(_ID) else {}
ICON_BY_N = {k.lower().replace('ё', 'е'): v for k, v in ICON_IDS.items()}


def ico(n, cls='ico'):
    i = ICON_BY_N.get(n.lower().replace('ё', 'е'))
    if i and os.path.exists(os.path.join(ROOT, 'img/icons/%d.png' % i)):
        return '<img class="%s" src="/img/icons/%d.png" width="36" height="36" alt="" loading="lazy">' % (cls, i)
    return ''


FORUM = 'https://forum.arena2d-fans.ru'
BUY_F, SELL_F, TRADE_CAT = 14, 15, 13


def _n(x):
    return x.lower().replace('ё', 'е').strip()


BY_RESULT, USED_IN = {}, {}
for _k, _r in RECIPES.items():
    if _k.startswith('_') or not _r.get('ingredients'):
        continue
    _res = re.sub(r'^рецепт:\s*', '', _k, flags=re.I)
    if not _res.lower().startswith('починки'):
        BY_RESULT[_n(_res)] = _k
    for _a, _q in _r['ingredients']:
        USED_IN.setdefault(_n(_a), []).append((_k, _q))
assert len(set(ITEM_SLUG.values())) == len(ITEM_SLUG), 'совпали адреса предметов'
LOW = {n.lower().replace('ё', 'е'): n for n in items}

# Предметы, которые не падают с монстров, но есть в рецептах: снаряжение, которое только крафтится,
# и ингредиенты (слитки, доски, кожа, нитки, платина). Для них тоже делаются страницы.
CRAFT = {}  # имя -> 'made' (делается по рецепту) или 'ingr' (ингредиент)
for _k, _r in RECIPES.items():
    if _k.startswith('_') or not _r.get('ingredients'):
        continue
    _res = re.sub(r'^рецепт:\s*', '', _k, flags=re.I)
    if not _res.lower().startswith('починки') and _n(_res) not in LOW:
        CRAFT.setdefault(_res, 'made')
    for _a, _q in _r['ingredients']:
        if _n(_a) not in LOW and _a not in CRAFT:
            CRAFT[_a] = 'ingr'
TOOL_IN = {}
for _k, _r in RECIPES.items():
    if _k.startswith('_') or not _r.get('ingredients'):
        continue
    for _t in _r.get('tools') or []:
        TOOL_IN.setdefault(_n(_t), []).append(_k)
        if _n(_t) not in LOW and _t not in CRAFT:
            CRAFT[_t] = 'tool'
_RS = os.path.join(ROOT, 'assets/resources.json')
RES = {_n(k): v for k, v in json.load(open(_RS, encoding='utf-8')).items() if not k.startswith('_')} if os.path.exists(_RS) else {}
for _k in RES:
    if _k not in LOW and not any(_n(c) == _k for c in CRAFT):
        _orig = next((k for k in json.load(open(_RS, encoding='utf-8')) if _n(k) == _k), _k)
        CRAFT[_orig] = 'tool' if re.search(r'топор|кирка', _orig) else 'res'
GOES_INTO, TOOL_FOR = {}, {}
for _k, _v in json.load(open(_RS, encoding='utf-8')).items() if os.path.exists(_RS) else []:
    if _k.startswith('_'):
        continue
    for _f in _v.get('from') or []:
        GOES_INTO.setdefault(_n(_f), []).append(_k)
    for _t in _v.get('tools') or []:
        TOOL_FOR.setdefault(_n(_t), []).append(_k)
SKILL_ANCHOR = {'Ковка': 'bs', 'Кузнечное дело': 'bs', 'Плотник': 'carp', 'Портной': 'tai', 'Кожевник': 'tan',
                'Плавка руды': 'refin', 'Горные работы': 'min', 'Рубка леса': 'lumb'}
for _c in CRAFT:
    ITEM_SLUG[_c] = slug(_c)
    LOW[_n(_c)] = _c
assert len(set(ITEM_SLUG.values())) == len(ITEM_SLUG), 'совпали адреса предметов'



def sort_rows(rows):
    return sorted(rows, key=lambda x: (-(x[1][2] or 0), x[0][2]))


def best(rows):
    r = [x for x in rows if x[1][2] is not None]
    return max(r, key=lambda x: (x[1][2], -x[0][2])) if r else None


def calc_btn(rk):
    import urllib.parse
    return "<p><a class='btn' href='/kalkulyator/?i=%s'>Посчитать сырьё в калькуляторе</a></p>" % urllib.parse.quote(rk)


def item_link(n, c=False, icon=False):
    return "<a href='/items/%s/'>%s%s</a>" % (ITEM_SLUG[n], ico(n, 'ico s') if icon else '', e(cap(n) if c else n))


# ---------- общий каркас ----------
def read(p):
    return open(os.path.join(ROOT, p), encoding='utf-8').read()


TPL = read('mobs/minotavr/index.html')
HEAD_END = TPL.index('</head>')
BODY_START = TPL.index('<main class="wrap">')
MAIN_END = TPL.index('</main>') + len('</main>')
HEADER = TPL[HEAD_END:BODY_START]
FOOTER = TPL[MAIN_END:]


def page(path, title, desc, crumbs, body, og_image=None):
    url = SITE + path
    img = og_image or SITE + '/og.jpg'
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList",
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(crumbs)]}
    head = ('<!DOCTYPE html>\n<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<title>%s</title>\n<meta name="description" content="%s">\n<link rel="canonical" href="%s">\n'
            '<meta property="og:type" content="website"><meta property="og:site_name" content="Arena Online 2D — фан-сайт игроков">\n'
            '<meta property="og:title" content="%s"><meta property="og:description" content="%s">\n'
            '<meta property="og:url" content="%s"><meta property="og:image" content="%s"><meta name="twitter:card" content="summary_large_image">\n'
            '<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="icon" href="/favicon.png" type="image/png"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="manifest" href="/manifest.webmanifest"><meta name="theme-color" content="#0d1a17">\n'
            '<link href="/assets/fonts.css" rel="stylesheet">\n<link rel="stylesheet" href="/assets/site.css?v=3">\n'
            '<script type="application/ld+json">%s</script>\n') % (e(title), e(desc), url, e(title), e(desc), url, img, json.dumps(ld, ensure_ascii=False))
    cr = ' <span>›</span> '.join(('<a href="%s">%s</a>' % (u, e(n))) if i < len(crumbs) - 1 else '<span aria-current="page">%s</span>' % e(n)
                                 for i, (n, u) in enumerate(crumbs))
    return head + HEADER + '<main class="wrap">\n<nav class="crumbs" aria-label="Навигация">' + cr + '</nav>\n' + body + '\n</main>' + FOOTER


def write(path, s):
    full = os.path.join(ROOT, path.strip('/'), 'index.html')
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, 'w', encoding='utf-8').write(s)


# ---------- страница предмета ----------
def item_page(n):
    rows = sort_rows(items[n])
    c = cat(n)
    b = best(rows)
    lo = min(rows, key=lambda x: x[0][2])
    cnt = len(rows)
    mobs_word = plural(cnt, 'монстра', 'монстров', 'монстров')
    title = '%s — где взять в Arena Online 2D: с кого падает, шанс' % cap(n)
    parts = ['%s (%s)' % (x[0][0], pct(x[1][2])) for x in rows[:4]]
    desc = '%s в Arena Online 2D: падает с %d %s — %s.' % (cap(n), cnt, mobs_word, ', '.join(parts))
    if cnt > 4:
        desc += ' И ещё %d.' % (cnt - 4)
    lead = 'Выпадает с %d %s.' % (cnt, mobs_word)
    chances = set(x[1][2] for x in rows if x[1][2] is not None)
    if b and cnt > 1 and len(chances) == 1:
        lead += ' Шанс у всех одинаковый — %s.' % pct(b[1][2])
    elif b:
        lead += ' Чаще всего — с монстра «%s» (%d ур.): %s.' % (b[0][0], b[0][2], pct(b[1][2]))
    if cnt > 1 and lo is not b:
        lead += ' Самый слабый из них — «%s», %d уровень.' % (lo[0][0], lo[0][2])
    if b and b[1][2] < 1:
        lead += ' Это редкий предмет: в среднем выпадает %s.' % one_in(b[1][2]).replace('1 из', 'один раз из')
    if not b:
        lead += ' Нужен для задания.'

    rar = one_in(b[1][2]) if b and b[1][2] < 100 else ('всегда' if b else '—')
    stats = ('<div class="stats"><div><span>Монстров</span><b>%d</b></div>'
             '<div><span>Лучший шанс</span><b>%s</b></div><div><span>В среднем</span><b>%s</b></div><div><span>Мин. уровень</span><b>%d</b></div></div>') % (
        cnt, pct(b[1][2]) if b else '—', rar, lo[0][2])

    tr = ''.join(
        "<tr><td data-l='Монстр'><a href='/mobs/%s/'>%s</a>%s</td><td class='n' data-l='Уровень'>%d</td><td class='n' data-l='HP'>%s</td>"
        "<td class='n' data-l='Шанс'><b>%s</b></td><td class='n' data-l='Кол-во'>%s</td><td data-l='Где'>%s</td></tr>" % (
            m[1], e(m[0]), ' <span class="agr">агр.</span>' if m[3] else '', m[2], num(m[4]), pct(it[2]), e(str(it[1]).replace('-', '–')),
            ', '.join("<a href='/locations/%s/'>%s</a>" % (l[1], e(l[0])) for l in m[6][:3]) + (' <span class="muted">и ещё %d</span>' % (len(m[6]) - 3) if len(m[6]) > 3 else '') if m[6] else '<span class="muted">неизвестно</span>')
        for m, it in rows)
    table = ("<section><h2>С кого падает</h2><div class='scroll'><table class='stack'><thead><tr><th>Монстр</th><th class='n'>Ур.</th><th class='n'>HP</th>"
             "<th class='n'>Шанс</th><th class='n'>Кол-во</th><th>Где искать</th></tr></thead><tbody>%s</tbody></table></div>"
             "<p><a class='btn' href='/map/#loot=%s'>Показать на карте</a></p></section>") % (tr, e(n))

    extra = ''
    key = n.lower().replace('ё', 'е')
    comp = ''
    if c[0] == 'recipe':
        r = RECIPES.get(n) or {}
        if r.get('ingredients'):
            ing = ', '.join(('%s × %s' % (item_link(a, icon=True), e(b))) if a in ITEM_SLUG else ('%s × %s' % (e(a), e(b))) for a, b in r['ingredients'])
            sk = (e(r.get('skill') or '') + (', мастерство %s' % e(r['level']) if r.get('level') not in (None, '') else '')).strip(' ·')
            res = re.sub(r'^рецепт:\s*', '', n, flags=re.I)
            how = []
            if sk:
                how.append('Ремесло: %s.' % sk.replace(e(r.get('skill') or ''), skill_link(r.get('skill') or ''), 1))
            if r.get('tools'):
                how.append('Инструмент: %s.' % tools_html(r['tools']))
            if r.get('station'):
                how.append('Где делать: %s.' % e(r['station']))
            comp = '<section><h2>Состав</h2><p>%s</p>%s%s%s</section>' % (
                ing, ('<p>%s</p>' % ' '.join(how)) if how else '', ('<p>%s</p>' % e(r['note'])) if r.get('note') else '',
                '')
        else:
            comp = '<section><h2>Состав</h2><p class="muted">Пока неизвестен. Знаете, из чего делается? <a href="/recepty/">Помогите заполнить</a>.</p></section>'
        target = LOW.get(re.sub(r'^рецепт:\s*', '', key))
        if target:
            extra += "<p>Сам предмет тоже выпадает с монстров: %s.</p>" % item_link(target)
    else:
        rec = LOW.get('рецепт: ' + key)
        if rec:
            extra += "<p>Есть и рецепт, чтобы сделать его самому: %s.</p>" % item_link(rec)
    craft = ''
    rk = BY_RESULT.get(key) if c[0] != 'recipe' else None
    if rk:
        r = RECIPES[rk]
        ing = ', '.join(('%s × %s' % (item_link(a, icon=True), e(b))) if a in ITEM_SLUG else ('%s × %s' % (e(a), e(b))) for a, b in r['ingredients'])
        how = []
        if r.get('skill'):
            how.append('ремесло %s%s' % (skill_link(r['skill']), (', мастерство %s' % e(r['level'])) if r.get('level') not in (None, '') else ''))
        if r.get('tools'):
            how.append('инструмент: ' + tools_html(r['tools']))
        if r.get('station'):
            how.append('у объекта ' + e(r['station']))
        rname = cap(re.sub(r'^рецепт:\s*', '', rk, flags=re.I))
        rlink = ("<a href='/items/%s/'>рецепт «%s»</a>" % (ITEM_SLUG[rk], e(rname))) if rk in ITEM_SLUG else '<a href="/recepty/?q=%s">рецепт «%s»</a>' % (e(rname), e(rname))
        craft = ('<section><h2>Как сделать самому</h2><p>Нужен %s. Из чего: %s.</p>%s%s</section>') % (
            rlink, ing, ('<p class="muted">%s.</p>' % cap('; '.join(how))) if how else '', calc_btn(rk))
        extra = extra.replace("<p>Есть и рецепт, чтобы сделать его самому: %s.</p>" % item_link(LOW.get('рецепт: ' + key) or rk), '') if LOW.get('рецепт: ' + key) else extra
    used = ''
    uses = sorted(USED_IN.get(key, []), key=lambda x: (RECIPES[x[0]].get('level') or 0, x[0].lower()))
    if uses:
        li = []
        for rk2, q in uses:
            r2 = RECIPES[rk2]
            nm = cap(re.sub(r'^рецепт:\s*', '', rk2, flags=re.I))
            nm = 'Починка ' + nm[8:] if nm.lower().startswith('починки ') else nm
            lk = "<a href='/items/%s/'>%s%s</a>" % (ITEM_SLUG[rk2], ico(rk2, 'ico s'), e(nm)) if rk2 in ITEM_SLUG else '<a href="/recepty/?q=%s">%s</a>' % (e(nm), e(nm))
            li.append('<li>%s — × %s <span class="muted">(%s%s)</span></li>' % (lk, e(q), e(r2.get('skill') or ''), (' %s' % e(r2['level'])) if r2.get('level') not in (None, '') else ''))
        used = '<section><h2>Нужен для крафта <small class="muted">%d</small></h2><ul class="uses">%s</ul></section>' % (len(uses), ''.join(li))
    q = quote(n)
    trade = ('<section class="trade"><h2>Объявления игроков</h2><p>Купить у игроков или продать им — в разделе «Торговля» на форуме.</p><p>'
             '<a class="btn" href="%s/search.php?keywords=%s&amp;fid%%5B%%5D=%d&amp;sc=1&amp;sr=topics&amp;sf=titleonly">Найти объявления</a> '
             '<a class="btn" href="%s/viewforum.php?f=%d">Куплю</a> <a class="btn" href="%s/viewforum.php?f=%d">Продам</a></p></section>') % (
        FORUM, q, TRADE_CAT, FORUM, BUY_F, FORUM, SELL_F)
    if extra.strip():
        extra = '<section><h2>Связанные предметы</h2>' + extra + '</section>'
    else:
        extra = ''

    same = [x for x in items if x != n and cat(x)[0] == c[0]]
    same.sort(key=lambda x: min(r[0][2] for r in items[x]))
    lvl = lo[0][2]
    same.sort(key=lambda x: abs(min(r[0][2] for r in items[x]) - lvl))
    chips = '<section><h2>Похожие предметы</h2><div class="chips">%s</div></section>' % ''.join(
        "<a href='/items/%s/'>%s%s</a>" % (ITEM_SLUG[x], ico(x, 'ico s'), e(x)) for x in same[:8]) if same else ''

    body = ('<article class="mob">\n<header class="phead"><span class="eyebrow">%s</span><h1>%s</h1>\n<p class="lead">%s</p></header>\n%s\n%s\n%s\n'
            '<p class="rep"><button type="button" class="lnk" data-report>Нашли ошибку или знаете больше? Сообщите нам</button></p>\n%s\n</article>') % (
        c[2], ico(n, 'ico big') + e(cap(n)), e(lead), stats, comp + craft + table + use_block(n) + res_blocks(n)[0] + chain_blocks(n) + used + res_blocks(n)[1] + trade, extra, chips)
    path = '/items/%s/' % ITEM_SLUG[n]
    return path, page(path, title, desc, [('Главная', '/'), ('Предметы', '/items/'), (cap(n), path)], body,
                      SITE + '/img/og/items/%s.jpg' % ITEM_SLUG[n] if os.path.exists(os.path.join(ROOT, 'img/og/items/%s.jpg' % ITEM_SLUG[n])) else None)


def loc_at(x, y):
    best_l = None
    for l in D['l']:
        if len(l) >= 7 and l[3] <= x <= l[5] and l[4] <= y <= l[6]:
            area = (l[5] - l[3]) * (l[6] - l[4])
            if best_l is None or area < best_l[0]:
                best_l = (area, l)
    return best_l[1] if best_l else None


def loc_near(x, y, limit=120):
    def dist(l):
        dx = max(l[3] - x, 0, x - l[5]); dy = max(l[4] - y, 0, y - l[6])
        return (dx * dx + dy * dy) ** .5
    ls = [l for l in D['l'] if len(l) >= 7]
    l = min(ls, key=dist) if ls else None
    return l if l and dist(l) <= limit else None


def tools_html(tools):
    return ', '.join(item_link(t) if t in ITEM_SLUG else e(t) for t in tools)


def res_blocks(n):
    r = RES.get(_n(n))
    if not r:
        return '', ''
    how = ''
    if r.get('how'):
        how = '<section><h2>%s</h2><p>%s</p>%s</section>' % (
            'Описание' if CRAFT.get(n) == 'tool' else 'Как получить', e(r['how']), ('<p class="muted">Свойства: %s.</p>' % e(r['bonus'])) if r.get('bonus') else '')
    shops = ''
    if r.get('shops'):
        rows = []
        for who, x, y, buy, sell in sorted(r['shops'], key=lambda z: (z[3] is None, z[0], z[1])):
            l = loc_at(x, y)
            if l:
                lh = "<a href='/locations/%s/'>%s</a>" % (l[1], e(l[0]))
            else:
                nl = loc_near(x, y)
                lh = ("рядом с <a href='/locations/%s/'>%s</a>" % (nl[1], e(nl[0]))) if nl else '<span class="muted">вне локаций</span>'
            rows.append("<tr><td data-l='Где'>%s</td><td data-l='Кто'>%s</td><td class='n' data-l='Купить'>%s</td><td class='n' data-l='Продать'>%s</td>"
                        "<td data-l='На карте'><a href='/map/#xy=%d,%d'>%d, %d</a></td></tr>" % (
                            lh, e(who), ('<b>%s</b>' % e(buy)) if buy else '<span class="muted">нельзя</span>',
                            e(sell) if sell else '<span class="muted">нельзя</span>', x, y, x, y))
        buys = sorted({z[3] for z in r['shops'] if z[3]}); sells = sorted({z[4] for z in r['shops'] if z[4]})
        summ = []
        if buys:
            summ.append('купить можно за %s' % ' / '.join(buys))
        else:
            summ.append('у торговцев не купить — только сделать самому или взять у игроков')
        if sells:
            summ.append('продать — за %s' % ' / '.join(sells))
        shops = ("<section><h2>Где купить или продать</h2><p>%s.</p><div class='scroll'><table class='stack'><thead><tr><th>Где</th><th>Кто</th>"
                 "<th class='n'>Купить</th><th class='n'>Продать</th><th>На карте</th></tr></thead><tbody>%s</tbody></table></div>%s</section>") % (
            cap('; '.join(summ)), ''.join(rows),
            '')
    return how, shops


def skill_link(sk):
    a = SKILL_ANCHOR.get(sk)
    return ("<a href='/umeniya/#%s'>%s</a>" % (a, e(sk))) if a else e(sk)


def names_html(ns, q=False):
    out = []
    for x in ns:
        if x in ITEM_SLUG or _n(x) in LOW:
            out.append(item_link(LOW.get(_n(x), x), icon=True))
        elif q:
            out.append("<a href='/gde-dobyt/?q=%s'>%s</a>" % (quote(x), e(x)))
        else:
            out.append(e(x))
    return ', '.join(out)


def use_block(n):
    u = (RES.get(_n(n)) or {}).get('use')
    if not u:
        return ''
    bits = []
    if u.get('input'):
        bits.append('Тратит: %s.' % ', '.join('%s × %s' % (names_html([a]), e(q)) for a, q in u['input']))
    if u.get('output'):
        bits.append('Даёт: %s × %s.' % (names_html([u['output'][0]]), e(u['output'][1])))
    req = []
    if u.get('skill'):
        req.append('умение %s' % skill_link(u['skill']))
    if u.get('level') not in (None, ''):
        req.append('с нуля' if u['level'] == 0 else 'не ниже %s' % e(u['level']))
    out = '<section><h2>Как пользоваться</h2><p>%s</p>' % ' '.join(bits)
    if req:
        out += '<p class="muted">Нужно: %s. Инструмент должен лежать в котомке; используется двойным щелчком.</p>' % ' '.join(req)
    if u.get('station'):
        out += '<p>Где: %s.</p>' % e(u['station'])
    if u.get('note'):
        out += '<p>%s</p>' % e(u['note'])
    return out + '</section>'


def chain_blocks(n):
    k = _n(n)
    r = RES.get(k) or {}
    out = []
    if r.get('from') or r.get('places'):
        src = ('Из чего: %s.' % names_html(r['from'])) if r.get('from') else ('Деревья и рудники: %s.' % names_html(r['places'], q=True))
        bits = []
        if r.get('tools'):
            bits.append('Инструмент: %s.' % names_html(r['tools']))
        if r.get('skill'):
            bits.append('Умение: %s.' % skill_link(r['skill']))
        out.append('<section><h2>%s</h2><p>%s</p>%s</section>' % ('Из чего делают' if r.get('from') else 'Где добывают', src, ('<p>%s</p>' % ' '.join(bits)) if bits else ''))
    if GOES_INTO.get(k):
        out.append('<section><h2>Идёт на</h2><p>%s.</p></section>' % cap(names_html(GOES_INTO[k])))
    if TOOL_FOR.get(k):
        out.append('<section><h2>Инструмент для</h2><p>%s.</p></section>' % cap(names_html(TOOL_FOR[k])))
    return ''.join(out)


# ---------- страница предмета, который не падает с монстров ----------
def craft_page(n):
    key = _n(n)
    rk = BY_RESULT.get(key)
    uses = sorted(USED_IN.get(key, []), key=lambda x: (RECIPES[x[0]].get('level') or 0, x[0].lower()))
    c = cat(n)
    blocks, stats = [], []
    if rk:
        r = RECIPES[rk]
        rname = cap(re.sub(r'^рецепт:\s*', '', rk, flags=re.I))
        drops = len(items.get(rk, []))
        lead = '%s не выпадает с монстров — его делают сами по рецепту. Нужно ремесло %s%s.' % (
            cap(n), r.get('skill') or '—', (', мастерство %s' % r['level']) if r.get('level') not in (None, '') else '')
        if drops:
            lead += ' Сам рецепт падает с %d %s.' % (drops, plural(drops, 'монстра', 'монстров', 'монстров'))
        stats = [('Ремесло', e(r.get('skill') or '—')), ('Мастерство', e(r.get('level') if r.get('level') is not None else '—')),
                 ('Ингредиентов', str(len(r['ingredients']))), ('Рецепт падает с', ('%d %s' % (drops, plural(drops, 'монстра', 'монстров', 'монстров'))) if drops else '—')]
        ing = ', '.join(('%s × %s' % (item_link(a, icon=True), e(b))) if a in ITEM_SLUG else ('%s × %s' % (e(a), e(b))) for a, b in r['ingredients'])
        how = []
        if r.get('tools'):
            how.append('инструмент: ' + tools_html(r['tools']))
        if r.get('station'):
            how.append('у объекта ' + e(r['station']))
        rlink = ("<a href='/items/%s/'>рецепт «%s»</a>" % (ITEM_SLUG[rk], e(rname))) if rk in ITEM_SLUG else 'рецепт «%s»' % e(rname)
        blocks.append('<section><h2>Как сделать</h2><p>Нужен %s. Из чего: %s.</p>%s%s</section>' % (
            rlink, ing, ('<p class="muted">%s.</p>' % cap('; '.join(how))) if how else '',
            calc_btn(rk)))
        if drops:
            blocks.append("<p><a class='btn' href='/items/%s/'>С кого падает рецепт</a></p>" % ITEM_SLUG[rk])
    elif CRAFT.get(n) == 'tool':
        tin = sorted(TOOL_IN.get(key, []), key=lambda k: (RECIPES[k].get('level') or 0, k.lower()))
        uses = [(k, 1) for k in tin]
        skills = sorted({RECIPES[k].get('skill') for k in tin if RECIPES[k].get('skill')})
        if tin:
            lead = '%s — инструмент для крафта: должен лежать в котомке, когда используете рецепт. Нужен в %d %s.' % (
                cap(n), len(tin), plural(len(tin), 'рецепте', 'рецептах', 'рецептах'))
        else:
            lead = re.split(r'(?<=\.)\s', (RES.get(key) or {}).get('how') or cap(n))[0]
        rr = RES.get(key) or {}
        buys = sorted({z[3] for z in rr.get('shops', []) if z[3]})
        if tin:
            stats = [('Нужен в рецептах', str(len(tin))), ('Ремесло', e(', '.join(skills) or '—')), ('Купить', e(' / '.join(buys)) if buys else '—')]
        else:
            tf = TOOL_FOR.get(key, [])
            stats = [('Инструмент для', '%d %s' % (len(tf), plural(len(tf), 'ресурса', 'ресурсов', 'ресурсов')) if tf else '—'), ('Умение', skill_link(rr.get('skill')) if rr.get('skill') else '—')]
    elif CRAFT.get(n) == 'res':
        rr = RES.get(key) or {}
        first = re.split(r'(?<=\.)\s', rr.get('how') or '')[0]
        into = GOES_INTO.get(key, [])
        lead = first or cap(n)
        sells = sorted({z[4] for z in rr.get('shops', []) if z[4]}); buys = sorted({z[3] for z in rr.get('shops', []) if z[3]})
        stats = [('Идёт на', '%d %s' % (len(into), plural(len(into), 'ресурс', 'ресурса', 'ресурсов')) if into else '—')]
        if rr.get('skill'):
            stats.append(('Умение', skill_link(rr['skill'])))
        if buys:
            stats.append(('Купить', e(' / '.join(buys))))
        if sells:
            stats.append(('Продать за', e(' / '.join(sells))))
    else:
        rr = RES.get(key) or {}
        first = re.split(r'(?<=\.)\s', rr.get('how') or '')[0]
        lead = (first + ' ' if first else '%s — ресурс для крафта, с монстров не выпадает. ' % cap(n)) + 'Нужен в %d %s.' % (len(uses), plural(len(uses), 'рецепте', 'рецептах', 'рецептах'))
        tot = sum(q for _, q in uses)
        skills = sorted({RECIPES[k].get('skill') for k, _ in uses if RECIPES[k].get('skill')})
        sells = sorted({z[4] for z in rr.get('shops', []) if z[4]})
        stats = [('Нужен в рецептах', str(len(uses))), ('Всего на все', '× %d' % tot), ('Ремёсла', e(', '.join(skills) or '—'))]
        if sells:
            stats.append(('Продать за', e(' / '.join(sells))))
    how_b, shop_b = res_blocks(n)
    ub = use_block(n)
    if ub:
        blocks.append(ub)
    if how_b:
        blocks.append(how_b)
    ch = chain_blocks(n)
    if ch:
        blocks.append(ch)
    if uses:
        li = []
        for rk2, q in uses:
            r2 = RECIPES[rk2]
            nm = cap(re.sub(r'^рецепт:\s*', '', rk2, flags=re.I))
            nm = 'Починка ' + nm[8:] if nm.lower().startswith('починки ') else nm
            lk = "<a href='/items/%s/'>%s%s</a>" % (ITEM_SLUG[rk2], ico(rk2, 'ico s'), e(nm)) if rk2 in ITEM_SLUG else e(nm)
            li.append('<li>%s%s <span class="muted">(%s%s)</span></li>' % (lk, '' if CRAFT.get(n) == 'tool' else ' — × %s' % e(q), e(r2.get('skill') or ''), (' %s' % e(r2['level'])) if r2.get('level') not in (None, '') else ''))
        blocks.append('<section><h2>%s <small class="muted">%d</small></h2><ul class="uses">%s</ul></section>' % (
            'Используется в рецептах' if CRAFT.get(n) == 'tool' else 'Нужен для крафта', len(uses), ''.join(li)))
    if shop_b:
        blocks.append(shop_b)
    blocks.append(('<section class="trade"><h2>Объявления игроков</h2><p>Купить у игроков или продать им — в разделе «Торговля» на форуме.</p><p>'
                   '<a class="btn" href="%s/search.php?keywords=%s&amp;fid%%5B%%5D=%d&amp;sc=1&amp;sr=topics&amp;sf=titleonly">Найти объявления</a> '
                   '<a class="btn" href="%s/viewforum.php?f=%d">Куплю</a> <a class="btn" href="%s/viewforum.php?f=%d">Продам</a></p></section>') % (
        FORUM, quote(n), TRADE_CAT, FORUM, BUY_F, FORUM, SELL_F))
    st = '<div class="stats">%s</div>' % ''.join('<div><span>%s</span><b>%s</b></div>' % (a, b) for a, b in stats)
    body = ('<article class="mob">\n<header class="phead"><span class="eyebrow">%s</span><h1>%s</h1>\n<p class="lead">%s</p></header>\n%s\n%s\n'
            '<p class="rep"><button type="button" class="lnk" data-report>Нашли ошибку или знаете больше? Сообщите нам</button></p>\n</article>') % (
        c[2] if rk else ('Инструмент' if CRAFT.get(n) == 'tool' else 'Сырьё' if CRAFT.get(n) == 'res' else 'Ресурс для крафта'), ico(n, 'ico big') + e(cap(n)), e(lead), st, '\n'.join(blocks))
    path = '/items/%s/' % ITEM_SLUG[n]
    if rk:
        title = '%s — как сделать в Arena Online 2D: рецепт и состав' % cap(n)
        desc = '%s в Arena Online 2D делается по рецепту: %s. Ремесло %s%s.' % (
            cap(n), ', '.join('%s × %s' % (a, b) for a, b in RECIPES[rk]['ingredients']), RECIPES[rk].get('skill') or '',
            (', мастерство %s' % RECIPES[rk]['level']) if RECIPES[rk].get('level') not in (None, '') else '')
    elif CRAFT.get(n) == 'tool':
        title = '%s — инструмент для крафта в Arena Online 2D: где купить, для каких рецептов' % cap(n)
        desc = '%s в Arena Online 2D нужен для %d рецептов. Где купить и за сколько продать.' % (cap(n), len(uses))
    else:
        title = '%s — как получить и для чего нужен в Arena Online 2D' % cap(n)
        desc = '%s в Arena Online 2D нужен в %d рецептах: %s.' % (cap(n), len(uses), ', '.join(cap(re.sub(r'^рецепт:\s*', '', k, flags=re.I)) for k, _ in uses[:5]))
    img = SITE + '/img/og/items/%s.jpg' % ITEM_SLUG[n] if os.path.exists(os.path.join(ROOT, 'img/og/items/%s.jpg' % ITEM_SLUG[n])) else None
    return path, page(path, title, desc[:240], [('Главная', '/'), ('Предметы', '/items/'), (cap(n), path)], body, img)


# ---------- каталог ----------
def catalog():
    groups = []
    for c in CATS:
        ns = [n for n in items if cat(n)[0] == c[0]]
        cr = sorted([n for n in CRAFT if cat(n)[0] == c[0]], key=lambda n: n.lower())
        if not ns and not cr:
            continue
        ns.sort(key=lambda n: (min(r[0][2] for r in items[n]), n.lower()))
        tr = ''.join("<tr><td data-l='Предмет'>%s</td><td class='n' data-l='Монстров'>%d</td><td class='n' data-l='Лучший шанс'>%s</td><td class='n' data-l='С уровня'>%d</td></tr>" % (
            item_link(n, True, icon=True), len(items[n]), pct(best(items[n])[1][2]) if best(items[n]) else '—', min(r[0][2] for r in items[n])) for n in ns)
        tr += ''.join("<tr><td data-l='Предмет'>%s</td><td class='n' data-l='Монстров'>—</td><td class='n' data-l='Лучший шанс'>%s</td><td class='n' data-l='С уровня'>—</td></tr>" % (
            item_link(n, True, icon=True), 'крафт' if CRAFT[n] == 'made' else 'ресурс') for n in cr)
        ns = ns + cr
        groups.append((c, len(ns), "<section id='%s'><h2>%s <small class='muted'>%d</small></h2><div class='scroll'><table class='stack'><thead><tr><th>Предмет</th><th class='n'>Монстров</th><th class='n'>Лучший шанс</th><th class='n'>С уровня</th></tr></thead><tbody>%s</tbody></table></div></section>" % (
            c[0], c[1], len(ns), tr)))
    chips = '<div class="chips" style="margin-bottom:28px">' + ''.join("<a href='#%s'>%s <i>%d</i></a>" % (c[0], c[1], k) for c, k, _ in groups) + '</div>'
    total = len(items) + len(CRAFT)
    body = ('<header class="phead"><span class="eyebrow">Справочник</span><h1>Все предметы Арены</h1><p class="lead">%d %s: рецепты, снаряжение, инструменты и ресурсы — и то, что выпадает с монстров, и то, что делается крафтом. '
            'Нажмите на предмет, чтобы узнать, с кого он падает или как его сделать. «С уровня» — уровень самого слабого монстра, с которого он выпадает.</p></header>\n%s\n%s') % (
        total, plural(total, 'предмет', 'предмета', 'предметов'), chips, ''.join(g[2] for g in groups))
    return page('/items/', 'Все предметы Arena Online 2D — рецепты, снаряжение, ресурсы и где их добыть',
                'Справочник предметов Arena Online 2D: %d предметов — рецепты, оружие, броня, инструменты и ресурсы. С каких монстров падают и с каким шансом.' % total,
                [('Главная', '/'), ('Предметы', '/items/')], body)


# ---------- ссылки на предметы в существующих страницах ----------
NAV_OLD = '<a href="/mobs/">Монстры</a><a href="/locations/">Локации</a>'
NAV_NEW = '<a href="/mobs/">Монстры</a><a href="/items/">Предметы</a><a href="/locations/">Локации</a>'
FOOT_OLD = '<a href="/mobs/">Монстры</a><a href="/locations/">Локации</a><a href="/map/">Карта</a><a href="/tools/">'
FOOT_NEW = '<a href="/mobs/">Монстры</a><a href="/items/">Предметы</a><a href="/locations/">Локации</a><a href="/map/">Карта</a><a href="/tools/">'


SLUG_NAME = {}


MOB_FAM = [(r'волк|волчон', 'wolf'), (r'медвед', 'bear'), (r'мыш|крыс', 'rat'), (r'голем', 'golem'), (r'гоблин', 'goblin'), (r'призрак|привидение', 'ghost'), (r'амазонк|защитниц', 'amazon'), (r'варвар', 'barbarian'), (r'эльф', 'elf')]
MOB_ICON = {}
for _m in D['m']:
    for _re, _f in MOB_FAM:
        if re.search(_re, _m[0], re.I):
            if _f and os.path.exists(os.path.join(ROOT, 'img/mobs/ico/%s.png' % _f)):
                MOB_ICON[_m[1]] = _f
            break


def mob_icons(s, rel):
    def a(mt):
        f = MOB_ICON.get(mt.group(2))
        if not f:
            return mt.group(0)
        return mt.group(0) + '<img class="ico s" src="/img/mobs/ico/%s.png" width="36" height="36" alt="" loading="lazy">' % f
    s = re.sub(r"<a href=(['\"])/mobs/([a-z0-9-]+)/\1>(?!<img)", a, s)

    def it(mt):
        nm = SLUG_NAME.get(mt.group(2))
        ic = ico(nm, 'ico s') if nm else ''
        return mt.group(0) + ic
    s = re.sub(r"<a href=(['\"])/items/([a-z0-9-]+)/\1>(?!<img)", it, s)
    if rel.startswith('mobs/') and rel.count('/') == 2:
        f = MOB_ICON.get(rel.split('/')[1])
        if f:
            s = re.sub(r'<h1>(?!<img)', '<h1><img class="ico big" src="/img/mobs/ico/%s.png" width="36" height="36" alt="">' % f, s, count=1)
    return s


def patch_all():
    SLUG_NAME.update({v: k for k, v in ITEM_SLUG.items()})
    changed = 0
    for dp, dn, fn in os.walk(ROOT):
        if '/.git' in dp or '/_build' in dp:
            continue
        for f in fn:
            if not f.endswith('.html'):
                continue
            p = os.path.join(dp, f)
            s = open(p, encoding='utf-8').read()
            o = s
            s = s.replace(NAV_OLD, NAV_NEW).replace(FOOT_OLD, FOOT_NEW)
            rel = os.path.relpath(p, ROOT)
            if rel.startswith('mobs/') and rel != 'mobs/index.html':
                def td(mt):
                    name = html.unescape(mt.group(1))
                    return "<tr><td><a href='/items/%s/'>%s</a></td>" % (ITEM_SLUG[name], mt.group(1)) if name in ITEM_SLUG else mt.group(0)
                s = re.sub(r"<tr><td>([^<]+)</td>", td, s)
            if rel.startswith('mobs/') and rel != 'mobs/index.html' and ICON_IDS:
                def add_ico(mt):
                    nm = SLUG_NAME.get(mt.group(1))
                    ic = ico(nm, 'ico s') if nm else ''
                    return mt.group(0) + ic if ic else mt.group(0)
                s = re.sub(r"<td><a href='/items/([a-z0-9-]+)/'>(?!<img)", add_ico, s)
            if rel == 'redkaya-dobycha/index.html':
                def rk(mt):
                    name = html.unescape(mt.group(2))
                    return "<a href='/items/%s/'>%s</a>" % (ITEM_SLUG[name], mt.group(2)) if name in ITEM_SLUG else mt.group(0)
                s = re.sub(r"<a href='/gde-dobyt/\?q=([^']*)'>([^<]+)</a>", rk, s)
            s = mob_icons(s, rel)
            if s != o:
                open(p, 'w', encoding='utf-8').write(s)
                changed += 1
    return changed


def sitemap(paths):
    p = os.path.join(ROOT, 'sitemap.xml')
    s = open(p, encoding='utf-8').read()
    today = datetime.date.today().isoformat()
    add = ''.join('  <url><loc>%s%s</loc><lastmod>%s</lastmod><priority>%s</priority></url>\n' % (SITE, u, today, '0.8' if u == '/items/' else '0.6') for u in paths if (SITE + u + '<') not in s)
    if add:
        s = s.replace('</urlset>', add + '</urlset>')
        open(p, 'w', encoding='utf-8').write(s)


if __name__ == '__main__':
    paths = ['/items/']
    write('/items/', catalog())
    for n in items:
        path, s = item_page(n)
        write(path, s)
        paths.append(path)
    for n in CRAFT:
        path, s = craft_page(n)
        write(path, s)
        paths.append(path)
    print('страниц предметов:', len(items), '+ крафтовых:', len(CRAFT), '; правок в старых страницах:', patch_all())
    sitemap(paths)
