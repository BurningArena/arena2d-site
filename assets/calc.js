/* Калькулятор крафта: путь от сырья через заготовки до готовой вещи */
(function () {
  'use strict';
  var box = document.getElementById('calc');
  var src = document.getElementById('calc-data');
  if (!box || !src) return;
  var D = JSON.parse(src.textContent), R = D.R, P = D.P, S = D.S;
  var GN = { weapon: 'Оружие и щиты', armor: 'Броня и одежда', repair: 'Починка снаряжения' };
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function num(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ' '); }
  function cap(s) { return s ? s[0].toUpperCase() + s.slice(1) : s; }
  function norm(s) { return String(s).toLowerCase().replace(/ё/g, 'е').trim(); }
  function info(n) { return S[n] || {}; }
  function ico(n, big) { var i = info(n).i; return i ? '<img class="ico' + (big ? '' : ' s') + '" src="/img/icons/' + i + '.png" width="36" height="36" alt="" loading="lazy">' : ''; }
  function nm(n, c) { var u = info(n).u, t = ico(n) + esc(c ? cap(n) : n); return u ? '<a href="' + u + '">' + t + '</a>' : '<span class="nl">' + t + '</span>'; }
  function lvl(sk, lv) { return sk ? esc(sk) + ' ' + (lv == null ? '<span class="muted">(уровень неизвестен)</span>' : (lv ? lv : 'с нуля')) : ''; }
  function pl(n, a, b, c) { n = Math.abs(n) % 100; var x = n % 10; return n > 10 && n < 20 ? c : x > 1 && x < 5 ? b : x === 1 ? a : c; }

  var st = { r: 0, n: 1, imp: false, have: {}, pick: {} };
  (function () {
    var q = new URLSearchParams(location.search), want = norm(q.get('i') || '');
    if (want) R.forEach(function (r, i) { if (norm(r.n) === want || norm(r.k) === want) st.r = i; });
    st.n = Math.max(1, Math.min(999, parseInt(q.get('n'), 10) || 1));
    st.imp = q.get('u') === '1';
  })();

  var groups = {};
  R.forEach(function (r, i) { (groups[r.g] = groups[r.g] || []).push('<option value="' + i + '">' + esc(cap(r.n)) + '</option>'); });
  box.innerHTML = '<div class="tbar">'
    + '<label class="fld grow"><span>Что сделать</span><select id="cr">' + ['weapon', 'armor', 'repair'].filter(function (g) { return groups[g]; }).map(function (g) { return '<optgroup label="' + GN[g] + '">' + groups[g].join('') + '</optgroup>'; }).join('') + '</select></label>'
    + '<label class="fld"><span>Сколько штук</span><input id="cn" type="number" min="1" max="999" inputmode="numeric"></label>'
    + '<label class="chk"><input id="cu" type="checkbox"> Улучшенные инструменты<small>9 сырья → 2 заготовки</small></label>'
    + '</div><div id="co"></div>';
  var $r = document.getElementById('cr'), $n = document.getElementById('cn'), $u = document.getElementById('cu'), out = document.getElementById('co');
  $r.value = st.r; $n.value = st.n; $u.checked = st.imp;

  function variant(name) {
    var v = P[name]; if (!v) return null;
    var k = st.pick[name];
    if (k == null) k = st.imp && v.length > 1 ? 1 : 0;
    return v[Math.min(k, v.length - 1)];
  }

  function compute() {
    var r = R[st.r], n = st.n, mid = {}, raw = {}, order = [];
    function addRaw(name, q) { if (!raw[name]) { raw[name] = 0; order.push(name); } raw[name] += q; }
    r.in.forEach(function (x) {
      var name = x[0], q = x[1] * n;
      if (P[name]) { mid[name] = (mid[name] || 0) + q; } else addRaw(name, q);
    });
    var steps = Object.keys(mid).map(function (name) {
      var v = variant(name), need = mid[name], have = Math.min(need, st.have[name] || 0), left = need - have;
      var ops = Math.ceil(left / v.q), made = ops * v.q;
      v.in.forEach(function (y) { if (ops) addRaw(y[0], y[1] * ops); });
      return { name: name, v: v, need: need, have: have, ops: ops, made: made, extra: made - left };
    });
    var raws = order.map(function (name) { var need = raw[name], have = Math.min(need, st.have[name] || 0); return { name: name, need: need, have: have, left: need - have }; });
    return { r: r, steps: steps, raws: raws };
  }

  function haveInput(name, max) { return '<label class="have">есть <input type="number" min="0" max="' + max + '" value="' + (st.have[name] || 0) + '" data-have="' + esc(name) + '" inputmode="numeric"></label>'; }

  function where(name) {
    var s = info(name), parts = [];
    if (s.pl) parts.push('Добыть: ' + s.pl.map(function (p) { return '<a href="/gde-dobyt/?q=' + encodeURIComponent(p) + '">' + esc(p) + '</a>'; }).join(', ')
      + (s.pt && s.pt.length ? ' · ' + s.pt.map(function (t) { return nm(t); }).join(', ') : '') + (s.ps ? ' · <span class="muted">' + esc(s.ps) + '</span>' : ''));
    if (s.b) parts.push('Купить у NPC «' + esc(s.b[0]) + '» — ' + esc(s.b[1]) + ' за шт.');
    if (s.m) parts.push('Падает с: ' + s.m.map(function (m) { return '<a href="/mobs/' + m[1] + '/">' + esc(m[0]) + '</a> <span class="muted">' + m[2] + ' ур., ' + String(m[3]).replace('.', ',') + '%</span>'; }).join(', ')
      + ' · <a href="/gde-dobyt/?q=' + encodeURIComponent(name) + '">все</a>');
    if (/монет/.test(name)) parts.push('Игровая валюта');
    return parts.length ? parts.join('<br>') : '<span class="muted">Пока неизвестно</span>';
  }

  function price(s) { var m = /([\d\s]+)\s*Au/.exec(s || ''); return m ? parseInt(m[1].replace(/\s/g, ''), 10) : 0; }

  function render() {
    var c = compute(), r = c.r, n = st.n;
    var skills = {}, tools = [];
    function sk(name, lv) { if (!name) return; if (!(name in skills) || (lv != null && (skills[name] == null || lv > skills[name]))) skills[name] = lv; }
    function tl(t) { if (tools.indexOf(t) < 0) tools.push(t); }
    sk(r.sk, r.lv); r.to.forEach(tl);
    c.steps.forEach(function (s) { if (s.ops) { sk(s.v.sk, s.v.lv); tl(s.v.t); } });
    c.raws.forEach(function (x) { var s = info(x.name); if (x.left && s.pl) { sk(s.ps, null); (s.pt || []).forEach(tl); } });
    var cost = 0, costItems = [];
    c.raws.forEach(function (x) { var s = info(x.name); if (x.left && s.b && !s.pl) { var p = price(s.b[1]); if (p) { cost += p * x.left; costItems.push(x.name); } } });

    // путь: каждая строка — от сырья через заготовку к вещи
    var chip = function (name, q, cls) { return '<div class="fchip' + (cls ? ' ' + cls : '') + '">' + nm(name, true) + ' <b>×' + num(q) + '</b></div>'; };
    var rows = r.in.map(function (y) {
      var name = y[0], st2 = null;
      c.steps.forEach(function (x) { if (x.name === name) st2 = x; });
      if (st2) {
        var rw = st2.ops ? st2.v.in.map(function (z) { return chip(z[0], z[1] * st2.ops); }).join('') : '<div class="fchip done"><span class="muted">уже есть</span></div>';
        return '<div class="fraw">' + rw + '</div><div class="farr">→</div><div class="fmid">' + chip(name, y[1] * n, st2.ops ? '' : 'done') + '<small>' + nm(st2.v.t) + '</small></div>';
      }
      var x = null; c.raws.forEach(function (z) { if (z.name === name) x = z; });
      return '<div class="fraw">' + chip(name, y[1] * n, x && !x.left ? 'done' : '') + '</div><div class="farr">→</div><div class="fmid empty"><span class="muted">без обработки</span></div>';
    });
    var flow = '<div class="flow"><div class="fhead">Сырьё</div><div></div><div class="fhead">Заготовки</div><div></div><div class="fhead">Готово</div>'
      + rows.map(function (rw) { return '<div class="frow">' + rw + '<div class="farr f3">→</div></div>'; }).join('') + '<div class="ffin" style="grid-row:2/span ' + rows.length + '"><span class="fdown">↓</span>' + chip(r.n, n, 'final') + (r.to.length ? '<small>' + r.to.map(function (t) { return nm(t); }).join(', ') + '</small>' : '') + '</div>'
      + '</div>';
    var h = flow;
    // шаг 1
    h += '<section class="cstep"><h2><span>1</span>Добыть и купить сырьё</h2>';
    h += c.raws.length ? '<div class="scroll"><table class="stack"><thead><tr><th>Сырьё</th><th class="n">Нужно</th><th>Где взять</th></tr></thead><tbody>'
      + c.raws.map(function (x) {
        return '<tr' + (x.left ? '' : ' class="done"') + '><td data-l="Сырьё">' + nm(x.name, true) + '</td><td class="n" data-l="Нужно"><b>' + num(x.left) + '</b>' + (x.have ? ' <span class="muted">(всего ' + num(x.need) + ')</span>' : '') + haveInput(x.name, x.need) + '</td><td data-l="Где взять">' + where(x.name) + '</td></tr>';
      }).join('') + '</tbody></table></div>' : '<p class="muted">Сырьё не нужно.</p>';
    h += '</section>';
    // шаг 2
    if (c.steps.length) {
      h += '<section class="cstep"><h2><span>2</span>Переработать в заготовки</h2><div class="pcards">';
      c.steps.forEach(function (s) {
        var vs = P[s.name], v = s.v, ins = v.in.map(function (y) { return nm(y[0]) + ' ×' + num(y[1] * s.ops); }).join(' + ');
        h += '<article class="pcard' + (s.ops ? '' : ' done') + '"><div class="eq">' + (s.ops ? ins : '<span class="muted">уже есть</span>') + ' <i>→</i> ' + nm(s.name, true) + ' <b>×' + num(s.made || s.have) + '</b></div><ul>'
          + (s.ops ? '<li>' + s.ops + ' ' + pl(s.ops, 'раз', 'раза', 'раз') + ' по ' + v.in.map(function (y) { return y[1] + ' ' + esc(y[0]); }).join(' + ') + ' → ' + v.q + ' шт.</li>' : '')
          + '<li>Инструмент: ' + (vs.length > 1 ? '<select data-pick="' + esc(s.name) + '">' + vs.map(function (x, i) { return '<option value="' + i + '"' + (x === v ? ' selected' : '') + '>' + esc(x.t) + ' (' + x.in[0][1] + ' → ' + x.q + ')</option>'; }).join('') + '</select> ' + (v.tu ? '<a href="' + v.tu + '">о нём</a>' : '') : nm(v.t)) + '</li>'
          + '<li>Умение: ' + lvl(v.sk, v.lv) + '</li>'
          + (v.st ? '<li>Где: ' + esc(v.st) + '</li>' : '')
          + (s.extra > 0 ? '<li class="muted">Останется лишних: ' + s.extra + ' шт.</li>' : '')
          + '<li>Нужно ' + num(s.need) + ' шт. ' + haveInput(s.name, s.need) + '</li>'
          + '</ul></article>';
      });
      h += '</div></section>';
    }
    // шаг 3
    var k3 = c.steps.length ? 3 : 2;
    h += '<section class="cstep"><h2><span>' + k3 + '</span>Изготовить</h2><article class="pcard final"><div class="eq">'
      + r.in.map(function (y) { return nm(y[0]) + ' ×' + num(y[1] * n); }).join(' + ') + ' <i>→</i> ' + nm(r.n, true) + ' <b>×' + num(n) + '</b></div><ul>'
      + '<li>' + (r.g === 'repair' ? 'Нужен рецепт ' : 'Нужен рецепт ') + (r.ru ? '<a href="' + r.ru + '">«' + esc(r.k) + '»</a>' : '«' + esc(r.k) + '»') + '</li>'
      + (r.sk ? '<li>Умение: ' + lvl(r.sk, r.lv) + '</li>' : '')
      + (r.to.length ? '<li>Инструменты: ' + r.to.map(function (t) { return nm(t); }).join(', ') + '</li>' : '')
      + (r.st ? '<li>Где: ' + esc(r.st) + '</li>' : '')
      + (r.no ? '<li class="muted">' + esc(r.no) + '</li>' : '')
      + '</ul></article></section>';
    // итого
    h += '<section class="cstep sum"><h2>Итого</h2><div class="cards3">'
      + '<div><h3>Умения</h3><ul>' + Object.keys(skills).map(function (k) { return '<li><a href="/umeniya/">' + esc(k) + '</a>' + (skills[k] ? ' — от ' + skills[k] : skills[k] === 0 ? ' — с нуля' : '') + '</li>'; }).join('') + '</ul></div>'
      + '<div><h3>Инструменты</h3><ul>' + tools.map(function (t) { return '<li>' + nm(t) + '</li>'; }).join('') + '</ul></div>'
      + '<div><h3>Покупки у NPC</h3>' + (cost ? '<p><b>≈ ' + num(cost) + ' Au</b></p><p class="muted">' + costItems.map(esc).join(', ') + '</p>' : '<p class="muted">Покупать ничего не нужно.</p>') + '</div>'
      + '</div></section>';
    out.innerHTML = h;
    var u = new URL(location.href);
    u.searchParams.set('i', r.n); if (n > 1) u.searchParams.set('n', n); else u.searchParams.delete('n');
    if (st.imp) u.searchParams.set('u', '1'); else u.searchParams.delete('u');
    history.replaceState(null, '', u);
  }

  $r.addEventListener('change', function () { st.r = +$r.value; st.pick = {}; render(); });
  $n.addEventListener('input', function () { st.n = Math.max(1, Math.min(999, parseInt($n.value, 10) || 1)); render(); });
  $u.addEventListener('change', function () { st.imp = $u.checked; st.pick = {}; render(); });
  out.addEventListener('change', function (e) {
    var t = e.target;
    if (t.dataset.pick) { st.pick[t.dataset.pick] = +t.value; render(); }
    if (t.dataset.have != null) { st.have[t.dataset.have] = Math.max(0, parseInt(t.value, 10) || 0); render(); }
  });
  render();
})();
