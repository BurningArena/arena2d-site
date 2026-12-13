/* Инструменты фан-сайта: поиск по сайту, «Где добыть», «Кого бить», «Сравнение» */
(function () {
  'use strict';
  var DBP = null;
  var ICO = {};
  function db() { return DBP || (DBP = Promise.all([fetch('/assets/db.json?v=3').then(function (r) { return r.json(); }), fetch('/assets/item_ids.json?v=1').then(function (r) { return r.json(); }).catch(function () { return {}; })]).then(function (a) { ICO = a[1] || {}; return a[0]; })); }
  var MOBF = [[/волк|волчон/i, 'wolf'], [/медвед/i, 'bear'], [/мыш|крыс/i, 'rat'], [/голем/i, 'golem'], [/гоблин/i, 'goblin'], [/призрак|привидение/i, 'ghost'], [/амазонк|защитниц/i, 'amazon'], [/варвар/i, 'barbarian'], [/эльф/i, 'elf']];
  function mobIco(name) { for (var i = 0; i < MOBF.length; i++) if (MOBF[i][0].test(name)) return MOBF[i][1] ? '<img class="ico s" src="/img/mobs/ico/' + MOBF[i][1] + '.png" width="36" height="36" alt="" loading="lazy">' : ''; return ''; }
  function itemIco(n, big) { var id = ICO[n]; return id ? '<img class="ico' + (big ? ' big' : ' s') + '" src="/img/icons/' + id + '.png" width="36" height="36" alt="" loading="lazy">' : ''; }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function num(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ' '); }
  function norm(s) { return String(s).toLowerCase().replace(/ё/g, 'е').trim(); }
  function pct(v) { return v == null ? 'для задания' : (v + '').replace('.', ',') + '%'; }
  function gain(m) { return m[5] / Math.max(1, m[4]); }
  function g2(x) { return x.toFixed(2).replace('.', ','); }
  function goal(n, p) { try { ym(115014270, 'reachGoal', n, p || {}); } catch (_) {} }
  function mobLink(m) { return '<a href="/mobs/' + m[1] + '/">' + mobIco(m[0]) + esc(m[0]) + '</a>' + (m[3] ? ' <span class="agr">агр.</span>' : ''); }
  function locLinks(ll, k) { return ll.slice(0, k).map(function (l) { return '<a href="/locations/' + l[1] + '/">' + esc(l[0]) + '</a>'; }).join(', ') + (ll.length > k ? ' <span class="muted">и ещё ' + (ll.length - k) + '</span>' : ''); }
  function mapLoc(D, slug) { var l = D.l.filter(function (x) { return x[1] === slug; })[0]; return l ? '/map/#b=' + l.slice(3, 7).join(',') : '/map/'; }
  var TRL = { 'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'e', 'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch', 'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya' };
  function itemUrl(n) { return '/items/' + String(n).toLowerCase().split('').map(function (c) { return c in TRL ? TRL[c] : c; }).join('').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') + '/'; }
  function qs(k) { return new URLSearchParams(location.search).get(k) || ''; }
  function setQs(k, v) { var u = new URL(location.href); if (v) u.searchParams.set(k, v); else u.searchParams.delete(k); history.replaceState(null, '', u); }
  function score(name, q) { var n = norm(name); if (n === q) return 0; if (n.indexOf(q) === 0) return 1; if (n.indexOf(' ' + q) >= 0) return 2; if (n.indexOf(q) >= 0) return 3; return -1; }

  /* ---------- поиск по сайту ---------- */
  var TOOLS = [['Ремёсла', '/remesla/', 'ремесла ремёсла мастерство рубка лес руда рудник дерево'], ['Самая редкая добыча', '/redkaya-dobycha/', 'редкая добыча редкие предметы шанс'], ['Калькулятор крафта', '/kalkulyator/', 'калькулятор крафт сколько руды слитков досок кожи сырьё посчитать'], ['Где добыть?', '/gde-dobyt/', 'где добыть предмет добыча лут дроп ресурсы'], ['Кого бить на моём уровне', '/kogo-bit/', 'кого бить прокачка уровень опыт фарм'], ['Сравнение монстров', '/sravnenie/', 'сравнение сравнить монстров'], ['Карта ресурсов и монстров', '/map/', 'карта мира ресурсы монстры'], ['Все монстры', '/mobs/', 'бестиарий монстры мобы'], ['Все локации', '/locations/', 'локации города замки']];
  var ov;
  function openSearch() {
    if (!ov) {
      ov = document.createElement('div'); ov.className = 'sov'; ov.setAttribute('role', 'dialog'); ov.setAttribute('aria-modal', 'true'); ov.setAttribute('aria-label', 'Поиск по сайту');
      ov.innerHTML = '<div class="sbox"><div class="srow"><input type="search" placeholder="Монстр, локация или предмет" aria-label="Что искать" autocomplete="off"><button type="button" class="sx" aria-label="Закрыть">Esc</button></div><div class="sres" aria-live="polite"></div></div>';
      document.body.appendChild(ov);
      var inp = ov.querySelector('input'), res = ov.querySelector('.sres');
      ov.addEventListener('click', function (e) { if (e.target === ov || e.target.closest('.sx')) closeSearch(); });
      ov.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') closeSearch();
        if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { var a = [].slice.call(res.querySelectorAll('a')); if (!a.length) return; e.preventDefault(); var i = a.indexOf(document.activeElement); i = e.key === 'ArrowDown' ? Math.min(a.length - 1, i + 1) : i - 1; (i < 0 ? inp : a[i]).focus(); }
        if (e.key === 'Enter' && document.activeElement === inp) { var f = res.querySelector('a'); if (f) location.href = f.href; }
      });
      var tm; inp.addEventListener('input', function () { clearTimeout(tm); tm = setTimeout(function () { run(inp.value); }, 80); });
      function run(v) {
        var q = norm(v);
        if (q.length < 2) { res.innerHTML = '<p class="muted">Например: <i>волк</i>, <i>шкура медведя</i>, <i>Вилла Гохи</i>, <i>кедр</i></p>'; return; }
        db().then(function (D) {
          var out = [];
          D.m.forEach(function (m) { var s = score(m[0], q); if (s >= 0) out.push([s, 'Монстр', m[0], '/mobs/' + m[1] + '/', m[2] + ' ур. · ' + num(m[4]) + ' HP']); });
          D.l.forEach(function (l) { var s = score(l[0], q); if (s >= 0) out.push([s, l[2], l[0], '/locations/' + l[1] + '/', '']); });
          var items = {}; D.m.forEach(function (m) { m[7].forEach(function (it) { items[it[0]] = (items[it[0]] || 0) + 1; }); });
          Object.keys(items).forEach(function (n) { var s = score(n, q); if (s >= 0) out.push([s + .5, 'Предмет', n, itemUrl(n), 'падает с ' + items[n] + ' ' + (items[n] % 10 === 1 && items[n] % 100 !== 11 ? 'монстра' : 'монстров')]); });
          D.r.forEach(function (r) { var s = score(r[0], q); if (s >= 0) out.push([s + .5, r[1], r[0], '/gde-dobyt/?q=' + encodeURIComponent(r[0]), 'мастерство ' + r[2]]); });
          TOOLS.forEach(function (t) { if (norm(t[2]).indexOf(q) >= 0 || norm(t[0]).indexOf(q) >= 0) out.push([4, 'Раздел', t[0], t[1], '']); });
          out.sort(function (a, b) { return a[0] - b[0] || a[2].localeCompare(b[2], 'ru'); });
          res.innerHTML = out.length ? out.slice(0, 12).map(function (r) { return '<a href="' + r[3] + '"><i>' + esc(r[1]) + '</i><b>' + (r[1] === 'Монстр' ? mobIco(r[2]) : r[1] === 'Предмет' ? itemIco(r[2]) : '') + esc(r[2]) + '</b><span>' + esc(r[4]) + '</span></a>'; }).join('') + (out.length > 12 ? '<p class="muted">Ещё ' + (out.length - 12) + ' — уточни запрос</p>' : '')
            : '<p class="muted">Ничего не нашлось. Попробуй другое слово.</p>';
        });
      }
      run('');
    }
    ov.hidden = false; document.documentElement.style.overflow = 'hidden';
    var i = ov.querySelector('input'); i.focus(); i.select(); db(); goal('site_search');
  }
  function closeSearch() { if (ov) { ov.hidden = true; document.documentElement.style.overflow = ''; } }
  document.addEventListener('click', function (e) { if (e.target.closest('[data-search]')) { e.preventDefault(); openSearch(); } });
  document.addEventListener('keydown', function (e) { if (e.key === '/' && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) { e.preventDefault(); openSearch(); } });

  /* ---------- сообщить об ошибке ---------- */
  var REPORT = { mail: '', link: 'https://vk.me/join/NVCnqEC6NfPI6hRzASA8z0_OZMQvgGF81BE=' }; // куда отправлять: почта и/или ссылка (VK, Telegram)
  var rv;
  function openReport() {
    if (!rv) {
      rv = document.createElement('div'); rv.className = 'sov'; rv.setAttribute('role', 'dialog'); rv.setAttribute('aria-modal', 'true'); rv.setAttribute('aria-label', 'Сообщить об ошибке');
      rv.innerHTML = '<form class="sbox rbox"><h2>Нашли ошибку?</h2><p class="muted">Неверное здоровье, нет нужной добычи, монстр живёт в другом месте — напишите, и мы поправим. Сообщение уйдёт в наш чат ВКонтакте.</p>'
        + '<label class="fld"><span>Что не так или что добавить</span><textarea required rows="5" placeholder="Например: у Серого волка 230 HP, а не 217"></textarea></label>'
        + '<label class="fld"><span>Ваш ник в игре (необязательно)</span><input type="text" maxlength="40"></label>'
        + '<div class="rbtn"><button type="submit" class="btn hot">Отправить во ВКонтакте</button><button type="button" class="btn rx">Отмена</button></div><p class="rmsg muted" aria-live="polite"></p></form>';
      document.body.appendChild(rv);
      var fm = rv.querySelector('form'), ta = rv.querySelector('textarea'), nk = rv.querySelector('input'), msg = rv.querySelector('.rmsg');
      rv.addEventListener('click', function (e) { if (e.target === rv || e.target.closest('.rx')) closeReport(); });
      rv.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeReport(); });
      fm.addEventListener('submit', function (e) {
        e.preventDefault();
        var text = 'Страница: ' + location.href.split('#')[0] + '\n' + (nk.value.trim() ? 'Ник: ' + nk.value.trim() + '\n' : '') + '\n' + ta.value.trim();
        goal('report_sent');
        if (REPORT.mail) { location.href = 'mailto:' + REPORT.mail + '?subject=' + encodeURIComponent('Поправка: ' + document.title.split(' — ')[0]) + '&body=' + encodeURIComponent(text); msg.textContent = 'Открываем почту… Если ничего не произошло, напишите на ' + REPORT.mail; return; }
        if (REPORT.link) { (navigator.clipboard ? navigator.clipboard.writeText(text) : Promise.reject()).then(function () { msg.textContent = 'Текст скопирован. В открывшемся чате ВКонтакте вставьте его в сообщение и отправьте.'; }, function () { msg.textContent = 'Скопируйте текст из поля и отправьте его в открывшийся чат ВКонтакте.'; }); window.open(REPORT.link, '_blank', 'noopener'); return; }
        msg.textContent = 'Спасибо!';
      });
    }
    rv.hidden = false; document.documentElement.style.overflow = 'hidden'; rv.querySelector('textarea').focus();
  }
  function closeReport() { if (rv) { rv.hidden = true; document.documentElement.style.overflow = ''; } }
  document.addEventListener('click', function (e) { if (e.target.closest('[data-report]')) { e.preventDefault(); openReport(); } });


  /* ---------- приложение (PWA): работа без сети и установка на телефон ---------- */
  if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) {
    window.addEventListener('load', function () { navigator.serviceWorker.register('/sw.js').catch(function () {}); });
  }
  var deferredInstall = null;
  function installBtn() {
    var f = document.querySelector('footer .fw, footer'); if (!f || f.querySelector('.appbtn')) return;
    var b = document.createElement('button'); b.type = 'button'; b.className = 'btn appbtn'; b.textContent = 'Установить приложение';
    b.addEventListener('click', function () {
      if (!deferredInstall) return;
      deferredInstall.prompt(); goal('pwa_install_click');
      deferredInstall.userChoice.then(function (c) { if (c && c.outcome === 'accepted') { goal('pwa_installed'); b.remove(); } deferredInstall = null; });
    });
    f.appendChild(b);
  }
  window.addEventListener('beforeinstallprompt', function (e) { e.preventDefault(); deferredInstall = e; if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', installBtn); else installBtn(); });
  if (/[?&]source=pwa/.test(location.search)) goal('pwa_open');

  /* ---------- инструменты ---------- */
  var box = document.querySelector('[data-tool]');
  if (!box) return;
  db().then(function (D) { ({ loot: loot, level: level, compare: compare, craft: craft })[box.dataset.tool](D); goal('tool_open', { tool: box.dataset.tool }); })
    .catch(function () { box.innerHTML = '<p class="muted">Не удалось загрузить данные. Обнови страницу.</p>'; });

  function loot(D) {
    var idx = {};
    D.m.forEach(function (m) { m[7].forEach(function (it) { if (it[0] === 'золотые монеты') return; (idx[it[0]] = idx[it[0]] || []).push([m, it]); }); });
    var names = Object.keys(idx).concat(D.r.map(function (r) { return r[0]; }));
    box.innerHTML = '<div class="tbar"><label class="fld grow"><span>Предмет, дерево или рудник</span><input id="lq" type="search" list="ld" placeholder="Например: шкура медведя" autocomplete="off"></label><datalist id="ld">' + names.map(function (n) { return '<option value="' + esc(n) + '">'; }).join('') + '</datalist></div>'
      + '<div class="chips tpop">' + ['шкура волка', 'шкура медведя', 'медная руда', 'кости гоблина', 'кедр', 'железный рудник'].map(function (n) { return '<button type="button">' + esc(n) + '</button>'; }).join('') + '</div><div id="lr"></div>';
    var q = box.querySelector('#lq'), r = box.querySelector('#lr');
    box.querySelector('.tpop').addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) { q.value = b.textContent; go(); } });
    q.addEventListener('input', go);
    function go() {
      var v = norm(q.value); setQs('q', q.value.trim());
      if (v.length < 2) { r.innerHTML = '<p class="muted hint">Начни вводить название — подскажем варианты. В базе ' + Object.keys(idx).length + ' предметов, ' + D.r.length + ' видов деревьев и рудников.</p>'; return; }
      var hits = Object.keys(idx).map(function (n) { return [score(n, v), n]; }).filter(function (a) { return a[0] >= 0; }).sort(function (a, b) { return a[0] - b[0] || a[1].localeCompare(b[1], 'ru'); });
      var res = D.r.filter(function (x) { return score(x[0], v) >= 0; }).sort(function (a, b) { return score(a[0], v) - score(b[0], v); });
      var html = '';
      res.slice(0, 4).forEach(function (x) {
        html += '<section class="tres"><h2>' + esc(x[0][0].toUpperCase() + x[0].slice(1)) + ' <small>' + esc(x[1]) + ' · мастерство ' + x[2] + '</small></h2><div class="chips">' + x[3].map(function (l) { return '<a href="/locations/' + l[1] + '/">' + esc(l[0]) + ' <i>' + l[2] + ' шт.</i></a>'; }).join('') + '</div><p><a class="btn" href="' + mapLoc(D, x[3][0][1]) + '">Показать на карте</a></p></section>';
      });
      hits.slice(0, 6 - Math.min(4, res.length)).forEach(function (h) {
        var rows = idx[h[1]].slice().sort(function (a, b) { return (b[1][2] || 0) - (a[1][2] || 0) || a[0][2] - b[0][2]; });
        html += '<section class="tres"><h2><a href="' + itemUrl(h[1]) + '">' + itemIco(h[1], true) + esc(h[1]) + '</a> <small>падает с ' + rows.length + ' ' + (rows.length % 10 === 1 && rows.length % 100 !== 11 ? 'монстра' : 'монстров') + '</small></h2><div class="scroll"><table class="stack"><thead><tr><th>Монстр</th><th class="n">Ур.</th><th class="n">HP</th><th class="n">Шанс</th><th class="n">Кол-во</th><th>Где искать</th></tr></thead><tbody>'
          + rows.map(function (x) { var m = x[0], it = x[1]; return '<tr><td data-l="Монстр">' + mobLink(m) + '</td><td class="n" data-l="Уровень">' + m[2] + '</td><td class="n" data-l="HP">' + num(m[4]) + '</td><td class="n" data-l="Шанс"><b>' + pct(it[2]) + '</b></td><td class="n" data-l="Кол-во">' + esc(it[1]) + '</td><td data-l="Где">' + (m[6].length ? locLinks(m[6], 2) : '<span class="muted">неизвестно</span>') + '</td></tr>'; }).join('')
          + '</tbody></table></div><p><a class="btn" href="/map/#loot=' + encodeURIComponent(h[1]) + '">Показать на карте</a></p></section>';
      });
      if (hits.length + res.length > 6) html += '<p class="muted">Нашлось ещё ' + (hits.length + res.length - 6) + ' — уточни название.</p>';
      r.innerHTML = html || '<p class="muted hint">Такого предмета в базе нет. Проверь написание или попробуй часть слова.</p>';
    }
    q.value = qs('q'); go();
  }

  function level(D) {
    var save = function (k, v) { try { localStorage.setItem(k, v); } catch (_) {} }, load = function (k) { try { return localStorage.getItem(k); } catch (_) { return null; } };
    var L0 = +qs('lvl') || +load('a2d_lvl') || 5;
    box.innerHTML = '<div class="tbar"><label class="fld"><span>Мой уровень</span><span class="step"><button type="button" data-d="-1" aria-label="Меньше">−</button><input id="ll" type="number" min="0" max="60" value="' + L0 + '" inputmode="numeric"><button type="button" data-d="1" aria-label="Больше">+</button></span></label>'
      + '<label class="fld"><span>Разброс уровней</span><select id="lw"><option value="1">±1</option><option value="2" selected>±2</option><option value="3">±3</option><option value="5">±5</option></select></label>'
      + '<label class="fld"><span>Сортировка</span><select id="ls"><option value="g">По выгоде</option><option value="e">По опыту</option><option value="h">Сначала слабые</option></select></label>'
      + '<label class="chk"><input id="la" type="checkbox"> Скрыть агрессивных</label></div><div id="lr"></div>';
    var li = box.querySelector('#ll'), lw = box.querySelector('#lw'), ls = box.querySelector('#ls'), la = box.querySelector('#la'), r = box.querySelector('#lr');
    box.querySelectorAll('[data-d]').forEach(function (b) { b.onclick = function () { li.value = Math.max(0, Math.min(60, (+li.value || 0) + +b.dataset.d)); go(); }; });
    [li, lw, ls, la].forEach(function (e) { e.addEventListener('input', go); });
    function go() {
      var L = Math.max(0, +li.value || 0), w = +lw.value; save('a2d_lvl', L); setQs('lvl', L);
      var list = D.m.filter(function (m) { return Math.abs(m[2] - L) <= w && !(la.checked && m[3]) && m[6].length; });
      var mx = Math.max.apply(null, list.map(gain).concat([0.0001]));
      list.sort(ls.value === 'g' ? function (a, b) { return gain(b) - gain(a); } : ls.value === 'e' ? function (a, b) { return b[5] - a[5]; } : function (a, b) { return a[4] - b[4]; });
      if (!list.length) { r.innerHTML = '<p class="muted hint">На этих уровнях монстров нет. Увеличь разброс.</p>'; return; }
      r.innerHTML = '<p class="muted">Нашлось ' + list.length + ' — от ' + Math.max(0, L - w) + ' до ' + (L + w) + ' уровня.</p><div class="mcards">' + list.map(function (m, i) {
        var g = gain(m), d = m[2] - L;
        return '<article class="mc' + (i === 0 && ls.value === 'g' ? ' best' : '') + '">' + (i === 0 && ls.value === 'g' ? '<span class="tag">Лучший выбор</span>' : '') + '<h3>' + mobLink(m) + '</h3>'
          + '<p class="lv">' + m[2] + ' ур. <span class="' + (d > 0 ? 'up' : d < 0 ? 'dn' : '') + '">' + (d > 0 ? 'на ' + d + ' выше' : d < 0 ? 'на ' + (-d) + ' ниже' : 'твой уровень') + '</span></p>'
          + '<dl><div><dt>HP</dt><dd>' + num(m[4]) + '</dd></div><div><dt>Опыт</dt><dd>' + num(m[5]) + '</dd></div><div><dt>Выгода</dt><dd>' + g2(g) + '</dd></div></dl>'
          + '<div class="bar2" title="Выгода относительно лучшего"><i style="width:' + Math.round(100 * g / mx) + '%"></i></div>'
          + '<p class="wh">' + locLinks(m[6], 2) + '</p></article>';
      }).join('') + '</div><p class="muted small">Выгода — опыт за одну единицу здоровья монстра.</p>';
    }
    go();
  }

  function craft(D) {
    var save = function (k, v) { try { localStorage.setItem(k, v); } catch (_) {} }, load = function (k) { try { return localStorage.getItem(k); } catch (_) { return null; } };
    var KINDS = [['Дерево', 'Рубка леса', 'a2d_wood', 'w'], ['Рудник', 'Добыча руды', 'a2d_ore', 'o']];
    box.innerHTML = '<div class="tbar">' + KINDS.map(function (k) { var v = qs(k[3]) || load(k[2]) || 0; return '<label class="fld"><span>' + k[1] + ' — мастерство</span><span class="step"><button type="button" data-k="' + k[3] + '" data-d="-1" aria-label="Меньше">−</button><input data-k="' + k[3] + '" type="number" min="0" max="30" value="' + (+v || 0) + '" inputmode="numeric"><button type="button" data-k="' + k[3] + '" data-d="1" aria-label="Больше">+</button></span></label>'; }).join('') + '</div><div id="cr"></div>';
    var r = box.querySelector('#cr');
    box.querySelectorAll('button[data-d]').forEach(function (b) { b.onclick = function () { var i = box.querySelector('input[data-k="' + b.dataset.k + '"]'); i.value = Math.max(0, Math.min(30, (+i.value || 0) + +b.dataset.d)); go(); }; });
    box.querySelectorAll('input[data-k]').forEach(function (i) { i.addEventListener('input', go); });
    function go() {
      var html = '<div class="craft">';
      KINDS.forEach(function (k) {
        var v = Math.max(0, +box.querySelector('input[data-k="' + k[3] + '"]').value || 0); save(k[2], v); setQs(k[3], v);
        var all = D.r.filter(function (x) { return x[1] === k[0]; }).sort(function (a, b) { return a[2] - b[2]; });
        var ok = all.filter(function (x) { return x[2] <= v; }), next = all.filter(function (x) { return x[2] > v; })[0];
        html += '<section class="ccol"><h2>' + k[1] + ' <small>мастерство ' + v + '</small></h2>';
        html += ok.length ? ok.slice().reverse().map(function (x, i) {
          return '<article class="cres' + (i === 0 ? ' top' : '') + '">' + (i === 0 ? '<span class="tag">Лучшее сейчас</span>' : '') + '<h3>' + esc(x[0][0].toUpperCase() + x[0].slice(1)) + ' <small>с ' + x[2] + ' мастерства</small></h3><div class="chips">'
            + x[3].slice(0, 4).map(function (l) { return '<a href="/locations/' + l[1] + '/">' + esc(l[0]) + ' <i>' + l[2] + ' шт.</i></a>'; }).join('') + (x[3].length > 4 ? '<span class="muted">и ещё ' + (x[3].length - 4) + '</span>' : '') + '</div>'
            + '<a class="mlink" href="' + mapLoc(D, x[3][0][1]) + '">Показать на карте →</a></article>';
        }).join('') : '<p class="muted hint">Пока ничего не доступно.</p>';
        html += next ? '<p class="nxt">Следующее: <b>' + esc(next[0]) + '</b> — с ' + next[2] + ' мастерства' + (next[2] - v === 1 ? ' (остался 1)' : ' (ещё ' + (next[2] - v) + ')') + '</p>' : '<p class="nxt">Открыто всё — ты мастер!</p>';
        html += '</section>';
      });
      r.innerHTML = html + '</div>';
    }
    go();
  }

  function compare(D) {
    var by = {}; D.m.forEach(function (m) { by[m[1]] = m; });
    var sel = qs('m').split(',').filter(function (s) { return by[s]; }).slice(0, 3);
    if (!sel.length) sel = ['seryy-volk', 'buryy-medved'].filter(function (s) { return by[s]; });
    var opts = D.m.map(function (m) { return '<option value="' + m[1] + '">' + esc(m[0]) + ' — ' + m[2] + ' ур.</option>'; }).join('');
    box.innerHTML = '<div class="tbar">' + [0, 1, 2].map(function (i) { return '<label class="fld grow"><span>Монстр ' + (i + 1) + '</span><select data-i="' + i + '"><option value="">— не выбран —</option>' + opts + '</select></label>'; }).join('')
      + '<button type="button" class="btn" id="cs">Скопировать ссылку</button></div><div id="cr"></div>';
    var ss = box.querySelectorAll('select[data-i]'), r = box.querySelector('#cr');
    ss.forEach(function (s, i) { s.value = sel[i] || ''; s.addEventListener('change', go); });
    box.querySelector('#cs').onclick = function () { var b = this; (navigator.clipboard ? navigator.clipboard.writeText(location.href) : Promise.reject()).then(function () { b.textContent = 'Ссылка скопирована'; }, function () { b.textContent = 'Скопируй адрес из строки браузера'; }); setTimeout(function () { b.textContent = 'Скопировать ссылку'; }, 2500); };
    function go() {
      var ms = [].map.call(ss, function (s) { return by[s.value]; }).filter(Boolean);
      setQs('m', ms.map(function (m) { return m[1]; }).join(','));
      if (!ms.length) { r.innerHTML = '<p class="muted hint">Выбери хотя бы одного монстра.</p>'; return; }
      function best(f, hi) { var v = ms.map(f), b = hi ? Math.max.apply(null, v) : Math.min.apply(null, v); return function (m) { return ms.length > 1 && f(m) === b ? ' class="n win"' : ' class="n"'; }; }
      var bh = best(function (m) { return m[4]; }), be = best(function (m) { return m[5]; }, 1), bg = best(gain, 1);
      var row = function (t, f) { return '<tr><th scope="row">' + t + '</th>' + ms.map(f).join('') + '</tr>'; };
      r.innerHTML = '<div class="scroll"><table class="cmp"><thead><tr><th></th>' + ms.map(function (m) { return '<th scope="col">' + mobLink(m) + '</th>'; }).join('') + '</tr></thead><tbody>'
        + row('Уровень', function (m) { return '<td class="n">' + m[2] + '</td>'; })
        + row('Здоровье', function (m) { return '<td' + bh(m) + '>' + num(m[4]) + '</td>'; })
        + row('Опыт', function (m) { return '<td' + be(m) + '>' + num(m[5]) + '</td>'; })
        + row('Выгода', function (m) { return '<td' + bg(m) + '>' + g2(gain(m)) + '</td>'; })
        + row('Поведение', function (m) { return '<td>' + (m[3] ? '<span class="agr">Агрессивный</span>' : 'Мирный') + '</td>'; })
        + row('Где обитает', function (m) { return '<td>' + (m[6].length ? locLinks(m[6], 3) : '<span class="muted">неизвестно</span>') + '</td>'; })
        + row('Добыча', function (m) { var l = m[7].filter(function (x) { return x[0] !== 'золотые монеты'; }).sort(function (a, b) { return (b[2] || 0) - (a[2] || 0); }); return '<td class="lt">' + (l.length ? l.slice(0, 6).map(function (x) { return '<a href="/gde-dobyt/?q=' + encodeURIComponent(x[0]) + '">' + itemIco(x[0]) + esc(x[0]) + '</a> <span class="muted">' + pct(x[2]) + '</span>'; }).join('<br>') + (l.length > 6 ? '<br><a href="/mobs/' + m[1] + '/">ещё ' + (l.length - 6) + '…</a>' : '') : '<span class="muted">нет</span>') + '</td>'; })
        + '</tbody></table></div><p class="muted small">Зелёным отмечено лучшее значение: меньше здоровья, больше опыта и выгоды.</p>';
    }
    go();
  }
})();
