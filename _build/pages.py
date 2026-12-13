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


SORT_JS = """<script>
(function () {
  var box = document.getElementById('rsort'); if (!box) return;
  var q = box.querySelector('[name=q]'), sk = box.querySelector('[name=skill]'), so = box.querySelector('[name=sort]'), cnt = document.getElementById('rcount');
  var secs = [].slice.call(document.querySelectorAll('.rsec'));
  var KEYS = { lvl: ['lvl', 1], name: ['name', 1], res: ['res', 1], drops: ['drops', -1], lvld: ['lvl', -1] };
  function val(tr, k) { var v = tr.dataset[k]; return k === 'lvl' || k === 'drops' ? +v : v; }
  function cmp(k, dir) { return function (a, b) { var x = val(a, k), y = val(b, k); var r = typeof x === 'number' ? x - y : x.localeCompare(y, 'ru'); return r * dir || a.dataset.name.localeCompare(b.dataset.name, 'ru'); }; }
  function norm(t) { return t.toLowerCase().replace(/ё/g, 'е'); }
  function go() {
    var k = KEYS[so.value] || KEYS.lvl, text = norm(q.value.trim()), s = sk.value, shown = 0;
    secs.forEach(function (sec) {
      var tb = sec.querySelector('tbody'), rows = [].slice.call(tb.rows), vis = 0;
      rows.sort(cmp(k[0], k[1])).forEach(function (tr) {
        var ok = (!s || tr.dataset.skill === s) && (!text || tr.dataset.text.indexOf(text) >= 0);
        tr.hidden = !ok; if (ok) vis++; tb.appendChild(tr);
      });
      sec.hidden = !vis; sec.querySelector('h2 small').textContent = vis; shown += vis;
      sec.querySelectorAll('th[data-k]').forEach(function (th) { th.setAttribute('aria-sort', th.dataset.k === so.value || (th.dataset.k === 'lvl' && so.value === 'lvld') ? (k[1] > 0 ? 'ascending' : 'descending') : 'none'); });
    });
    cnt.textContent = shown ? 'Показано: ' + shown : 'Ничего не нашлось — попробуйте другое название или ремесло';
    try { var u = new URL(location.href); ['q', 'skill', 'sort'].forEach(function (n) { var v = n === 'q' ? q.value.trim() : n === 'skill' ? s : so.value; if (v && !(n === 'sort' && v === 'lvl')) u.searchParams.set(n, v); else u.searchParams.delete(n); }); history.replaceState(null, '', u); } catch (e) {}
  }
  document.querySelectorAll('.rsec th[data-k]').forEach(function (th) {
    th.tabIndex = 0;
    function click() { var k = th.dataset.k; so.value = k === 'lvl' && so.value === 'lvl' ? 'lvld' : k; go(); }
    th.addEventListener('click', click); th.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); click(); } });
  });
  var P = new URLSearchParams(location.search);
  if (P.get('q')) q.value = P.get('q'); if (P.get('skill')) sk.value = P.get('skill'); if (P.get('sort')) so.value = P.get('sort');
  q.addEventListener('input', go); sk.addEventListener('change', go); so.addEventListener('change', go);
  box.hidden = false; go();
})();
</script>"""

SORT_CSS = ('<style>.rsec th[data-k]{cursor:pointer;user-select:none;white-space:nowrap}.rsec th[data-k]:hover{color:var(--ink)}'
            '.rsec th[data-k]::after{content:" ↕";opacity:.35}.rsec th[aria-sort=ascending]::after{content:" ↑";opacity:1;color:var(--red2)}'
            '.rsec th[aria-sort=descending]::after{content:" ↓";opacity:1;color:var(--red2)}#rcount{margin:-4px 0 18px}</style>')


