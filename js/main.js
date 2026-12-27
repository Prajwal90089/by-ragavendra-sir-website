/* B Y Raghavendra: site interactions */
(function () {
  const root = document.documentElement;
  const intro = document.getElementById('intro');

  /* ---------- Intro: plays on every load, no skip ---------- */
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  window.scrollTo(0, 0);

  /* Emblem slide + name reveal run on ONE timeline, so the name is always cut
     exactly at the emblem's right edge and never shows around it. */
  const emblem = intro && intro.querySelector('.intro__emblem');
  const textWrap = intro && intro.querySelector('.intro__textwrap');
  const text = intro && intro.querySelector('.intro__text');
  if (emblem && textWrap && text) {
    // Positions as fractions of the logo width (from the logo's own proportions)
    const EW = 334 / 1699, TL = 407 / 1699, TW = 1292 / 1699;
    const START_SHIFT = 0.5 - EW / 2;   // emblem starts centred
    const TEXT_SHIFT = 0.5;             // name starts tucked behind the emblem
    const ease = p => p < .5 ? 8 * p ** 4 : 1 - (-2 * p + 2) ** 4 / 2;
    const apply = p => {
      const q = 1 - ease(p);
      emblem.style.transform = `translate3d(${(START_SHIFT * q / EW) * 100}%,0,0)`;
      text.style.transform = `translate3d(${(-TEXT_SHIFT * q / TW) * 100}%,0,0)`;
      const emblemRight = EW + START_SHIFT * q;
      const cut = Math.max(0, (emblemRight - TL) / TW) * 100;
      textWrap.style.clipPath = `inset(-20% 0 -20% ${cut}%)`;
    };
    apply(0);
    const DELAY = 2000, DUR = 1250;
    setTimeout(() => {
      const t0 = performance.now();
      const step = now => {
        const p = Math.min(1, (now - t0) / DUR);
        apply(p);
        if (p < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    }, DELAY);
  }

  const INTRO_REVEAL = 4050; // panels start opening: the site is revealed
  const INTRO_END = 5100;    // intro fully gone

  // Inner pages (no intro): reveal straight away
  if (!intro) { root.classList.add('is-ready', 'is-inner'); }
  else setTimeout(() => {
    root.classList.add('is-ready');
    if (document.body.classList.contains('inner')) root.classList.add('is-inner');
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
  const phoneNow = matchMedia('(max-width: 640px)');

  // Phones: the Current Focus cards are a swipeable row; the meter and counter follow the swipe
  const nowCards = document.querySelector('.now__cards');
  if (nowCards && nowMeter) {
    const cards = [...nowCards.children];
    const count = document.createElement('div');
    count.className = 'now__count';
    nowMeter.parentElement.after(count);
    const pad = n => String(n).padStart(2, '0');
    const update = () => {
      if (!phoneNow.matches) return;
      const max = nowCards.scrollWidth - nowCards.clientWidth;
      const p = max > 0 ? nowCards.scrollLeft / max : 0;
      nowMeter.style.transform = `scaleX(${(1 + p * (cards.length - 1)) / cards.length})`;
      count.innerHTML = `<b>${pad(Math.round(p * (cards.length - 1)) + 1)}</b> / ${pad(cards.length)}`;
    };
    nowCards.addEventListener('scroll', update, { passive: true });
    phoneNow.addEventListener('change', () => { update(); onScroll(); });
    update();
  }

  function onScroll() {
    const y = window.scrollY;
    const max = document.documentElement.scrollHeight - innerHeight;
    progress.style.transform = `scaleX(${max > 0 ? y / max : 0})`;

    header.classList.toggle('is-solid', !hero || y > hero.offsetHeight - 120);
    header.classList.toggle('is-hidden', y > lastY && y > 300 && !root.classList.contains('nav-open'));
    if (y > 0) header.classList.add('is-live');
    lastY = y;

    parallax.forEach(el => {
      const r = el.parentElement.getBoundingClientRect();
      if (r.bottom < 0 || r.top > innerHeight) return;
      el.style.transform = `translate3d(0, ${(-r.top) * parseFloat(el.dataset.parallax)}px, 0)`;
    });

    if (nowSection && nowMeter && !phoneNow.matches) {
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
  }, { threshold: 0.1, rootMargin: '0px 0px -2% 0px' });
  document.querySelectorAll('[data-reveal]').forEach(el => revealObs.observe(el));

  /* ---------- Journey line + photo marquee ---------- */
  const journey = document.querySelector('.journey');
  if (journey) {
    // Each dot fills when the moving line reaches it: --p is the dot's position along the line (0-1)
    const placeDots = () => {
      const rail = getComputedStyle(journey).display === 'flex';
      const horizontal = getComputedStyle(journey).gridTemplateColumns.split(' ').length > 1;
      const items = journey.querySelectorAll('li');
      items.forEach((li, i) => li.style.setProperty('--p', rail ? i / items.length
        : horizontal ? li.offsetLeft / journey.offsetWidth : li.offsetTop / journey.offsetHeight));
    };
    placeDots();
    window.addEventListener('resize', placeDots);
    new IntersectionObserver((es, o) => es.forEach(e => {
      if (e.isIntersecting) { placeDots(); journey.classList.add('is-drawn'); o.disconnect(); }
    }), { threshold: 0.5 }).observe(journey);
  }
  const track = document.querySelector('.marquee__track');
  if (track) track.innerHTML += track.innerHTML.replace(/<figure>/g, '<figure aria-hidden="true">'); // seamless loop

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
  links.forEach(a => { const h = a.getAttribute('href'); if (!h.startsWith('#')) return; const s = document.querySelector(h); if (s) navObs.observe(s); });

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
  // Source: MP's office works list (March 2024), Vijayavani supplement (16 Aug 2022) and Bhadravati taluk works leaflet (2024).
  const IMG = 'assets/img/photos/';
  const AREAS = {
    overview: {
      title: 'Eight segments, one constituency',
      desc: 'Seven assembly segments in Shivamogga district and Byndoor in Udupi district. Over ₹13,000 crore of major works have been listed for the district.',
      works: [
        ['Trains at Shivamogga: from 8–10 before 2009 to 28 today', '', 'Completed'],
        ['Seven irrigation projects filling 500+ tanks', '₹1,403.71 cr', 'Taken up'],
        ['PMGSY: 567 km of rural roads and 6 bridges', '₹375 cr', 'Taken up'],
        ['PM Adarsh Gram Yojana: amenities in 80 villages', '₹15.40 cr', 'Taken up']
      ],
      imgs: [['meetings/06-review-meeting-wide', 'District review meeting, Shivamogga'], ['public/04-greeting-supporters', 'Greeting supporters'], ['projects/06-factory-floor-address', 'Addressing a gathering']]
    },
    shivamogga: {
      inv: ['₹2,398.80 cr', '26 works in the March 2024 list · Shivamogga city and rural combined'],
      title: 'Shivamogga',
      desc: 'The district headquarters gained an airport, a passport office, a Kendriya Vidyalaya and a ring of railway overbridges.',
      works: [
        ['Airport at Sogane with a 3.2 km runway', '₹449 cr', 'Completed'],
        ['Smart City: 73 projects', '₹990 cr', 'Taken up'],
        ['Coaching depot and terminal at Kotegangur', '₹100 cr', 'Taken up'],
        ['100-bed ESI hospital and 32 staff quarters', '₹100 cr', 'Taken up'],
        ['Kendriya Vidyalaya building, 750 children', '₹18 cr', 'Completed']
      ],
      imgs: [['projects/04-shivamogga-airport-exterior', 'Rashtrakavi Kuvempu Airport'], ['projects/01-shivamogga-airport-terminal-visit', 'At the airport terminal'], ['projects/11-shivamogga-medical-college-mist', 'Medical college campus, Shivamogga']]
    },
    rural: {
      inv: ['₹2,398.80 cr', '26 works in the March 2024 list · Shivamogga city and rural combined'],
      title: 'Shivamogga Rural',
      desc: 'Lift irrigation from the Tunga for the villages of Shivamogga taluk, a new gaur safari and a model village.',
      works: [
        ['Lift from the Tunga near Hosahalli to fill 75 tanks in Kumsi and Haranahalli hoblis', '₹250 cr', 'Taken up'],
        ['Lift from the Tunga near Holehanasavadi to 29 tanks', '₹29 cr', 'Taken up'],
        ['Tyavarekoppa: the State\'s first gaur safari', '₹14.64 cr', 'Taken up'],
        ['Sansad Adarsh Gram: Holalur gram panchayat', '', 'Taken up']
      ],
      imgs: [['projects/02-shivamogga-airport-model-viewing', 'Viewing the airport model'], ['meetings/07-review-meeting-04', 'Review meeting, DC office, Shivamogga'], ['public/16-with-students', 'Interacting with students']]
    },
    bhadravati: {
      inv: ['₹1,509.62 cr', '4 works in the March 2024 list, plus the RAF battalion'],
      title: 'Bhadravati',
      desc: 'A steel town that lost two major industries now hosts a Rapid Action Force battalion, and its railway station and crossings are being rebuilt.',
      works: [
        ['Rapid Action Force, 97th battalion, at Bullapura', '₹1,500 cr', 'Taken up'],
        ['Railway overbridge at level crossing 34, Kadadakatte', '₹35 cr', 'Taken up'],
        ['AMRUT: drinking water, drains, parks and tanks in the town', '₹162.05 cr', 'Taken up'],
        ['118 community halls (63 completed) and 83 roads', '₹66.58 cr', 'Taken up'],
        ['Steps to revive VISL; about 1,500 contract workers kept in work', '', 'Taken up'],
        ['10 kW FM transmitter, Akashvani Bhadravati', '₹9.62 cr', 'Taken up']
      ],
      imgs: [['projects/12-visl-bhadravati-gate', 'VISL main gate, Bhadravati'], ['raf/01-foundation-plaque', 'RAF battalion foundation stone, 16 January 2021'], ['projects/06-factory-floor-address', 'Addressing workers on a factory floor']]
    },
    tirthahalli: {
      inv: ['₹1,199.12 cr', '13 works in the March 2024 list'],
      title: 'Tirthahalli',
      desc: 'Tirthahalli and Hosanagar taluks: bridges over the Tunga, the road to Agumbe and the Malgudi museum at Arasalu.',
      works: [
        ['NH-169 Mudaba–Tirthahalli four-lane', '₹538.71 cr', 'Taken up'],
        ['NH-766C bypass Mavinakoppa–Adugodi with 2 major bridges', '₹313.56 cr', 'Taken up'],
        ['NH-169A Megaravalli–Agumbe two-lane road', '₹96.30 cr', 'Taken up'],
        ['Tunga bridge and bypass at Tirthahalli', '₹55.62 cr', 'Taken up'],
        ['Old Arasalu station rebuilt as a Malgudi Days museum', '₹38 lakh', 'Completed']
      ],
      imgs: [['family/13-temple-visit-01', 'Temple visit'], ['meetings/05-review-meeting-03', 'Review meeting, DC office, Shivamogga'], ['stage/17-stage-speech-03', 'Addressing a public meeting']]
    },
    shikaripura: {
      inv: ['₹2,323.29 cr', '6 works in the March 2024 list'],
      title: 'Shikaripura',
      desc: 'His home taluk, where he began as a town councillor in 2007 and served as MLA from 2014 to 2018. Its biggest need is water.',
      works: [
        ['Shivamogga–Shikaripura–Ranebennur new rail line', '₹994.47 cr', 'Taken up'],
        ['Filling 290 tanks in Udugani, Talagunda and Hosur hoblis', '₹890 cr', 'Taken up'],
        ['Kasaba lift irrigation: about 3,430 ha in 17 villages', '₹125 cr', 'Taken up'],
        ['NH-766C Shikaripura town bypass', '₹66.44 cr', 'Taken up'],
        ['Udutadi on the Akshardham model', '₹49 cr', 'Taken up']
      ],
      imgs: [['events/10-felicitation', 'Felicitation on stage'], ['public/04-greeting-supporters', 'Greeting supporters'], ['projects/06-factory-floor-address', 'Addressing a gathering']]
    },
    sorab: {
      inv: ['₹406.50 cr', '3 works in the March 2024 list'],
      title: 'Sorab',
      desc: 'Long-awaited lift irrigation projects bring Varada water to the tanks of Soraba taluk.',
      works: [
        ['Moodi: Varada water to 66 tanks of 38 villages', '₹285 cr', 'Taken up'],
        ['Muguru: Varada water to 31 tanks of 16 villages', '₹105 cr', 'Taken up'],
        ['Kachavi: 32 tanks of 16 villages through minor irrigation', '₹16.50 cr', 'Taken up']
      ],
      imgs: [['events/15-flag-off', 'Flag-off ceremony'], ['meetings/02-review-meeting-01', 'Review meeting, DC office, Shivamogga'], ['stage/08-stage-speech-01', 'Addressing a function']]
    },
    sagar: {
      inv: ['₹1,959.27 cr', '9 works in the March 2024 list'],
      title: 'Sagar',
      desc: 'Home of Jog Falls and the Sharavathi backwaters: the bridge to the islands, a four-lane road and the Talaguppa rail line.',
      works: [
        ['Sigandur cable-stayed bridge across the Sharavathi backwaters, opened 14 July 2025', '₹423.15 cr', 'Completed'],
        ['Shivamogga–Anandapura four-lane road', '₹653 cr', 'Taken up'],
        ['Comprehensive development of Jog Falls', '₹81 cr', 'Taken up'],
        ['NH-206 four-lane road in Sagar town, 8.40 km', '₹77.12 cr', 'Taken up'],
        ['Sansad Adarsh Gram: Tyagarthi gram panchayat', '', 'Taken up']
      ],
      imgs: [['projects/13-sigandur-bridge', 'Sigandur Bridge across the Sharavathi backwaters'], ['jog/00-jog-falls-plans', 'Reviewing the development plans at Jog Falls'], ['jog/03-jog-plan-review', 'Reviewing the Jog Falls plans with officials']]
    },
    byndoor: {
      inv: ['₹1,343.21 cr', '14 works in the March 2024 list'],
      title: 'Byndoor',
      desc: 'The coastal segment in Udupi district gains ports, bridge-barrages, lift irrigation and a faster road to Kollur.',
      works: [
        ['Ports on the Byndoor coast, including an international multipurpose port', '₹501 cr', 'Taken up'],
        ['NH-766C Byndoor–Nagodi two-lane road', '₹394.95 cr', 'Taken up'],
        ['Siddapura lift irrigation', '₹165 cr', 'Taken up'],
        ['Bridge-cum-barrage on the Souparnika', '₹83 cr', 'Taken up'],
        ['Kodachadri–Kollur cable car (3.80 km)', '₹320–350 cr', 'Proposed']
      ],
      imgs: [['meetings/07-review-meeting-04', 'Review meeting, DC office, Shivamogga'], ['events/10-felicitation', 'Felicitation on stage'], ['stage/17-stage-speech-03', 'Addressing a public meeting']]
    }
  };
  const esc = t => t.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const picture = (p, alt) => `<figure><picture><source type="image/webp" srcset="${IMG + p}-sm.webp 480w, ${IMG + p}-md.webp 960w" sizes="(max-width:1000px) 90vw, 40vw" /><img src="${IMG + p}-md.jpg" alt="${esc(alt)}" loading="lazy" decoding="async" /></picture><figcaption>${esc(alt)}</figcaption></figure>`;
  const panel = document.getElementById('consPanel');
  const tabs = [...document.querySelectorAll('.cons__tabs button')];
  function renderArea(key) {
    const d = AREAS[key];
    panel.querySelector('.cons__title').textContent = d.title;
    panel.querySelector('.cons__desc').textContent = d.desc;
    panel.querySelector('.cons__works').innerHTML = d.works.map(([w, amt, st]) =>
      `<li><span class="cons__work">${esc(w)}</span><span class="cons__meta">${amt ? `<b>${esc(amt)}</b>` : ''}<em class="stage stage--${st.toLowerCase().replace(/\s+/g, '-')}">${esc(st)}</em></span></li>`).join('');
    panel.querySelector('.cons__gallery').innerHTML = d.imgs.map(([p, alt]) => picture(p, alt)).join('');
    const isOverview = key === 'overview';
    panel.querySelector('.cons__works').hidden = !isOverview;
    panel.querySelector('.cons__works').scrollLeft = 0;
    const inv = panel.querySelector('.cons__invest');
    if (inv) {
      inv.hidden = isOverview;
      if (d.inv) { inv.querySelector('.cons__invest-value').textContent = d.inv[0]; inv.querySelector('.cons__invest-note').textContent = d.inv[1]; }
    }
    const btn = panel.querySelector('.cons__report-link');
    if (btn) {
      btn.href = isOverview ? 'report-constituency.html' : 'report-' + key + '.html';
      btn.querySelector('.cons__btn-label').innerHTML = 'Know more<span class="cons__btn-extra"> about ' + (isOverview ? 'the constituency' : d.title) + '</span>';
    }
  }
  if (panel) renderArea('overview');
  tabs.forEach(btn => btn.addEventListener('click', () => {
    if (btn.getAttribute('aria-selected') === 'true') return;
    tabs.forEach(b => b.setAttribute('aria-selected', b === btn));
    btn.scrollIntoView({ block: 'nearest', inline: 'center', behavior: 'smooth' });
    panel.classList.add('is-leaving');
    setTimeout(() => {
      renderArea(btn.dataset.area);
      panel.classList.remove('is-leaving');
      panel.classList.add('is-entering');
      void panel.offsetWidth; // restart transition
      panel.classList.remove('is-entering');
    }, 450);
  }));

  /* ---------- Spotlight photos: swipe counter on phones ---------- */
  document.querySelectorAll('.rep-spot__grid, .rep-works, .rep-timeline, .page-list').forEach((grid) => {
    const figs = grid.children; if (figs.length < 2) return;
    const c = document.createElement('div'); c.className = 'rep-spot__count'; c.setAttribute('aria-hidden', 'true');
    c.innerHTML = '<span class="rep-spot__bar"><i></i></span><b>01</b> / ' + String(figs.length).padStart(2, '0');
    grid.after(c);
    const b = c.querySelector('b'), bar = c.querySelector('i');
    const upd = () => {
      const max = grid.scrollWidth - grid.clientWidth; const p = max > 0 ? grid.scrollLeft / max : 0;
      bar.style.transform = 'scaleX(' + Math.max(1 / figs.length, p) + ')';
      b.textContent = String(Math.min(figs.length, Math.round(p * (figs.length - 1)) + 1)).padStart(2, '0');
    };
    grid.addEventListener('scroll', upd, { passive: true }); upd();
  });

  /* ---------- Video messages: tabbed featured player ---------- */
  document.querySelectorAll('.vids').forEach((sec) => {
    const tabs = [...sec.querySelectorAll('.vids__tab')], panels = [...sec.querySelectorAll('.vids__panel')], cards = [...sec.querySelectorAll('.vid')];
    const vids = cards.map((c) => c.querySelector('video'));
    let cur = 0;
    const reset = (i) => { const v = vids[i]; v.pause(); v.controls = false; cards[i].classList.remove('is-playing'); };
    const show = (i) => {
      if (i === cur) return; reset(cur); cur = i;
      tabs.forEach((t, k) => { t.classList.toggle('is-active', k === i); t.setAttribute('aria-selected', k === i); });
      panels.forEach((p, k) => { p.classList.toggle('is-active', k === i); p.hidden = k !== i; });
      cards.forEach((c, k) => { c.classList.toggle('is-active', k === i); c.hidden = k !== i; });
    };
    tabs.forEach((t, i) => t.addEventListener('click', () => show(i)));
    cards.forEach((c, i) => {
      const v = vids[i], prog = tabs[i].querySelector('.vids__prog');
      c.querySelector('.vid__play').addEventListener('click', () => { v.controls = true; c.classList.add('is-playing'); v.play(); });
      v.addEventListener('play', () => c.classList.add('is-playing'));
      v.addEventListener('timeupdate', () => { if (v.duration) prog.style.setProperty('--p', v.currentTime / v.duration); });
      v.addEventListener('ended', () => { reset(i); prog.style.setProperty('--p', 0); v.load(); if (i < cards.length - 1) show(i + 1); });
    });
    // swipe between videos on touch screens (only while not playing)
    const stage = sec.querySelector('.vids__stage'); let x0 = null, y0 = 0;
    stage.addEventListener('touchstart', (e) => { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; }, { passive: true });
    stage.addEventListener('touchend', (e) => {
      if (x0 === null || cards[cur].classList.contains('is-playing')) return;
      const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0; x0 = null;
      if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) show(Math.max(0, Math.min(cards.length - 1, cur + (dx < 0 ? 1 : -1))));
    }, { passive: true });
  });
  /* ---------- Current Focus reel: muted loop that plays only while on screen ---------- */
  document.querySelectorAll('.focus__video').forEach((v) => {
    v.muted = true;
    const play = () => { const pr = v.play(); if (pr) pr.catch(() => {}); };
    new IntersectionObserver((es) => es.forEach((e) => (e.isIntersecting ? play() : v.pause())), { threshold: 0.25 }).observe(v);
  });
  /* ---------- Current Focus page: highlight the pillar in view ---------- */
  const fpLinks = document.querySelectorAll('.fp-nav a[data-for]');
  if (fpLinks.length) {
    const fpSecs = [...fpLinks].map((a) => document.getElementById(a.dataset.for)).filter(Boolean);
    const fpSet = () => {
      const y = window.innerHeight * 0.35;
      let cur = null;
      fpSecs.forEach((s) => { if (s.getBoundingClientRect().top <= y) cur = s.id; });
      fpLinks.forEach((a) => {
        const on = a.dataset.for === cur;
        if (on && !a.classList.contains('is-active')) { const w = a.parentElement; w.scrollTo({ left: a.offsetLeft - (w.clientWidth - a.offsetWidth) / 2, behavior: 'smooth' }); }
        a.classList.toggle('is-active', on);
      });
    };
    window.addEventListener('scroll', fpSet, { passive: true });
    fpSet();
  }

  /* ---------- Sangh photos: slide one after another ---------- */
  document.querySelectorAll('[data-slider]').forEach(slider => {
    const track = slider.querySelector('.sangh__track');
    const slides = [...track.children];
    const dots = [...slider.querySelectorAll('.sangh__dot')];
    if (slides.length < 2) return;
    const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const DELAY = 4500;
    let i = 0, timer = null, inView = false, hover = false;

    // Collage: the big frame shows the current photo, the small one the photo coming up
    const media = slider.closest('.sangh__media');
    const cap = slider.querySelector('.sangh__cap');
    const next = media && media.querySelector('.sangh__next');
    const peeks = next ? slides.map(s => {
      const pic = s.querySelector('picture').cloneNode(true);
      pic.querySelector('source').sizes = '(max-width:640px) 45vw, 22vw';
      const im = pic.querySelector('img'); im.alt = ''; im.removeAttribute('loading');
      pic.className = 'sangh__peek'; next.prepend(pic); return pic;
    }) : [];

    const go = n => {
      i = (n + slides.length) % slides.length;
      if (cap) cap.textContent = slides[i].dataset.cap || '';
      peeks.forEach((pc, k) => pc.classList.toggle('is-on', k === (i + 1) % slides.length));
      track.style.transform = `translate3d(${-i * 100}%,0,0)`;
      slides.forEach((s, k) => { s.classList.toggle('is-active', k === i); s.setAttribute('aria-hidden', k === i ? 'false' : 'true'); });
      dots.forEach((d, k) => { d.classList.toggle('is-active', k === i); if (k === i) d.setAttribute('aria-current', 'true'); else d.removeAttribute('aria-current'); });
    };
    const stop = () => { clearInterval(timer); timer = null; };
    const start = () => { stop(); if (!still && inView && !hover && !document.hidden) timer = setInterval(() => go(i + 1), DELAY); };

    dots.forEach((d, k) => d.addEventListener('click', () => { go(k); start(); }));
    if (next) next.addEventListener('click', () => { go(i + 1); start(); });
    slider.addEventListener('mouseenter', () => { hover = true; stop(); });
    slider.addEventListener('mouseleave', () => { hover = false; start(); });
    slider.addEventListener('focusin', () => { hover = true; stop(); });
    slider.addEventListener('focusout', () => { hover = false; start(); });
    document.addEventListener('visibilitychange', start);

    // Swipe on touch screens
    let x0 = null, y0 = null;
    slider.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; }, { passive: true });
    slider.addEventListener('touchend', e => {
      if (x0 === null) return;
      const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0;
      if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) { go(i + (dx < 0 ? 1 : -1)); start(); }
      x0 = null;
    }, { passive: true });

    // Load every photo as the section comes near, so no slide arrives blank
    new IntersectionObserver((es, o) => es.forEach(e => {
      if (!e.isIntersecting) return;
      slider.querySelectorAll('img').forEach(img => { img.loading = 'eager'; });
      o.disconnect();
    }), { rootMargin: '400px 0px' }).observe(slider);
    new IntersectionObserver(es => es.forEach(e => { inView = e.isIntersecting; start(); }), { threshold: 0.3 }).observe(slider);

    go(0);
  });

  /* ---------- Gallery: full-size viewer ---------- */
  const galBtns = [...document.querySelectorAll('.gal__btn')];
  if (galBtns.length) {
    const lb = document.createElement('div');
    lb.className = 'lbx'; lb.setAttribute('role', 'dialog'); lb.setAttribute('aria-modal', 'true'); lb.setAttribute('aria-label', 'Photo viewer');
    lb.innerHTML = '<button class="lbx__close" type="button" aria-label="Close">&times;</button><button class="lbx__prev" type="button" aria-label="Previous photo">&larr;</button><button class="lbx__next" type="button" aria-label="Next photo">&rarr;</button><figure><img class="lbx__img" alt="" /></figure><div class="lbx__bar"><p class="lbx__cap"></p><span class="lbx__num"></span></div>';
    document.body.appendChild(lb);
    const img = lb.querySelector('.lbx__img'), cap = lb.querySelector('.lbx__cap'), num = lb.querySelector('.lbx__num');
    let gi = 0, opener = null;
    const show = (n) => {
      gi = (n + galBtns.length) % galBtns.length; const b = galBtns[gi];
      img.src = b.dataset.full; img.alt = b.dataset.cap; cap.textContent = b.dataset.cap;
      num.textContent = String(gi + 1).padStart(2, '0') + ' / ' + String(galBtns.length).padStart(2, '0');
    };
    const open = (n) => { opener = document.activeElement; show(n); lb.classList.add('is-open'); root.classList.add('lbx-open'); lb.querySelector('.lbx__close').focus(); };
    const close = () => { lb.classList.remove('is-open'); root.classList.remove('lbx-open'); if (opener) opener.focus(); };
    galBtns.forEach((b, k) => b.addEventListener('click', () => open(k)));
    lb.querySelector('.lbx__close').addEventListener('click', close);
    lb.querySelector('.lbx__prev').addEventListener('click', () => show(gi - 1));
    lb.querySelector('.lbx__next').addEventListener('click', () => show(gi + 1));
    lb.addEventListener('click', (e) => { if (e.target === lb || e.target.tagName === 'FIGURE') close(); });
    document.addEventListener('keydown', (e) => {
      if (!lb.classList.contains('is-open')) return;
      if (e.key === 'Escape') close(); else if (e.key === 'ArrowLeft') show(gi - 1); else if (e.key === 'ArrowRight') show(gi + 1);
    });
    let lx = null;
    lb.addEventListener('touchstart', (e) => { lx = e.touches[0].clientX; }, { passive: true });
    lb.addEventListener('touchend', (e) => { if (lx === null) return; const dx = e.changedTouches[0].clientX - lx; if (Math.abs(dx) > 50) show(gi + (dx < 0 ? 1 : -1)); lx = null; }, { passive: true });
  }

  /* ---------- YouTube: featured video + latest uploads */
  const yt = document.querySelector('[data-yt]');
  if (yt) {
    const player = yt.querySelector('[data-yt-player]');
    const list = yt.querySelector('[data-yt-list]');
    let current = yt.dataset.main;
    const play = (id) => {
      current = id;
      player.innerHTML = '<iframe src="https://www.youtube-nocookie.com/embed/' + id +
        '?autoplay=1&rel=0" title="YouTube video" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>';
      player.classList.add('is-playing');
    };
    player.addEventListener('click', () => { if (!player.classList.contains('is-playing')) play(current); });
    const fmt = (d) => d ? new Date(d).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '';
    const esc = (t) => t.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    const render = (videos) => {
      list.innerHTML = videos.map((v) =>
        '<li class="yt__item"><button type="button" data-id="' + v.id + '">' +
        '<span class="yt__thumb"><img src="https://i.ytimg.com/vi/' + v.id + '/mqdefault.jpg" width="320" height="180" alt="" loading="lazy" decoding="async" />' +
        '<span class="yt__play yt__play--sm" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5.5v13l10.5-6.5z"/></svg></span></span>' +
        '<span class="yt__text"><strong>' + esc(v.title) + '</strong><time>' + fmt(v.published) + '</time></span></button></li>').join('');
      list.querySelectorAll('button').forEach((b) => b.addEventListener('click', () => {
        play(b.dataset.id);
        list.querySelectorAll('.yt__item').forEach((li) => li.classList.toggle('is-active', li.contains(b)));
        if (window.innerWidth < 900) player.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }));
    };
    const titleEl = yt.querySelector('[data-yt-title]');
    fetch('/api/latest-videos?main=' + yt.dataset.main)
      .then((r) => r.json())
      .then((d) => {
        if (d.mainTitle && titleEl) { titleEl.textContent = d.mainTitle; player.setAttribute('aria-label', 'Play video: ' + d.mainTitle); }
        const vids = (d.videos || []).filter((v) => v.id !== yt.dataset.main).slice(0, 3);
        if (vids.length) render(vids); else yt.classList.add('yt--solo');
      })
      .catch(() => yt.classList.add('yt--solo'));
  }

  /* ---------- Social media: latest post from each account ----------
     Laptop: the panel drops down below the bar and fills the screen.
     Tablet and phone: it slides up as a sheet, one account at a time. */
  const soc = document.querySelector('[data-soc]');
  if (soc) {
    const bar = soc.querySelector('[data-soc-bar]');
    const panel = soc.querySelector('[data-soc-panel]');
    const track = soc.querySelector('[data-soc-track]');
    const drag = soc.querySelector('[data-soc-drag]');
    const toggles = soc.querySelectorAll('[data-soc-toggle]');
    const tabs = [...soc.querySelectorAll('[data-soc-tab]')];
    const cards = [...soc.querySelectorAll('[data-soc-card]')];
    const sheetMq = window.matchMedia('(max-width: 1000px)');
    const LINK = { ig: 'https://www.instagram.com/byrbjp/', fb: 'https://www.facebook.com/BYRBJP', x: 'https://x.com/BYRBJP' };
    const NAME = { ig: 'Instagram', fb: 'Facebook', x: 'X' };
    const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    const bodyOf = (k) => soc.querySelector(`[data-soc-card="${k}"] [data-soc-body]`);
    const fmt = (iso) => { const d = new Date(iso); return isNaN(d) ? '' : d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }); };
    const logo = (k) => `<span class="soc__logo soc__logo--${k}" aria-hidden="true"><svg><use href="#i-${k}"/></svg></span>`;
    const empty = (k) => `<div class="soc__empty">${logo(k)}<p>See his latest posts on ${NAME[k]}.</p><a class="btn btn--primary" href="${LINK[k]}" target="_blank" rel="noopener">Open ${NAME[k]}</a></div>`;
    const post = (k, p) => `<a class="soc__post" href="${esc(p.url)}" target="_blank" rel="noopener">` +
      (p.image ? `<span class="soc__media"><img src="${esc(p.image)}" alt="" decoding="async" referrerpolicy="no-referrer" />` +
        (p.video ? '<span class="soc__play" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5.5v13l10.5-6.5z"/></svg></span>' : '') + '</span>' : '') +
      `<span class="soc__meta"><span class="soc__tag">Latest post</span>${p.date ? `<time datetime="${esc(p.date)}">${fmt(p.date)}</time>` : ''}</span>` +
      (p.text ? `<span class="soc__text" data-no-tr>${esc(p.text)}</span>` : '') +
      `<span class="soc__cta">View on ${NAME[k]}<span aria-hidden="true"> &rarr;</span></span></a>`;

    // The API answer is fetched as the section comes near, so it is ready on click.
    let dataP = null;
    const getData = () => dataP || (dataP = fetch('/api/social').then((r) => (r.ok ? r.json() : {})).catch(() => ({})));
    if ('IntersectionObserver' in window) {
      const io = new IntersectionObserver((es) => { if (es.some((e) => e.isIntersecting)) { getData(); io.disconnect(); } }, { rootMargin: '600px 0px' });
      io.observe(soc);
    }

    // Facebook without a key: Facebook's own page embed, sized to the card.
    const fbEmbed = () => {
      const b = bodyOf('fb');
      const w = Math.max(180, Math.min(500, Math.floor(b.clientWidth)));
      const h = Math.max(320, Math.floor(b.clientHeight));
      b.innerHTML = empty('fb') + `<div class="soc__embed"><iframe title="Latest posts on Facebook" width="${w}" height="${h}" scrolling="no" allow="encrypted-media" ` +
        `src="https://www.facebook.com/plugins/page.php?href=${encodeURIComponent(LINK.fb)}&tabs=timeline&width=${w}&height=${h}&small_header=true&adapt_container_width=true&hide_cover=true&show_facepile=false"></iframe></div>`;
    };
    // X needs no key: X's own embed shows the newest post.
    const xEmbed = () => {
      const b = bodyOf('x');
      b.innerHTML = `<div class="soc__x"><span class="soc__skel"></span><a class="twitter-timeline" data-chrome="noheader nofooter noborders transparent" data-dnt="true" data-tweet-limit="1" href="https://twitter.com/BYRBJP">Posts by @BYRBJP</a></div>`;
      const fail = () => { if (!b.querySelector('iframe')) b.innerHTML = empty('x'); };
      const go = () => { try { window.twttr.widgets.load(b); } catch (e) { fail(); } };
      if (window.twttr && window.twttr.widgets) go();
      else {
        const s = document.createElement('script');
        s.src = 'https://platform.twitter.com/widgets.js'; s.async = true; s.charset = 'utf-8';
        s.onload = go; s.onerror = fail; document.head.appendChild(s);
      }
      setTimeout(fail, 10000);
    };

    let loaded = false;
    const load = () => {
      if (loaded) return; loaded = true;
      xEmbed();
      getData().then((d) => {
        bodyOf('ig').innerHTML = d.instagram && d.instagram.url ? post('ig', d.instagram) : empty('ig');
        if (d.facebook && d.facebook.url) bodyOf('fb').innerHTML = post('fb', d.facebook); else fbEmbed();
        soc.querySelectorAll('.soc__media img').forEach((im) => im.addEventListener('error', () => im.parentNode.remove(), { once: true }));
      });
    };

    let lastFocus = null;
    const setOpen = (on) => {
      if (on === soc.classList.contains('is-open')) return;
      const sheet = sheetMq.matches;
      soc.style.setProperty('--soc-bar', bar.offsetHeight + 'px');
      soc.classList.toggle('is-open', on);
      panel.inert = !on;
      toggles.forEach((t) => t.setAttribute('aria-expanded', String(on)));
      document.documentElement.classList.toggle('soc-lock', on && sheet);
      document.documentElement.classList.toggle('soc-open', on && !sheet);
      if (on) {
        lastFocus = document.activeElement;
        if (!sheet) window.scrollTo({ top: soc.getBoundingClientRect().top + window.scrollY, behavior: 'smooth' });
        else setTimeout(() => soc.querySelector('.soc__close').focus({ preventScroll: true }), 80);
        // On a laptop, wait for the panel to finish opening so the embeds get their full size.
        setTimeout(load, sheet ? 60 : 760);
      } else if (sheet && lastFocus) lastFocus.focus({ preventScroll: true });
    };
    toggles.forEach((t) => t.addEventListener('click', () => setOpen(!soc.classList.contains('is-open'))));
    soc.querySelectorAll('[data-soc-close]').forEach((c) => c.addEventListener('click', () => setOpen(false)));
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') setOpen(false); });
    sheetMq.addEventListener('change', () => setOpen(false));

    // Sheet: tabs and swipe between the three accounts
    const step = () => (cards[1].offsetLeft - cards[0].offsetLeft) || 1;
    tabs.forEach((t, i) => t.addEventListener('click', () => track.scrollTo({ left: step() * i, behavior: 'smooth' })));
    track.addEventListener('scroll', () => {
      if (!sheetMq.matches) return;
      const i = Math.min(cards.length - 1, Math.max(0, Math.round(track.scrollLeft / step())));
      tabs.forEach((t, j) => t.setAttribute('aria-pressed', String(i === j)));
    }, { passive: true });

    // Sheet: drag the top bar down to close
    let y0 = null, dy = 0;
    drag.addEventListener('touchstart', (e) => { y0 = e.touches[0].clientY; dy = 0; panel.style.transition = 'none'; }, { passive: true });
    drag.addEventListener('touchmove', (e) => {
      if (y0 === null) return;
      dy = Math.max(0, e.touches[0].clientY - y0);
      panel.style.transform = `translateY(${dy}px)`;
    }, { passive: true });
    drag.addEventListener('touchend', () => {
      panel.style.transition = ''; panel.style.transform = '';
      if (dy > 90) setOpen(false);
      y0 = null;
    });
  }

  /* ---------- Misc ---------- */
  const yearEl = document.getElementById('year'); if (yearEl) yearEl.textContent = new Date().getFullYear();
})();

