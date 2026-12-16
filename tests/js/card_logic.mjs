/*
 * The card's own logic, run in Node without a browser: the best time to run,
 * the price units and the energy cost. Run by tests/test_card.py; also on its own with
 * `node tests/js/card_logic.mjs`.
 */
import fs from "node:fs";
const src = fs.readFileSync(new URL("../../custom_components/selectra/frontend/selectra-card.js", import.meta.url), "utf8");
globalThis.HTMLElement = class {};
globalThis.customElements = { get: () => true, define() {} };
globalThis.window = {};
const api = new Function(src + "\nreturn { cheapestBlock, formatPrice, minorUnit, priceUnitChoice, localMidnight, localParts, energyCost, formatMoney };")();
let failed = 0;
const check = (name, got, want) => {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  if (!ok) failed += 1;
  console.log(ok ? "ok  " : "FAIL", name, ok ? "" : `got ${JSON.stringify(got)} want ${JSON.stringify(want)}`);
};
const clock = (d, tz) => { const p = api.localParts(d, tz); const h = Math.floor(p.hours + 1e-6); return `${p.day} ${String(h).padStart(2, "0")}:${String(Math.round((p.hours - h) * 60)).padStart(2, "0")}`; };

// Paris, hourly dynamic prices on 16 Dec (UTC+1): cheapest 2h block is 03:00–05:00.
const tz = "Europe/Paris";
const iso = (d, h) => new Date(Date.UTC(2026, 11, d, h - 1)).toISOString();
const hourly = [30, 28, 25, 10, 12, 30, 40, 50, 45, 40, 35, 30, 28, 26, 30, 40, 55, 60, 58, 50, 40, 35, 32, 31]
  .map((c, h) => ({ price: c / 100, start: iso(16, h), end: iso(16, h + 1) }));
