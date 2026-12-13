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
        nm = "<a href='/items/%s/'>%s%s</a>" % (IT.ITEM_SLUG[name], IT.ico(name, 'ico s'), e(name)) if name in IT.ITEM_SLUG else e(name)
        out.append('%s × %s' % (nm, e(cnt)))
    return ', '.join(out)


def extra_html(r):
    bits = []
    if r.get('tools'):
        bits.append('инструмент: ' + IT.tools_html(r['tools']))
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
    return '<span style="white-space:nowrap">%s</span>' % (IT.skill_link(s) + ('&nbsp;·&nbsp;%s' % e(lv) if lv not in (None, '') else ''))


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
            resh = ("<a href='/items/%s/'>%s%s</a>" % (IT.ITEM_SLUG[hit], IT.ico(hit, 'ico s'), e(IT.cap(res)))) if hit else e(IT.cap(res))
            nlink = ("<a href='/items/%s/'>%s%s</a>" % (IT.ITEM_SLUG[n], IT.ico(n, 'ico s'), e(IT.cap(n)))) if n in IT.ITEM_SLUG else e(IT.cap(n))
            cnt = len(IT.items.get(n, []))
            text = ' '.join([n, res, r.get('skill') or ''] + [x[0] for x in r.get('ingredients') or []]).lower().replace('ё', 'е')
            attrs = 'data-name="%s" data-res="%s" data-skill="%s" data-lvl="%s" data-drops="%d" data-text="%s"' % (
                e(re.sub(r'^рецепт:\s*', '', n, flags=re.I).lower()), e(res.lower()), e(r.get('skill') or ''),
                r.get('level') if r.get('level') is not None else 99, cnt, e(text))
            rows.append("<tr %s><td data-l='Рецепт'>%s</td><td data-l='Получается'>%s</td><td data-l='Ремесло'>%s</td><td data-l='Состав'>%s</td><td class='n' data-l='Падает с'>%s</td></tr>" % (
                attrs, nlink, resh + ("<br><a class='calc-l' href='/kalkulyator/?i=%s'>посчитать сырьё</a>" % __import__('urllib.parse').parse.quote(n) if known(r) else ''), skill_html(r), ingr_html(r) + (extra_html(r) if known(r) else ''),
                ('%d %s' % (cnt, IT.plural(cnt, 'монстра', 'монстров', 'монстров'))) if cnt else '—'))
        secs.append("<section class='rsec' id='%s'><h2>%s <small class='muted'>%d</small></h2><div class='scroll'><table class='stack'><thead><tr>"
                    "<th data-k='name'>Рецепт</th><th data-k='res'>Получается</th><th data-k='lvl'>Ремесло</th><th>Состав</th><th class='n' data-k='drops'>Падает с</th>"
                    "</tr></thead><tbody>%s</tbody></table></div></section>" % (gk, gt, len(ns), ''.join(rows)))
    yrs = sorted({re.search(r'(\d{4})\s*$', r['source']).group(1) for r in rec.values() if r.get('source') and re.search(r'(\d{4})\s*$', r['source'])})
    yr = (yrs[0] if len(yrs) == 1 else '%s–%s' % (yrs[0], yrs[-1])) if yrs else ''
    src_note = ''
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


