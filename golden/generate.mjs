// Generates golden.json.gz: reference outputs from the JS library (pinned in
// package.json). The Python test suite (tests/test_golden.py) must reproduce them.
//
//   cd golden && npm install && node generate.mjs
//
// The JS library builds dates in the *machine's* local timezone. To make the
// reference match the location, process.env.TZ is set to the location's zone
// before each group of cases.

import { writeFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { Zmanim, cities } from 'jewish-zmanim';

const START = [2025, 1, 1];
const END = [2026, 12, 31];

function* days([y0, m0, d0], [y1, m1, d1]) {
  const end = Date.UTC(y1, m1 - 1, d1);
  for (let t = Date.UTC(y0, m0 - 1, d0); t <= end; t += 86400000) {
    const d = new Date(t);
    yield [d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate()];
  }
}

const pad = (n) => String(n).padStart(2, '0');
const iso = ([y, m, d], [hh, mm]) => `${y}-${pad(m)}-${pad(d)}T${pad(hh)}:${pad(mm)}:00`;
const zoneOf = (row) => row.tz_name ?? (row.country_en === 'Israel' ? 'Asia/Jerusalem' : null);

const cases = [];

// 1. Every built-in city, every day of 2 years, at midnight (covers DST change days).
// 2. Some cities also at 09:00, 18:30 and 23:00 (Shabbat / Yom Tov flags depend on the hour).
const timedCities = new Set(['israel.jerusalem', 'israel.haifa', 'unitedStates.brooklyn', 'unitedKingdom.london', 'australia.melbourne']);
for (const [country, list] of Object.entries(cities)) {
  for (const [key, row] of Object.entries(list)) {
    const id = `${country}.${key}`;
    process.env.TZ = zoneOf(row);
    const hours = timedCities.has(id) ? [[0, 0], [9, 0], [18, 30], [23, 0]] : [[0, 0]];
    for (const day of days(START, END)) {
      for (const hm of hours) {
        const date = new Date(day[0], day[1] - 1, day[2], hm[0], hm[1]);
        const z = Zmanim.fromCityRow(row, date);
        const c = { kind: 'row', city: id, when: iso(day, hm), out: z.getTimes() };
        // JS bug: on some DST change days the offset depends on the host timezone.
        // When a UTC host gets another offset, keep that (correct) result too.
        process.env.TZ = 'UTC';
        const zUtc = Zmanim.fromCityRow(row, new Date(Date.UTC(day[0], day[1] - 1, day[2], hm[0], hm[1])));
        process.env.TZ = zoneOf(row);
        if (zUtc.timezone !== z.timezone) c.hostUtc = zUtc.getTimes();
        cases.push(c);
      }
    }
  }
}

// 3. Raw coordinates: auto-detected zones, options, half-hour offsets, southern
//    hemisphere, and polar latitudes where some zmanim do not exist.
const coords = [
  { name: 'jerusalem-auto', lat: 31.78, lng: 35.22 },
  { name: 'tel-aviv-auto', lat: 32.08, lng: 34.78 },
  { name: 'maaleh-adumim-opts', lat: 31.7771, lng: 35.3088, opts: { elevation: 430, tefillinDeg: 11, candleMinutes: 25 } },
  { name: 'beitar-illit', lat: 31.6967, lng: 35.115 },
  { name: 'ariel', lat: 32.1046, lng: 35.1745 },
  { name: 'new-york', lat: 40.71, lng: -74.0 },
  { name: 'los-angeles-elev', lat: 34.05, lng: -118.24, opts: { elevation: 90 } },
  { name: 'mexico-city', lat: 19.43, lng: -99.13, opts: { elevation: 2240 } },
  { name: 'buenos-aires', lat: -34.6, lng: -58.38 },
  { name: 'sydney', lat: -33.87, lng: 151.21 },
  { name: 'delhi', lat: 28.61, lng: 77.21 },
  { name: 'tokyo', lat: 35.68, lng: 139.69 },
  { name: 'berlin-override', lat: 52.52, lng: 13.4, opts: { timezoneName: 'Europe/Berlin', candleMinutes: 18 } },
  { name: 'reykjavik', lat: 64.14, lng: -21.94 },
  { name: 'tromso', lat: 69.65, lng: 18.96 },
  { name: 'svalbard', lat: 78.22, lng: 15.65 },
];
for (const c of coords) {
  // geo-tz may return a different zone with the same rules (Reykjavik -> Africa/Abidjan).
  process.env.TZ = Zmanim.fromCoordinates(c.lat, c.lng, new Date(Date.UTC(2026, 0, 1)), c.opts).timezoneInfo.timezoneName;
  for (const day of days([2026, 1, 1], END)) {
    const z = Zmanim.fromCoordinates(c.lat, c.lng, new Date(day[0], day[1] - 1, day[2]), c.opts);
    cases.push({
      kind: 'coords', city: c.name, lat: c.lat, lng: c.lng, opts: c.opts ?? {},
      when: iso(day, [0, 0]), tz: z.timezoneInfo, out: z.getTimes(),
    });
  }
}

const meta = { library: 'jewish-zmanim', version: '1.0.6', node: process.version, cases: cases.length };
writeFileSync('golden.json.gz', gzipSync(JSON.stringify({ meta, cases })));
console.log(`wrote golden.json.gz with ${cases.length} cases`);