/* ===== Development report viewer ===== */
(() => {
  const modal = document.getElementById('report');
  if (!modal) return;
  const REPORTS = {
    development: { dir: 'assets/report', title: 'Development Report', eyebrow: 'Shivamogga City & Shivamogga Rural', pages: { en: 5, kn: 5 } },
    constituency: { dir: 'assets/constituency', title: 'Constituency Development Report', eyebrow: 'Shivamogga Lok Sabha · All 8 segments', v: 3, pages: { en: 19, kn: 20 } },
    'seg-shivamogga': { dir: 'assets/segments/shivamogga', title: 'Shivamogga Development Report', eyebrow: 'Shivamogga Lok Sabha · Assembly segment', v: 3, pages: { en: 5, kn: 5 } },
    'seg-rural': { dir: 'assets/segments/rural', title: 'Shivamogga Rural Development Report', eyebrow: 'Shivamogga Lok Sabha · Assembly segment', v: 3, pages: { en: 5, kn: 5 } },
    'seg-bhadravati': { dir: 'assets/segments/bhadravati', title: 'Bhadravati Development Report', eyebrow: 'Shivamogga Lok Sabha · Assembly segment', pages: { en: 3, kn: 3 } },
    'seg-shikaripura': { dir: 'assets/segments/shikaripura', title: 'Shikaripura Development Report', eyebrow: 'Shivamogga Lok Sabha · Assembly segment', pages: { en: 4, kn: 4 } },
    'seg-sorab': { dir: 'assets/segments/sorab', title: 'Sorab Development Report', eyebrow: 'Shivamogga Lok Sabha · Assembly segment', pages: { en: 2, kn: 2 } },
    'seg-sagar': { dir: 'assets/segments/sagar', title: 'Sagar Development Report', eyebrow: 'Shivamogga Lok Sabha · Assembly segment', pages: { en: 4, kn: 4 } },
    'seg-tirthahalli': { dir: 'assets/segments/tirthahalli', title: 'Tirthahalli Development Report', eyebrow: 'Shivamogga Lok Sabha · Assembly segment', v: 3, pages: { en: 3, kn: 3 } },
    'seg-byndoor': { dir: 'assets/segments/byndoor', title: 'Byndoor Development Report', eyebrow: 'Shivamogga Lok Sabha · Assembly segment', v: 3, pages: { en: 3, kn: 3 } },
    milestones: { dir: 'assets/milestones', v: 2, title: 'Milestone Report', eyebrow: 'Shivamogga · 2009–2026', pages: { en: 25, kn: 26 } }
  };
  // "Every investment in detail" pages, stored once per segment and appended to the reports below
  const DETAILS = { part: 1, shivamogga: 9, rural: 3, bhadravati: 4, shikaripura: 5, sorab: 3, sagar: 5, tirthahalli: 6, byndoor: 6 };
  const SEGS = ['shivamogga', 'rural', 'bhadravati', 'shikaripura', 'sorab', 'sagar', 'tirthahalli', 'byndoor'];
  REPORTS.development.more = ['shivamogga', 'rural'];
  REPORTS.constituency.more = ['part'].concat(SEGS);
  SEGS.forEach(s => { REPORTS['seg-' + s].more = [s]; });
  function pageList() {
    const list = [];
    const n = report.pages[lang] || 0;
    for (let i = 1; i <= n; i++) list.push(report.dir + '/' + lang + '/page-' + String(i).padStart(2, '0') + '.webp' + (report.v ? '?v=' + report.v : ''));
    if (n) (report.more || []).forEach(s => {
      for (let i = 1; i <= DETAILS[s]; i++) list.push('assets/details/' + s + '/' + lang + '/page-' + String(i).padStart(2, '0') + '.webp');
    });
    return list;
  }
  let report = REPORTS.development, reportKey = null;
  const titleEl = modal.querySelector('.report__title');
  const eyebrowEl = modal.querySelector('.report__eyebrow');
  const emptyEl = modal.querySelector('.report__empty');
  const countEl = modal.querySelector('.report__count');
  const root = document.documentElement;
  const scroller = modal.querySelector('.report__scroll');
  const pagesEl = modal.querySelector('.report__pages');
  const langWrap = modal.querySelector('.report__lang');
  const langBtns = [...langWrap.querySelectorAll('[data-lang]')];
  const pageNow = modal.querySelector('[data-report-page]');
  const pageTotal = modal.querySelector('[data-report-total]');
  const bar = modal.querySelector('.report__progress span');
  const panel = modal.querySelector('.report__panel');
  let lang = 'en', lastFocus = null, closeTimer = null;

  const loadObs = new IntersectionObserver(entries => {
    entries.forEach(e => {
      if (!e.isIntersecting) return;
      const img = e.target.querySelector('img');
      if (img && !img.src) img.src = img.dataset.src;
      loadObs.unobserve(e.target);
    });
  }, { root: scroller, rootMargin: '150% 0px' });

  function render() {
    loadObs.disconnect();
    const list = pageList(), n = list.length;
    emptyEl.hidden = n > 0;
    countEl.style.visibility = n > 0 ? '' : 'hidden';
    const frag = document.createDocumentFragment();
    for (let i = 1; i <= n; i++) {
      const fig = document.createElement('figure');
      fig.className = 'report__page';
      const img = document.createElement('img');
      img.alt = (lang === 'kn' ? 'Kannada' : 'English') + ' report, page ' + i + ' of ' + n;
      img.dataset.src = list[i - 1];
      img.decoding = 'async';
      img.draggable = false;
      img.addEventListener('load', () => img.classList.add('is-loaded'), { once: true });
      fig.appendChild(img);
      frag.appendChild(fig);
    }
    pagesEl.replaceChildren(frag);
    pagesEl.querySelectorAll('.report__page').forEach(f => loadObs.observe(f));
    pageTotal.textContent = n;
    scroller.scrollTop = 0;
    update();
  }

  function update() {
    const max = scroller.scrollHeight - scroller.clientHeight;
    const p = max > 0 ? scroller.scrollTop / max : 0;
    bar.style.transform = 'scaleX(' + p + ')';
    const figs = pagesEl.children;
    const mid = scroller.scrollTop + scroller.clientHeight * 0.4;
    let cur = 1;
    for (let i = 0; i < figs.length; i++) { if (figs[i].offsetTop <= mid) cur = i + 1; else break; }
    pageNow.textContent = cur;
  }
  scroller.addEventListener('scroll', () => requestAnimationFrame(update), { passive: true });

  function setLang(next) {
    if (next === lang) return;
    lang = next;
    langWrap.dataset.active = lang;
    langBtns.forEach(b => b.setAttribute('aria-checked', String(b.dataset.lang === lang)));
    pagesEl.classList.add('is-swapping');
    setTimeout(() => { render(); requestAnimationFrame(() => pagesEl.classList.remove('is-swapping')); }, 280);
  }
  langBtns.forEach(b => b.addEventListener('click', () => setLang(b.dataset.lang)));
  modal.querySelectorAll('[data-lang-switch]').forEach(b => b.addEventListener('click', () => setLang(b.dataset.langSwitch)));
  langWrap.addEventListener('keydown', e => {
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
    e.preventDefault();
    const next = lang === 'en' ? 'kn' : 'en';
    setLang(next);
    langBtns.find(b => b.dataset.lang === next).focus();
  });

  function open(e) {
    clearTimeout(closeTimer);
    lastFocus = document.activeElement;
    const key = (e && e.currentTarget.dataset.reportOpen) || 'development';
    if (key !== reportKey) {
      reportKey = key;
      report = REPORTS[key] || REPORTS.development;
      titleEl.textContent = report.title;
      eyebrowEl.textContent = report.eyebrow;
      if (!report.pages[lang]) { lang = 'en'; langWrap.dataset.active = 'en'; langBtns.forEach(b => b.setAttribute('aria-checked', String(b.dataset.lang === 'en'))); }
      render();
    }
    // Buttons can ask for a language and a starting page (data-report-lang, data-report-start)
    const ds = (e && e.currentTarget && e.currentTarget.dataset) || {};
    if (ds.reportLang && report.pages[ds.reportLang] && ds.reportLang !== lang) {
      lang = ds.reportLang;
      langWrap.dataset.active = lang;
      langBtns.forEach(b => b.setAttribute('aria-checked', String(b.dataset.lang === lang)));
      render();
    }
    const startPage = +ds.reportStart || 1;
    modal.hidden = false;
    root.classList.add('report-open');
    if (startPage > 1) requestAnimationFrame(() => {
      const f = pagesEl.children[startPage - 1];
      if (f) scroller.scrollTop = f.offsetTop - 16;
    });
    requestAnimationFrame(() => requestAnimationFrame(() => modal.classList.add('is-open')));
    modal.querySelector('.report__close').focus({ preventScroll: true });
    update();
  }
  function close() {
    modal.classList.remove('is-open');
    root.classList.remove('report-open');
    closeTimer = setTimeout(() => { modal.hidden = true; }, 450);
    if (lastFocus) lastFocus.focus({ preventScroll: true });
  }
  document.querySelectorAll('[data-report-open]').forEach(b => b.addEventListener('click', open));
  modal.querySelectorAll('[data-report-close]').forEach(b => b.addEventListener('click', close));
  document.addEventListener('keydown', e => {
    if (modal.hidden) return;
    if (e.key === 'Escape') close();
    if (e.key === 'Tab') {
      const f = [...panel.querySelectorAll('button, [tabindex="0"]')].filter(el => el.offsetParent !== null);
      const first = f[0], last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  });
  modal.addEventListener('contextmenu', e => { if (e.target.tagName === 'IMG') e.preventDefault(); });

})();

/* Explore the Lok Sabha: segment card on the homepage 3D map.
   Pointer: hover a segment. Touch: tap a segment or a chip to select it, tap again to open its report. */
(function () {
  'use strict';
  var sec = document.querySelector('.lsx');
  if (!sec) return;
  var D = {
    shivamogga: ['Shivamogga', '₹2,398.80 crore', '26 works with Shivamogga Rural: the airport, Smart City, the ESI hospital and the Kotegangur coaching depot.'],
    rural: ['Shivamogga Rural', '₹2,398.80 crore', '26 works with Shivamogga city: lift irrigation from the Tunga, the Tyavarekoppa safari and new rail overbridges.'],
    bhadravati: ['Bhadravati', '₹1,509.62 crore', '4 works, among them the RAF battalion at Bullapura and the Akashvani upgrade.'],
    shikaripura: ['Shikaripura', '₹2,323.29 crore', '6 works: the new Shivamogga–Shikaripura–Ranebennur line and water for 290 tanks.'],
    sorab: ['Sorab', '₹406.50 crore', '3 works: the Moodi and Muguru lift schemes that fill tanks from the Varada.'],
    sagar: ['Sagar', '₹1,959.27 crore', '9 works: the Sigandur cable-stayed bridge, the Talaguppa line and Jog Falls.'],
    tirthahalli: ['Tirthahalli', '₹1,199.12 crore', '13 works: NH-169 bridges and bypasses, and the Malgudi Museum at Arasalu.'],
    byndoor: ['Byndoor', '₹1,343.21 crore', '14 works: harbours at Kodery and Gangolli, lift irrigation and coastal roads.']
  };
  var card = sec.querySelector('[data-lsx-card]'), k = sec.querySelector('[data-lsx-k]'), v = sec.querySelector('[data-lsx-v]'), d = sec.querySelector('[data-lsx-d]');
  var link = sec.querySelector('[data-lsx-a]'), chips = sec.querySelector('[data-lsx-chips]');
  var more = sec.querySelector('[data-lsx-more]'), pop = sec.querySelector('[data-lsx-pop]');
  function closePop() { if (!pop || pop.hidden) return; pop.hidden = true; more.setAttribute('aria-expanded', 'false'); more.firstChild.nodeValue = 'Read more '; card.classList.remove('is-open'); }
  function fitMore() {
    if (!more) return;
    closePop();
    more.hidden = d.scrollHeight <= d.clientHeight + 1;
  }
  if (more) {
    more.addEventListener('click', function (e) {
      e.stopPropagation();
      if (!pop.hidden) { closePop(); return; }
      pop.textContent = d.textContent; pop.hidden = false; more.setAttribute('aria-expanded', 'true'); more.firstChild.nodeValue = 'Read less '; card.classList.add('is-open');
    });
    document.addEventListener('click', function (e) { if (!card.contains(e.target)) closePop(); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closePop(); });
    window.addEventListener('resize', fitMore);
  }
  var segs = sec.querySelectorAll('.lsm__seg');
  var base = null, held = null;
  var touch = window.matchMedia('(hover: none)');
  var kn = function () { return document.documentElement.lang === 'kn'; };
  var nameOf = function (s) { var t = sec.querySelector('.lsm__lab[data-seg="' + s + '"] text'); return kn() && t ? t.getAttribute('data-kn') : D[s][0]; };

  if (chips) {
    chips.innerHTML = Object.keys(D).map(function (s) { return '<button type="button" class="lsx__chip" data-seg="' + s + '" aria-pressed="false">' + D[s][0] + '</button>'; }).join('');
    chips.addEventListener('click', function (e) {
      var b = e.target.closest('.lsx__chip'); if (!b) return;
      hold(held === b.dataset.seg ? null : b.dataset.seg);
    });
  }

  function show(s) {
    if (s && !base) base = [k.textContent, v.textContent, d.textContent];
    sec.className = sec.className.replace(/\s?is-seg-\w+/g, '');
    segs.forEach(function (a) { a.classList.toggle('is-on', a.dataset.seg === s); });
    if (chips) chips.querySelectorAll('.lsx__chip').forEach(function (b) { var on = b.dataset.seg === s; b.classList.toggle('is-on', on); b.setAttribute('aria-pressed', on); });
    if (!s) {
      if (base) { k.textContent = base[0]; v.textContent = base[1]; d.textContent = base[2]; base = null; }
      card.classList.remove('is-on'); if (link) link.hidden = true; fitMore(); return;
    }
    sec.classList.add('is-seg-' + s);
    k.textContent = nameOf(s); v.textContent = D[s][1]; d.textContent = D[s][2];
    card.classList.add('is-on');
    if (link) { link.hidden = false; link.href = 'report-' + s + '.html'; }
    fitMore();
  }
  function hold(s) {
    held = s; show(s);
    if (s && chips) { var c = chips.querySelector('[data-seg="' + s + '"]'); if (c) chips.scrollTo({ left: c.offsetLeft - chips.clientWidth / 2 + c.offsetWidth / 2, behavior: 'smooth' }); }
  }

  segs.forEach(function (a) {
    a.addEventListener('mouseenter', function () { if (!touch.matches && held !== a.dataset.seg) hold(a.dataset.seg); });
    a.addEventListener('focus', function () { if (held !== a.dataset.seg) hold(a.dataset.seg); });
    a.addEventListener('click', function (e) {
      // on touch screens the first tap selects, the second opens the report
      if (touch.matches && held !== a.dataset.seg) { e.preventDefault(); hold(a.dataset.seg); }
    });
  });
})();