def recipes_page(data):
    rec = {k: v for k, v in data.items() if not k.startswith('_')}
    total, filled = len(rec), sum(1 for r in rec.values() if known(r))
    skills = sorted({r.get('skill') for r in rec.values() if r.get('skill')})
    secs = []
    for gk, gt in GROUPS:
        ns = sorted([n for n in rec if group(n) == gk],
                    key=lambda n: (rec[n].get('level') if rec[n].get('level') is not None else 99, n.lower()))
        if not ns:
            continue
        rows = []
        for n in ns:
            r = rec[n]
            res, hit = result_of(n)
            resh = ("<a href='/items/%s/'>%s</a>" % (IT.ITEM_SLUG[hit], e(IT.cap(res)))) if hit else e(IT.cap(res))
            nlink = ("<a href='/items/%s/'>%s</a>" % (IT.ITEM_SLUG[n], e(IT.cap(n)))) if n in IT.ITEM_SLUG else e(IT.cap(n))
            cnt = len(IT.items.get(n, []))
            text = ' '.join([n, res, r.get('skill') or ''] + [x[0] for x in r.get('ingredients') or []]).lower().replace('ё', 'е')
            attrs = 'data-name="%s" data-res="%s" data-skill="%s" data-lvl="%s" data-drops="%d" data-text="%s"' % (
                e(re.sub(r'^рецепт:\s*', '', n, flags=re.I).lower()), e(res.lower()), e(r.get('skill') or ''),
                r.get('level') if r.get('level') is not None else 99, cnt, e(text))
            rows.append("<tr %s><td data-l='Рецепт'>%s</td><td data-l='Получается'>%s</td><td data-l='Ремесло'>%s</td><td data-l='Состав'>%s</td><td class='n' data-l='Падает с'>%s</td></tr>" % (
                attrs, nlink, resh, skill_html(r), ingr_html(r) + (extra_html(r) if known(r) else ''),
                ('%d %s' % (cnt, IT.plural(cnt, 'монстра', 'монстров', 'монстров'))) if cnt else '—'))
        secs.append("<section class='rsec' id='%s'><h2>%s <small class='muted'>%d</small></h2><div class='scroll'><table class='stack'><thead><tr>"
                    "<th data-k='name'>Рецепт</th><th data-k='res'>Получается</th><th data-k='lvl'>Ремесло</th><th>Состав</th><th class='n' data-k='drops'>Падает с</th>"
                    "</tr></thead><tbody>%s</tbody></table></div></section>" % (gk, gt, len(ns), ''.join(rows)))
    yrs = sorted({re.search(r'(\d{4})\s*$', r['source']).group(1) for r in rec.values() if r.get('source') and re.search(r'(\d{4})\s*$', r['source'])})
    yr = (yrs[0] if len(yrs) == 1 else '%s–%s' % (yrs[0], yrs[-1])) if yrs else ''
    src_note = ('<p class="muted">Источник составов: архив базы знаний kb.arena.ru (%s). Если в нынешней Арене рецепт изменился, сообщите нам.</p>' % e(yr)) if yrs else ''
    bar = ('<div class="tbar" id="rsort" hidden>'
           '<label class="fld grow"><span>Поиск</span><input type="search" name="q" placeholder="Рецепт, предмет или ингредиент" autocomplete="off"></label>'
           '<label class="fld"><span>Ремесло</span><select name="skill"><option value="">Все ремёсла</option>%s</select></label>'
           '<label class="fld"><span>Сортировка</span><select name="sort">'
           '<option value="lvl">Мастерство: сначала простые</option><option value="lvld">Мастерство: сначала сложные</option>'
           '<option value="name">По названию рецепта</option><option value="res">По названию предмета</option>'
           '<option value="drops">С большего числа монстров</option></select></label></div>'
           '<p class="muted" id="rcount" aria-live="polite"></p>') % ''.join('<option>%s</option>' % e(x) for x in skills)
    if filled == total:
        lead = ('%d %s: что по ним получается, из чего и где делать и с каких монстров падает рецепт. '
                'Отфильтруйте по ремеслу, найдите нужный ингредиент или отсортируйте таблицы — заголовки столбцов тоже нажимаются.') % (
            total, IT.plural(total, 'рецепт', 'рецепта', 'рецептов'))
    else:
        lead = '%d %s выпадают с монстров. Состав известен для %d из %d.' % (total, IT.plural(total, 'рецепт', 'рецепта', 'рецептов'), filled, total)
    body = ('<header class="phead"><span class="eyebrow">Ремёсла</span><h1>Рецепты Арены</h1><p class="lead">%s</p></header>\n%s%s\n%s\n%s') % (
        e(lead), SORT_CSS, bar, ''.join(secs) + src_note, SORT_JS)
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
