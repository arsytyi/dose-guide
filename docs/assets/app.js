/* Dose Guide — progressive enhancement (zero dependencies, no pair checker per D-12) */
(function () {
  var root = document.documentElement;
  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function currentTheme() {
    var explicit = root.getAttribute('data-theme');
    if (explicit === 'dark' || explicit === 'light') return explicit;
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }

  /* 1. Site Light/Dark toggle + Hero phone independent override */
  var toggle = document.getElementById('theme-toggle');
  var heroPhone = document.getElementById('hero-phone-frame');
  var phoneBtns = document.querySelectorAll('[data-phone-theme-btn]');

  function syncPhoneButtons(mode) {
    for (var i = 0; i < phoneBtns.length; i++) {
      var btn = phoneBtns[i];
      btn.setAttribute('aria-pressed', btn.getAttribute('data-phone-theme-btn') === mode ? 'true' : 'false');
    }
  }

  if (heroPhone && phoneBtns.length) {
    syncPhoneButtons(currentTheme());
    for (var p = 0; p < phoneBtns.length; p++) {
      phoneBtns[p].addEventListener('click', function (ev) {
        var mode = ev.currentTarget.getAttribute('data-phone-theme-btn');
        heroPhone.setAttribute('data-phone-theme', mode);
        syncPhoneButtons(mode);
      });
    }
  }

  if (toggle) {
    toggle.addEventListener('click', function () {
      var next = currentTheme() === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('dose-theme', next); } catch (e) {}
      toggle.setAttribute('aria-pressed', next === 'dark' ? 'true' : 'false');
      if (heroPhone) {
        heroPhone.removeAttribute('data-phone-theme');
        syncPhoneButtons(next);
      }
    });
    toggle.setAttribute('aria-pressed', currentTheme() === 'dark' ? 'true' : 'false');
  }

  /* 2. Mobile navigation drawer & language dropdown cleanup */
  var menuBtn = document.getElementById('menu-toggle');
  var drawer = document.getElementById('mobile-drawer');
  if (menuBtn && drawer) {
    function setDrawer(open) {
      menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
      drawer.hidden = !open;
    }
    menuBtn.addEventListener('click', function () {
      setDrawer(drawer.hidden);
    });
    drawer.addEventListener('click', function (ev) {
      if (ev.target && ev.target.closest('a')) setDrawer(false);
    });
    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape' && !drawer.hidden) {
        setDrawer(false);
        menuBtn.focus();
      }
    });
  }

  document.addEventListener('click', function (ev) {
    var openDrops = document.querySelectorAll('.lang-dropdown[open]');
    for (var d = 0; d < openDrops.length; d++) {
      if (!openDrops[d].contains(ev.target)) openDrops[d].removeAttribute('open');
    }
  });

  /* Helper: slide directional phone deck */
  function setDeckSlide(deck, nextIdx) {
    if (!deck) return;
    var slides = deck.querySelectorAll('.phone-slide');
    for (var i = 0; i < slides.length; i++) {
      var active = i === nextIdx;
      slides[i].classList.toggle('is-active', active);
      slides[i].classList.toggle('is-prev', i < nextIdx);
      slides[i].setAttribute('aria-hidden', active ? 'false' : 'true');
    }
  }

  /* 2b. Hero phone 3-screen carousel + cue emphasis + desktop 3D tilt */
  var heroVisual = document.querySelector('.hero-visual');
  var heroDots = Array.prototype.slice.call(document.querySelectorAll('[data-hero-dot]'));
  var heroCues = Array.prototype.slice.call(document.querySelectorAll('.hero-cue[data-cue-slides]'));
  if (heroPhone && heroDots.length) {
    var heroIdx = 0;
    var HERO_MS = 4800;
    var heroTimer = null;
    var heroInView = true;
    var heroHover = false;

    function syncHeroCues(idx) {
      var key = String(idx);
      for (var c = 0; c < heroCues.length; c++) {
        var list = (heroCues[c].getAttribute('data-cue-slides') || '').split(',');
        var matches = list.indexOf(key) !== -1;
        if (idx === 0) {
          heroCues[c].classList.remove('is-dim');
          heroCues[c].classList.toggle('is-lit', false);
        } else {
          heroCues[c].classList.toggle('is-lit', matches);
          heroCues[c].classList.toggle('is-dim', !matches);
        }
      }
    }

    function showHeroSlide(idx) {
      heroIdx = idx;
      setDeckSlide(heroPhone, idx);
      for (var d = 0; d < heroDots.length; d++) {
        heroDots[d].setAttribute('aria-pressed', d === idx ? 'true' : 'false');
      }
      syncHeroCues(idx);
    }

    function stopHeroTimer() {
      if (heroTimer) {
        clearTimeout(heroTimer);
        heroTimer = null;
      }
    }

    function scheduleHeroTimer() {
      stopHeroTimer();
      if (reduceMotion || !heroInView || heroHover || document.hidden) return;
      heroTimer = setTimeout(function () {
        showHeroSlide((heroIdx + 1) % heroDots.length);
        scheduleHeroTimer();
      }, HERO_MS);
    }

    for (var hd = 0; hd < heroDots.length; hd++) {
      heroDots[hd].addEventListener('click', function (ev) {
        var idx = Number(ev.currentTarget.getAttribute('data-hero-dot') || 0);
        showHeroSlide(idx);
        scheduleHeroTimer();
      });
    }

    if (heroVisual) {
      heroVisual.addEventListener('mouseenter', function () {
        heroHover = true;
        stopHeroTimer();
      });
      heroVisual.addEventListener('mouseleave', function () {
        heroHover = false;
        scheduleHeroTimer();
      });
      heroVisual.addEventListener('focusin', function () {
        heroHover = true;
        stopHeroTimer();
      });
      heroVisual.addEventListener('focusout', function (ev) {
        if (!heroVisual.contains(ev.relatedTarget)) {
          heroHover = false;
          scheduleHeroTimer();
        }
      });

      if ('IntersectionObserver' in window) {
        var heroIO = new IntersectionObserver(function (entries) {
          for (var e = 0; e < entries.length; e++) {
            heroInView = entries[e].isIntersecting;
            if (heroInView) scheduleHeroTimer();
            else stopHeroTimer();
          }
        }, { threshold: 0.25 });
        heroIO.observe(heroVisual);
      } else {
        scheduleHeroTimer();
      }

      document.addEventListener('visibilitychange', function () {
        if (document.hidden) stopHeroTimer();
        else scheduleHeroTimer();
      });

      var finePointer = window.matchMedia && window.matchMedia('(pointer: fine)').matches;
      if (!reduceMotion && finePointer) {
        var tiltRaf = null;
        var lastX = 0;
        var lastY = 0;
        heroVisual.addEventListener('pointermove', function (ev) {
          lastX = ev.clientX;
          lastY = ev.clientY;
          if (tiltRaf) return;
          tiltRaf = requestAnimationFrame(function () {
            tiltRaf = null;
            var rect = heroPhone.getBoundingClientRect();
            var cx = rect.left + rect.width / 2;
            var cy = rect.top + rect.height / 2;
            var dx = (lastX - cx) / Math.max(rect.width / 2, 1);
            var dy = (lastY - cy) / Math.max(rect.height / 2, 1);
            dx = Math.max(-1, Math.min(1, dx));
            dy = Math.max(-1, Math.min(1, dy));
            heroPhone.classList.add('is-tilting');
            heroPhone.style.setProperty('--ry', (dx * 4).toFixed(2) + 'deg');
            heroPhone.style.setProperty('--rx', (-dy * 3.5).toFixed(2) + 'deg');
          });
        });
        heroVisual.addEventListener('pointerleave', function () {
          if (tiltRaf) {
            cancelAnimationFrame(tiltRaf);
            tiltRaf = null;
          }
          heroPhone.classList.remove('is-tilting');
          heroPhone.style.setProperty('--rx', '0deg');
          heroPhone.style.setProperty('--ry', '0deg');
        });
      }
    }
  }

  /* 3. Interactive tab groups (Rhythm 3-tab + Showcase 4-step with persistent deck & auto-tour) */
  var tabGroups = document.querySelectorAll('[data-tab-group]');
  for (var g = 0; g < tabGroups.length; g++) {
    (function (group) {
      var tabs = Array.prototype.slice.call(group.querySelectorAll('[data-tab-target]'));
      var panels = Array.prototype.slice.call(group.querySelectorAll('[data-tab-panel]'));
      var deck = group.querySelector('[data-phone-deck]');
      var slides = deck ? Array.prototype.slice.call(deck.querySelectorAll('.phone-slide')) : [];
      if (!tabs.length || (!panels.length && !deck)) return;

      var activeIdx = 0;
      for (var ai = 0; ai < tabs.length; ai++) {
        if (tabs[ai].getAttribute('aria-selected') === 'true') {
          activeIdx = ai;
          break;
        }
      }

      var tourAttr = group.getAttribute('data-auto-tour');
      var tourMs = tourAttr ? (Number(tourAttr) || 4800) : 0;
      var inView = false;
      var paused = false;
      var remaining = tourMs;
      var startedAt = 0;
      var tourTimer = null;

      if (tourMs > 0) {
        group.style.setProperty('--tour-ms', tourMs + 'ms');
      }

      function clearTourTimer() {
        if (tourTimer) {
          clearTimeout(tourTimer);
          tourTimer = null;
        }
      }

      function restartProgressAnim() {
        if (tourMs <= 0) return;
        group.classList.remove('is-playing');
        void group.offsetWidth;
        if (inView && !reduceMotion && !document.hidden) {
          group.classList.add('is-playing');
        }
      }

      function scheduleTour() {
        clearTourTimer();
        if (tourMs <= 0 || reduceMotion || !inView || paused || document.hidden) return;
        startedAt = Date.now();
        group.classList.add('is-playing');
        group.classList.remove('is-paused');
        tourTimer = setTimeout(function () {
          remaining = tourMs;
          var next = (activeIdx + 1) % tabs.length;
          activate(tabs[next].getAttribute('data-tab-target'), false);
          restartProgressAnim();
          scheduleTour();
        }, remaining);
      }

      function pauseTour() {
        if (tourMs <= 0 || paused) return;
        paused = true;
        if (tourTimer) {
          var elapsed = Date.now() - startedAt;
          remaining = Math.max(250, remaining - elapsed);
          clearTourTimer();
        }
        group.classList.add('is-paused');
      }

      function resumeTour() {
        if (tourMs <= 0 || !paused) return;
        paused = false;
        group.classList.remove('is-paused');
        scheduleTour();
      }

      function activate(targetId, isManual) {
        for (var i = 0; i < tabs.length; i++) {
          var active = tabs[i].getAttribute('data-tab-target') === targetId;
          if (active) activeIdx = i;
          tabs[i].setAttribute('aria-selected', active ? 'true' : 'false');
          tabs[i].setAttribute('tabindex', active ? '0' : '-1');
        }
        for (var j = 0; j < panels.length; j++) {
          panels[j].hidden = panels[j].getAttribute('data-tab-panel') !== targetId;
        }
        if (deck && slides.length) {
          var slideIdx = -1;
          for (var s = 0; s < slides.length; s++) {
            if (slides[s].getAttribute('data-slide-id') === targetId) {
              slideIdx = s;
              break;
            }
          }
          if (slideIdx !== -1) setDeckSlide(deck, slideIdx);
        }
        if (isManual && tourMs > 0) {
          remaining = tourMs;
          clearTourTimer();
          restartProgressAnim();
          if (paused) group.classList.add('is-paused');
          else scheduleTour();
        }
      }

      for (var t = 0; t < tabs.length; t++) {
        tabs[t].addEventListener('click', function (ev) {
          activate(ev.currentTarget.getAttribute('data-tab-target'), true);
        });
        tabs[t].addEventListener('keydown', function (ev) {
          var idx = tabs.indexOf(ev.currentTarget);
          var nextIdx = -1;
          if (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') nextIdx = (idx + 1) % tabs.length;
          else if (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') nextIdx = (idx - 1 + tabs.length) % tabs.length;
          else if (ev.key === 'Home') nextIdx = 0;
          else if (ev.key === 'End') nextIdx = tabs.length - 1;
          if (nextIdx !== -1) {
            ev.preventDefault();
            tabs[nextIdx].focus();
            activate(tabs[nextIdx].getAttribute('data-tab-target'), true);
          }
        });
      }

      if (tourMs > 0) {
        var hoverTarget = group.querySelector('.showcase-layout') || group;
        hoverTarget.addEventListener('mouseenter', pauseTour);
        hoverTarget.addEventListener('mouseleave', resumeTour);
        hoverTarget.addEventListener('focusin', pauseTour);
        hoverTarget.addEventListener('focusout', function (ev) {
          if (!hoverTarget.contains(ev.relatedTarget)) resumeTour();
        });

        document.addEventListener('visibilitychange', function () {
          if (document.hidden) clearTourTimer();
          else if (inView && !paused) scheduleTour();
        });

        if ('IntersectionObserver' in window) {
          var tourIO = new IntersectionObserver(function (entries) {
            for (var e = 0; e < entries.length; e++) {
              inView = entries[e].isIntersecting;
              if (inView) {
                scheduleTour();
              } else {
                clearTourTimer();
                group.classList.remove('is-playing');
              }
            }
          }, { threshold: 0.3 });
          tourIO.observe(group);
        } else {
          inView = true;
          scheduleTour();
        }
      }
    })(tabGroups[g]);
  }

  /* 4. Subtle scroll-reveal (once on enter) */
  var reveals = document.querySelectorAll('.reveal');
  if (reveals.length) {
    if (reduceMotion || !('IntersectionObserver' in window)) {
      for (var r = 0; r < reveals.length; r++) reveals[r].classList.add('is-visible');
    } else {
      var io = new IntersectionObserver(function (entries) {
        for (var e = 0; e < entries.length; e++) {
          if (entries[e].isIntersecting) {
            entries[e].target.classList.add('is-visible');
            io.unobserve(entries[e].target);
          }
        }
      }, { rootMargin: '0px 0px -40px 0px', threshold: 0.08 });
      for (var r2 = 0; r2 < reveals.length; r2++) io.observe(reveals[r2]);
    }
  }

  /* 5. Directory page: live search, quick chips, category filter, sort */
  var dirList = document.getElementById('dir-list');
  var search = document.getElementById('dir-search');
  if (dirList && search) {
    var rows = Array.prototype.slice.call(dirList.querySelectorAll('.dir-row'));
    var empty = document.getElementById('dir-empty');
    var countWrap = document.getElementById('dir-count-wrap');
    var countEl = document.getElementById('dir-count');
    var filters = document.querySelectorAll('[data-filter]');
    var chips = document.querySelectorAll('[data-chip]');
    var sortBtns = document.querySelectorAll('[data-sort]');
    var activeFilter = 'all';
    var activeSort = 'alpha';

    function syncChips(q) {
      var norm = q.trim().toLowerCase();
      for (var i = 0; i < chips.length; i++) {
        var val = (chips[i].getAttribute('data-chip') || '').toLowerCase();
        chips[i].setAttribute('aria-pressed', norm && norm === val ? 'true' : 'false');
      }
    }

    function applySort() {
      var sorted = rows.slice().sort(function (a, b) {
        if (activeSort === 'rules') {
          var dr = Number(b.getAttribute('data-rules') || 0) - Number(a.getAttribute('data-rules') || 0);
          if (dr !== 0) return dr;
        }
        var na = a.getAttribute('data-name') || '';
        var nb = b.getAttribute('data-name') || '';
        return na.localeCompare(nb);
      });
      var frag = document.createDocumentFragment();
      for (var i = 0; i < sorted.length; i++) frag.appendChild(sorted[i]);
      dirList.appendChild(frag);
    }

    function applyFilter() {
      var q = (search.value || '').trim().toLowerCase();
      syncChips(q);
      var shown = 0;
      for (var i = 0; i < rows.length; i++) {
        var row = rows[i];
        var kind = row.getAttribute('data-kind');
        var hay = row.getAttribute('data-search') || '';
        var okKind = activeFilter === 'all' || kind === activeFilter;
        var okQuery = !q || hay.indexOf(q) !== -1;
        var visible = okKind && okQuery;
        row.hidden = !visible;
        if (visible) shown++;
      }
      if (empty) empty.hidden = shown > 0;
      if (countEl) countEl.textContent = String(shown);
      if (countWrap) countWrap.hidden = !q;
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
    for (var c = 0; c < chips.length; c++) {
      chips[c].addEventListener('click', function (ev) {
        var val = ev.currentTarget.getAttribute('data-chip') || '';
        search.value = (search.value.trim().toLowerCase() === val.toLowerCase()) ? '' : val;
        activeFilter = 'all';
        for (var k = 0; k < filters.length; k++) {
          filters[k].setAttribute('aria-pressed', filters[k].getAttribute('data-filter') === 'all' ? 'true' : 'false');
        }
        applyFilter();
        search.focus({ preventScroll: true });
      });
    }
    for (var s = 0; s < sortBtns.length; s++) {
      sortBtns[s].addEventListener('click', function (ev) {
        activeSort = ev.currentTarget.getAttribute('data-sort') || 'alpha';
        for (var k = 0; k < sortBtns.length; k++) {
          sortBtns[k].setAttribute('aria-pressed', sortBtns[k] === ev.currentTarget ? 'true' : 'false');
        }
        applySort();
      });
    }
  }

  /* 6. Substance page: rule-type filter chips */
  var ruleFilters = document.querySelectorAll('[data-rule-filter]');
  var ruleTiles = document.querySelectorAll('[data-rule-type]');
  if (ruleFilters.length && ruleTiles.length) {
    for (var rf = 0; rf < ruleFilters.length; rf++) {
      ruleFilters[rf].addEventListener('click', function (ev) {
        var mode = ev.currentTarget.getAttribute('data-rule-filter') || 'all';
        for (var k = 0; k < ruleFilters.length; k++) {
          ruleFilters[k].setAttribute('aria-pressed', ruleFilters[k] === ev.currentTarget ? 'true' : 'false');
        }
        for (var i = 0; i < ruleTiles.length; i++) {
          var rt = ruleTiles[i].getAttribute('data-rule-type');
          ruleTiles[i].hidden = !(mode === 'all' || rt === mode);
        }
      });
    }
  }
})();
