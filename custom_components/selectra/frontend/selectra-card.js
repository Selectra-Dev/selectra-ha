/*
 * Selectra card: a contract's electricity prices for today and tomorrow.
 *
 * Reads the Planned Run sensor of one Selectra device (its `prices`
 * attribute holds the whole series) and the device's other sensors. Bars per
 * price period, coloured from cheap to expensive within the day, Planned Run
 * marked under them, and a summary above. No build step and no dependencies:
 * Home Assistant loads this file as it is.
 */

const CARD_VERSION = "1.3.0";

const TEXT = {
  en: { today: "Today", tomorrow: "Tomorrow", now: "Now", average: "Average", cheapest: "Cheapest", most_expensive: "Most expensive", next_run: "Next planned run", negative_hours: "Negative price", not_published: "Tomorrow's prices are not published yet.", planned_run: "Planned Run", feed_in: "Feed-in", no_data: "No prices for this day.", hours: "h", pick: "Pick the Planned Run sensor of a Selectra contract." },
  ar: { today: "اليوم", tomorrow: "غدًا", now: "الآن", average: "المتوسط", cheapest: "الأرخص", most_expensive: "الأغلى", next_run: "التشغيل المخطط التالي", negative_hours: "سعر سالب", not_published: "لم تُنشر أسعار الغد بعد.", planned_run: "تشغيل مخطط", feed_in: "التغذية", no_data: "لا توجد أسعار لهذا اليوم.", hours: "س", pick: "اختر مستشعر التشغيل المخطط لعقد Selectra." },
  bg: { today: "Днес", tomorrow: "Утре", now: "Сега", average: "Средна", cheapest: "Най-евтино", most_expensive: "Най-скъпо", next_run: "Следваща планирана работа", negative_hours: "Отрицателна цена", not_published: "Цените за утре още не са публикувани.", planned_run: "Планирана работа", feed_in: "Изкупуване", no_data: "Няма цени за този ден.", hours: "ч", pick: "Изберете сензора за планирана работа на договор на Selectra." },
  bn: { today: "আজ", tomorrow: "আগামীকাল", now: "এখন", average: "গড়", cheapest: "সবচেয়ে সস্তা", most_expensive: "সবচেয়ে দামি", next_run: "পরবর্তী পরিকল্পিত পরিচালনা", negative_hours: "ঋণাত্মক মূল্য", not_published: "আগামীকালের মূল্য এখনও প্রকাশিত হয়নি।", planned_run: "পরিকল্পিত পরিচালনা", feed_in: "ফিড-ইন", no_data: "এই দিনের কোনো মূল্য নেই।", hours: "ঘ", pick: "একটি Selectra চুক্তির পরিকল্পিত পরিচালনা সেন্সর বেছে নিন।" },
  da: { today: "I dag", tomorrow: "I morgen", now: "Nu", average: "Gennemsnit", cheapest: "Billigst", most_expensive: "Dyrest", next_run: "Næste planlagte drift", negative_hours: "Negativ pris", not_published: "Morgendagens priser er ikke offentliggjort endnu.", planned_run: "Planlagt drift", feed_in: "Afregning", no_data: "Ingen priser for denne dag.", hours: "t", pick: "Vælg sensoren for planlagt drift for en Selectra-aftale." },
  de: { today: "Heute", tomorrow: "Morgen", now: "Jetzt", average: "Durchschnitt", cheapest: "Am günstigsten", most_expensive: "Am teuersten", next_run: "Nächster geplanter Betrieb", negative_hours: "Negativer Preis", not_published: "Die Preise für morgen sind noch nicht veröffentlicht.", planned_run: "Geplanter Betrieb", feed_in: "Einspeisung", no_data: "Keine Preise für diesen Tag.", hours: "Std.", pick: "Wähle den Sensor „Geplanter Betrieb“ eines Selectra-Vertrags." },
  el: { today: "Σήμερα", tomorrow: "Αύριο", now: "Τώρα", average: "Μέση", cheapest: "Φθηνότερα", most_expensive: "Ακριβότερα", next_run: "Επόμενη προγραμματισμένη λειτουργία", negative_hours: "Αρνητική τιμή", not_published: "Οι τιμές της αύριο δεν έχουν δημοσιευτεί ακόμη.", planned_run: "Προγραμματισμένη λειτουργία", feed_in: "Έγχυση", no_data: "Δεν υπάρχουν τιμές για αυτή την ημέρα.", hours: "ώ", pick: "Επιλέξτε τον αισθητήρα προγραμματισμένης λειτουργίας ενός συμβολαίου Selectra." },
  es: { today: "Hoy", tomorrow: "Mañana", now: "Ahora", average: "Media", cheapest: "Más barato", most_expensive: "Más caro", next_run: "Próximo funcionamiento planificado", negative_hours: "Precio negativo", not_published: "Los precios de mañana aún no se han publicado.", planned_run: "Funcionamiento planificado", feed_in: "Excedentes", no_data: "No hay precios para este día.", hours: "h", pick: "Elige el sensor de funcionamiento planificado de un contrato de Selectra." },
  fr: { today: "Aujourd'hui", tomorrow: "Demain", now: "Maintenant", average: "Moyenne", cheapest: "Le moins cher", most_expensive: "Le plus cher", next_run: "Prochaine marche planifiée", negative_hours: "Prix négatif", not_published: "Les prix de demain ne sont pas encore publiés.", planned_run: "Marche planifiée", feed_in: "Revente", no_data: "Aucun prix pour ce jour.", hours: "h", pick: "Choisissez le capteur de marche planifiée d'un contrat Selectra." },
  he: { today: "היום", tomorrow: "מחר", now: "עכשיו", average: "ממוצע", cheapest: "הזול ביותר", most_expensive: "היקר ביותר", next_run: "ההפעלה המתוכננת הבאה", negative_hours: "מחיר שלילי", not_published: "מחירי מחר עדיין לא פורסמו.", planned_run: "הפעלה מתוכננת", feed_in: "הזנה", no_data: "אין מחירים ליום זה.", hours: "ש׳", pick: "בחרו את חיישן ההפעלה המתוכננת של חוזה Selectra." },
  hr: { today: "Danas", tomorrow: "Sutra", now: "Sada", average: "Prosjek", cheapest: "Najjeftinije", most_expensive: "Najskuplje", next_run: "Sljedeći planirani rad", negative_hours: "Negativna cijena", not_published: "Sutrašnje cijene još nisu objavljene.", planned_run: "Planirani rad", feed_in: "Predaja", no_data: "Nema cijena za ovaj dan.", hours: "h", pick: "Odaberite senzor planiranog rada Selectra ugovora." },
  id: { today: "Hari ini", tomorrow: "Besok", now: "Sekarang", average: "Rata-rata", cheapest: "Termurah", most_expensive: "Termahal", next_run: "Operasi terjadwal berikutnya", negative_hours: "Harga negatif", not_published: "Harga besok belum diterbitkan.", planned_run: "Operasi terjadwal", feed_in: "Ekspor", no_data: "Tidak ada harga untuk hari ini.", hours: "j", pick: "Pilih sensor operasi terjadwal dari kontrak Selectra." },
  it: { today: "Oggi", tomorrow: "Domani", now: "Ora", average: "Media", cheapest: "Più economico", most_expensive: "Più caro", next_run: "Prossimo funzionamento pianificato", negative_hours: "Prezzo negativo", not_published: "I prezzi di domani non sono ancora pubblicati.", planned_run: "Funzionamento pianificato", feed_in: "Immissione", no_data: "Nessun prezzo per questo giorno.", hours: "h", pick: "Scegli il sensore di funzionamento pianificato di un contratto Selectra." },
  ja: { today: "今日", tomorrow: "明日", now: "現在", average: "平均", cheapest: "最安", most_expensive: "最高値", next_run: "次の計画稼働", negative_hours: "マイナス価格", not_published: "明日の価格はまだ公開されていません。", planned_run: "計画稼働", feed_in: "売電", no_data: "この日の価格はありません。", hours: "時間", pick: "Selectra 契約の計画稼働センサーを選んでください。" },
  ko: { today: "오늘", tomorrow: "내일", now: "지금", average: "평균", cheapest: "최저", most_expensive: "최고", next_run: "다음 계획된 가동", negative_hours: "마이너스 가격", not_published: "내일 가격이 아직 발표되지 않았습니다.", planned_run: "계획된 가동", feed_in: "판매", no_data: "이 날의 가격이 없습니다.", hours: "시간", pick: "Selectra 계약의 계획된 가동 센서를 선택하세요." },
  mk: { today: "Денес", tomorrow: "Утре", now: "Сега", average: "Просек", cheapest: "Најевтино", most_expensive: "Најскапо", next_run: "Следна планирана работа", negative_hours: "Негативна цена", not_published: "Цените за утре сè уште не се објавени.", planned_run: "Планирана работа", feed_in: "Откуп", no_data: "Нема цени за овој ден.", hours: "ч", pick: "Изберете го сензорот за планирана работа на договор со Selectra." },
  ms: { today: "Hari ini", tomorrow: "Esok", now: "Sekarang", average: "Purata", cheapest: "Termurah", most_expensive: "Termahal", next_run: "Operasi berjadual seterusnya", negative_hours: "Harga negatif", not_published: "Harga esok belum diterbitkan.", planned_run: "Operasi berjadual", feed_in: "Eksport", no_data: "Tiada harga untuk hari ini.", hours: "j", pick: "Pilih sensor operasi berjadual bagi kontrak Selectra." },
  nl: { today: "Vandaag", tomorrow: "Morgen", now: "Nu", average: "Gemiddeld", cheapest: "Goedkoopst", most_expensive: "Duurst", next_run: "Volgend gepland gebruik", negative_hours: "Negatieve prijs", not_published: "De prijzen van morgen zijn nog niet gepubliceerd.", planned_run: "Gepland gebruik", feed_in: "Teruglevering", no_data: "Geen prijzen voor deze dag.", hours: "u", pick: "Kies de sensor Gepland gebruik van een Selectra-contract." },
  pl: { today: "Dziś", tomorrow: "Jutro", now: "Teraz", average: "Średnia", cheapest: "Najtaniej", most_expensive: "Najdrożej", next_run: "Następne zaplanowane uruchomienie", negative_hours: "Ujemna cena", not_published: "Ceny na jutro nie zostały jeszcze opublikowane.", planned_run: "Zaplanowane uruchomienie", feed_in: "Oddawanie", no_data: "Brak cen na ten dzień.", hours: "godz.", pick: "Wybierz czujnik zaplanowanego uruchomienia umowy Selectra." },
  pt: { today: "Hoje", tomorrow: "Amanhã", now: "Agora", average: "Média", cheapest: "Mais barato", most_expensive: "Mais caro", next_run: "Próximo funcionamento planeado", negative_hours: "Preço negativo", not_published: "Os preços de amanhã ainda não foram publicados.", planned_run: "Funcionamento planeado", feed_in: "Injeção", no_data: "Sem preços para este dia.", hours: "h", pick: "Escolha o sensor de funcionamento planeado de um contrato Selectra." },
  ro: { today: "Azi", tomorrow: "Mâine", now: "Acum", average: "Medie", cheapest: "Cel mai ieftin", most_expensive: "Cel mai scump", next_run: "Următoarea funcționare planificată", negative_hours: "Preț negativ", not_published: "Prețurile de mâine nu sunt încă publicate.", planned_run: "Funcționare planificată", feed_in: "Livrare", no_data: "Nu există prețuri pentru această zi.", hours: "h", pick: "Alegeți senzorul de funcționare planificată al unui contract Selectra." },
  sq: { today: "Sot", tomorrow: "Nesër", now: "Tani", average: "Mesatarja", cheapest: "Më e lira", most_expensive: "Më e shtrenjta", next_run: "Funksionimi i ardhshëm i planifikuar", negative_hours: "Çmim negativ", not_published: "Çmimet e nesërme ende nuk janë publikuar.", planned_run: "Funksionimi i planifikuar", feed_in: "Shitja në rrjet", no_data: "Nuk ka çmime për këtë ditë.", hours: "orë", pick: "Zgjidhni sensorin e funksionimit të planifikuar të një kontrate Selectra." },
  sr: { today: "Данас", tomorrow: "Сутра", now: "Сада", average: "Просек", cheapest: "Најјефтиније", most_expensive: "Најскупље", next_run: "Следећи планирани рад", negative_hours: "Негативна цена", not_published: "Цене за сутра још нису објављене.", planned_run: "Планирани рад", feed_in: "Откуп", no_data: "Нема цена за овај дан.", hours: "ч", pick: "Изаберите сензор планираног рада Selectra уговора." },
  th: { today: "วันนี้", tomorrow: "พรุ่งนี้", now: "ตอนนี้", average: "เฉลี่ย", cheapest: "ถูกที่สุด", most_expensive: "แพงที่สุด", next_run: "การทำงานตามแผนครั้งถัดไป", negative_hours: "ราคาติดลบ", not_published: "ยังไม่ได้ประกาศราคาของพรุ่งนี้", planned_run: "การทำงานตามแผน", feed_in: "ขายไฟคืน", no_data: "ไม่มีราคาสำหรับวันนี้", hours: "ชม.", pick: "เลือกเซ็นเซอร์การทำงานตามแผนของสัญญา Selectra" },
  tr: { today: "Bugün", tomorrow: "Yarın", now: "Şimdi", average: "Ortalama", cheapest: "En ucuz", most_expensive: "En pahalı", next_run: "Sonraki planlı çalışma", negative_hours: "Negatif fiyat", not_published: "Yarının fiyatları henüz yayımlanmadı.", planned_run: "Planlı çalışma", feed_in: "Satış", no_data: "Bu gün için fiyat yok.", hours: "sa", pick: "Bir Selectra sözleşmesinin planlı çalışma sensörünü seçin." },
  vi: { today: "Hôm nay", tomorrow: "Ngày mai", now: "Hiện tại", average: "Trung bình", cheapest: "Rẻ nhất", most_expensive: "Đắt nhất", next_run: "Lần vận hành theo kế hoạch tiếp theo", negative_hours: "Giá âm", not_published: "Giá ngày mai chưa được công bố.", planned_run: "Vận hành theo kế hoạch", feed_in: "Bán điện", no_data: "Không có giá cho ngày này.", hours: "giờ", pick: "Chọn cảm biến vận hành theo kế hoạch của một hợp đồng Selectra." },
  zh: { today: "今天", tomorrow: "明天", now: "现在", average: "平均", cheapest: "最便宜", most_expensive: "最贵", next_run: "下次计划运行", negative_hours: "负电价", not_published: "明天的价格尚未公布。", planned_run: "计划运行", feed_in: "上网", no_data: "这一天没有价格。", hours: "小时", pick: "请选择一个 Selectra 合同的计划运行传感器。" },
};