SKILLS = [
    ('Боевые умения', [
        ('vit', 'VIT', 'Живучесть', 'Богатырь', 'Запас здоровья: чем выше, тем дольше держишься в бою.', 'Растёт, пока здоровье восстанавливается — то есть чем чаще воин ранен.', ''),
        ('str', 'STR', 'Сила', 'Силач', 'Сила удара и физической работы: шахтёр и лесоруб с силой добывают быстрее.', 'Растёт от любой физической работы и убийства противников.', ''),
        ('dex', 'DEX', 'Ловкость', 'Ассасин', 'Шанс критического удара (в два раза сильнее обычного) и уворота.', 'Только в бою — при критах и увороте.', ''),
        ('atk', 'ATK', 'Атака', 'Мечник', 'Точность: как часто удар попадает в цель.', 'Только в бою — при точных ударах.', ''),
        ('def', 'DEF', 'Защита', 'Латник', 'Как часто удаётся заблокировать удар противника.', 'Только в бою — при блоках.', ''),
    ]),
    ('Добыча и ремёсла', [
        ('lumb', 'LUMB', 'Рубка леса', 'Лесоруб', 'Какие деревья можно рубить. Инструмент — топор (простой бесплатно на лесопилке).', 'Растёт, когда рубишь деревья.', 'Кедр — с нуля, сосна — с 6, любое дерево, включая старый ясень, — с 23.'),
        ('min', 'MIN', 'Горные работы', 'Шахтёр', 'Из каких рудников можно добывать руду. Инструмент — кирка (простая бесплатно в кузнице).', 'Растёт, когда добываешь руду.', 'Медь — с нуля, любой рудник, включая большой титановый, — с 23.'),
        ('refin', 'REFIN', 'Плавка руды', 'Металлург', 'Какую руду можно переплавлять в слитки. Инструмент — тигель (продаётся в Магазине кузнецов).', 'Растёт, когда выплавляешь слитки.', 'Медь — с нуля, любые слитки, включая титан, — с 20.'),
        ('bs', 'BS', 'Кузнечное дело (Ковка)', 'Кузнец', 'Какое оружие и броню можно ковать. Инструмент — молот.', 'Растёт с каждой сделанной вещью.', 'Стандартный меч — с нуля, широкий меч — с 1, всё кузнечное — с 21, починка титанового оружия — с 23.'),
        ('carp', 'CARP', 'Плотник', 'Плотник', 'Какие доски и щиты можно делать. Инструменты — пила и рубанок (Столярный магазин).', 'Растёт с каждой доской и щитом.', 'Доски из кедра и малый щит — с нуля, любые щиты — с 5, любые доски — с 18.'),
        ('tan', 'TAN', 'Кожевник', 'Кожевник', 'Какую кожу можно выделывать из шкур. Инструмент — скребок (Кожевенный магазин), нужно ещё дубильное вещество.', 'Растёт с каждой выделанной кожей.', 'Крысиная кожа — с нуля, волчья — с 5, любая, включая гоблинскую, — с 13.'),
        ('tai', 'TAI', 'Портной', 'Портной', 'Какие вещи можно шить. Инструмент — игла (Кожевенный магазин).', 'Растёт с каждой сшитой вещью.', 'Вещи +1 — с нуля, +2 — с 3, всё портновское, включая вещи стража, — с 19.'),
    ]),
    ('Торговля', [
        ('disc', 'DISC', 'Скидка', 'Торговец', 'Насколько дешевле покупаешь в магазинах.', 'Растёт от покупок в магазинах.', 'Можно покупать дёшево и перепродавать игрокам.'),
        ('over', 'OVER', 'Наценка', 'Торговец', 'Насколько дороже продаёшь в магазины.', 'Растёт от продаж в магазины.', 'Выгодно сдавать в магазины то, что купил у игроков.'),
    ]),
]
SKILL_RECIPES = {'bs': 'Ковка', 'carp': 'Плотник', 'tai': 'Портной'}


