/* Pragati Patra: the MP's video series on the development of Shivamogga Lok Sabha.
   On load it asks /api/pragati for the channel's current "ಪ್ರಗತಿ ಪತ್ರ" videos, adds any new
   episode to the list, then plays the latest one (muted, as browsers require for autoplay)
   and moves on to the next when it ends. */
(function () {
  'use strict';
  var root = document.querySelector('[data-pp]');
  if (!root) return;

  var SEG = {
    shivamogga: 'Shivamogga', rural: 'Shivamogga Rural', bhadravati: 'Bhadravati', shikaripura: 'Shikaripura',
    sorab: 'Sorab', sagar: 'Sagar', tirthahalli: 'Tirthahalli', byndoor: 'Byndoor'
  };
  var ALL = Object.keys(SEG);

  // n: episode number (0 = trailer). kn: Kannada title as on YouTube. Figures are those the episode shows.
  var EPISODES = [
    { n: 0, id: 'Y37s5_I5OOM', len: '0:29', cover: 'ep-00', en: 'The series begins',
      kn: '\'ಪ್ರಗತಿ ಪತ್ರ\' ಸಂಚಿಕೆಗಳು ನನ್ನ ಸಾಮಾಜಿಕ ಮಾಧ್ಯಮ ಪುಟಗಳಲ್ಲಿ ನಾಳೆಯಿಂದ ಪ್ರಸಾರವಾಗಲಿದೆ',
      sum: 'A short trailer announcing Pragati Patra, a series of short episodes on what has been done for Shivamogga Lok Sabha constituency, released on the MP\'s social media pages from 25 March 2024.',
      facts: [['19', 'episodes, one subject each'], ['8', 'assembly segments covered']], segs: ALL },
    { n: 1, id: 'E47lVzKt8gM', len: '0:42', cover: 'ep-01', en: 'Roads across the constituency',
      kn: 'ಶಿವಮೊಗ್ಗ ಲೋಕಸಭಾ ಕ್ಷೇತ್ರದ ರಸ್ತೆ ಅಭಿವೃದ್ಧಿಗೆ ನೀಡಿದ ಪ್ರಮುಖ ಕೊಡುಗೆಗಳು',
      sum: 'The major road works of the constituency. The episode leads with NH-206, where the 39 km stretch from Shivamogga to Anandapura is being made four-lane at a cost of ₹653 crore, part of the wider upgrade of the highways that link the Malnad to the rest of the State.',
      facts: [['₹653 crore', 'Shivamogga–Anandapura four-lane'], ['39 km', 'on NH-206']], segs: ['shivamogga', 'rural', 'sagar'] },
    { n: 2, id: 'bWx0n64DzEM', len: '0:29', cover: 'ep-02', en: 'A ₹449 crore airport for the Malnad',
      kn: 'ಮಲೆನಾಡಿನ ಜನತೆಗಾಗಿ ₹449 ಕೋಟಿ ವೆಚ್ಚದ ಸುಸಜ್ಜಿತ ವಿಮಾನ ನಿಲ್ದಾಣ',
      sum: 'Rashtrakavi Kuvempu Airport at Sogane, built for ₹449 crore and inaugurated by Prime Minister Narendra Modi on 27 February 2023. In its first year it handled 288 flights, 560 in all, putting Shivamogga directly on the country\'s air map.',
      facts: [['₹449 crore', 'cost of the airport'], ['288', 'flights in the first year'], ['27 Feb 2023', 'inaugurated']], segs: ['rural', 'shivamogga'] },
    { n: 3, id: 'OxCrRRe9h-4', len: '0:35', cover: 'ep-03', en: 'New bridges across the constituency',
      kn: 'ಶಿವಮೊಗ್ಗ ಲೋಕಸಭಾ ಕ್ಷೇತ್ರದ ವಿವಿಧೆಡೆ ನಿರ್ಮಾಣಗೊಂಡ ನೂತನ ಸೇತುವೆಗಳು',
      sum: 'New bridges built in different parts of the constituency. Among them, the bridge over the Tunga at Tirthahalli, built with a bypass road for ₹55.62 crore, takes through traffic out of the town and gives the river a second crossing.',
      facts: [['₹55.62 crore', 'Tunga bridge and bypass, Tirthahalli']], segs: ['tirthahalli', 'sagar', 'byndoor'] },
    { n: 4, id: 'pt8Q9MRvbzY', len: '0:30', cover: 'ep-04', en: 'Smart City projects for Shivamogga',
      kn: '\'ಸ್ಮಾರ್ಟ್ ಸಿಟಿ\' ಯೋಜನೆ ಅಡಿಯಲ್ಲಿ ಶಿವಮೊಗ್ಗ ನಗರಕ್ಕೆ ಸ್ಮಾರ್ಟ್ ಯೋಜನೆಗಳು',
      sum: 'Projects for Shivamogga city under the Smart City Mission: 73 projects worth about ₹990 crore, among them a ₹30 crore multi-level car park at Shivappa Nayaka Circle, new streets and public spaces.',
      facts: [['₹990 crore', '73 Smart City projects'], ['₹30 crore', 'multi-level parking, Shivappa Nayaka Circle']], segs: ['shivamogga'] },
    { n: 5, id: 'w-wv28V8MNw', len: '0:30', cover: 'ep-05', en: 'An RAF battalion for peace and order',
      kn: 'ಆರ್‍ಎಎಫ್ ಬಟಾಲಿಯನ್ ಸ್ಥಾಪನೆ ಮೂಲಕ ಶಾಂತಿ ಸುವ್ಯವಸ್ಥೆಗೆ ಮಹತ್ವದ ಕೊಡುಗೆ',
      sum: 'A Rapid Action Force battalion set up near Bullapura in Bhadravati at a total cost of ₹230 crore. The force covers several states and strengthens peace and public order across the region.',
      facts: [['₹230 crore', 'total cost'], ['50.29 ha', 'campus at Bullapura']], segs: ['bhadravati'] },
    { n: 6, id: 'RqcvcHvbbw8', len: '0:34', cover: 'ep-06', en: 'Standing with people in hard times',
      kn: 'ವಿವಿಧ ಸಂದರ್ಭಗಳಲ್ಲಿ ಜನತೆಗೆ ನೆರವಾದ ಸಾರ್ಥಕ ಕ್ಷಣಗಳು',
      sum: 'Moments of help when people needed it: tricycles for 32 people with disabilities, and Ayushman Bharat health cards for 1.74 lakh people, handed out on the birthdays of Shri Atal Bihari Vajpayee and Shri B.S. Yediyurappa.',
      facts: [['1.74 lakh', 'Ayushman Bharat cards'], ['32', 'tricycles for people with disabilities']], segs: ALL },
    { n: 7, id: '4R7qBG0zKII', len: '0:34', cover: 'ep-07', en: 'Putting the MP fund to good use',
      kn: 'ಶಿವಮೊಗ್ಗ ಲೋಕಸಭಾ ಕ್ಷೇತ್ರದ ಅಭಿವೃದ್ಧಿಗಾಗಿ ಸಂಸದರ ಸ್ಥಳೀಯ ಪ್ರದೇಶಾಭಿವೃದ್ಧಿ ನಿಧಿಯ ಸದ್ವಿನಿಯೋಗ',
      sum: 'How the MP\'s Local Area Development fund has been spent: 93 bus shelters for ₹3.48 crore, 87 roads and more for ₹5.57 crore, and high-mast lights in towns and villages across the constituency.',
      facts: [['93', 'bus shelters, ₹3.48 crore'], ['87', 'roads and more, ₹5.57 crore']], segs: ALL },
    { n: 8, id: 'vaQxqmCHksM', len: '0:21', cover: 'ep-08', en: 'A Passport Seva Kendra at home',
      kn: 'ಜನರು ಪಾಸ್‌ಪೋರ್ಟ್ ಸೇವೆಗಳಿಗಾಗಿ ಊರುಗಳಿಗೆ ಅಲೆಯುವುದನ್ನು ತಪ್ಪಿಸಿದ ಪಾಸ್‌ಪೋರ್ಟ್ ಸೇವಾಕೇಂದ್ರ',
      sum: 'The Passport Seva Kendra in Shivamogga ended the long trips to Bengaluru, Mangaluru and Hubballi for a passport. More than 50,000 people have received their passports through it.',
      facts: [['50,000+', 'passports issued']], segs: ['shivamogga'] },
    { n: 9, id: 'ddQ4WefVZK8', len: '0:30', cover: 'ep-09', en: 'Akashvani Bhadravati upgraded to 10 kW',
      kn: 'ಶಿವಮೊಗ್ಗದಿಂದ 150 ಕಿಮೀ ತಲುಪುವಂತೆ ಭದ್ರಾವತಿಯ ಆಕಾಶವಾಣಿ ಕೇಂದ್ರದ ಸಾಮರ್ಥ್ಯ 10KWಗೆ ಉನ್ನತೀಕರಣ',
      sum: 'The Akashvani station at Bhadravati has a new 10 kW transmitter, a project of about ₹9.62 crore, so that its broadcasts reach about 150 km from Shivamogga: news, weather and farm programmes in Kannada for the whole region.',
      facts: [['10 kW', 'new FM transmitter'], ['150 km', 'reach'], ['₹9.62 crore', 'project cost']], segs: ['bhadravati'] },
    { n: 10, id: 'Ng-AUOGIRH8', len: '0:34', cover: 'ep-10', en: 'Irrigation for the farmers',
      kn: 'ಅನ್ನದಾತರ ನೆಮ್ಮದಿಗಾಗಿ ಶಿವಮೊಗ್ಗ ಲೋಕಸಭಾ ಕ್ಷೇತ್ರದ ವಿವಿಧೆಡೆ ಹಲವು ನೀರಾವರಿ ಯೋಜನೆಗಳು',
      sum: 'Irrigation schemes across the constituency for the peace of mind of its farmers. The Hosahalli lift scheme fills 75 tanks with water from the Tunga for ₹250 crore, and the Siddapura lift irrigation scheme in Byndoor costs ₹165 crore.',
      facts: [['₹250 crore', 'Hosahalli lift, 75 tanks'], ['₹165 crore', 'Siddapura lift irrigation']], segs: ['rural', 'byndoor', 'shikaripura', 'sorab'] },
    { n: 11, id: '8VQixeXxUXg', len: '0:34', cover: 'ep-11', en: 'Better schools and health care',
      kn: 'ಶಿವಮೊಗ್ಗ ಲೋಕಸಭಾ ಕ್ಷೇತ್ರದ ಶಿಕ್ಷಣ ಹಾಗೂ ಆರೋಗ್ಯ ವಲಯದ ಸುಧಾರಣೆಗೆ ನೀಡಿದ ಪ್ರಮುಖ ಕೊಡುಗೆಗಳು',
      sum: 'Key contributions to education and health: a ₹15 crore mother and child hospital at Shikaripura, ₹4.50 crore from the PM\'s National Relief Fund for the treatment of more than 150 patients, and new campuses such as the Rashtriya Raksha University in Shivamogga.',
      facts: [['₹15 crore', 'mother and child hospital, Shikaripura'], ['150+', 'patients helped, ₹4.50 crore']], segs: ['shikaripura', 'shivamogga', 'rural'] },
    { n: 12, id: 'w55ozJGtbAA', len: '0:34', cover: 'ep-12', en: 'Tourist spots made more inviting',
      kn: 'ಹಲವು ಪ್ರವಾಸಿ ತಾಣಗಳ ಮೂಲಸೌಕರ್ಯಗಳ ಅಭಿವೃದ್ಧಿಯಿಂದಾಗಿ ಮನಮೋಹಕವಾದ ಶಿವಮೊಗ್ಗ ಲೋಕಸಭಾ ಕ್ಷೇತ್ರ',
      sum: 'Better facilities at the constituency\'s tourist spots, from ₹5 crore for the lion and tiger safari and animal enclosures at Tyavarekoppa near Shivamogga to new amenities at Jog Falls and the Akkamahadevi birthplace at Udutadi.',
      facts: [['₹5 crore', 'Tyavarekoppa lion and tiger safari']], segs: ['shivamogga', 'sagar', 'shikaripura'] },
    { n: 13, id: '1gyg-s2kLmo', len: '0:34', cover: 'ep-13', en: 'A stronger rail service',
      kn: 'ಶಿವಮೊಗ್ಗ ಲೋಕಸಭಾ ಕ್ಷೇತ್ರದ ಸದೃಢವಾದ ರೈಲ್ವೆ ಸೇವೆ',
      sum: 'A stronger rail network for the constituency: the Shivamogga–Talaguppa line converted to broad gauge for ₹280 crore, and the new Shivamogga–Shikaripura–Ranebennur line, a ₹994.47 crore project that links the Malnad to north Karnataka.',
      facts: [['₹994.47 crore', 'Shivamogga–Shikaripura–Ranebennur line'], ['₹280 crore', 'Shivamogga–Talaguppa broad gauge']], segs: ['shikaripura', 'sagar', 'shivamogga'] },
    { n: 14, id: 'D_lwwlmp434', len: '0:30', cover: 'ep-14', en: 'Arasalu station becomes the Malgudi Museum',
      kn: 'ಆಕರ್ಷಕವಾದ \'ಮಾಲ್ಗುಡಿ ಮ್ಯೂಸಿಯಂ\' ಆಗಿ ಪರಿವರ್ತನೆಗೊಂಡಿರುವ ಅರಸಾಳು ರೈಲು ನಿಲ್ದಾಣ',
      sum: 'Arasalu, the station where Malgudi Days was filmed, has been turned into the Malgudi Museum. The platform was extended for ₹1.86 crore and old railway coaches now serve as a bright canteen for visitors.',
      facts: [['₹1.86 crore', 'platform extension'], ['Malgudi Days', 'the station from the TV series']], segs: ['tirthahalli'] },
    { n: 15, id: 'XBQWJzQud3U', len: '0:29', cover: 'ep-15', en: 'Harbours for Byndoor\'s fishermen',
      kn: 'ಬೈಂದೂರು ಕ್ಷೇತ್ರದ ಮೀನುಗಾರರ ಹಿತರಕ್ಷಣೆಗಾಗಿ ಹಲವು ಬಂದರುಗಳ ಸಮಗ್ರ ಅಭಿವೃದ್ಧಿ',
      sum: 'Several harbours on the Byndoor coast developed for the welfare of its fishermen: a mini harbour at Kodery for ₹63 crore and the modernisation of the harbour at Gangolli for ₹22 crore.',
      facts: [['₹63 crore', 'mini harbour at Kodery'], ['₹22 crore', 'Gangolli harbour modernised']], segs: ['byndoor'] },
    { n: 16, id: 'CptmKBgDpHk', len: '0:33', cover: 'ep-16', en: 'The Sigandur cable-stayed bridge',
      kn: 'ಶ್ರೀ ಚೌಡೇಶ್ವರಿ ದೇವಿಯ ಭಕ್ತರ ಅನುಕೂಲಕ್ಕಾಗಿ ದೇಶದ ಎರಡನೇ ಅತಿದೊಡ್ಡ ಕೇಬಲ್‌ ಆಧಾರಿತ ಸೇತುವೆ',
      sum: 'For the devotees of Sri Chowdeshwari Devi at Sigandur and the island villages around it, a cable-stayed bridge across the Sharavathi backwaters, the second longest of its kind in the country. It is 2.25 km long, cost ₹423.15 crore and opened on 14 July 2025.',
      facts: [['2.25 km', 'across the Sharavathi backwaters'], ['₹423.15 crore', 'cost'], ['14 Jul 2025', 'opened']], segs: ['sagar'] },
    { n: 17, id: 'LtQq4jCWpfs', len: '0:30', cover: 'ep-17', en: 'Sports facilities for young athletes',
      kn: 'ಕ್ರೀಡಾಪಟುಗಳಿಗೆ ಹೆಚ್ಚಿನ ಪ್ರೋತ್ಸಾಹ ನೀಡಲು ಕ್ರೀಡಾ ಮೂಲಸೌಕರ್ಯಗಳ ಅಭಿವೃದ್ಧಿಗೆ ಆದ್ಯತೆ',
      sum: 'Sports facilities to encourage young athletes: Khelo India indoor stadiums at Shiralakoppa and at the first grade college in Shikaripura, built for ₹3.5 crore, and an indoor stadium in Shivamogga.',
      facts: [['₹3.5 crore', 'Khelo India indoor stadiums']], segs: ['shikaripura', 'shivamogga'] },
    { n: 18, id: 'Ae5zq1U0jwM', len: '0:30', cover: 'ep-18', en: 'Community halls for every occasion',
      kn: 'ಧಾರ್ಮಿಕ, ಸಾಂಸ್ಕೃತಿಕ, ಸಾಮಾಜಿಕ ಕಾರ್ಯಕ್ರಮಗಳಿಗೆ ಅನುಕೂಲವಾಗುವಂತೆ ಸುಸಜ್ಜಿತ ಸಮುದಾಯ ಭವನಗಳು',
      sum: 'Well-equipped community halls in towns and villages across the constituency, so that religious, cultural and social events have a proper place to gather.',
      facts: [['118', 'community halls'], ['63', 'already completed']], segs: ALL },
    { n: 19, id: 'CV69SnlHaHA', len: '0:30', cover: 'ep-19', en: 'Roads for Byndoor\'s fishing villages',
      kn: 'ಬೈಂದೂರು ವಿಧಾನಸಭಾ ಕ್ಷೇತ್ರದ ಮೀನುಗಾರರ ಹಿತರಕ್ಷಣೆಗಾಗಿ ರಸ್ತೆಗಳ ಅಭಿವೃದ್ಧಿಗೆ ಆದ್ಯತೆ',
      sum: 'Roads for the fishing villages of Byndoor: the Kanchagodu fisheries road developed with a new drain for ₹1.34 crore, and the cross road from Edatrekodu to Shiroor Pete Dombe for ₹1.8 crore.',
      facts: [['₹1.34 crore', 'Kanchagodu fisheries road'], ['₹1.8 crore', 'Edatrekodu–Shiroor cross road']], segs: ['byndoor'] }
  ];

  var listEl = root.querySelector('[data-pp-list]');
  var frameEl = root.querySelector('[data-pp-frame]');
  var infoEl = root.querySelector('[data-pp-info]');
  var statusEl = root.querySelector('[data-pp-status]');
  var countEls = document.querySelectorAll('[data-pp-count]');
  var phone = window.matchMedia('(max-width: 700px)');
  var cur = 0, player = null, apiReady = !!(window.YT && window.YT.Player), queued = null;

  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var label = function (e) { return e.n ? 'Episode ' + e.n : 'Trailer'; };
  // every episode has a cover in the same pattern: its own picture, or the series' universal cover
  var cover = function (e, sm) { return 'assets/img/pragati/' + (e.cover || 'universal') + (sm ? '-sm' : '') + '.webp'; };

  // newest first; the trailer last
  function sort() { EPISODES.sort(function (a, b) { return (b.n || -1) - (a.n || -1); }); }

  function renderList() {
    listEl.innerHTML = EPISODES.map(function (e, i) {
      return '<li><button type="button" class="pp-ep' + (i === cur ? ' is-on' : '') + '" data-i="' + i + '" id="ep-' + String(e.n).padStart(2, '0') + '">' +
        '<span class="pp-ep__cover"><img src="' + cover(e, true) + '" alt="" width="480" height="270" loading="lazy" decoding="async" />' +
        '<span class="pp-ep__num">' + (e.n ? String(e.n).padStart(2, '0') : '▶') + '</span><span class="pp-ep__len">' + esc(e.len || '') + '</span>' +
        (e.fresh ? '<span class="pp-ep__new">New</span>' : '') + '<i class="pp-ep__bar"></i></span>' +
        '<span class="pp-ep__txt"><small>' + label(e) + '</small><strong>' + esc(e.en) + '</strong><span lang="kn">' + esc(e.kn) + '</span></span></button></li>';
    }).join('');
    var cnt = EPISODES.filter(function (e) { return e.n; }).length;
    countEls.forEach(function (c) { c.textContent = cnt; });
  }

  // a small card for the next episode, at the foot of the details
  function upNextCard(nx) {
    if (!nx || EPISODES.length < 2) return '';
    return '<button type="button" class="pp-upnext" data-pp-upnext>' +
      '<span class="pp-upnext__img"><img src="' + cover(nx, true) + '" alt="" width="480" height="270" loading="lazy" decoding="async" /></span>' +
      '<span class="pp-upnext__txt"><small>Up next &middot; ' + label(nx) + '</small><strong>' + esc(nx.en) + '</strong></span>' +
      '<span class="pp-upnext__go" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></svg></span></button>';
  }

  function renderInfo(e) {
    var segs = (e.segs || []).length === ALL.length
      ? '<span class="pp-seg">All 8 segments</span>'
      : (e.segs || []).map(function (s) { return '<a class="pp-seg" href="report-' + s + '.html">' + SEG[s] + '</a>'; }).join('');
    infoEl.innerHTML =
      '<p class="pp-info__tag"><span>' + label(e) + '</span>' + (e.n === EPISODES[0].n && e.n ? '<em>Latest</em>' : '') + '</p>' +
      '<h2 class="pp-info__title">' + esc(e.en) + '</h2>' +
      '<p class="pp-info__kn" lang="kn">' + esc(e.kn) + '</p>' +
      '<p class="pp-info__sum">' + esc(e.sum || e.kn) + '</p>' +
      (e.facts && e.facts.length ? '<ul class="pp-facts">' + e.facts.map(function (f) { return '<li><strong>' + esc(f[0]) + '</strong><span>' + esc(f[1]) + '</span></li>'; }).join('') + '</ul>' : '') +
      (segs ? '<div class="pp-info__where"><small>Where</small>' + segs + '</div>' : '') +
      upNextCard(EPISODES[(cur + 1) % EPISODES.length]);
    infoEl.setAttribute('data-n', e.n ? String(e.n).padStart(2, '0') : '');
    var un = infoEl.querySelector('[data-pp-upnext]');
    if (un) un.addEventListener('click', function () { var b = root.querySelector('[data-pp-next]'); if (b) b.click(); });
    infoEl.classList.remove('is-in'); void infoEl.offsetWidth; infoEl.classList.add('is-in');
  }

  var coverEl = root.querySelector('[data-pp-cover]'), stageEl = root.querySelector('[data-pp-stage]');
  var ctlPlay = root.querySelector('[data-pp-ctl-play]'), ctlMute = root.querySelector('[data-pp-ctl-mute]'), ctlFs = root.querySelector('[data-pp-ctl-fs]');
  var barEl = root.querySelector('[data-pp-progress]'), fillEl = root.querySelector('[data-pp-fill]'), timeEl = root.querySelector('[data-pp-time]');
  var upNext = false, tick = null;
  var total = function () { return EPISODES.filter(function (x) { return x.n; }).length; };
  var mmss = function (t) { t = Math.max(0, Math.floor(t || 0)); return Math.floor(t / 60) + ':' + String(t % 60).padStart(2, '0'); };
  var segNames = function (e) { return (e.segs || []).length === ALL.length ? 'All 8 segments' : (e.segs || []).map(function (k) { return SEG[k]; }).join(' · '); };

  function renderCover(e) {
    var tag = upNext ? 'Up next' : (e.n && e.n === EPISODES[0].n ? 'Latest episode' : '');
    var meta = [e.len, segNames(e)].filter(Boolean).join(' · ');
    coverEl.innerHTML =
      '<img class="pp-cover__img" src="' + cover(e) + '" alt="" width="800" height="450" decoding="async" />' +
      '<div class="pp-cover__in">' +
        '<p class="pp-cover__brand"><span lang="kn">ಪ್ರಗತಿ ಪತ್ರ</span><i></i>Pragati Patra' + (tag ? '<em>' + tag + '</em>' : '') + '</p>' +
        '<div class="pp-cover__ep"><span class="pp-cover__no">' + (e.n ? String(e.n).padStart(2, '0') : '▶') + '</span><span class="pp-cover__of">' + (e.n ? 'Episode<br>of ' + total() : 'Series<br>trailer') + '</span></div>' +
        '<h2 class="pp-cover__t">' + esc(e.en) + '</h2>' +
        '<p class="pp-cover__kn" lang="kn">' + esc(e.kn) + '</p>' +
        (meta ? '<p class="pp-cover__meta">' + esc(meta) + '</p>' : '') +
        '<button type="button" class="pp-cover__play" data-pp-play><span class="pp-cover__pi" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5.5v13l10.5-6.5z"/></svg></span>Play episode</button>' +
      '</div>';
    coverEl.querySelector('[data-pp-play]').addEventListener('click', play);
  }

  function showCover() {
    clearInterval(tick);
    frameEl.classList.remove('is-on', 'is-playing', 'is-paused');
    coverEl.hidden = false;
    if (player && player.stopVideo) player.stopVideo();
  }

  function select(i, how) {
    cur = (i + EPISODES.length) % EPISODES.length;
    var e = EPISODES[cur];
    listEl.querySelectorAll('.pp-ep').forEach(function (b, k) { b.classList.toggle('is-on', k === cur); });
    var on = listEl.querySelector('.pp-ep.is-on');
    if (on && how !== 'init') {
      var lr = listEl.getBoundingClientRect(), br = on.getBoundingClientRect();
      if (br.left < lr.left || br.right > lr.right) listEl.scrollBy({ left: br.left - lr.left - 8, behavior: 'smooth' });
      else if (br.top < lr.top || br.bottom > lr.bottom) listEl.scrollBy({ top: br.top - lr.top - 8, behavior: 'smooth' });
    }
    upNext = how === 'next';
    renderInfo(e); renderCover(e); showCover();
    if (nowEl) nowEl.textContent = (upNext ? 'Up next · ' : 'Selected · ') + label(e) + (e.len ? ' · ' + e.len : '');
  }

  // the video plays only when asked, inside our own frame and controls
  function play() {
    var e = EPISODES[cur];
    coverEl.hidden = true; frameEl.classList.add('is-on');
    if (nowEl) nowEl.textContent = 'Now playing · ' + label(e);
    if (player && player.loadVideoById) { player.loadVideoById(e.id); return; }
    queued = e.id;
    if (apiReady) makePlayer(); else loadApi();
  }

  function makePlayer() {
    if (player) return;
    player = new window.YT.Player(root.querySelector('[data-pp-player]'), {
      host: 'https://www.youtube-nocookie.com',
      videoId: queued,
      playerVars: { autoplay: 1, controls: 0, disablekb: 1, fs: 0, rel: 0, modestbranding: 1, playsinline: 1, iv_load_policy: 3 },
      events: {
        onReady: function (ev) { ev.target.playVideo(); },
        onStateChange: function (ev) {
          var st = ev.data;
          frameEl.classList.toggle('is-playing', st === 1);
          frameEl.classList.toggle('is-paused', st === 2);
          ctlPlay.setAttribute('aria-label', st === 1 ? 'Pause' : 'Play');
          clearInterval(tick);
          if (st === 1) tick = setInterval(progress, 250);
          if (st === 0) select(cur + 1, 'next');   // finished: show the next episode's cover, without playing it
        }
      }
    });
  }
  function progress() {
    if (!player || !player.getDuration) return;
    var d = player.getDuration() || 0, t = player.getCurrentTime() || 0;
    fillEl.style.width = (d ? t / d * 100 : 0) + '%';
    timeEl.textContent = mmss(t) + ' / ' + mmss(d);
  }
  var toggle = function () { if (!player || !player.getPlayerState) return; if (player.getPlayerState() === 1) player.pauseVideo(); else player.playVideo(); };
  window.onYouTubeIframeAPIReady = function () { apiReady = true; if (queued) makePlayer(); };
  function loadApi() {
    if (document.querySelector('script[src*="youtube.com/iframe_api"]')) return;
    var sc = document.createElement('script'); sc.src = 'https://www.youtube.com/iframe_api'; sc.async = true;
    document.head.appendChild(sc);
  }
  root.querySelector('[data-pp-shield]').addEventListener('click', toggle);
  ctlPlay.addEventListener('click', toggle);
  ctlMute.addEventListener('click', function () {
    if (!player || !player.isMuted) return;
    if (player.isMuted()) { player.unMute(); ctlMute.classList.remove('is-muted'); } else { player.mute(); ctlMute.classList.add('is-muted'); }
  });
  barEl.addEventListener('click', function (ev) {
    if (!player || !player.getDuration) return;
    var r = barEl.getBoundingClientRect();
    player.seekTo(Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width)) * player.getDuration(), true);
    progress();
  });
  var fsOn = frameEl.requestFullscreen || frameEl.webkitRequestFullscreen;
  if (!fsOn) ctlFs.hidden = true;
  ctlFs.addEventListener('click', function () {
    if (document.fullscreenElement || document.webkitFullscreenElement) (document.exitFullscreen || document.webkitExitFullscreen).call(document);
    else fsOn.call(frameEl);
  });
  // load the player script early so pressing play starts at once
  setTimeout(loadApi, 1500);

  listEl.addEventListener('click', function (ev) {
    var b = ev.target.closest('.pp-ep'); if (!b) return;
    select(+b.dataset.i);
    if (phone.matches) tab('info');
  });

  // phones: one view at a time under the pinned video
  function tab(which) {
    root.classList.toggle('is-tab-list', which === 'list');
    root.querySelectorAll('[data-pp-tab]').forEach(function (b) { var on = b.dataset.ppTab === which; b.classList.toggle('is-on', on); b.setAttribute('aria-selected', on); });
    var t = root.querySelector('.pp__tabs');
    if (t && t.getBoundingClientRect().top < 0) window.scrollTo({ top: window.scrollY + t.getBoundingClientRect().top - frameEl.offsetHeight - 70, behavior: 'smooth' });
  }
  root.querySelectorAll('[data-pp-tab]').forEach(function (b) { b.addEventListener('click', function () { tab(b.dataset.ppTab); }); });

  // the episode rail: arrows and a filter by assembly segment
  root.querySelectorAll('[data-pp-rail]').forEach(function (b) {
    b.addEventListener('click', function () { listEl.scrollBy({ left: +b.dataset.ppRail * listEl.clientWidth * 0.8, behavior: 'smooth' }); });
  });
  var filtersEl = root.querySelector('[data-pp-filters]'), filter = 'all';
  function applyFilter() {
    listEl.querySelectorAll('.pp-ep').forEach(function (b) {
      var e = EPISODES[+b.dataset.i], sg = e.segs || [];
      b.parentNode.hidden = !(filter === 'all' || sg.length === ALL.length || sg.indexOf(filter) > -1);
    });
    listEl.scrollTo({ left: 0, top: 0 });
  }
  if (filtersEl) {
    filtersEl.innerHTML = '<button type="button" class="pp-filter is-on" data-f="all" aria-pressed="true">All</button>' +
      ALL.map(function (k) { return '<button type="button" class="pp-filter" data-f="' + k + '" aria-pressed="false">' + SEG[k] + '</button>'; }).join('');
    filtersEl.addEventListener('click', function (ev) {
      var b = ev.target.closest('.pp-filter'); if (!b) return;
      filter = b.dataset.f;
      filtersEl.querySelectorAll('.pp-filter').forEach(function (x) { var on = x === b; x.classList.toggle('is-on', on); x.setAttribute('aria-pressed', on); });
      applyFilter();
      if (phone.matches) { tab('list'); filtersEl.scrollTo({ left: b.offsetLeft - filtersEl.offsetLeft - 24, behavior: 'smooth' }); }
    });
    // phones: the area filters sit above the tabs, always in view; larger screens keep them in the episode rail
    var filtersHome = filtersEl.parentNode, filtersNext = filtersEl.nextSibling, tabsEl = root.querySelector('.pp__tabs');
    var placeFilters = function () {
      if (phone.matches && tabsEl) tabsEl.parentNode.insertBefore(filtersEl, tabsEl);
      else filtersHome.insertBefore(filtersEl, filtersNext);
      filtersEl.classList.toggle('pp__filters--top', phone.matches);
    };
    placeFilters();
    if (phone.addEventListener) phone.addEventListener('change', placeFilters); else phone.addListener(placeFilters);
  }

  var nextBtn = root.querySelector('[data-pp-next]');
  if (nextBtn) nextBtn.addEventListener('click', function () { select(cur + 1); });
  var prevBtn = root.querySelector('[data-pp-prev]');
  if (prevBtn) prevBtn.addEventListener('click', function () { select(cur - 1); });
  var nowEl = root.querySelector('[data-pp-now]');

  function startAt() {
    var m = location.hash.match(/^#ep-(\d+)$/);
    if (!m) return 0;
    var k = EPISODES.findIndex(function (e) { return e.n === +m[1]; });
    return k < 0 ? 0 : k;
  }

  sort(); renderList(); cur = startAt(); select(cur, 'init');

  // look for episodes newer than the list above
  statusEl.textContent = 'Checking the channel for new episodes…';
  fetch('/api/pragati', { headers: { Accept: 'application/json' } })
    .then(function (r) { if (!r.ok) throw 0; return r.json(); })
    .then(function (d) {
      var known = {}, added = 0;
      EPISODES.forEach(function (e) { known[e.id] = e; });
      (d.videos || []).forEach(function (v) {
        if (known[v.id]) { if (v.len) known[v.id].len = v.len; return; }
        var m = v.title.match(/ಪ್ರಗತಿ\s*ಪತ್ರ\s*[-–|:.]?\s*(\d+)/);
        if (!m) return;
        var kn = v.title.replace(/^.*?ಪ್ರಗತಿ\s*ಪತ್ರ\s*[-–|:.]?\s*\d+\s*[|.:-]?\s*/, '').trim() || v.title;
        EPISODES.push({ n: +m[1], id: v.id, len: v.len, en: kn, kn: 'ಪ್ರಗತಿ ಪತ್ರ - ' + m[1], sum: 'New on the channel: ' + kn + '.', facts: [], segs: [], fresh: true });
        added++;
      });
      if (added) {
        var playing = EPISODES[cur].id;
        sort(); renderList(); applyFilter();
        cur = location.hash ? EPISODES.findIndex(function (e) { return e.id === playing; }) : 0;
        select(cur);
      }
      statusEl.textContent = added ? added + ' new episode' + (added > 1 ? 's' : '') + ' found on the channel' : 'Up to date with the channel';
      statusEl.classList.add('is-ok');
    })
    .catch(function () { statusEl.textContent = 'Showing the 19 published episodes'; });
})();