function text(hass, key) {
  const lang = ((hass && (hass.locale?.language || hass.language)) || "en").slice(0, 2).toLowerCase();
  return (TEXT[lang] || TEXT.en)[key] || TEXT.en[key];
}

/** The calendar day ("2026-12-16") and clock of a moment, in Home Assistant's time zone. */
function localParts(date, timeZone) {
  const parts = {};
  for (const part of new Intl.DateTimeFormat("en-CA", {
    timeZone, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
  }).formatToParts(date)) {
    parts[part.type] = part.value;
  }
  return { day: `${parts.year}-${parts.month}-${parts.day}`, hours: Number(parts.hour) + Number(parts.minute) / 60 };
}

/**
 * The periods of one local day, cut to it, as hours from midnight (0-24).
 * A period across midnight (an off-peak 22:00-06:00) shows on both days.
 */
function dayPeriods(prices, day, timeZone) {
  const result = [];
  for (const p of prices) {
    const start = new Date(p.start);
    const end = new Date(p.end);
    const s = localParts(start, timeZone);
    const e = localParts(end, timeZone);
    if (s.day > day || e.day < day || (e.day === day && e.hours === 0 && s.day < day)) {
      continue;
    }
    const from = s.day < day ? 0 : s.hours;
    const to = e.day > day ? 24 : e.hours;
    if (to <= from) {
      continue;
    }
    result.push({ ...p, from, to, startDate: start, endDate: end });
  }
  return result.sort((a, b) => a.from - b.from);
}

