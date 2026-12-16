/* B Y Raghavendra: site interactions */
(function () {
  const root = document.documentElement;
  const intro = document.getElementById('intro');

  /* ---------- Intro: plays on every load, no skip ---------- */
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  window.scrollTo(0, 0);

  const INTRO_REVEAL = 4050; // panels start opening: the site is revealed
  const INTRO_END = 5100;    // intro fully gone

  setTimeout(() => {
    root.classList.add('is-ready');
    root.classList.remove('is-intro');
    // Jump to a #section in the URL only after the intro
    if (location.hash) {
      const t = document.querySelector(location.hash);
      if (t) setTimeout(() => t.scrollIntoView({ behavior: 'smooth' }), 900);
    }
  }, INTRO_REVEAL);
  setTimeout(() => intro && intro.remove(), INTRO_END);

  /* ---------- Header: solid after hero, hide on scroll down ---------- */
  const header = document.getElementById('header');
  const progress = document.querySelector('.progress span');
  const hero = document.querySelector('.hero');
  let lastY = 0;

  /* ---------- Parallax + section progress ---------- */
  const parallax = [...document.querySelectorAll('[data-parallax]')];
  const nowSection = document.getElementById('now');
  const nowMeter = document.querySelector('.now__meter span');

  function onScroll() {
    const y = window.scrollY;
    const max = document.documentElement.scrollHeight - innerHeight;
    progress.style.transform = `scaleX(${max > 0 ? y / max : 0})`;

    header.classList.toggle('is-solid', y > hero.offsetHeight - 120);
    header.classList.toggle('is-hidden', y > lastY && y > 300 && !root.classList.contains('nav-open'));
    lastY = y;

    parallax.forEach(el => {
      const r = el.parentElement.getBoundingClientRect();
      if (r.bottom < 0 || r.top > innerHeight) return;
      el.style.transform = `translate3d(0, ${(-r.top) * parseFloat(el.dataset.parallax)}px, 0)`;
    });

    if (nowSection && nowMeter) {
      const r = nowSection.getBoundingClientRect();
      const p = Math.min(1, Math.max(0, (innerHeight * .5 - r.top) / (r.height - innerHeight * .5)));
      nowMeter.style.transform = `scaleX(${p})`;
    }
  }
  let ticking = false;
  window.addEventListener('scroll', () => {
    if (!ticking) { requestAnimationFrame(() => { onScroll(); ticking = false; }); ticking = true; }
  }, { passive: true });
  onScroll();

  /* ---------- Scroll reveal (with stagger) ---------- */
  document.querySelectorAll('[data-stagger]').forEach(group => {
    [...group.querySelectorAll('[data-reveal]')].forEach((el, i) => el.style.setProperty('--d', `${i * 0.12}s`));
  });
  const revealObs = new IntersectionObserver(entries => {
    entries.forEach(e => {
      if (e.isIntersecting) { e.target.classList.add('is-in'); revealObs.unobserve(e.target); }
    });
  }, { threshold: 0.15, rootMargin: '0px 0px -8% 0px' });
  document.querySelectorAll('[data-reveal]').forEach(el => revealObs.observe(el));

  /* ---------- Count-up stats ---------- */
  const countObs = new IntersectionObserver(entries => {
    entries.forEach(e => {
      if (!e.isIntersecting) return;
      const el = e.target, end = +el.dataset.count, dur = 1800, t0 = performance.now();
      const tick = now => {
        const p = Math.min(1, (now - t0) / dur);
        el.textContent = Math.round(end * (1 - Math.pow(1 - p, 3)));
        if (p < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
      countObs.unobserve(el);
    });
  }, { threshold: 0.6 });
  document.querySelectorAll('[data-count]').forEach(el => countObs.observe(el));

  /* ---------- Active nav link ---------- */
  const links = [...document.querySelectorAll('.nav a')];
  const navObs = new IntersectionObserver(entries => {
    entries.forEach(e => {
      if (e.isIntersecting) links.forEach(a => a.classList.toggle('is-active', a.getAttribute('href') === '#' + e.target.id));
    });
  }, { rootMargin: '-45% 0px -50% 0px' });
  links.forEach(a => { const s = document.querySelector(a.getAttribute('href')); if (s) navObs.observe(s); });

  /* ---------- Mobile menu ---------- */
  const toggle = document.getElementById('navToggle');
  links.forEach((a, i) => a.style.setProperty('--i', i));
  toggle.addEventListener('click', () => {
    const open = root.classList.toggle('nav-open');
    toggle.setAttribute('aria-expanded', open);
    toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
  });
  links.forEach(a => a.addEventListener('click', () => {
    root.classList.remove('nav-open');
    toggle.setAttribute('aria-expanded', 'false');
  }));

  /* ---------- Constituency: swap the gallery intro with a transition ---------- */
  // Replace these placeholder texts with real content for each area.
  const AREAS = {
    overview: { title: 'Across the constituency', desc: 'Gallery intro: a short summary of the developments and concerns addressed across all assembly segments of Shivamogga.' }
  };
  const panel = document.getElementById('consPanel');
  const tabs = [...document.querySelectorAll('.cons__tabs button')];
  tabs.forEach(btn => btn.addEventListener('click', () => {
    if (btn.getAttribute('aria-selected') === 'true') return;
    tabs.forEach(b => b.setAttribute('aria-selected', b === btn));
    const key = btn.dataset.area;
    const data = AREAS[key] || { title: key, desc: `Gallery intro for ${key}: key developments, concerns raised and work done in this area.` };
    panel.classList.add('is-leaving');
    setTimeout(() => {
      panel.querySelector('.cons__title').textContent = data.title;
      panel.querySelector('.cons__desc').textContent = data.desc;
      panel.querySelectorAll('.cons__gallery .ph span').forEach((s, i) => s.textContent = `${key === 'overview' ? '' : key + ' '}Photo ${i + 1}`);
      panel.classList.remove('is-leaving');
      panel.classList.add('is-entering');
      void panel.offsetWidth; // restart transition
      panel.classList.remove('is-entering');
    }, 450);
  }));

  /* ---------- Misc ---------- */
  document.getElementById('year').textContent = new Date().getFullYear();
  document.querySelectorAll('[data-pdf]').forEach(a => a.addEventListener('click', e => {
    if (a.getAttribute('href') === '#') { e.preventDefault(); alert('The Smart City PDF overview will be linked here.'); }
  }));
})();