def skills_page():
    secs = []
    for title, rows in SKILLS:
        tr = []
        has_note = any(r[6] for r in rows) or any(r[0] in SKILL_RECIPES for r in rows)
        for a, code, name, rank, what, grow, note in rows:
            extra = []
            if note:
                extra.append(e(note))
            if a in SKILL_RECIPES:
                extra.append("<a href='/recepty/?skill=%s'>Рецепты ремесла</a>" % e(SKILL_RECIPES[a]))
            tr.append("<tr id='%s'><td data-l='Умение'><b>%s</b><br><small class='muted'>%s%s</small></td><td data-l='Что даёт'>%s</td><td data-l='Как растёт'>%s</td>%s</tr>" % (
                a, e(name), code, (' · звание «%s»' % e(rank)) if rank else '', e(what), e(grow) or '<span class="muted">—</span>',
                ("<td data-l='Важно'>%s</td>" % ('<br>'.join(extra) or '<span class="muted">—</span>')) if has_note else ''))
        secs.append("<section><h2>%s</h2><div class='scroll'><table class='stack'><thead><tr><th>Умение</th><th>Что даёт</th><th>Как растёт</th>%s</tr></thead><tbody>%s</tbody></table></div></section>" % (
            e(title), '<th>Важно знать</th>' if has_note else '', ''.join(tr)))
    tower = ('<section id="bashnya"><h2>Система «Башня»: сколько умений можно прокачать</h2>'
             '<p>Развить всё до максимума нельзя. Уровни умений: 5 — новичок, 10 — любитель, 15 — профессионал, 20 — мастер, 25 — грандмастер, 30 — великий, 35 — именитый.</p>'
             '<ul class="nlist"><li>До 5 можно поднять все умения.</li><li>До 10 — не больше 6 умений на выбор.</li><li>До 15 — не больше 4 из них.</li>'
             '<li>До 20 — не больше 2.</li><li>Дальше, до 25, 30 и 35, — только одно.</li></ul>'
             '<p>Когда умение доходит до очередного порога, оно закрывается на замок. Открыть замок и выбрать, что качать дальше, помогает Тренер. '
             'Чтобы сменить специализацию, ненужное умение понижают свитками у Торговца свитками — до уровня не выше порога, иначе замок не снимется.</p>'
             '<p><b>Совет воину.</b> Опыт за убийства делится между открытыми боевыми умениями — силой, ловкостью, атакой и защитой. '
             'Если на время закрыть на замок те, которые не нужны высоко, опыт пойдёт в главные умения быстрее.</p></section>')
    body = ('<header class="phead"><span class="eyebrow">Персонаж</span><h1>Умения Арены</h1><p class="lead">Боевые, ремесленные и торговые умения: '
            'что каждое даёт, как его качать и какие пороги важны. Внизу — как устроена «Башня»: сколько умений можно развить до каждого уровня.</p></header>\n'
            '<div class="chips" style="margin-bottom:28px">%s<a href="#bashnya">Система «Башня»</a></div>%s%s'
            '') % (
        ''.join('<a href="#%s">%s</a>' % (rows[0][0], e(t)) for t, rows in SKILLS), ''.join(secs), tower)
    return IT.page('/umeniya/', 'Умения Arena Online 2D — боевые, ремёсла, торговля и система «Башня»',
                   'Все умения Arena Online 2D: что дают живучесть, сила, ловкость, ремёсла (ковка, плотник, портной, кожевник, плавка, добыча) и торговля. Как качать и система «Башня».',
                   [('Главная', '/'), ('Инструменты', '/tools/'), ('Умения', '/umeniya/')], body)


def offline_page():
    body = ('<header class="phead"><span class="eyebrow">Нет сети</span><h1>Вы сейчас офлайн</h1>'
            '<p class="lead">Эта страница ещё не сохранена на телефоне. Справочник работает и без интернета — откройте нужный раздел:</p></header>'
            '<div class="cards tcards">'
            "<a class='lcard' href='/mobs/'><b>Монстры</b><span>Все монстры с добычей и местами обитания.</span></a>"
            "<a class='lcard' href='/items/'><b>Предметы</b><span>С кого падает и с каким шансом.</span></a>"
            "<a class='lcard' href='/locations/'><b>Локации</b><span>Монстры, деревья и рудники.</span></a>"
            "<a class='lcard' href='/gde-dobyt/'><b>Где добыть?</b><span>Поиск по добыче и ресурсам.</span></a>"
            "<a class='lcard' href='/kalkulyator/'><b>Калькулятор крафта</b><span>Сколько сырья нужно на вещь.</span></a>"
            "<a class='lcard' href='/kogo-bit/'><b>Кого бить</b><span>Монстры для прокачки на твоём уровне.</span></a>"
            "<a class='lcard' href='/map/'><b>Карта мира</b><span>Деревья, рудники и монстры на карте.</span></a>"
            '</div>')
    s = IT.page('/offline/', 'Нет сети — фан-сайт Arena Online 2D', 'Офлайн-режим фан-сайта Arena Online 2D.',
                [('Главная', '/'), ('Нет сети', '/offline/')], body)
    return s.replace('<link rel="canonical"', '<meta name="robots" content="noindex">\n<link rel="canonical"', 1)