function windowsWhere(periods, matches) {
  const windows = [];
  for (const p of periods) {
    if (!matches(p.price)) continue;
    const last = windows[windows.length - 1];
    if (last && Math.abs(last.to - p.from) < 1e-6) {
      last.to = p.to;
    } else {
      windows.push({ from: p.from, to: p.to });
    }
  }
  return windows;
}

function clock(hours) {
  const h = Math.floor(hours + 1e-6);
  const m = Math.round((hours - h) * 60);
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
}

function windowsText(windows) {
  return windows.map((w) => `${clock(w.from)}–${clock(w.to)}`).join(", ");
}

/** Lowest, highest, time-weighted average and their hours, for one day. */
function summarize(periods) {
  if (!periods.length) return null;
  let total = 0;
  let span = 0;
  for (const p of periods) {
    total += p.price * (p.to - p.from);
    span += p.to - p.from;
  }
  const lowest = Math.min(...periods.map((p) => p.price));
  const highest = Math.max(...periods.map((p) => p.price));
  const negative = windowsWhere(periods, (price) => price < 0);
  return {
    lowest,
    highest,
    average: total / span,
    complete: span >= 23 * 0.99,
    lowestWindows: windowsWhere(periods, (price) => Math.abs(price - lowest) < 1e-9),
    highestWindows: windowsWhere(periods, (price) => Math.abs(price - highest) < 1e-9),
    negativeHours: negative.reduce((sum, w) => sum + (w.to - w.from), 0),
    negativeWindows: negative,
  };
}

