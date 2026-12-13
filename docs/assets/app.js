/* Dose Guide — progressive enhancement: theme toggle + directory filter (no pair checker per D-12) */
(function () {
  var root = document.documentElement;
  var toggle = document.getElementById('theme-toggle');
  if (toggle) {
    function currentTheme() {
      var explicit = root.getAttribute('data-theme');
      if (explicit === 'dark' || explicit === 'light') return explicit;
      return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    }
    toggle.addEventListener('click', function () {
      var next = currentTheme() === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('dose-theme', next); } catch (e) {}
      toggle.setAttribute('aria-pressed', next === 'dark' ? 'true' : 'false');
    });
    toggle.setAttribute('aria-pressed', currentTheme() === 'dark' ? 'true' : 'false');
  }

  var search = document.getElementById('dir-search');
  var grid = document.getElementById('dir-grid');
  var empty = document.getElementById('dir-empty');
  var countEl = document.getElementById('dir-count');
  var filters = document.querySelectorAll('[data-filter]');
  if (!grid || !search) return;

  var cards = Array.prototype.slice.call(grid.querySelectorAll('.sub-card'));
  var activeFilter = 'all';

  function applyFilter() {
    var q = (search.value || '').trim().toLowerCase();
    var shown = 0;
    for (var i = 0; i < cards.length; i++) {
      var card = cards[i];
      var kind = card.getAttribute('data-kind');
      var hay = card.getAttribute('data-search') || '';
      var okKind = activeFilter === 'all' || kind === activeFilter;
      var okQuery = !q || hay.indexOf(q) !== -1;
      var visible = okKind && okQuery;
      card.hidden = !visible;
      if (visible) shown++;
    }
    if (empty) empty.hidden = shown > 0;
    if (countEl) countEl.textContent = String(shown);
  }

  search.addEventListener('input', applyFilter);
  for (var j = 0; j < filters.length; j++) {
    filters[j].addEventListener('click', function (ev) {
      activeFilter = ev.currentTarget.getAttribute('data-filter') || 'all';
      for (var k = 0; k < filters.length; k++) {
        filters[k].setAttribute('aria-pressed', filters[k] === ev.currentTarget ? 'true' : 'false');
      }
      applyFilter();
    });
  }
})();
