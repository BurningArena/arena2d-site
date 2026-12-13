#!/usr/bin/env python3
"""Страница рецептов /recepty/ (из assets/recipes.json) и офлайн-страница /offline/.

Запуск из корня репозитория:  python3 _build/pages.py
Если в recipes.json появился рецепт, которого там ещё нет, он добавится пустым шаблоном.
"""
import json, os, re, sys
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, '_build'))
import items as IT  # noqa: E402

e = IT.e
RP = os.path.join(ROOT, 'assets/recipes.json')
HELP = ('Как заполнять: найдите рецепт и впишите skill — ремесло (например «Кузнец»), level — нужное мастерство (число), '
        'ingredients — список [«название», количество], например [["медная руда", 3], ["уголь", 1]]. '
        'tools — инструменты, например ["молот"]; station — где делать, например «наковальня (не дальше 3 шагов)»; '
        'note — короткое примечание; source — откуда данные. Пустые поля на сайте показываются как «пока неизвестно». '
        'forum — адрес темы на форуме, куда игроки присылают рецепты.')


def recipes_data():
    names = sorted((n for n in IT.items if IT.cat(n)[0] == 'recipe'), key=lambda n: n.lower())
    data = json.load(open(RP, encoding='utf-8'), object_pairs_hook=OrderedDict) if os.path.exists(RP) else OrderedDict()
    data['_как_заполнять'] = HELP
    data.setdefault('_forum', '')
    changed = False
    for n in names:
        if n not in data:
            data[n] = OrderedDict([('skill', ''), ('level', None), ('ingredients', []), ('tools', []), ('station', ''), ('note', ''), ('source', '')]); changed = True
    out = OrderedDict([('_как_заполнять', HELP), ('_forum', data['_forum'])])
    for k in sorted((k for k in data if not k.startswith('_')), key=lambda k: k.lower()):
        out[k] = data[k]
    txt = json.dumps(out, ensure_ascii=False, indent=2)
    txt = re.sub(r'\[\s+"([^"]*)",\s+(\d+)\s+\]', r'["\1", \2]', txt)  # пара [название, кол-во] в одну строку
    if not os.path.exists(RP) or open(RP, encoding='utf-8').read() != txt + '\n':
        open(RP, 'w', encoding='utf-8').write(txt + '\n')
    return out


def result_of(n):
    """Что получается по рецепту: (название, ссылка на предмет или None)."""
    t = re.sub(r'^рецепт:\s*', '', n, flags=re.I)
    hit = IT.LOW.get(t.lower().replace('ё', 'е'))
    if t.lower().startswith('починки'):
        t = 'починка ' + t[8:]
    return t, hit


def group(n):
    t = result_of(n)[0].lower()
    if t.startswith('починка'):
        return 'repair'
    if re.search(r'меч|щит|громовержец|потрошитель', t):
        return 'weapon'
    return 'armor'


GROUPS = [('weapon', 'Оружие и щиты'), ('armor', 'Броня и одежда'), ('repair', 'Починка снаряжения')]


def known(r):
    return bool(r.get('ingredients'))


def ingr_html(r):
    if not known(r):
        return '<span class="muted">пока неизвестно</span>'
    out = []
    for name, cnt in r['ingredients']:
        nm = "<a href='/items/%s/'>%s</a>" % (IT.ITEM_SLUG[name], e(name)) if name in IT.ITEM_SLUG else e(name)
        out.append('%s × %s' % (nm, e(cnt)))
    return ', '.join(out)


def extra_html(r):
    bits = []
    if r.get('tools'):
        bits.append('инструмент: ' + ', '.join(e(t) for t in r['tools']))
    if r.get('station'):
        bits.append('у объекта ' + e(r['station']))
    out = ('<br><small class="muted">%s</small>' % '; '.join(bits)) if bits else ''
    if r.get('note'):
        out += '<br><small class="muted">%s</small>' % e(r['note'])
    return out


def skill_html(r):
    s = r.get('skill') or ''
    lv = r.get('level')
    if not s and lv in (None, ''):
        return '<span class="muted">—</span>'
    return '<span style="white-space:nowrap">%s</span>' % (e(s) + ('&nbsp;·&nbsp;%s' % e(lv) if lv not in (None, '') else ''))