/** Where a price sits in its day: paid (below zero), cheap, medium or expensive. */
function level(price, summary) {
  if (price < 0) return "paid";
  const range = summary.highest - Math.max(summary.lowest, 0);
  if (range < 1e-9) return "flat";
  const position = (price - Math.max(summary.lowest, 0)) / range;
  if (position < 1 / 3) return "cheap";
  if (position < 2 / 3) return "medium";
  return "expensive";
}

class SelectraCard extends HTMLElement {
  static getConfigElement() {
    return document.createElement("selectra-card-editor");
  }

  static getStubConfig(hass) {
    const planned = Object.values(hass.entities || {}).find(
      (e) => e.platform === "selectra" && e.translation_key === "planned_run",
    );
    return { entity: planned ? planned.entity_id : "" };
  }

  setConfig(config) {
    if (!config || !config.entity) {
      throw new Error("Pick the Planned Run sensor of a Selectra contract (entity).");
    }
    this._config = config;
    this._day = this._day || "today";
    this._selected = null;
    this._render();
  }

  set hass(hass) {
    const previous = this._hass;
    this._hass = hass;
    const watched = this._watchedIds();
    if (!previous || watched.some((id) => previous.states[id] !== hass.states[id])) {
      this._render();
    }
  }

  getCardSize() {
    return 6;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  connectedCallback() {
    // The "now" line moves with the clock, not only when a state changes.
    this._timer = setInterval(() => this._render(), 60 * 1000);
  }

  disconnectedCallback() {
    clearInterval(this._timer);
  }

  _watchedIds() {
    return [this._config?.entity, ...Object.values(this._siblings())].filter(Boolean);
  }

  /** The other entities of the same contract, by what they are. */
  _siblings() {
    const hass = this._hass;
    const own = hass?.entities?.[this._config?.entity];
    if (!own?.device_id) return {};
    const siblings = {};
    for (const entity of Object.values(hass.entities)) {
      if (entity.device_id === own.device_id && entity.translation_key) {
        siblings[entity.translation_key] = entity.entity_id;
      }
    }
    return siblings;
  }

  _price(value, currency) {
    if (value === null || value === undefined || Number.isNaN(value)) return "–";
    const locale = this._hass?.locale?.language || this._hass?.language || "en";
    let formatted;
    try {
      formatted = new Intl.NumberFormat(locale, {
        style: currency ? "currency" : "decimal",
        currency: currency || undefined,
        minimumFractionDigits: 2,
        maximumFractionDigits: 4,
      }).format(value);
    } catch (err) {
      formatted = `${value.toFixed(4)} ${currency || ""}`.trim();
    }
    return `${formatted}/kWh`;
  }

  _render() {
    if (!this._config || !this._hass) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    const hass = this._hass;
    const state = hass.states[this._config.entity];
    const t = (key) => text(hass, key);

    if (!state) {
      this.shadowRoot.innerHTML = `${STYLE}<ha-card><div class="empty">${t("pick")}</div></ha-card>`;
      return;
    }

    const timeZone = hass.config?.time_zone || Intl.DateTimeFormat().resolvedOptions().timeZone;
    const prices = (state.attributes.prices || []).filter((p) => typeof p.price === "number");
    const currency = state.attributes.currency;
    const now = new Date();
    const today = localParts(now, timeZone).day;
    // The calendar day after today; noon avoids any daylight-saving edge.
    const [year, month, date] = today.split("-").map(Number);
    const tomorrow = localParts(new Date(Date.UTC(year, month - 1, date + 1, 12)), timeZone).day;

    const days = { today: dayPeriods(prices, today, timeZone) };
    days.tomorrow = dayPeriods(prices, tomorrow, timeZone);
    const summaries = { today: summarize(days.today), tomorrow: summarize(days.tomorrow) };
    const tomorrowReady = summaries.tomorrow && summaries.tomorrow.complete;
    const day = this._day === "tomorrow" && !tomorrowReady ? "today" : this._day;
    const periods = days[day];
    const summary = summaries[day];

    const nowHours = localParts(now, timeZone).hours;
    const current = days.today.find((p) => p.from <= nowHours && nowHours < p.to);
    const selected = this._selected !== null ? periods[this._selected] : day === "today" ? current : null;
    const siblings = this._siblings();
    const nextRunState = siblings.next_planned_run && hass.states[siblings.next_planned_run];
    const nextRun = nextRunState && !["unknown", "unavailable"].includes(nextRunState.state)
      ? new Date(nextRunState.state)
      : null;
    const device = hass.devices?.[hass.entities?.[this._config.entity]?.device_id];
    const title = this._config.title || device?.name_by_user || device?.name || "Selectra";

    const headline = current
      ? `<div class="now ${level(current.price, summaries.today)}">
           <span class="label">${t("now")}</span>
           <span class="value">${this._price(current.price, currency)}</span>
           <span class="slot">${clock(current.from)}–${clock(current.to)}</span>
         </div>`
      : "";

    // One price all day: nothing is cheaper or dearer than the rest.
    const varies = summary && summary.highest - summary.lowest > 1e-9;
    const chips = summary && !varies
      ? `<div class="chips"><div class="chip"><span class="label">${t("average")}</span><span class="value">${this._price(summary.average, currency)}</span></div></div>`
      : summary
      ? `<div class="chips">
          <div class="chip"><span class="label">${t("average")}</span><span class="value">${this._price(summary.average, currency)}</span></div>
          <div class="chip cheap"><span class="label">${t("cheapest")}</span><span class="value">${this._price(summary.lowest, currency)}</span><span class="hours">${windowsText(summary.lowestWindows)}</span></div>
          <div class="chip expensive"><span class="label">${t("most_expensive")}</span><span class="value">${this._price(summary.highest, currency)}</span><span class="hours">${windowsText(summary.highestWindows)}</span></div>
          ${summary.negativeHours > 0 ? `<div class="chip paid"><span class="label">${t("negative_hours")}</span><span class="value">${Math.round(summary.negativeHours * 100) / 100} ${t("hours")}</span><span class="hours">${windowsText(summary.negativeWindows)}</span></div>` : ""}
          ${nextRun && day === "today" ? `<div class="chip run"><span class="label">${t("next_run")}</span><span class="value">${new Intl.DateTimeFormat(hass.locale?.language || "en", { timeZone, weekday: "short", hour: "2-digit", minute: "2-digit" }).format(nextRun)}</span></div>` : ""}
        </div>`
      : "";

    const tabs = `<div class="tabs" role="tablist">
        <button role="tab" data-day="today" aria-selected="${day === "today"}">${t("today")}</button>
        <button role="tab" data-day="tomorrow" aria-selected="${day === "tomorrow"}" ${tomorrowReady ? "" : "disabled"}>${t("tomorrow")}</button>
      </div>`;

    const chart = periods.length ? this._chart(periods, summary, day === "today" ? nowHours : null, selected) : `<div class="empty">${t("no_data")}</div>`;
    const detail = selected
      ? `<div class="detail">${clock(selected.from)}–${clock(selected.to)} · <strong>${this._price(selected.price, currency)}</strong>${selected.is_active ? ` · ${t("planned_run")}` : ""}${typeof selected.feed_in_price === "number" ? ` · ${t("feed_in")} ${this._price(selected.feed_in_price, currency)}` : ""}</div>`
      : "";
    const note = !tomorrowReady ? `<div class="note">${t("not_published")}</div>` : "";

    this.shadowRoot.innerHTML = `${STYLE}
      <ha-card>
        <div class="header"><span class="title">${title}</span>${tabs}</div>
        ${day === "today" ? headline : ""}
        ${chips}
        ${chart}
        ${detail}
        <div class="legend">
          ${varies ? `<span class="scale">${t("cheapest")}<i class="cheap"></i><i class="medium"></i><i class="expensive"></i>${t("most_expensive")}</span>` : ""}
          ${summary && summary.negativeHours > 0 ? `<span><i class="paid"></i>${t("negative_hours")}</span>` : ""}
          ${periods.some((p) => p.is_active) ? `<span><i class="run"></i>${t("planned_run")}</span>` : ""}
        </div>
        ${note}
      </ha-card>`;

    this.shadowRoot.querySelectorAll("button[data-day]").forEach((button) => {
      button.addEventListener("click", () => {
        this._day = button.dataset.day;
        this._selected = null;
        this._render();
      });
    });
    this.shadowRoot.querySelectorAll("rect[data-index]").forEach((rect) => {
      const pick = () => {
        this._selected = Number(rect.dataset.index);
        this._render();
      };
      rect.addEventListener("click", pick);
      rect.addEventListener("mouseenter", pick);
    });
    const svg = this.shadowRoot.querySelector("svg");
    if (svg) {
      svg.addEventListener("mouseleave", () => {
        if (this._selected !== null) {
          this._selected = null;
          this._render();
        }
      });
    }
  }

  _chart(periods, summary, nowHours, selected) {
    const width = 480;
    const height = 150;
    const top = 8;
    const bottom = 128;
    const feedIn = periods.filter((p) => typeof p.feed_in_price === "number");
    const values = [...periods.map((p) => p.price), ...feedIn.map((p) => p.feed_in_price), 0];
    const min = Math.min(...values);
    const max = Math.max(...values);
    const span = max - min || 1;
    const y = (value) => top + ((max - value) / span) * (bottom - top);
    const x = (hours) => (hours / 24) * width;
    const zero = y(0);

    const bars = periods.map((p, index) => {
      const x0 = x(p.from) + 0.5;
      const w = Math.max(x(p.to) - x(p.from) - 1, 1);
      const yTop = Math.min(y(p.price), zero);
      const h = Math.max(Math.abs(zero - y(p.price)), 1.5);
      const isSelected = selected && selected.from === p.from && selected.to === p.to;
      return `<rect data-index="${index}" class="bar ${level(p.price, summary)}${isSelected ? " selected" : ""}" x="${x0}" y="${yTop}" width="${w}" height="${h}" rx="2"></rect>`;
    }).join("");

    // Known for every day on a time-of-use plan; a dynamic one plans today only.
    const runs = periods.filter((p) => p.is_active)
      .map((p) => `<rect class="runbar" x="${x(p.from) + 0.5}" y="${bottom + 4}" width="${Math.max(x(p.to) - x(p.from) - 1, 1)}" height="4" rx="2"></rect>`)
      .join("");

    const feedLine = feedIn.length
      ? `<path class="feedin" d="${feedIn.map((p, i) => `${i ? "L" : "M"}${x(p.from)},${y(p.feed_in_price)} L${x(p.to)},${y(p.feed_in_price)}`).join(" ")}"></path>`
      : "";

    const nowLine = nowHours !== null
      ? `<line class="nowline" x1="${x(nowHours)}" x2="${x(nowHours)}" y1="${top - 4}" y2="${bottom}"></line>`
      : "";

    const ticks = [0, 6, 12, 18, 24].map((h) => `<text class="tick" x="${Math.min(Math.max(x(h), 10), width - 10)}" y="${height - 2}" text-anchor="middle">${String(h).padStart(2, "0")}:00</text>`).join("");

    return `<svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" role="img">
        ${min < 0 ? `<line class="zero" x1="0" x2="${width}" y1="${zero}" y2="${zero}"></line>` : ""}
        ${bars}${feedLine}${nowLine}${runs}${ticks}
      </svg>`;
  }
}

const STYLE = `<style>
  ha-card { padding: 16px; }
  .header { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 12px; }
  .title { font-size: 16px; font-weight: 500; color: var(--primary-text-color); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .tabs { display: inline-flex; background: var(--secondary-background-color); border-radius: 18px; padding: 2px; flex-shrink: 0; }
  .tabs button { border: 0; background: none; color: var(--secondary-text-color); font: inherit; font-size: 13px; padding: 4px 12px; border-radius: 16px; cursor: pointer; }
  .tabs button[aria-selected="true"] { background: var(--card-background-color); color: var(--primary-text-color); box-shadow: 0 1px 2px rgba(0,0,0,.2); }
  .tabs button:disabled { opacity: .4; cursor: default; }
  .now { display: flex; align-items: baseline; gap: 8px; margin-bottom: 12px; }
  .now .label { color: var(--secondary-text-color); font-size: 13px; }
  .now .value { font-size: 28px; font-weight: 500; }
  .now .slot { color: var(--secondary-text-color); font-size: 13px; }
  .now.cheap .value { color: var(--selectra-cheap); }
  .now.medium .value { color: var(--selectra-medium); }
  .now.expensive .value { color: var(--selectra-expensive); }
  .now.paid .value { color: var(--selectra-paid); }
  .chips { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 8px; margin-bottom: 12px; }
  .chip { background: var(--secondary-background-color); border-radius: 10px; padding: 8px 10px; display: flex; flex-direction: column; gap: 2px; border-left: 3px solid transparent; }
  .chip .label { font-size: 12px; color: var(--secondary-text-color); }
  .chip .value { font-size: 15px; font-weight: 500; color: var(--primary-text-color); }
  .chip .hours { font-size: 12px; color: var(--secondary-text-color); }
  .chip.cheap { border-left-color: var(--selectra-cheap); }
  .chip.expensive { border-left-color: var(--selectra-expensive); }
  .chip.paid { border-left-color: var(--selectra-paid); }
  .chip.run { border-left-color: var(--selectra-run); }
  svg { width: 100%; height: 150px; display: block; overflow: visible; }
  .bar { cursor: pointer; transition: opacity .15s; }
  .bar.cheap { fill: var(--selectra-cheap); }
  .bar.medium { fill: var(--selectra-medium); }
  .bar.expensive { fill: var(--selectra-expensive); }
  .bar.paid { fill: var(--selectra-paid); }
  .bar.flat { fill: var(--selectra-run); }
  .bar.selected { stroke: var(--primary-text-color); stroke-width: 1.5; }
  .runbar { fill: var(--selectra-run); }
  .feedin { fill: none; stroke: var(--secondary-text-color); stroke-width: 1.5; stroke-dasharray: 4 3; }
  .nowline { stroke: var(--primary-text-color); stroke-width: 1.5; stroke-dasharray: 2 2; }
  .zero { stroke: var(--divider-color); stroke-width: 1; }
  .tick { fill: var(--secondary-text-color); font-size: 11px; }
  .detail { font-size: 13px; color: var(--secondary-text-color); margin-top: 6px; min-height: 18px; }
  .detail strong { color: var(--primary-text-color); font-weight: 500; }
  .legend { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 8px; font-size: 12px; color: var(--secondary-text-color); }
  .legend i { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 4px; vertical-align: -1px; }
  .legend .scale i { margin: 0 0 0 2px; border-radius: 0; }
  .legend .scale i.cheap { margin-left: 6px; border-radius: 3px 0 0 3px; }
  .legend .scale i.expensive { margin-right: 6px; border-radius: 0 3px 3px 0; }
  .legend i.cheap { background: var(--selectra-cheap); }
  .legend i.medium { background: var(--selectra-medium); }
  .legend i.expensive { background: var(--selectra-expensive); }
  .legend i.paid { background: var(--selectra-paid); }
  .legend i.run { background: var(--selectra-run); }
  .note { font-size: 12px; color: var(--secondary-text-color); margin-top: 8px; }
  .empty { padding: 24px 0; text-align: center; color: var(--secondary-text-color); }
  :host {
    --selectra-cheap: var(--success-color, #43a047);
    --selectra-medium: var(--warning-color, #ffa600);
    --selectra-expensive: var(--error-color, #db4437);
    --selectra-paid: var(--info-color, #039be5);
    --selectra-run: var(--primary-color, #03a9f4);
  }
</style>`;

class SelectraCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = config;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  _render() {
    if (!this._hass || !this._config) return;
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (schema) => (schema.name === "entity" ? text(this._hass, "planned_run") : "Title");
      this._form.addEventListener("value-changed", (event) => {
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: event.detail.value }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.data = this._config;
    this._form.schema = [
      { name: "entity", required: true, selector: { entity: { integration: "selectra", domain: "binary_sensor" } } },
      { name: "title", selector: { text: {} } },
    ];
  }
}

if (!customElements.get("selectra-card")) {
  customElements.define("selectra-card", SelectraCard);
  customElements.define("selectra-card-editor", SelectraCardEditor);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "selectra-card",
    name: "Selectra",
    description: "Today's and tomorrow's electricity prices, the cheapest hours and Planned Run.",
    preview: true,
    documentationURL: "https://github.com/Selectra-Dev/selectra-ha#-visualization",
  });
  console.info(`%c SELECTRA-CARD %c ${CARD_VERSION} `, "background:#0b3a6b;color:#fff", "");
}