check("midnight Paris", new Date(api.localMidnight("2026-12-16", tz)).toISOString(), "2026-12-15T23:00:00.000Z");
check("midnight Chicago", new Date(api.localMidnight("2026-12-16", "America/Chicago")).toISOString(), "2026-12-16T06:00:00.000Z");
check("midnight Auckland", new Date(api.localMidnight("2026-12-16", "Pacific/Auckland")).toISOString(), "2026-12-15T11:00:00.000Z");
let b = api.cheapestBlock(hourly, "2026-12-16", tz, 2);
check("2h block", [clock(b.start, tz), clock(b.end, tz), +b.average.toFixed(4)], ["2026-12-16 03:00", "2026-12-16 05:00", 0.11]);
b = api.cheapestBlock(hourly, "2026-12-16", tz, 1, 6.2);
check("1h block from 06:12 starts on a quarter", [clock(b.start, tz), +b.average.toFixed(4)], ["2026-12-16 13:00", 0.26]);
b = api.cheapestBlock(hourly, "2026-12-16", tz, 3, 22.5);
check("no block past the last price", b, null);
// Off-peak 22:00–06:00 across midnight: the 3h block at 22:00 runs into tomorrow.
const tou = [
  { price: 0.25, start: iso(16, 6), end: iso(16, 22) },
  { price: 0.15, start: iso(16, 22), end: iso(17, 6) },
  { price: 0.25, start: iso(17, 6), end: iso(17, 22) },
];
b = api.cheapestBlock(tou, "2026-12-16", tz, 3, 20);
check("block over midnight", [clock(b.start, tz), clock(b.end, tz), b.average], ["2026-12-16 22:00", "2026-12-17 01:00", 0.15]);
b = api.cheapestBlock(tou, "2026-12-16", tz, 2, 23.6, 23.6 + 24);
check("today late: starts now in off-peak", [clock(b.start, tz), b.average], ["2026-12-16 23:45", 0.15]);
// Spanish 2.0TD style: 00:00–08:00 cheapest, the evening dearer; at 23:30 the best start is tomorrow 00:00.
const es = [
  { price: 0.25, start: iso(16, 8), end: iso(17, 0) },
  { price: 0.15, start: iso(17, 0), end: iso(17, 8) },
  { price: 0.25, start: iso(17, 8), end: iso(18, 0) },
];
b = api.cheapestBlock(es, "2026-12-16", tz, 2, 23.5, 23.5 + 24);
check("today runs on into tomorrow", [clock(b.start, tz), b.average, b.from], ["2026-12-17 00:00", 0.15, 24]);
b = api.cheapestBlock(tou, "2026-12-17", tz, 4);
check("tomorrow: earliest of the ties", [clock(b.start, tz), b.average], ["2026-12-17 00:00", 0.15]);
// Units.
const hass = (language) => ({ locale: { language } });
check("EUR main nl", api.formatPrice(hass("nl"), 0.1552, "EUR"), "€ 0,1552/kWh");
check("EUR ct nl", api.formatPrice(hass("nl"), 0.1552, "EUR", "minor"), "15,52 ct/kWh");
check("EUR c fr", api.formatPrice(hass("fr"), 0.1552, "EUR", "minor"), "15,52 c€/kWh");
check("USD ¢ en", api.formatPrice(hass("en"), 0.07625, "USD", "minor"), "7.63¢/kWh");
check("GBP p en", api.formatPrice(hass("en"), 0.2450, "GBP", "minor"), "24.50 p/kWh");
check("NOK øre", api.formatPrice(hass("nb"), 1.2345, "NOK", "minor"), "123,45 øre/kWh");
check("CHF Rp. de", api.minorUnit("CHF", "de"), "Rp.");
check("CHF ct. fr", api.minorUnit("CHF", "fr"), "ct.");
check("JPY keeps yen", api.formatPrice(hass("ja"), 31.2, "JPY", "minor"), api.formatPrice(hass("ja"), 31.2, "JPY"));
check("no choice for HUF", api.priceUnitChoice("HUF", "hu"), null);
check("choice for EUR de", api.priceUnitChoice("EUR", "de").map((o) => o.label), ["€/kWh", "ct/kWh"]);
check("choice for CAD fr", api.priceUnitChoice("CAD", "fr").map((o) => o.label), ["$/kWh", "¢/kWh"]);
// Cost: 15-minute prices, hourly use rows weighted over the hour; 5-minute rows at their own price.
const t0 = Date.UTC(2026, 11, 16, 0);
const q = (i, price) => ({ price, start: new Date(t0 + i * 900e3).toISOString(), end: new Date(t0 + (i + 1) * 900e3).toISOString() });
const quarters = [q(0, 0.10), q(1, 0.20), q(2, 0.30), q(3, 0.40), q(4, 0.50)];
let c = api.energyCost([{ start: t0, end: t0 + 3600e3, change: 2 }], quarters);
check("hour row at the hour's average price", [+c.cost.toFixed(6), c.kwh, c.unpriced], [0.5, 2, 0]);
c = api.energyCost([{ start: t0, end: t0 + 300e3, change: 0.1 }, { start: t0 + 900e3, end: t0 + 1200e3, change: 0.2 }], quarters);
check("5-minute rows", [+c.cost.toFixed(6), +c.kwh.toFixed(6)], [0.05, 0.3]);
c = api.energyCost([{ start: t0 + 3600e3, end: t0 + 7200e3, change: 1 }], quarters);
check("use beyond the prices is not priced", [+c.cost.toFixed(6), c.kwh, c.unpriced], [0, 1, 1]);
c = api.energyCost([{ start: t0, end: t0 + 900e3, change: 1 }], [{ price: -0.05, start: new Date(t0).toISOString(), end: new Date(t0 + 900e3).toISOString() }]);
check("negative price earns", +c.cost.toFixed(6), -0.05);
check("money nl", api.formatMoney(hass("nl"), 1.234, "EUR"), "€ 1,23");
process.exit(failed ? 1 : 0);