def recipes_page(data):
    rec = {k: v for k, v in data.items() if not k.startswith('_')}
    forum = data.get('_forum') or ''
    total, filled = len(rec), sum(1 for r in rec.values() if known(r))
    secs = []
    for gk, gt in GROUPS:
        ns = sorted([n for n in rec if group(n) == gk], key=lambda n: (min(x[0][2] for x in IT.items[n]) if n in IT.items else 99, n.lower()))
        if not ns:
            continue
        rows = []
        for n in ns:
            res, hit = result_of(n)
            resh = ("<a href='/items/%s/'>%s</a>" % (IT.ITEM_SLUG[hit], e(IT.cap(res)))) if hit else e(IT.cap(res))
            nlink = ("<a href='/items/%s/'>%s</a>" % (IT.ITEM_SLUG[n], e(IT.cap(n)))) if n in IT.ITEM_SLUG else e(IT.cap(n))
            cnt = len(IT.items.get(n, []))
            rows.append("<tr><td data-l='Рецепт'>%s</td><td data-l='Получается'>%s</td><td data-l='Ремесло'>%s</td><td data-l='Состав'>%s</td><td class='n' data-l='Падает с'>%s</td></tr>" % (
                nlink, resh, skill_html(rec[n]), ingr_html(rec[n]) + (extra_html(rec[n]) if known(rec[n]) else ''), ('%d %s' % (cnt, IT.plural(cnt, 'монстра', 'монстров', 'монстров'))) if cnt else '—'))
        secs.append("<section id='%s'><h2>%s <small class='muted'>%d</small></h2><div class='scroll'><table class='stack'><thead><tr><th>Рецепт</th><th>Получается</th><th>Ремесло</th><th>Состав</th><th class='n'>Падает с</th></tr></thead><tbody>%s</tbody></table></div></section>" % (
            gk, gt, len(ns), ''.join(rows)))
    yrs = sorted({re.search(r'(\d{4})\s*$', r['source']).group(1) for r in rec.values() if r.get('source') and re.search(r'(\d{4})\s*$', r['source'])})
    yr = (yrs[0] if len(yrs) == 1 else '%s–%s' % (yrs[0], yrs[-1])) if yrs else ''
    src_note = ('<p class="muted">Источник составов: архив базы знаний kb.arena.ru (%s). Если в нынешней Арене рецепт изменился, сообщите нам.</p>' % e(yr)) if yrs else ''
    ask = ('<div class="ask"><h2>Знаете, из чего делается?</h2><p>Состав рецептов собираем вместе с игроками. Откройте рецепт в игре и пришлите: '
           'название, ремесло и мастерство, все ингредиенты с количеством. Лучше со скриншотом.</p><p>%s'
           '<button type="button" class="btn" data-report>Сообщить на сайте</button></p></div>') % (
        ('<a class="btn hot" href="%s">Написать на форуме</a> ' % e(forum)) if forum.startswith('https://forum.arena2d-fans.ru/') else '')
    body = ('<header class="phead"><span class="eyebrow">Ремёсла</span><h1>Рецепты Арены</h1>'
            '<p class="lead">%d %s выпадают с монстров. Здесь — что по ним получается и с кого они падают. '
            'Состав известен для %d из %d — помогите заполнить остальное.</p></header>\n%s\n%s') % (
        total, IT.plural(total, 'рецепт', 'рецепта', 'рецептов'), filled, total, ask, ''.join(secs) + src_note)
    return IT.page('/recepty/', 'Рецепты Arena Online 2D — что из чего делается и с кого падает',
                   'Все %d рецептов Arena Online 2D: оружие, броня и починка. Что получается, ремесло, состав и с каких монстров падает рецепт.' % total,
                   [('Главная', '/'), ('Инструменты', '/tools/'), ('Рецепты', '/recepty/')], body)


def offline_page():
    body = ('<header class="phead"><span class="eyebrow">Нет сети</span><h1>Вы сейчас офлайн</h1>'
            '<p class="lead">Эта страница ещё не сохранена на телефоне. Справочник работает и без интернета — откройте нужный раздел:</p></header>'
            '<div class="cards tcards">'
            "<a class='lcard' href='/mobs/'><b>Монстры</b><span>Все монстры с добычей и местами обитания.</span></a>"
            "<a class='lcard' href='/items/'><b>Предметы</b><span>С кого падает и с каким шансом.</span></a>"
            "<a class='lcard' href='/locations/'><b>Локации</b><span>Монстры, деревья и рудники.</span></a>"
            "<a class='lcard' href='/gde-dobyt/'><b>Где добыть?</b><span>Поиск по добыче и ресурсам.</span></a>"
            "<a class='lcard' href='/kogo-bit/'><b>Кого бить</b><span>Монстры для прокачки на твоём уровне.</span></a>"
            "<a class='lcard' href='/map/'><b>Карта мира</b><span>Деревья, рудники и монстры на карте.</span></a>"
            '</div>')
    s = IT.page('/offline/', 'Нет сети — фан-сайт Arena Online 2D', 'Офлайн-режим фан-сайта Arena Online 2D.',
                [('Главная', '/'), ('Нет сети', '/offline/')], body)
    return s.replace('<link rel="canonical"', '<meta name="robots" content="noindex">\n<link rel="canonical"', 1)


if __name__ == '__main__':
    data = recipes_data()
    IT.write('/recepty/', recipes_page(data))
    IT.write('/offline/', offline_page())
    IT.sitemap(['/recepty/'])
    rec = [k for k in data if not k.startswith('_')]
    print('рецептов:', len(rec), '; с составом:', sum(1 for k in rec if known(data[k])))
