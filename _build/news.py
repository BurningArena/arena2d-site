#!/usr/bin/env python3
"""Страницы новостей из news.json: /news/, /news/<дата>-<заголовок>/ и RSS /news/rss.xml.

Запуск из корня репозитория:  python3 _build/news.py
Адрес новости = дата + первые 6 слов заголовка латиницей. Так же его считает главная (index.html).
Если рядом есть шрифты (_build/fonts), заодно рисуется картинка-превью для соцсетей.
"""
import datetime, email.utils, html, json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, '_build'))
import items as IT  # noqa: E402

SITE = IT.SITE
e = IT.e
NEWS = json.load(open(os.path.join(ROOT, 'news.json'), encoding='utf-8'))
NEWS.sort(key=lambda n: n['date'], reverse=True)  # стабильная сортировка: порядок в файле внутри дня сохраняется
MONTHS = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря']

try:
    import og as OG  # noqa: E402
except Exception as ex:  # нет шрифтов или библиотек — живём без картинок
    OG = None
    print('превью новостей пропущены:', ex)


def nslug(n):
    return n['date'] + '-' + '-'.join(IT.slug(n['title']).split('-')[:6])


def rudate(d):
    y, m, dd = map(int, d.split('-'))
    return '%d %s %d' % (dd, MONTHS[m - 1], y)


def forum_link(n):
    u = n.get('forum') or ''
    return u if u.startswith('https://forum.arena2d-fans.ru/') else ''


def post_card(n):
    p = '/news/%s/' % nslug(n)
    return ('<article class="post"><span class="k">%s</span><time datetime="%s">%s</time><h3><a href="%s">%s</a></h3>%s</article>' % (
        e(n.get('tag', '')), e(n['date']), rudate(n['date']), p, e(n['title']), ('<p>%s</p>' % e(n['text'])) if n.get('text') else ''))


RSS_LINK = '<link rel="alternate" type="application/rss+xml" title="Новости фан-сайта Arena Online 2D" href="/news/rss.xml">'


def with_rss(s):
    return s.replace('<link rel="stylesheet" href="/assets/site.css?v=3">', '<link rel="stylesheet" href="/assets/site.css?v=3">\n' + RSS_LINK, 1)


def news_page(i, n):
    p = '/news/%s/' % nslug(n)
    items = ''.join('<li>%s</li>' % e(x) for x in n.get('items') or [])
    fl = forum_link(n)
    others = [x for x in NEWS if x is not n][:4]
    body = ('<article class="mob newsp">\n<header class="phead"><span class="eyebrow">%s</span><h1>%s</h1>\n'
            '<p class="muted"><time datetime="%s">%s</time></p></header>\n%s%s%s\n</article>\n'
            '<section><h2>Другие новости</h2><div class="news">%s</div><p><a class="btn" href="/news/">Все новости</a></p></section>') % (
        e(n.get('tag', 'Новости')), e(n['title']), e(n['date']), rudate(n['date']),
        ('<p class="lead">%s</p>' % e(n['text'])) if n.get('text') else '',
        ('<ul class="nlist">%s</ul>' % items) if items else '',
        ('<p class="btns">%s%s</p>' % (('<a class="btn hot" href="%s">Открыть раздел</a> ' % e(n['link'])) if (n.get('link') or '').startswith('/') else '',
                                        ('<a class="btn%s" href="%s">Обсудить на форуме</a>' % ('' if n.get('link') else ' hot', e(fl))) if fl else '')) if fl or n.get('link') else '',
        ''.join(post_card(x) for x in others))
    desc = n.get('text') or n['title']
    if n.get('items'):
        desc = (desc.rstrip(':') + ': ' + '; '.join(n['items'][:4])).strip()
    desc = desc[:240]
    img = None
    if OG is not None:
        sub = n.get('text') or ''
        OG.card(n.get('tag') or 'Новости', n['title'], sub, [('Дата', rudate(n['date']))], None,
                os.path.join(ROOT, 'img/og/news/%s.jpg' % nslug(n)))
        img = SITE + '/img/og/news/%s.jpg' % nslug(n)
    return p, with_rss(IT.page(p, '%s — новости Arena Online 2D' % n['title'], desc,
                               [('Главная', '/'), ('Новости', '/news/'), (n['title'], p)], body, img))


def index_page():
    body = ('<header class="phead"><span class="eyebrow">Новости</span><h1>Новости Арены</h1>'
            '<p class="lead">Обновления игры, новости сайта и сообщества. Подпишитесь на <a href="/news/rss.xml">RSS</a>, чтобы не пропускать.</p></header>\n'
            '<div class="news">%s</div>') % ''.join(post_card(n) for n in NEWS)
    return with_rss(IT.page('/news/', 'Новости Arena Online 2D — обновления игры и сообщества',
                            'Все новости Arena Online 2D: обновления игры, изменения баланса, новости фан-сайта и форума игроков.',
                            [('Главная', '/'), ('Новости', '/news/')], body))


def rss():
    out = []
    for n in NEWS:
        p = SITE + '/news/%s/' % nslug(n)
        y, m, d = map(int, n['date'].split('-'))
        dt = datetime.datetime(y, m, d, 12, 0, tzinfo=datetime.timezone(datetime.timedelta(hours=5)))
        desc = html.escape(n.get('text') or '')
        if n.get('items'):
            desc += html.escape('<ul>' + ''.join('<li>%s</li>' % html.escape(x) for x in n['items']) + '</ul>')
        out.append('<item><title>%s</title><link>%s</link><guid isPermaLink="true">%s</guid><pubDate>%s</pubDate><category>%s</category><description>%s</description></item>' % (
            html.escape(n['title']), p, p, email.utils.format_datetime(dt), html.escape(n.get('tag', '')), desc))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
            '<title>Новости фан-сайта Arena Online 2D</title><link>%s/news/</link>'
            '<atom:link href="%s/news/rss.xml" rel="self" type="application/rss+xml"/>'
            '<description>Обновления игры Arena Online 2D, новости сайта и сообщества игроков</description><language>ru</language>\n%s\n</channel></rss>\n') % (SITE, SITE, '\n'.join(out))


if __name__ == '__main__':
    # убрать страницы удалённых новостей
    want = {nslug(n) for n in NEWS}
    nd = os.path.join(ROOT, 'news')
    if os.path.isdir(nd):
        for d in os.listdir(nd):
            if os.path.isdir(os.path.join(nd, d)) and d not in want:
                shutil.rmtree(os.path.join(nd, d))
    paths = ['/news/']
    IT.write('/news/', index_page())
    for i, n in enumerate(NEWS):
        p, s = news_page(i, n)
        IT.write(p, s)
        paths.append(p)
    open(os.path.join(nd, 'rss.xml'), 'w', encoding='utf-8').write(rss())
    IT.sitemap(paths)
    print('новостей:', len(NEWS))