# ---------- калькулятор крафта ----------
def calc_data(data):
    def link(n):
        k = n.lower().replace('ё', 'е')
        nm = IT.LOW.get(k) or (n if n in IT.ITEM_SLUG else None)
        return '/items/%s/' % IT.ITEM_SLUG[nm] if nm and nm in IT.ITEM_SLUG else ''

    def icon(n):
        return IT.ICON_BY_N.get(n.lower().replace('ё', 'е')) or 0

    R = []
    for k, r in data.items():
        if k.startswith('_') or not known(r):
            continue
        t, hit = result_of(k)
        name = hit or t
        R.append({'n': name[0].upper() + name[1:] if group(k) == 'repair' else name, 'k': k, 'g': group(k),
                  'u': link(name) if group(k) != 'repair' else '', 'ru': link(k), 'sk': r.get('skill') or '', 'lv': r.get('level'),
                  'in': r['ingredients'], 'to': r.get('tools') or [], 'st': r.get('station') or '', 'no': r.get('note') or ''})
    R.sort(key=lambda x: (['weapon', 'armor', 'repair'].index(x['g']), x['n'].lower()))
    P = {}
    for tool, v in IT.RES.items():
        u = v.get('use') if isinstance(v, dict) else None
        if not u:
            continue
        P.setdefault(u['output'][0], []).append({'t': tool, 'in': u['input'], 'q': u['output'][1], 'sk': u['skill'], 'lv': u.get('level'),
                                                 'imp': tool.startswith('улучш'), 'tu': link(tool), 'st': u.get('station') or ''})
    for v in P.values():
        v.sort(key=lambda x: x['imp'])
    best = {}
    for m in IT.D['m']:
        for d in m[7]:
            if d[2] is None:
                continue
            best.setdefault(d[0], []).append([m[0], m[1], m[2], d[2]])
    names = set()
    for r in R:
        names.update(n for n, q in r['in'])
        names.update(r['to'])
        names.add(r['n'])
    for o, v in P.items():
        names.add(o)
        for x in v:
            names.add(x['t'])
            names.update(n for n, q in x['in'])
    S = {}
    for n in sorted(names):
        v = IT.RES.get(n) if isinstance(IT.RES.get(n), dict) else {}
        info = {'u': link(n), 'i': icon(n)}
        if v.get('places'):
            info['pl'] = v['places']
            info['pt'] = v.get('tools') or []
            info['ps'] = v.get('skill') or ''
        buy = [x for x in (v.get('shops') or []) if x[3]]
        if buy:
            info['b'] = [buy[0][0], buy[0][3]]
        if n in best:
            info['m'] = sorted(best[n], key=lambda x: -x[3])[:3]
        S[n] = info
    return {'R': R, 'P': P, 'S': S}


def calc_page(data):
    D = calc_data(data)
    js = json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    body = ('<header class="phead"><span class="eyebrow">Инструмент</span><h1>Калькулятор крафта</h1>'
            '<p class="lead">Выбери вещь и количество — покажем весь путь: какое сырьё добыть или купить, сколько переплавить, распилить и выделать, '
            'какие нужны инструменты и умения, и что получится в конце.</p></header>'
            '<div id="calc" class="calc"><noscript><p>Для калькулятора нужен JavaScript.</p></noscript></div>'
            '<script id="calc-data" type="application/json">%s</script>'
            '<script src="/assets/calc.js?v=2" defer></script>') % js
    return IT.page('/kalkulyator/', 'Калькулятор крафта Arena Online 2D — сколько руды, досок и кожи нужно',
                   'Калькулятор крафта Arena Online 2D: путь от руды, брёвен и шкур через слитки, доски и кожу до готовой вещи. Количество сырья, инструменты, умения и цены.',
                   [('Главная', '/'), ('Инструменты', '/tools/'), ('Калькулятор крафта', '/kalkulyator/')], body)


if __name__ == '__main__':
    data = recipes_data()
    IT.write('/recepty/', recipes_page(data))
    IT.write('/offline/', offline_page())
    IT.write('/umeniya/', skills_page())
    IT.write('/kalkulyator/', calc_page(data))
    IT.sitemap(['/recepty/', '/umeniya/', '/kalkulyator/'])
    rec = [k for k in data if not k.startswith('_')]
    print('рецептов:', len(rec), '; с составом:', sum(1 for k in rec if known(data[k])))
