/*
 * Selectra card: a contract's electricity prices for today and tomorrow.
 *
 * Reads the Planned Run sensor of one Selectra device (its `prices`
 * attribute holds the whole series) and the device's other sensors. Bars per
 * price period, coloured from cheap to expensive within the day, Planned Run
 * marked under them, and a summary above. No build step and no dependencies:
 * Home Assistant loads this file as it is.
 */

const CARD_VERSION = "1.4.0";

const TEXT = {
  en: { today: "Today", tomorrow: "Tomorrow", now: "Now", average: "Average", cheapest: "Cheapest", most_expensive: "Most expensive", next_run: "Next planned run", negative_hours: "Negative price", not_published: "Tomorrow's prices are not published yet.", planned_run: "Planned Run", feed_in: "Feed-in", no_data: "No prices for this day.", hours: "h", pick: "Pick the Planned Run sensor of a Selectra contract." },
  ar: { today: "اليوم", tomorrow: "غدًا", now: "الآن", average: "المتوسط", cheapest: "الأرخص", most_expensive: "الأغلى", next_run: "التشغيل المخطط التالي", negative_hours: "سعر سالب", not_published: "لم تُنشر أسعار الغد بعد.", planned_run: "تشغيل مخطط", feed_in: "التغذية", no_data: "لا توجد أسعار لهذا اليوم.", hours: "س", pick: "اختر مستشعر التشغيل المخطط لعقد Selectra." },
  bg: { today: "Днес", tomorrow: "Утре", now: "Сега", average: "Средна", cheapest: "Най-евтино", most_expensive: "Най-скъпо", next_run: "Следваща планирана работа", negative_hours: "Отрицателна цена", not_published: "Цените за утре още не са публикувани.", planned_run: "Планирана работа", feed_in: "Изкупуване", no_data: "Няма цени за този ден.", hours: "ч", pick: "Изберете сензора за планирана работа на договор на Selectra." },
  bn: { today: "আজ", tomorrow: "আগামীকাল", now: "এখন", average: "গড়", cheapest: "সবচেয়ে সস্তা", most_expensive: "সবচেয়ে দামি", next_run: "পরবর্তী পরিকল্পিত পরিচালনা", negative_hours: "ঋণাত্মক মূল্য", not_published: "আগামীকালের মূল্য এখনও প্রকাশিত হয়নি।", planned_run: "পরিকল্পিত পরিচালনা", feed_in: "ফিড-ইন", no_data: "এই দিনের কোনো মূল্য নেই।", hours: "ঘ", pick: "একটি Selectra চুক্তির পরিকল্পিত পরিচালনা সেন্সর বেছে নিন।" },
  cs: { today: "Dnes", tomorrow: "Zítra", now: "Nyní", average: "Průměr", cheapest: "Nejlevnější", most_expensive: "Nejdražší", next_run: "Příští plánovaný provoz", negative_hours: "Záporná cena", not_published: "Zítřejší ceny ještě nebyly zveřejněny.", planned_run: "Plánovaný provoz", feed_in: "Výkup", no_data: "Pro tento den nejsou žádné ceny.", hours: "h", pick: "Vyberte senzor plánovaného provozu některé smlouvy Selectra." },
  da: { today: "I dag", tomorrow: "I morgen", now: "Nu", average: "Gennemsnit", cheapest: "Billigst", most_expensive: "Dyrest", next_run: "Næste planlagte drift", negative_hours: "Negativ pris", not_published: "Morgendagens priser er ikke offentliggjort endnu.", planned_run: "Planlagt drift", feed_in: "Afregning", no_data: "Ingen priser for denne dag.", hours: "t", pick: "Vælg sensoren for planlagt drift for en Selectra-aftale." },
  de: { today: "Heute", tomorrow: "Morgen", now: "Jetzt", average: "Durchschnitt", cheapest: "Am günstigsten", most_expensive: "Am teuersten", next_run: "Nächster geplanter Betrieb", negative_hours: "Negativer Preis", not_published: "Die Preise für morgen sind noch nicht veröffentlicht.", planned_run: "Geplanter Betrieb", feed_in: "Einspeisung", no_data: "Keine Preise für diesen Tag.", hours: "Std.", pick: "Wähle den Sensor „Geplanter Betrieb“ eines Selectra-Vertrags." },
  el: { today: "Σήμερα", tomorrow: "Αύριο", now: "Τώρα", average: "Μέση", cheapest: "Φθηνότερα", most_expensive: "Ακριβότερα", next_run: "Επόμενη προγραμματισμένη λειτουργία", negative_hours: "Αρνητική τιμή", not_published: "Οι τιμές της αύριο δεν έχουν δημοσιευτεί ακόμη.", planned_run: "Προγραμματισμένη λειτουργία", feed_in: "Έγχυση", no_data: "Δεν υπάρχουν τιμές για αυτή την ημέρα.", hours: "ώ", pick: "Επιλέξτε τον αισθητήρα προγραμματισμένης λειτουργίας ενός συμβολαίου Selectra." },
  es: { today: "Hoy", tomorrow: "Mañana", now: "Ahora", average: "Media", cheapest: "Más barato", most_expensive: "Más caro", next_run: "Próximo funcionamiento planificado", negative_hours: "Precio negativo", not_published: "Los precios de mañana aún no se han publicado.", planned_run: "Funcionamiento planificado", feed_in: "Excedentes", no_data: "No hay precios para este día.", hours: "h", pick: "Elige el sensor de funcionamiento planificado de un contrato de Selectra." },
  fi: { today: "Tänään", tomorrow: "Huomenna", now: "Nyt", average: "Keskiarvo", cheapest: "Edullisin", most_expensive: "Kallein", next_run: "Seuraava suunniteltu käyttö", negative_hours: "Negatiivinen hinta", not_published: "Huomisen hintoja ei ole vielä julkaistu.", planned_run: "Suunniteltu käyttö", feed_in: "Syöttö", no_data: "Tälle päivälle ei ole hintoja.", hours: "h", pick: "Valitse jonkin Selectra-sopimuksen suunnitellun käytön anturi." },
  fr: { today: "Aujourd'hui", tomorrow: "Demain", now: "Maintenant", average: "Moyenne", cheapest: "Le moins cher", most_expensive: "Le plus cher", next_run: "Prochaine marche planifiée", negative_hours: "Prix négatif", not_published: "Les prix de demain ne sont pas encore publiés.", planned_run: "Marche planifiée", feed_in: "Revente", no_data: "Aucun prix pour ce jour.", hours: "h", pick: "Choisissez le capteur de marche planifiée d'un contrat Selectra." },
  he: { today: "היום", tomorrow: "מחר", now: "עכשיו", average: "ממוצע", cheapest: "הזול ביותר", most_expensive: "היקר ביותר", next_run: "ההפעלה המתוכננת הבאה", negative_hours: "מחיר שלילי", not_published: "מחירי מחר עדיין לא פורסמו.", planned_run: "הפעלה מתוכננת", feed_in: "הזנה", no_data: "אין מחירים ליום זה.", hours: "ש׳", pick: "בחרו את חיישן ההפעלה המתוכננת של חוזה Selectra." },
  hr: { today: "Danas", tomorrow: "Sutra", now: "Sada", average: "Prosjek", cheapest: "Najjeftinije", most_expensive: "Najskuplje", next_run: "Sljedeći planirani rad", negative_hours: "Negativna cijena", not_published: "Sutrašnje cijene još nisu objavljene.", planned_run: "Planirani rad", feed_in: "Predaja", no_data: "Nema cijena za ovaj dan.", hours: "h", pick: "Odaberite senzor planiranog rada Selectra ugovora." },
  hu: { today: "Ma", tomorrow: "Holnap", now: "Most", average: "Átlag", cheapest: "Legolcsóbb", most_expensive: "Legdrágább", next_run: "Következő tervezett működés", negative_hours: "Negatív ár", not_published: "A holnapi árakat még nem tették közzé.", planned_run: "Tervezett működés", feed_in: "Betáplálás", no_data: "Erre a napra nincsenek árak.", hours: "ó", pick: "Válassza ki egy Selectra-szerződés Tervezett működés érzékelőjét." },
  id: { today: "Hari ini", tomorrow: "Besok", now: "Sekarang", average: "Rata-rata", cheapest: "Termurah", most_expensive: "Termahal", next_run: "Operasi terjadwal berikutnya", negative_hours: "Harga negatif", not_published: "Harga besok belum diterbitkan.", planned_run: "Operasi terjadwal", feed_in: "Ekspor", no_data: "Tidak ada harga untuk hari ini.", hours: "j", pick: "Pilih sensor operasi terjadwal dari kontrak Selectra." },
  it: { today: "Oggi", tomorrow: "Domani", now: "Ora", average: "Media", cheapest: "Più economico", most_expensive: "Più caro", next_run: "Prossimo funzionamento pianificato", negative_hours: "Prezzo negativo", not_published: "I prezzi di domani non sono ancora pubblicati.", planned_run: "Funzionamento pianificato", feed_in: "Immissione", no_data: "Nessun prezzo per questo giorno.", hours: "h", pick: "Scegli il sensore di funzionamento pianificato di un contratto Selectra." },
  ja: { today: "今日", tomorrow: "明日", now: "現在", average: "平均", cheapest: "最安", most_expensive: "最高値", next_run: "次の計画稼働", negative_hours: "マイナス価格", not_published: "明日の価格はまだ公開されていません。", planned_run: "計画稼働", feed_in: "売電", no_data: "この日の価格はありません。", hours: "時間", pick: "Selectra 契約の計画稼働センサーを選んでください。" },
  ko: { today: "오늘", tomorrow: "내일", now: "지금", average: "평균", cheapest: "최저", most_expensive: "최고", next_run: "다음 계획된 가동", negative_hours: "마이너스 가격", not_published: "내일 가격이 아직 발표되지 않았습니다.", planned_run: "계획된 가동", feed_in: "판매", no_data: "이 날의 가격이 없습니다.", hours: "시간", pick: "Selectra 계약의 계획된 가동 센서를 선택하세요." },
  mk: { today: "Денес", tomorrow: "Утре", now: "Сега", average: "Просек", cheapest: "Најевтино", most_expensive: "Најскапо", next_run: "Следна планирана работа", negative_hours: "Негативна цена", not_published: "Цените за утре сè уште не се објавени.", planned_run: "Планирана работа", feed_in: "Откуп", no_data: "Нема цени за овој ден.", hours: "ч", pick: "Изберете го сензорот за планирана работа на договор со Selectra." },
  ms: { today: "Hari ini", tomorrow: "Esok", now: "Sekarang", average: "Purata", cheapest: "Termurah", most_expensive: "Termahal", next_run: "Operasi berjadual seterusnya", negative_hours: "Harga negatif", not_published: "Harga esok belum diterbitkan.", planned_run: "Operasi berjadual", feed_in: "Eksport", no_data: "Tiada harga untuk hari ini.", hours: "j", pick: "Pilih sensor operasi berjadual bagi kontrak Selectra." },
  nb: { today: "I dag", tomorrow: "I morgen", now: "Nå", average: "Gjennomsnitt", cheapest: "Billigst", most_expensive: "Dyrest", next_run: "Neste planlagte drift", negative_hours: "Negativ pris", not_published: "Morgendagens priser er ikke publisert ennå.", planned_run: "Planlagt drift", feed_in: "Innmating", no_data: "Ingen priser for denne dagen.", hours: "t", pick: "Velg sensoren for planlagt drift i en Selectra-avtale." },
  nl: { today: "Vandaag", tomorrow: "Morgen", now: "Nu", average: "Gemiddeld", cheapest: "Goedkoopst", most_expensive: "Duurst", next_run: "Volgend gepland gebruik", negative_hours: "Negatieve prijs", not_published: "De prijzen van morgen zijn nog niet gepubliceerd.", planned_run: "Gepland gebruik", feed_in: "Teruglevering", no_data: "Geen prijzen voor deze dag.", hours: "u", pick: "Kies de sensor Gepland gebruik van een Selectra-contract." },
  pl: { today: "Dziś", tomorrow: "Jutro", now: "Teraz", average: "Średnia", cheapest: "Najtaniej", most_expensive: "Najdrożej", next_run: "Następne zaplanowane uruchomienie", negative_hours: "Ujemna cena", not_published: "Ceny na jutro nie zostały jeszcze opublikowane.", planned_run: "Zaplanowane uruchomienie", feed_in: "Oddawanie", no_data: "Brak cen na ten dzień.", hours: "godz.", pick: "Wybierz czujnik zaplanowanego uruchomienia umowy Selectra." },
  pt: { today: "Hoje", tomorrow: "Amanhã", now: "Agora", average: "Média", cheapest: "Mais barato", most_expensive: "Mais caro", next_run: "Próximo funcionamento planeado", negative_hours: "Preço negativo", not_published: "Os preços de amanhã ainda não foram publicados.", planned_run: "Funcionamento planeado", feed_in: "Injeção", no_data: "Sem preços para este dia.", hours: "h", pick: "Escolha o sensor de funcionamento planeado de um contrato Selectra." },
  ro: { today: "Azi", tomorrow: "Mâine", now: "Acum", average: "Medie", cheapest: "Cel mai ieftin", most_expensive: "Cel mai scump", next_run: "Următoarea funcționare planificată", negative_hours: "Preț negativ", not_published: "Prețurile de mâine nu sunt încă publicate.", planned_run: "Funcționare planificată", feed_in: "Livrare", no_data: "Nu există prețuri pentru această zi.", hours: "h", pick: "Alegeți senzorul de funcționare planificată al unui contract Selectra." },
  sq: { today: "Sot", tomorrow: "Nesër", now: "Tani", average: "Mesatarja", cheapest: "Më e lira", most_expensive: "Më e shtrenjta", next_run: "Funksionimi i ardhshëm i planifikuar", negative_hours: "Çmim negativ", not_published: "Çmimet e nesërme ende nuk janë publikuar.", planned_run: "Funksionimi i planifikuar", feed_in: "Shitja në rrjet", no_data: "Nuk ka çmime për këtë ditë.", hours: "orë", pick: "Zgjidhni sensorin e funksionimit të planifikuar të një kontrate Selectra." },
  sr: { today: "Данас", tomorrow: "Сутра", now: "Сада", average: "Просек", cheapest: "Најјефтиније", most_expensive: "Најскупље", next_run: "Следећи планирани рад", negative_hours: "Негативна цена", not_published: "Цене за сутра још нису објављене.", planned_run: "Планирани рад", feed_in: "Откуп", no_data: "Нема цена за овај дан.", hours: "ч", pick: "Изаберите сензор планираног рада Selectra уговора." },
  sv: { today: "I dag", tomorrow: "I morgon", now: "Nu", average: "Genomsnitt", cheapest: "Billigast", most_expensive: "Dyrast", next_run: "Nästa planerade drift", negative_hours: "Negativt pris", not_published: "Morgondagens priser är inte publicerade ännu.", planned_run: "Planerad drift", feed_in: "Inmatning", no_data: "Inga priser för den här dagen.", hours: "h", pick: "Välj sensorn för planerad drift i ett Selectra-avtal." },
  th: { today: "วันนี้", tomorrow: "พรุ่งนี้", now: "ตอนนี้", average: "เฉลี่ย", cheapest: "ถูกที่สุด", most_expensive: "แพงที่สุด", next_run: "การทำงานตามแผนครั้งถัดไป", negative_hours: "ราคาติดลบ", not_published: "ยังไม่ได้ประกาศราคาของพรุ่งนี้", planned_run: "การทำงานตามแผน", feed_in: "ขายไฟคืน", no_data: "ไม่มีราคาสำหรับวันนี้", hours: "ชม.", pick: "เลือกเซ็นเซอร์การทำงานตามแผนของสัญญา Selectra" },
  tr: { today: "Bugün", tomorrow: "Yarın", now: "Şimdi", average: "Ortalama", cheapest: "En ucuz", most_expensive: "En pahalı", next_run: "Sonraki planlı çalışma", negative_hours: "Negatif fiyat", not_published: "Yarının fiyatları henüz yayımlanmadı.", planned_run: "Planlı çalışma", feed_in: "Satış", no_data: "Bu gün için fiyat yok.", hours: "sa", pick: "Bir Selectra sözleşmesinin planlı çalışma sensörünü seçin." },
  vi: { today: "Hôm nay", tomorrow: "Ngày mai", now: "Hiện tại", average: "Trung bình", cheapest: "Rẻ nhất", most_expensive: "Đắt nhất", next_run: "Lần vận hành theo kế hoạch tiếp theo", negative_hours: "Giá âm", not_published: "Giá ngày mai chưa được công bố.", planned_run: "Vận hành theo kế hoạch", feed_in: "Bán điện", no_data: "Không có giá cho ngày này.", hours: "giờ", pick: "Chọn cảm biến vận hành theo kế hoạch của một hợp đồng Selectra." },
  zh: { today: "今天", tomorrow: "明天", now: "现在", average: "平均", cheapest: "最便宜", most_expensive: "最贵", next_run: "下次计划运行", negative_hours: "负电价", not_published: "明天的价格尚未公布。", planned_run: "计划运行", feed_in: "上网", no_data: "这一天没有价格。", hours: "小时", pick: "请选择一个 Selectra 合同的计划运行传感器。" },
};

/** Texts of the dashboard, section and badge, in the same languages. */
const EXTRA = {
  en: { price_bar: "Selectra price today", cost_today: "Energy cost today", meter: "Energy meter (kWh used)", best_time: "Best time to run", price_unit: "Price unit", negative_feed_in: "Negative feed-in price", prices: "Prices", price_history: "Price, last 7 days", run_history: "Planned Run, last 2 days", details: "Contract", contracts: "Contracts (empty: all of them)", show_badges: "Price badges at the top", show_card: "Price card (today and tomorrow)", show_price_history: "Price over the last 7 days", show_run_history: "Planned Run over the last 2 days", show_details: "Contract details", title: "Title", no_contract: "No Selectra contract yet. Add one under Settings → Devices & services → Add integration → Selectra.", dashboard_description: "Every Selectra contract on one page: today's and tomorrow's prices, the cheapest hours, the price history and Planned Run.", section_description: "One Selectra contract: its prices, cheapest hours, price history and Planned Run.", badge_description: "The price now, coloured from cheap to expensive.", peak_day: "Peak day", critical_peak: "Critical peak", peak_days: "Peak days", show_peak_days: "Peak days (today, tomorrow, now)" },
  ar: { price_bar: "سعر Selectra اليوم", cost_today: "تكلفة الطاقة اليوم", meter: "عداد الطاقة (kWh المستهلكة)", best_time: "أفضل وقت للتشغيل", price_unit: "وحدة السعر", negative_feed_in: "سعر تغذية سالب", prices: "الأسعار", price_history: "السعر، آخر 7 أيام", run_history: "التشغيل المخطط، آخر يومين", details: "العقد", contracts: "العقود (فارغ: جميعها)", show_badges: "شارات الأسعار في الأعلى", show_card: "بطاقة الأسعار (اليوم وغدًا)", show_price_history: "السعر خلال آخر 7 أيام", show_run_history: "التشغيل المخطط خلال آخر يومين", show_details: "تفاصيل العقد", title: "العنوان", no_contract: "لا يوجد عقد Selectra بعد. أضف واحدًا من الإعدادات ← الأجهزة والخدمات ← إضافة تكامل ← Selectra.", dashboard_description: "كل عقود Selectra في صفحة واحدة: أسعار اليوم والغد، أرخص الساعات، سجل الأسعار والتشغيل المخطط.", section_description: "عقد Selectra واحد: أسعاره، أرخص الساعات، سجل الأسعار والتشغيل المخطط.", badge_description: "السعر الآن، ملوّن من الرخيص إلى الغالي.", peak_day: "يوم الذروة", critical_peak: "ذروة حرجة", peak_days: "أيام الذروة", show_peak_days: "أيام الذروة (اليوم، غدًا، الآن)" },
  bg: { price_bar: "Цена Selectra днес", cost_today: "Разход за енергия днес", meter: "Електромер (изразходвани kWh)", best_time: "Най-добро време за пускане", price_unit: "Единица за цена", negative_feed_in: "Отрицателна изкупна цена", prices: "Цени", price_history: "Цена, последните 7 дни", run_history: "Планирана работа, последните 2 дни", details: "Договор", contracts: "Договори (празно: всички)", show_badges: "Значки с цени най-горе", show_card: "Карта с цени (днес и утре)", show_price_history: "Цена за последните 7 дни", show_run_history: "Планирана работа за последните 2 дни", show_details: "Подробности за договора", title: "Заглавие", no_contract: "Все още няма договор със Selectra. Добавете от Настройки → Устройства и услуги → Добавяне на интеграция → Selectra.", dashboard_description: "Всички договори със Selectra на една страница: цените днес и утре, най-евтините часове, историята на цените и планираната работа.", section_description: "Един договор със Selectra: цените, най-евтините часове, историята на цените и планираната работа.", badge_description: "Цената сега, оцветена от евтино към скъпо.", peak_day: "Пиков ден", critical_peak: "Критичен пик", peak_days: "Пикови дни", show_peak_days: "Пикови дни (днес, утре, сега)" },
  bn: { price_bar: "আজকের Selectra মূল্য", cost_today: "আজকের বিদ্যুৎ খরচ", meter: "বিদ্যুৎ মিটার (ব্যবহৃত kWh)", best_time: "চালানোর সেরা সময়", price_unit: "মূল্যের একক", negative_feed_in: "ঋণাত্মক ফিড-ইন মূল্য", prices: "মূল্য", price_history: "মূল্য, গত ৭ দিন", run_history: "পরিকল্পিত পরিচালনা, গত ২ দিন", details: "চুক্তি", contracts: "চুক্তি (খালি: সবগুলো)", show_badges: "উপরে মূল্যের ব্যাজ", show_card: "মূল্যের কার্ড (আজ ও আগামীকাল)", show_price_history: "গত ৭ দিনের মূল্য", show_run_history: "গত ২ দিনের পরিকল্পিত পরিচালনা", show_details: "চুক্তির বিবরণ", title: "শিরোনাম", no_contract: "এখনও কোনো Selectra চুক্তি নেই। সেটিংস → ডিভাইস ও পরিষেবা → ইন্টিগ্রেশন যোগ করুন → Selectra থেকে যোগ করুন।", dashboard_description: "সব Selectra চুক্তি এক পৃষ্ঠায়: আজ ও আগামীকালের মূল্য, সবচেয়ে সস্তা সময়, মূল্যের ইতিহাস ও পরিকল্পিত পরিচালনা।", section_description: "একটি Selectra চুক্তি: এর মূল্য, সবচেয়ে সস্তা সময়, মূল্যের ইতিহাস ও পরিকল্পিত পরিচালনা।", badge_description: "এখনকার মূল্য, সস্তা থেকে দামি রঙে।", peak_day: "পিক দিন", critical_peak: "সংকটপূর্ণ পিক", peak_days: "পিক দিন", show_peak_days: "পিক দিন (আজ, আগামীকাল, এখন)" },
  cs: { price_bar: "Cena Selectra dnes", cost_today: "Náklady na energii dnes", meter: "Elektroměr (spotřebované kWh)", best_time: "Nejlepší čas ke spuštění", price_unit: "Jednotka ceny", negative_feed_in: "Záporná výkupní cena", prices: "Ceny", price_history: "Cena, posledních 7 dní", run_history: "Plánovaný provoz, poslední 2 dny", details: "Smlouva", contracts: "Smlouvy (prázdné: všechny)", show_badges: "Cenové odznaky nahoře", show_card: "Karta s cenami (dnes a zítra)", show_price_history: "Cena za posledních 7 dní", show_run_history: "Plánovaný provoz za poslední 2 dny", show_details: "Údaje o smlouvě", title: "Název", no_contract: "Zatím žádná smlouva Selectra. Přidejte ji v Nastavení → Zařízení a služby → Přidat integraci → Selectra.", dashboard_description: "Všechny smlouvy Selectra na jedné stránce: dnešní a zítřejší ceny, nejlevnější hodiny, historie cen a plánovaný provoz.", section_description: "Jedna smlouva Selectra: její ceny, nejlevnější hodiny, historie cen a plánovaný provoz.", badge_description: "Aktuální cena, barevně od levné po drahou.", peak_day: "Špičkový den", critical_peak: "Kritická špička", peak_days: "Špičkové dny", show_peak_days: "Špičkové dny (dnes, zítra, nyní)" },
  da: { price_bar: "Selectra-pris i dag", cost_today: "Energiudgift i dag", meter: "Elmåler (forbrugte kWh)", best_time: "Bedste tidspunkt at køre", price_unit: "Prisenhed", negative_feed_in: "Negativ afregningspris", prices: "Priser", price_history: "Pris, seneste 7 dage", run_history: "Planlagt drift, seneste 2 dage", details: "Aftale", contracts: "Aftaler (tom: alle)", show_badges: "Prismærker øverst", show_card: "Priskort (i dag og i morgen)", show_price_history: "Pris de seneste 7 dage", show_run_history: "Planlagt drift de seneste 2 dage", show_details: "Aftaledetaljer", title: "Titel", no_contract: "Ingen Selectra-aftale endnu. Tilføj en under Indstillinger → Enheder og tjenester → Tilføj integration → Selectra.", dashboard_description: "Alle Selectra-aftaler på én side: dagens og morgendagens priser, de billigste timer, prishistorikken og planlagt drift.", section_description: "Én Selectra-aftale: priserne, de billigste timer, prishistorikken og planlagt drift.", badge_description: "Prisen nu, farvet fra billig til dyr.", peak_day: "Spidsdag", critical_peak: "Kritisk spids", peak_days: "Spidsdage", show_peak_days: "Spidsdage (i dag, i morgen, nu)" },
  de: { price_bar: "Selectra-Preis heute", cost_today: "Energiekosten heute", meter: "Stromzähler (verbrauchte kWh)", best_time: "Beste Startzeit", price_unit: "Preiseinheit", negative_feed_in: "Negative Einspeisevergütung", prices: "Preise", price_history: "Preis, letzte 7 Tage", run_history: "Geplanter Betrieb, letzte 2 Tage", details: "Vertrag", contracts: "Verträge (leer: alle)", show_badges: "Preis-Badges oben", show_card: "Preiskarte (heute und morgen)", show_price_history: "Preis der letzten 7 Tage", show_run_history: "Geplanter Betrieb der letzten 2 Tage", show_details: "Vertragsdetails", title: "Titel", no_contract: "Noch kein Selectra-Vertrag. Füge einen hinzu unter Einstellungen → Geräte & Dienste → Integration hinzufügen → Selectra.", dashboard_description: "Alle Selectra-Verträge auf einer Seite: die Preise von heute und morgen, die günstigsten Stunden, der Preisverlauf und der geplante Betrieb.", section_description: "Ein Selectra-Vertrag: seine Preise, die günstigsten Stunden, der Preisverlauf und der geplante Betrieb.", badge_description: "Der Preis jetzt, eingefärbt von günstig bis teuer.", peak_day: "Spitzentag", critical_peak: "Kritische Spitze", peak_days: "Spitzentage", show_peak_days: "Spitzentage (heute, morgen, jetzt)" },
  el: { price_bar: "Τιμή Selectra σήμερα", cost_today: "Κόστος ενέργειας σήμερα", meter: "Μετρητής ενέργειας (kWh κατανάλωσης)", best_time: "Καλύτερη ώρα λειτουργίας", price_unit: "Μονάδα τιμής", negative_feed_in: "Αρνητική τιμή έγχυσης", prices: "Τιμές", price_history: "Τιμή, τελευταίες 7 ημέρες", run_history: "Προγραμματισμένη λειτουργία, τελευταίες 2 ημέρες", details: "Συμβόλαιο", contracts: "Συμβόλαια (κενό: όλα)", show_badges: "Σήματα τιμής στην κορυφή", show_card: "Κάρτα τιμών (σήμερα και αύριο)", show_price_history: "Τιμή τις τελευταίες 7 ημέρες", show_run_history: "Προγραμματισμένη λειτουργία τις τελευταίες 2 ημέρες", show_details: "Στοιχεία συμβολαίου", title: "Τίτλος", no_contract: "Δεν υπάρχει ακόμη συμβόλαιο Selectra. Προσθέστε ένα από Ρυθμίσεις → Συσκευές και υπηρεσίες → Προσθήκη ενσωμάτωσης → Selectra.", dashboard_description: "Όλα τα συμβόλαια Selectra σε μία σελίδα: οι τιμές σήμερα και αύριο, οι φθηνότερες ώρες, το ιστορικό τιμών και η προγραμματισμένη λειτουργία.", section_description: "Ένα συμβόλαιο Selectra: οι τιμές, οι φθηνότερες ώρες, το ιστορικό τιμών και η προγραμματισμένη λειτουργία.", badge_description: "Η τιμή τώρα, χρωματισμένη από φθηνή σε ακριβή.", peak_day: "Ημέρα αιχμής", critical_peak: "Κρίσιμη αιχμή", peak_days: "Ημέρες αιχμής", show_peak_days: "Ημέρες αιχμής (σήμερα, αύριο, τώρα)" },
  es: { price_bar: "Precio Selectra de hoy", cost_today: "Coste de energía hoy", meter: "Contador de energía (kWh consumidos)", best_time: "Mejor hora para usar", price_unit: "Unidad de precio", negative_feed_in: "Precio de excedentes negativo", prices: "Precios", price_history: "Precio, últimos 7 días", run_history: "Funcionamiento planificado, últimos 2 días", details: "Contrato", contracts: "Contratos (vacío: todos)", show_badges: "Insignias de precio arriba", show_card: "Tarjeta de precios (hoy y mañana)", show_price_history: "Precio de los últimos 7 días", show_run_history: "Funcionamiento planificado de los últimos 2 días", show_details: "Detalles del contrato", title: "Título", no_contract: "Aún no hay ningún contrato de Selectra. Añade uno en Ajustes → Dispositivos y servicios → Añadir integración → Selectra.", dashboard_description: "Todos los contratos de Selectra en una página: los precios de hoy y mañana, las horas más baratas, el historial de precios y el funcionamiento planificado.", section_description: "Un contrato de Selectra: sus precios, las horas más baratas, el historial de precios y el funcionamiento planificado.", badge_description: "El precio ahora, coloreado de barato a caro.", peak_day: "Día punta", critical_peak: "Punta crítica", peak_days: "Días punta", show_peak_days: "Días punta (hoy, mañana, ahora)" },
  fi: { price_bar: "Selectra-hinta tänään", cost_today: "Energian hinta tänään", meter: "Sähkömittari (käytetyt kWh)", best_time: "Paras käyttöaika", price_unit: "Hintayksikkö", negative_feed_in: "Negatiivinen syöttöhinta", prices: "Hinnat", price_history: "Hinta, viimeiset 7 päivää", run_history: "Suunniteltu käyttö, viimeiset 2 päivää", details: "Sopimus", contracts: "Sopimukset (tyhjä: kaikki)", show_badges: "Hintamerkit ylhäällä", show_card: "Hintakortti (tänään ja huomenna)", show_price_history: "Viimeisten 7 päivän hinta", show_run_history: "Viimeisten 2 päivän suunniteltu käyttö", show_details: "Sopimuksen tiedot", title: "Otsikko", no_contract: "Ei vielä Selectra-sopimusta. Lisää se kohdassa Asetukset → Laitteet ja palvelut → Lisää integraatio → Selectra.", dashboard_description: "Kaikki Selectra-sopimukset yhdellä sivulla: tämän päivän ja huomisen hinnat, edullisimmat tunnit, hintahistoria ja suunniteltu käyttö.", section_description: "Yksi Selectra-sopimus: sen hinnat, edullisimmat tunnit, hintahistoria ja suunniteltu käyttö.", badge_description: "Hinta nyt, väritettynä edullisesta kalliiseen.", peak_day: "Huippupäivä", critical_peak: "Kriittinen huippu", peak_days: "Huippupäivät", show_peak_days: "Huippupäivät (tänään, huomenna, nyt)" },
  fr: { price_bar: "Prix Selectra du jour", cost_today: "Coût de l'énergie aujourd'hui", meter: "Compteur d'énergie (kWh consommés)", best_time: "Meilleur moment pour lancer", price_unit: "Unité de prix", negative_feed_in: "Tarif de rachat négatif", prices: "Prix", price_history: "Prix, 7 derniers jours", run_history: "Marche planifiée, 2 derniers jours", details: "Contrat", contracts: "Contrats (vide : tous)", show_badges: "Badges de prix en haut", show_card: "Carte des prix (aujourd'hui et demain)", show_price_history: "Prix des 7 derniers jours", show_run_history: "Marche planifiée des 2 derniers jours", show_details: "Détails du contrat", title: "Titre", no_contract: "Aucun contrat Selectra pour l'instant. Ajoutez-en un dans Paramètres → Appareils et services → Ajouter une intégration → Selectra.", dashboard_description: "Tous vos contrats Selectra sur une page : les prix d'aujourd'hui et de demain, les heures les moins chères, l'historique des prix et la marche planifiée.", section_description: "Un contrat Selectra : ses prix, les heures les moins chères, l'historique des prix et la marche planifiée.", badge_description: "Le prix actuel, coloré du moins cher au plus cher.", peak_day: "Jour de pointe", critical_peak: "Pointe critique", peak_days: "Jours de pointe", show_peak_days: "Jours de pointe (aujourd'hui, demain, maintenant)" },
  he: { price_bar: "מחיר Selectra היום", cost_today: "עלות האנרגיה היום", meter: "מונה אנרגיה (kWh שנצרכו)", best_time: "הזמן הטוב ביותר להפעלה", price_unit: "יחידת מחיר", negative_feed_in: "תעריף הזנה שלילי", prices: "מחירים", price_history: "מחיר, 7 הימים האחרונים", run_history: "הפעלה מתוכננת, יומיים אחרונים", details: "חוזה", contracts: "חוזים (ריק: כולם)", show_badges: "תגי מחיר למעלה", show_card: "כרטיס מחירים (היום ומחר)", show_price_history: "מחיר ב-7 הימים האחרונים", show_run_history: "הפעלה מתוכננת ביומיים האחרונים", show_details: "פרטי החוזה", title: "כותרת", no_contract: "אין עדיין חוזה Selectra. הוסיפו אחד דרך הגדרות ← מכשירים ושירותים ← הוספת שילוב ← Selectra.", dashboard_description: "כל חוזי Selectra בעמוד אחד: מחירי היום ומחר, השעות הזולות, היסטוריית המחירים וההפעלה המתוכננת.", section_description: "חוזה Selectra אחד: המחירים, השעות הזולות, היסטוריית המחירים וההפעלה המתוכננת.", badge_description: "המחיר עכשיו, צבוע מזול ליקר.", peak_day: "יום שיא", critical_peak: "שיא קריטי", peak_days: "ימי שיא", show_peak_days: "ימי שיא (היום, מחר, עכשיו)" },
  hr: { price_bar: "Selectra cijena danas", cost_today: "Trošak energije danas", meter: "Brojilo energije (potrošeni kWh)", best_time: "Najbolje vrijeme za pokretanje", price_unit: "Jedinica cijene", negative_feed_in: "Negativna otkupna cijena", prices: "Cijene", price_history: "Cijena, zadnjih 7 dana", run_history: "Planirani rad, zadnja 2 dana", details: "Ugovor", contracts: "Ugovori (prazno: svi)", show_badges: "Oznake cijene na vrhu", show_card: "Kartica cijena (danas i sutra)", show_price_history: "Cijena u zadnjih 7 dana", show_run_history: "Planirani rad u zadnja 2 dana", show_details: "Pojedinosti ugovora", title: "Naslov", no_contract: "Još nema Selectra ugovora. Dodajte ga u Postavke → Uređaji i usluge → Dodaj integraciju → Selectra.", dashboard_description: "Svi Selectra ugovori na jednoj stranici: današnje i sutrašnje cijene, najjeftiniji sati, povijest cijena i planirani rad.", section_description: "Jedan Selectra ugovor: njegove cijene, najjeftiniji sati, povijest cijena i planirani rad.", badge_description: "Cijena sada, obojena od jeftine do skupe.", peak_day: "Vršni dan", critical_peak: "Kritični vrh", peak_days: "Vršni dani", show_peak_days: "Vršni dani (danas, sutra, sada)" },
  hu: { price_bar: "Mai Selectra-ár", cost_today: "Mai energiaköltség", meter: "Villanyóra (felhasznált kWh)", best_time: "A legjobb indítási idő", price_unit: "Ár mértékegysége", negative_feed_in: "Negatív betáplálási ár", prices: "Árak", price_history: "Ár, elmúlt 7 nap", run_history: "Tervezett működés, elmúlt 2 nap", details: "Szerződés", contracts: "Szerződések (üres: mind)", show_badges: "Árjelvények felül", show_card: "Árkártya (ma és holnap)", show_price_history: "Az elmúlt 7 nap ára", show_run_history: "Az elmúlt 2 nap tervezett működése", show_details: "A szerződés adatai", title: "Cím", no_contract: "Még nincs Selectra-szerződés. Adjon hozzá egyet itt: Beállítások → Eszközök és szolgáltatások → Integráció hozzáadása → Selectra.", dashboard_description: "Minden Selectra-szerződés egy oldalon: a mai és holnapi árak, a legolcsóbb órák, az ártörténet és a tervezett működés.", section_description: "Egy Selectra-szerződés: az árai, a legolcsóbb órák, az ártörténet és a tervezett működés.", badge_description: "A mostani ár, az olcsótól a drágáig színezve.", peak_day: "Csúcsnap", critical_peak: "Kritikus csúcs", peak_days: "Csúcsnapok", show_peak_days: "Csúcsnapok (ma, holnap, most)" },
  id: { price_bar: "Harga Selectra hari ini", cost_today: "Biaya energi hari ini", meter: "Meteran energi (kWh terpakai)", best_time: "Waktu terbaik untuk menyalakan", price_unit: "Satuan harga", negative_feed_in: "Harga ekspor negatif", prices: "Harga", price_history: "Harga, 7 hari terakhir", run_history: "Operasi terjadwal, 2 hari terakhir", details: "Kontrak", contracts: "Kontrak (kosong: semua)", show_badges: "Lencana harga di atas", show_card: "Kartu harga (hari ini dan besok)", show_price_history: "Harga 7 hari terakhir", show_run_history: "Operasi terjadwal 2 hari terakhir", show_details: "Detail kontrak", title: "Judul", no_contract: "Belum ada kontrak Selectra. Tambahkan di Pengaturan → Perangkat & layanan → Tambah integrasi → Selectra.", dashboard_description: "Semua kontrak Selectra dalam satu halaman: harga hari ini dan besok, jam termurah, riwayat harga, dan operasi terjadwal.", section_description: "Satu kontrak Selectra: harganya, jam termurah, riwayat harga, dan operasi terjadwal.", badge_description: "Harga saat ini, berwarna dari murah ke mahal.", peak_day: "Hari puncak", critical_peak: "Puncak kritis", peak_days: "Hari puncak", show_peak_days: "Hari puncak (hari ini, besok, sekarang)" },
  it: { price_bar: "Prezzo Selectra di oggi", cost_today: "Costo dell'energia oggi", meter: "Contatore di energia (kWh consumati)", best_time: "Momento migliore per avviare", price_unit: "Unità di prezzo", negative_feed_in: "Prezzo di immissione negativo", prices: "Prezzi", price_history: "Prezzo, ultimi 7 giorni", run_history: "Funzionamento pianificato, ultimi 2 giorni", details: "Contratto", contracts: "Contratti (vuoto: tutti)", show_badges: "Badge dei prezzi in alto", show_card: "Scheda prezzi (oggi e domani)", show_price_history: "Prezzo degli ultimi 7 giorni", show_run_history: "Funzionamento pianificato degli ultimi 2 giorni", show_details: "Dettagli del contratto", title: "Titolo", no_contract: "Ancora nessun contratto Selectra. Aggiungine uno in Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Selectra.", dashboard_description: "Tutti i contratti Selectra in una pagina: i prezzi di oggi e domani, le ore più economiche, lo storico dei prezzi e il funzionamento pianificato.", section_description: "Un contratto Selectra: i suoi prezzi, le ore più economiche, lo storico dei prezzi e il funzionamento pianificato.", badge_description: "Il prezzo attuale, colorato da economico a caro.", peak_day: "Giorno di picco", critical_peak: "Picco critico", peak_days: "Giorni di picco", show_peak_days: "Giorni di picco (oggi, domani, ora)" },
  ja: { price_bar: "今日の Selectra 価格", cost_today: "今日の電力量料金", meter: "電力量計（使用 kWh）", best_time: "最適な稼働時間", price_unit: "価格の単位", negative_feed_in: "マイナス売電価格", prices: "料金", price_history: "料金（過去 7 日間）", run_history: "計画稼働（過去 2 日間）", details: "契約", contracts: "契約（空欄ですべて）", show_badges: "上部に料金バッジ", show_card: "料金カード（今日と明日）", show_price_history: "過去 7 日間の料金", show_run_history: "過去 2 日間の計画稼働", show_details: "契約の詳細", title: "タイトル", no_contract: "Selectra の契約がまだありません。設定 → デバイスとサービス → 統合を追加 → Selectra から追加してください。", dashboard_description: "すべての Selectra 契約を 1 ページに：今日と明日の料金、最安の時間帯、料金の履歴、計画稼働。", section_description: "1 つの Selectra 契約：料金、最安の時間帯、料金の履歴、計画稼働。", badge_description: "現在の料金を、安い〜高いの色で表示します。", peak_day: "ピーク日", critical_peak: "クリティカルピーク", peak_days: "ピーク日", show_peak_days: "ピーク日（今日・明日・現在）" },
  ko: { price_bar: "오늘의 Selectra 가격", cost_today: "오늘 전력량 요금", meter: "전력량계 (사용 kWh)", best_time: "가동하기 가장 좋은 시간", price_unit: "가격 단위", negative_feed_in: "마이너스 판매 단가", prices: "요금", price_history: "요금, 최근 7일", run_history: "계획된 가동, 최근 2일", details: "계약", contracts: "계약 (비우면 전체)", show_badges: "상단에 요금 배지", show_card: "요금 카드 (오늘과 내일)", show_price_history: "최근 7일 요금", show_run_history: "최근 2일 계획된 가동", show_details: "계약 세부 정보", title: "제목", no_contract: "아직 Selectra 계약이 없습니다. 설정 → 기기 및 서비스 → 통합 추가 → Selectra에서 추가하세요.", dashboard_description: "모든 Selectra 계약을 한 페이지에: 오늘과 내일 요금, 가장 저렴한 시간, 요금 기록, 계획된 가동.", section_description: "Selectra 계약 하나: 요금, 가장 저렴한 시간, 요금 기록, 계획된 가동.", badge_description: "현재 요금, 저렴함부터 비쌈까지 색으로 표시.", peak_day: "피크일", critical_peak: "긴급 피크", peak_days: "피크일", show_peak_days: "피크일 (오늘, 내일, 지금)" },
  mk: { price_bar: "Цена Selectra денес", cost_today: "Трошок за енергија денес", meter: "Броило за енергија (потрошени kWh)", best_time: "Најдобро време за вклучување", price_unit: "Единица за цена", negative_feed_in: "Негативна откупна цена", prices: "Цени", price_history: "Цена, последните 7 дена", run_history: "Планирана работа, последните 2 дена", details: "Договор", contracts: "Договори (празно: сите)", show_badges: "Значки со цена горе", show_card: "Картичка со цени (денес и утре)", show_price_history: "Цена во последните 7 дена", show_run_history: "Планирана работа во последните 2 дена", show_details: "Детали за договорот", title: "Наслов", no_contract: "Сè уште нема договор со Selectra. Додајте во Поставки → Уреди и услуги → Додај интеграција → Selectra.", dashboard_description: "Сите договори со Selectra на една страница: цените денес и утре, најевтините часови, историјата на цените и планираната работа.", section_description: "Еден договор со Selectra: цените, најевтините часови, историјата на цените и планираната работа.", badge_description: "Цената сега, обоена од евтина до скапа.", peak_day: "Вршен ден", critical_peak: "Критичен врв", peak_days: "Вршни денови", show_peak_days: "Вршни денови (денес, утре, сега)" },
  ms: { price_bar: "Harga Selectra hari ini", cost_today: "Kos tenaga hari ini", meter: "Meter tenaga (kWh digunakan)", best_time: "Masa terbaik untuk menghidupkan", price_unit: "Unit harga", negative_feed_in: "Harga eksport negatif", prices: "Harga", price_history: "Harga, 7 hari terakhir", run_history: "Operasi berjadual, 2 hari terakhir", details: "Kontrak", contracts: "Kontrak (kosong: semua)", show_badges: "Lencana harga di atas", show_card: "Kad harga (hari ini dan esok)", show_price_history: "Harga 7 hari terakhir", show_run_history: "Operasi berjadual 2 hari terakhir", show_details: "Butiran kontrak", title: "Tajuk", no_contract: "Belum ada kontrak Selectra. Tambah satu di Tetapan → Peranti & perkhidmatan → Tambah integrasi → Selectra.", dashboard_description: "Semua kontrak Selectra dalam satu halaman: harga hari ini dan esok, jam termurah, sejarah harga dan operasi berjadual.", section_description: "Satu kontrak Selectra: harganya, jam termurah, sejarah harga dan operasi berjadual.", badge_description: "Harga sekarang, berwarna dari murah ke mahal.", peak_day: "Hari puncak", critical_peak: "Puncak kritikal", peak_days: "Hari puncak", show_peak_days: "Hari puncak (hari ini, esok, sekarang)" },
  nb: { price_bar: "Selectra-pris i dag", cost_today: "Energikostnad i dag", meter: "Strømmåler (brukte kWh)", best_time: "Beste tidspunkt å starte", price_unit: "Prisenhet", negative_feed_in: "Negativ innmatingspris", prices: "Priser", price_history: "Pris, siste 7 dager", run_history: "Planlagt drift, siste 2 dager", details: "Avtale", contracts: "Avtaler (tomt: alle)", show_badges: "Prismerker øverst", show_card: "Priskort (i dag og i morgen)", show_price_history: "Prisen de siste 7 dagene", show_run_history: "Planlagt drift de siste 2 dagene", show_details: "Avtaledetaljer", title: "Tittel", no_contract: "Ingen Selectra-avtale ennå. Legg til en under Innstillinger → Enheter og tjenester → Legg til integrasjon → Selectra.", dashboard_description: "Alle Selectra-avtaler på én side: prisene i dag og i morgen, de billigste timene, prishistorikken og planlagt drift.", section_description: "Én Selectra-avtale: prisene, de billigste timene, prishistorikken og planlagt drift.", badge_description: "Prisen nå, farget fra billig til dyr.", peak_day: "Toppdag", critical_peak: "Kritisk topp", peak_days: "Toppdager", show_peak_days: "Toppdager (i dag, i morgen, nå)" },
  nl: { price_bar: "Selectra-prijs vandaag", cost_today: "Energiekosten vandaag", meter: "Energiemeter (verbruikte kWh)", best_time: "Beste starttijd", price_unit: "Prijseenheid", negative_feed_in: "Negatieve terugleverprijs", prices: "Prijzen", price_history: "Prijs, laatste 7 dagen", run_history: "Gepland gebruik, laatste 2 dagen", details: "Contract", contracts: "Contracten (leeg: allemaal)", show_badges: "Prijsbadges bovenaan", show_card: "Prijskaart (vandaag en morgen)", show_price_history: "Prijs van de laatste 7 dagen", show_run_history: "Gepland gebruik van de laatste 2 dagen", show_details: "Contractgegevens", title: "Titel", no_contract: "Nog geen Selectra-contract. Voeg er een toe via Instellingen → Apparaten & diensten → Integratie toevoegen → Selectra.", dashboard_description: "Al je Selectra-contracten op één pagina: de prijzen van vandaag en morgen, de goedkoopste uren, de prijsgeschiedenis en gepland gebruik.", section_description: "Eén Selectra-contract: de prijzen, de goedkoopste uren, de prijsgeschiedenis en gepland gebruik.", badge_description: "De prijs nu, gekleurd van goedkoop naar duur.", peak_day: "Piekdag", critical_peak: "Kritieke piek", peak_days: "Piekdagen", show_peak_days: "Piekdagen (vandaag, morgen, nu)" },
  pl: { price_bar: "Cena Selectra dziś", cost_today: "Koszt energii dziś", meter: "Licznik energii (zużyte kWh)", best_time: "Najlepsza pora na uruchomienie", price_unit: "Jednostka ceny", negative_feed_in: "Ujemna cena oddawania energii", prices: "Ceny", price_history: "Cena, ostatnie 7 dni", run_history: "Zaplanowane uruchomienie, ostatnie 2 dni", details: "Umowa", contracts: "Umowy (puste: wszystkie)", show_badges: "Plakietki z ceną na górze", show_card: "Karta cen (dziś i jutro)", show_price_history: "Cena z ostatnich 7 dni", show_run_history: "Zaplanowane uruchomienie z ostatnich 2 dni", show_details: "Szczegóły umowy", title: "Tytuł", no_contract: "Nie ma jeszcze umowy Selectra. Dodaj ją w Ustawienia → Urządzenia i usługi → Dodaj integrację → Selectra.", dashboard_description: "Wszystkie umowy Selectra na jednej stronie: ceny na dziś i jutro, najtańsze godziny, historia cen i zaplanowane uruchomienie.", section_description: "Jedna umowa Selectra: jej ceny, najtańsze godziny, historia cen i zaplanowane uruchomienie.", badge_description: "Cena teraz, w kolorach od taniej do drogiej.", peak_day: "Dzień szczytowy", critical_peak: "Szczyt krytyczny", peak_days: "Dni szczytowe", show_peak_days: "Dni szczytowe (dziś, jutro, teraz)" },
  pt: { price_bar: "Preço Selectra de hoje", cost_today: "Custo da energia hoje", meter: "Contador de energia (kWh consumidos)", best_time: "Melhor hora para ligar", price_unit: "Unidade de preço", negative_feed_in: "Preço de injeção negativo", prices: "Preços", price_history: "Preço, últimos 7 dias", run_history: "Funcionamento planeado, últimos 2 dias", details: "Contrato", contracts: "Contratos (vazio: todos)", show_badges: "Distintivos de preço no topo", show_card: "Cartão de preços (hoje e amanhã)", show_price_history: "Preço dos últimos 7 dias", show_run_history: "Funcionamento planeado dos últimos 2 dias", show_details: "Detalhes do contrato", title: "Título", no_contract: "Ainda não há contrato Selectra. Adicione um em Definições → Dispositivos e serviços → Adicionar integração → Selectra.", dashboard_description: "Todos os contratos Selectra numa página: os preços de hoje e amanhã, as horas mais baratas, o histórico de preços e o funcionamento planeado.", section_description: "Um contrato Selectra: os preços, as horas mais baratas, o histórico de preços e o funcionamento planeado.", badge_description: "O preço agora, colorido de barato a caro.", peak_day: "Dia de ponta", critical_peak: "Ponta crítica", peak_days: "Dias de ponta", show_peak_days: "Dias de ponta (hoje, amanhã, agora)" },
  ro: { price_bar: "Prețul Selectra de azi", cost_today: "Costul energiei azi", meter: "Contor de energie (kWh consumați)", best_time: "Cel mai bun moment de pornire", price_unit: "Unitatea prețului", negative_feed_in: "Preț negativ pentru energia livrată", prices: "Prețuri", price_history: "Preț, ultimele 7 zile", run_history: "Funcționare planificată, ultimele 2 zile", details: "Contract", contracts: "Contracte (gol: toate)", show_badges: "Insigne de preț sus", show_card: "Card de prețuri (azi și mâine)", show_price_history: "Prețul din ultimele 7 zile", show_run_history: "Funcționarea planificată din ultimele 2 zile", show_details: "Detalii contract", title: "Titlu", no_contract: "Încă nu există niciun contract Selectra. Adăugați unul din Setări → Dispozitive și servicii → Adăugați integrare → Selectra.", dashboard_description: "Toate contractele Selectra pe o pagină: prețurile de azi și de mâine, cele mai ieftine ore, istoricul prețurilor și funcționarea planificată.", section_description: "Un contract Selectra: prețurile, cele mai ieftine ore, istoricul prețurilor și funcționarea planificată.", badge_description: "Prețul acum, colorat de la ieftin la scump.", peak_day: "Zi de vârf", critical_peak: "Vârf critic", peak_days: "Zile de vârf", show_peak_days: "Zile de vârf (azi, mâine, acum)" },
  sq: { price_bar: "Çmimi Selectra sot", cost_today: "Kostoja e energjisë sot", meter: "Matësi i energjisë (kWh të konsumuara)", best_time: "Koha më e mirë për ndezje", price_unit: "Njësia e çmimit", negative_feed_in: "Çmim negativ i shitjes në rrjet", prices: "Çmimet", price_history: "Çmimi, 7 ditët e fundit", run_history: "Funksionimi i planifikuar, 2 ditët e fundit", details: "Kontrata", contracts: "Kontratat (bosh: të gjitha)", show_badges: "Distinktivët e çmimit lart", show_card: "Karta e çmimeve (sot dhe nesër)", show_price_history: "Çmimi i 7 ditëve të fundit", show_run_history: "Funksionimi i planifikuar i 2 ditëve të fundit", show_details: "Detajet e kontratës", title: "Titulli", no_contract: "Ende nuk ka kontratë Selectra. Shtoni një te Cilësimet → Pajisjet dhe shërbimet → Shto integrim → Selectra.", dashboard_description: "Të gjitha kontratat Selectra në një faqe: çmimet e sotme dhe të nesërme, orët më të lira, historiku i çmimeve dhe funksionimi i planifikuar.", section_description: "Një kontratë Selectra: çmimet, orët më të lira, historiku i çmimeve dhe funksionimi i planifikuar.", badge_description: "Çmimi tani, i ngjyrosur nga i lirë në i shtrenjtë.", peak_day: "Ditë pik", critical_peak: "Pik kritik", peak_days: "Ditë pik", show_peak_days: "Ditë pik (sot, nesër, tani)" },
  sr: { price_bar: "Selectra цена данас", cost_today: "Трошак енергије данас", meter: "Бројило енергије (потрошени kWh)", best_time: "Најбоље време за покретање", price_unit: "Јединица цене", negative_feed_in: "Негативна откупна цена", prices: "Цене", price_history: "Цена, последњих 7 дана", run_history: "Планирани рад, последња 2 дана", details: "Уговор", contracts: "Уговори (празно: сви)", show_badges: "Беџеви са ценом на врху", show_card: "Картица цена (данас и сутра)", show_price_history: "Цена у последњих 7 дана", show_run_history: "Планирани рад у последња 2 дана", show_details: "Детаљи уговора", title: "Наслов", no_contract: "Још нема Selectra уговора. Додајте га у Подешавања → Уређаји и услуге → Додај интеграцију → Selectra.", dashboard_description: "Сви Selectra уговори на једној страници: данашње и сутрашње цене, најјефтинији сати, историја цена и планирани рад.", section_description: "Један Selectra уговор: његове цене, најјефтинији сати, историја цена и планирани рад.", badge_description: "Цена сада, обојена од јефтине до скупе.", peak_day: "Вршни дан", critical_peak: "Критични врх", peak_days: "Вршни дани", show_peak_days: "Вршни дани (данас, сутра, сада)" },
  sv: { price_bar: "Selectra-pris i dag", cost_today: "Energikostnad i dag", meter: "Elmätare (förbrukade kWh)", best_time: "Bästa tid att köra", price_unit: "Prisenhet", negative_feed_in: "Negativt inmatningspris", prices: "Priser", price_history: "Pris, senaste 7 dagarna", run_history: "Planerad drift, senaste 2 dagarna", details: "Avtal", contracts: "Avtal (tomt: alla)", show_badges: "Prismärken högst upp", show_card: "Priskort (i dag och i morgon)", show_price_history: "Priset de senaste 7 dagarna", show_run_history: "Planerad drift de senaste 2 dagarna", show_details: "Avtalsuppgifter", title: "Titel", no_contract: "Inget Selectra-avtal ännu. Lägg till ett under Inställningar → Enheter och tjänster → Lägg till integration → Selectra.", dashboard_description: "Alla Selectra-avtal på en sida: priserna i dag och i morgon, de billigaste timmarna, prishistoriken och planerad drift.", section_description: "Ett Selectra-avtal: priserna, de billigaste timmarna, prishistoriken och planerad drift.", badge_description: "Priset nu, färgat från billigt till dyrt.", peak_day: "Toppdag", critical_peak: "Kritisk topp", peak_days: "Toppdagar", show_peak_days: "Toppdagar (i dag, i morgon, nu)" },
  th: { price_bar: "ราคา Selectra วันนี้", cost_today: "ค่าพลังงานวันนี้", meter: "มิเตอร์ไฟฟ้า (kWh ที่ใช้)", best_time: "เวลาที่ดีที่สุดในการใช้งาน", price_unit: "หน่วยราคา", negative_feed_in: "ราคาขายไฟคืนติดลบ", prices: "ราคา", price_history: "ราคา 7 วันล่าสุด", run_history: "การทำงานตามแผน 2 วันล่าสุด", details: "สัญญา", contracts: "สัญญา (ว่าง: ทั้งหมด)", show_badges: "ป้ายราคาด้านบน", show_card: "การ์ดราคา (วันนี้และพรุ่งนี้)", show_price_history: "ราคาใน 7 วันล่าสุด", show_run_history: "การทำงานตามแผนใน 2 วันล่าสุด", show_details: "รายละเอียดสัญญา", title: "ชื่อ", no_contract: "ยังไม่มีสัญญา Selectra เพิ่มได้ที่ การตั้งค่า → อุปกรณ์และบริการ → เพิ่มการผสานรวม → Selectra", dashboard_description: "ทุกสัญญา Selectra ในหน้าเดียว: ราคาวันนี้และพรุ่งนี้ ชั่วโมงที่ถูกที่สุด ประวัติราคา และการทำงานตามแผน", section_description: "สัญญา Selectra หนึ่งรายการ: ราคา ชั่วโมงที่ถูกที่สุด ประวัติราคา และการทำงานตามแผน", badge_description: "ราคาตอนนี้ ไล่สีจากถูกไปแพง", peak_day: "วันพีค", critical_peak: "พีควิกฤต", peak_days: "วันพีค", show_peak_days: "วันพีค (วันนี้ พรุ่งนี้ ตอนนี้)" },
  tr: { price_bar: "Bugünkü Selectra fiyatı", cost_today: "Bugünkü enerji maliyeti", meter: "Enerji sayacı (tüketilen kWh)", best_time: "En iyi çalıştırma zamanı", price_unit: "Fiyat birimi", negative_feed_in: "Negatif satış fiyatı", prices: "Fiyatlar", price_history: "Fiyat, son 7 gün", run_history: "Planlı çalışma, son 2 gün", details: "Sözleşme", contracts: "Sözleşmeler (boş: tümü)", show_badges: "Üstte fiyat rozetleri", show_card: "Fiyat kartı (bugün ve yarın)", show_price_history: "Son 7 günün fiyatı", show_run_history: "Son 2 günün planlı çalışması", show_details: "Sözleşme ayrıntıları", title: "Başlık", no_contract: "Henüz Selectra sözleşmesi yok. Ayarlar → Cihazlar ve hizmetler → Entegrasyon ekle → Selectra'dan ekleyin.", dashboard_description: "Tüm Selectra sözleşmeleri tek sayfada: bugünün ve yarının fiyatları, en ucuz saatler, fiyat geçmişi ve planlı çalışma.", section_description: "Tek bir Selectra sözleşmesi: fiyatları, en ucuz saatler, fiyat geçmişi ve planlı çalışma.", badge_description: "Şu anki fiyat, ucuzdan pahalıya renklendirilmiş.", peak_day: "Zirve günü", critical_peak: "Kritik zirve", peak_days: "Zirve günleri", show_peak_days: "Zirve günleri (bugün, yarın, şimdi)" },
  vi: { price_bar: "Giá Selectra hôm nay", cost_today: "Chi phí điện năng hôm nay", meter: "Đồng hồ điện (kWh đã dùng)", best_time: "Thời điểm tốt nhất để chạy", price_unit: "Đơn vị giá", negative_feed_in: "Giá bán điện âm", prices: "Giá", price_history: "Giá, 7 ngày qua", run_history: "Vận hành theo kế hoạch, 2 ngày qua", details: "Hợp đồng", contracts: "Hợp đồng (để trống: tất cả)", show_badges: "Huy hiệu giá ở trên cùng", show_card: "Thẻ giá (hôm nay và ngày mai)", show_price_history: "Giá trong 7 ngày qua", show_run_history: "Vận hành theo kế hoạch trong 2 ngày qua", show_details: "Chi tiết hợp đồng", title: "Tiêu đề", no_contract: "Chưa có hợp đồng Selectra nào. Hãy thêm trong Cài đặt → Thiết bị & dịch vụ → Thêm tích hợp → Selectra.", dashboard_description: "Mọi hợp đồng Selectra trên một trang: giá hôm nay và ngày mai, giờ rẻ nhất, lịch sử giá và vận hành theo kế hoạch.", section_description: "Một hợp đồng Selectra: giá, giờ rẻ nhất, lịch sử giá và vận hành theo kế hoạch.", badge_description: "Giá hiện tại, tô màu từ rẻ đến đắt.", peak_day: "Ngày cao điểm", critical_peak: "Cao điểm tới hạn", peak_days: "Ngày cao điểm", show_peak_days: "Ngày cao điểm (hôm nay, ngày mai, bây giờ)" },
  zh: { price_bar: "今日 Selectra 电价", cost_today: "今日电能费用", meter: "电表（用电 kWh）", best_time: "最佳运行时间", price_unit: "价格单位", negative_feed_in: "负上网电价", prices: "电价", price_history: "电价（最近 7 天）", run_history: "计划运行（最近 2 天）", details: "合同", contracts: "合同（留空：全部）", show_badges: "顶部电价徽章", show_card: "电价卡片（今天和明天）", show_price_history: "最近 7 天的电价", show_run_history: "最近 2 天的计划运行", show_details: "合同详情", title: "标题", no_contract: "还没有 Selectra 合同。请在 设置 → 设备与服务 → 添加集成 → Selectra 中添加。", dashboard_description: "所有 Selectra 合同集中在一页：今天和明天的电价、最便宜的时段、电价历史和计划运行。", section_description: "一个 Selectra 合同：电价、最便宜的时段、电价历史和计划运行。", badge_description: "当前电价，按便宜到昂贵着色。", peak_day: "高峰日", critical_peak: "关键高峰", peak_days: "高峰日", show_peak_days: "高峰日（今天、明天、现在）" },
};

function text(hass, key) {
  const lang = ((hass && (hass.locale?.language || hass.language)) || "en").slice(0, 2).toLowerCase();
  return (TEXT[lang] || TEXT.en)[key] || (EXTRA[lang] || EXTRA.en)[key] || TEXT.en[key] || EXTRA.en[key];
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

/** Peak-day values with no price jump, as the integration's CALM set. */
const CALM_DAYS = ["no_event", "low", "standard", "blue", "white", "not_ejp", "normal", "equilibre", "eco", "bonus"];
/** A middling day: Tempo white. */
const MIDDLE_DAYS = ["white", "standard"];

/** A peak-day sensor's events as hours of its day: [{from, to}]. */
function eventHours(stateObj) {
  const events = stateObj?.attributes?.events || [];
  const hours = (value) => {
    const [h, m] = String(value).split(":").map(Number);
    return h + (m || 0) / 60;
  };
  return events
    .map((e) => ({ from: hours(e.start ?? "00:00"), to: hours(e.end ?? "24:00") }))
    .filter((e) => Number.isFinite(e.from) && Number.isFinite(e.to) && e.to > e.from);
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

/**
 * Feed-in for one day, on a contract that has it: the price shown (now on
 * today, the time-weighted average on another day) and the hours in which
 * exporting costs money. Null without feed-in prices.
 */
function feedInOf(periods, current) {
  const feed = periods
    .filter((p) => typeof p.feed_in_price === "number")
    .map((p) => ({ ...p, price: p.feed_in_price }));
  if (!feed.length) return null;
  const isNow = Boolean(current && typeof current.feed_in_price === "number");
  return {
    isNow,
    shown: isNow ? current.feed_in_price : summarize(feed).average,
    negative: windowsWhere(feed, (price) => price < 0),
  };
}

/** A period's price in words (cheapest, most expensive, negative), so the bars don't rely on colour alone. */
function priceWords(t, price, summary) {
  if (price < 0) return t("negative_hours");
  if (summary.highest - summary.lowest < 1e-9) return "";
  if (Math.abs(price - summary.lowest) < 1e-9) return t("cheapest");
  if (Math.abs(price - summary.highest) < 1e-9) return t("most_expensive");
  return "";
}

/**
 * Currencies whose smaller unit is how bills usually show a kWh price, with that
 * unit's word per language. Any other currency (JPY, KRW, HUF, CZK, CLP, ISK, …)
 * keeps its main unit whatever the card is set to.
 */
const MINOR_UNITS = {
  EUR: { en: "c", fr: "c€", default: "ct" },
  USD: { default: "¢" },
  CAD: { default: "¢" },
  SGD: { default: "¢" },
  HKD: { default: "¢" },
  GBP: { default: "p" },
  AUD: { default: "c" },
  NZD: { default: "c" },
  ZAR: { default: "c" },
  SEK: { default: "öre" },
  NOK: { default: "øre" },
  DKK: { default: "øre" },
  CHF: { de: "Rp.", default: "ct." },
  PLN: { default: "gr" },
};

/** The word for a currency's hundredth ("ct", "¢", "p"), or null where prices aren't shown that way. */
function minorUnit(currency, language) {
  const unit = MINOR_UNITS[String(currency || "").toUpperCase()];
  if (!unit) return null;
  return unit[String(language || "en").slice(0, 2).toLowerCase()] || unit.default;
}

/** The currency's own sign ("€", "$", "kr"), for the price unit choice. */
function currencySign(currency, language) {
  try {
    return new Intl.NumberFormat(language || "en", { style: "currency", currency, currencyDisplay: "narrowSymbol" })
      .formatToParts(0).find((part) => part.type === "currency").value;
  } catch (err) {
    return currency || "";
  }
}

/** The two price units a contract can be shown in, or null when it has only one. */
function priceUnitChoice(currency, language) {
  const minor = minorUnit(currency, language);
  return minor
    ? [{ value: "main", label: `${currencySign(currency, language)}/kWh` }, { value: "minor", label: `${minor}/kWh` }]
    : null;
}

/** A kWh price in the user's number format: "€ 0,1552/kWh", or "15.52 ct/kWh" with the smaller unit. */
function formatPrice(hass, value, currency, priceUnit) {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  const locale = hass?.locale?.language || hass?.language || "en";
  const minor = priceUnit === "minor" ? minorUnit(currency, locale) : null;
  if (minor) {
    const number = new Intl.NumberFormat(locale, { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(value * 100);
    // "7.63¢/kWh" as in the US, "15.52 ct/kWh" elsewhere.
    return `${number}${minor === "¢" ? "" : " "}${minor}/kWh`;
  }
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

/** The moment a local day ("2026-12-16") starts, in Home Assistant's time zone. */
function localMidnight(day, timeZone) {
  const [year, month, date] = day.split("-").map(Number);
  let guess = Date.UTC(year, month - 1, date);
  // Two steps settle any offset, daylight saving included.
  for (let i = 0; i < 2; i += 1) {
    const local = localParts(new Date(guess), timeZone);
    const ahead = local.day === day ? local.hours : local.day < day ? local.hours - 24 : local.hours + 24;
    guess -= ahead * 3600 * 1000;
  }
  return guess;
}

/**
 * The cheapest block of `hours` that starts between `fromHours` and
 * `untilHours` of `day` (past 24 is the next day), in steps of 15 minutes:
 * when to start a dishwasher or a washing machine. A block with a gap in the
 * prices is skipped. The earliest wins a tie. Null when none fits.
 */
function cheapestBlock(prices, day, timeZone, hours, fromHours = 0, untilHours = 24) {
  const series = prices
    .map((p) => ({ s: new Date(p.start).getTime(), e: new Date(p.end).getTime(), price: p.price }))
    .filter((p) => p.e > p.s)
    .sort((a, b) => a.s - b.s);
  if (!series.length) return null;
  const midnight = localMidnight(day, timeZone);
  const step = 15 * 60 * 1000;
  const length = hours * 3600 * 1000;
  const first = Math.ceil((Math.max(fromHours, 0) * 3600 * 1000 - 1) / step) * step;
  let best = null;
  for (let offset = first; offset < untilHours * 3600 * 1000; offset += step) {
    const start = midnight + offset;
    const end = start + length;
    let covered = 0;
    let cost = 0;
    for (const p of series) {
      if (p.e <= start) continue;
      if (p.s >= end) break;
      const overlap = Math.min(p.e, end) - Math.max(p.s, start);
      covered += overlap;
      cost += overlap * p.price;
    }
    if (covered < length - 1000) continue;
    const average = cost / length;
    if (!best || average < best.average - 1e-12) {
      best = { start: new Date(start), end: new Date(end), from: offset / 3600000, to: offset / 3600000 + hours, average };
    }
  }
  return best;
}

/** The meters the cost can be worked out from: energy counters that keep statistics. */
const METER_SELECTOR = { domain: "sensor", device_class: "energy" };

/** How long a block can be in the card, in hours. */
const BLOCK_HOURS = [1, 2, 3, 4];

/**
 * What the energy used cost: each interval of the meter's statistics
 * ({start, end} in ms, `change` in kWh) at the time-weighted price over that
 * interval. Energy only: no standing charge or other fixed part. Use in an
 * interval without a price for all of it is counted in `kwh`, not in `cost`.
 */
function energyCost(usage, prices) {
  const series = prices
    .map((p) => ({ s: new Date(p.start).getTime(), e: new Date(p.end).getTime(), price: p.price }))
    .filter((p) => p.e > p.s && typeof p.price === "number");
  let cost = 0;
  let kwh = 0;
  let unpriced = 0;
  for (const u of usage) {
    if (typeof u.change !== "number" || !(u.end > u.start)) continue;
    kwh += u.change;
    let covered = 0;
    let weighted = 0;
    for (const p of series) {
      const overlap = Math.min(p.e, u.end) - Math.max(p.s, u.start);
      if (overlap > 0) {
        covered += overlap;
        weighted += overlap * p.price;
      }
    }
    if (covered < u.end - u.start - 1000) {
      unpriced += u.change;
    } else {
      cost += u.change * (weighted / covered);
    }
  }
  return { cost, kwh, unpriced };
}

/** A sum of money in the user's format, two decimals: "€ 1,23". */
function formatMoney(hass, value, currency) {
  const locale = hass?.locale?.language || hass?.language || "en";
  try {
    return new Intl.NumberFormat(locale, { style: "currency", currency, minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(value);
  } catch (err) {
    return `${value.toFixed(2)} ${currency || ""}`.trim();
  }
}

/** What a Planned Run sensor says of today: its periods, and the one going on now. */
function pricesToday(hass, state) {
  const timeZone = hass.config?.time_zone || Intl.DateTimeFormat().resolvedOptions().timeZone;
  const prices = (state.attributes.prices || []).filter((p) => typeof p.price === "number");
  const { day: today, hours: nowHours } = localParts(new Date(), timeZone);
  const periods = dayPeriods(prices, today, timeZone);
  const current = periods.find((p) => p.from <= nowHours && nowHours < p.to);
  return { timeZone, prices, currency: state.attributes.currency, today, nowHours, periods, current };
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
    return formatPrice(this._hass, value, currency, this._config?.price_unit);
  }

  /**
   * The meter's use since midnight, from Home Assistant's statistics: 5-minute
   * rows, or hourly ones where there are none. Asked at most every 5 minutes;
   * null until the first answer is in.
   */
  _usage(meter, midnight) {
    const key = `${meter}|${midnight}`;
    const cached = this._usageCache && this._usageCache.key === key ? this._usageCache : null;
    if ((cached && Date.now() - cached.at < 5 * 60 * 1000) || this._usageLoading === key) {
      return cached ? cached.rows : null;
    }
    this._usageLoading = key;
    const ask = (period) => this._hass.callWS({
      type: "recorder/statistics_during_period",
      start_time: new Date(midnight).toISOString(),
      end_time: new Date().toISOString(),
      statistic_ids: [meter],
      period,
      types: ["change"],
      units: { energy: "kWh" },
    }).then((answer) => (answer?.[meter] || []).map((row) => ({
      start: typeof row.start === "number" ? row.start : Date.parse(row.start),
      end: typeof row.end === "number" ? row.end : Date.parse(row.end),
      change: row.change,
    })));
    ask("5minute")
      .then((rows) => (rows.length ? rows : ask("hour")))
      .then((rows) => { this._usageCache = { key, at: Date.now(), rows }; })
      .catch(() => { this._usageCache = { key, at: Date.now(), rows: null }; })
      .finally(() => {
        this._usageLoading = null;
        this._render();
      });
    return cached ? cached.rows : null;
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

    const { timeZone, prices, currency, today, nowHours, periods: todayPeriods, current } = pricesToday(hass, state);
    // The calendar day after today; noon avoids any daylight-saving edge.
    const [year, month, date] = today.split("-").map(Number);
    const tomorrow = localParts(new Date(Date.UTC(year, month - 1, date + 1, 12)), timeZone).day;

    const days = { today: todayPeriods, tomorrow: dayPeriods(prices, tomorrow, timeZone) };
    const summaries = { today: summarize(days.today), tomorrow: summarize(days.tomorrow) };
    const tomorrowReady = summaries.tomorrow && summaries.tomorrow.complete;
    const day = this._day === "tomorrow" && !tomorrowReady ? "today" : this._day;
    const periods = days[day];
    const summary = summaries[day];

    const selected = this._selected !== null ? periods[this._selected] : day === "today" ? current : null;
    const siblings = this._siblings();
    const nextRunState = siblings.next_planned_run && hass.states[siblings.next_planned_run];
    const nextRun = nextRunState && !["unknown", "unavailable"].includes(nextRunState.state)
      ? new Date(nextRunState.state)
      : null;
    // The day on the contract's peak-day calendar (Tempo, a utility's events), when announced.
    const peakId = siblings[day === "today" ? "peak_day_today" : "peak_day_tomorrow"];
    const peakState = peakId && hass.states[peakId];
    const peakKnown = peakState && !["unknown", "unavailable"].includes(peakState.state);
    const peakJump = peakKnown && !CALM_DAYS.includes(peakState.state);
    const peakEvents = peakJump ? eventHours(peakState) : [];
    const peakValue = peakKnown ? (hass.formatEntityState ? hass.formatEntityState(peakState) : peakState.state) : "";
    const peakChip = peakKnown
      ? `<div class="chip ${peakJump ? "expensive" : MIDDLE_DAYS.includes(peakState.state) ? "medium" : "cheap"}"><span class="label">${t("peak_day")}</span><span class="value">${peakValue}</span>${peakEvents.length ? `<span class="hours">${windowsText(peakEvents)}</span>` : ""}</div>`
      : "";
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
    const feed = feedInOf(periods, day === "today" ? current : null);
    const hoursOf = (windows) => Math.round(windows.reduce((sum, w) => sum + (w.to - w.from), 0) * 100) / 100;
    // With a meter picked: what today's use has cost so far, energy only.
    const usage = this._config.meter && day === "today" ? this._usage(this._config.meter, localMidnight(today, timeZone)) : null;
    const spent = usage && usage.length ? energyCost(usage, prices) : null;
    const kwhText = spent
      ? `${new Intl.NumberFormat(hass.locale?.language || "en", { maximumFractionDigits: 2 }).format(spent.kwh)} kWh`
      : "";
    const chip = (kind, label, value, hours) =>
      `<div class="chip${kind ? ` ${kind}` : ""}"><span class="label">${label}</span><span class="value">${value}</span>${hours ? `<span class="hours">${hours}</span>` : ""}</div>`;
    const chipList = !summary ? [] : [
      chip("", t("average"), this._price(summary.average, currency)),
      ...(varies ? [
        chip("cheap", t("cheapest"), this._price(summary.lowest, currency), windowsText(summary.lowestWindows)),
        chip("expensive", t("most_expensive"), this._price(summary.highest, currency), windowsText(summary.highestWindows)),
      ] : []),
      ...(varies && summary.negativeHours > 0
        ? [chip("paid", t("negative_hours"), `${hoursOf(summary.negativeWindows)} ${t("hours")}`, windowsText(summary.negativeWindows))]
        : []),
      // Solar contracts: what exporting earns now (today) or on average (tomorrow).
      ...(feed ? [chip("feed", t("feed_in"), this._price(feed.shown, currency), feed.isNow ? t("now") : t("average"))] : []),
      ...(feed && feed.negative.length
        ? [chip("feed-negative", t("negative_feed_in"), `${hoursOf(feed.negative)} ${t("hours")}`, windowsText(feed.negative))]
        : []),
      ...(peakChip ? [peakChip] : []),
      ...(spent ? [chip("cost", t("cost_today"), formatMoney(hass, spent.cost, currency), kwhText)] : []),
      ...(varies && nextRun && day === "today"
        ? [chip("run", t("next_run"), new Intl.DateTimeFormat(hass.locale?.language || "en", { timeZone, weekday: "short", hour: "2-digit", minute: "2-digit" }).format(nextRun))]
        : []),
    ];
    const chips = chipList.length ? `<div class="chips">${chipList.join("")}</div>` : "";

    // When to start a block of a few hours: today, the next 24 hours from now; tomorrow, any start that day.
    const chosenHours = [this._hours, Number(this._config.best_time_hours), 2].find((h) => BLOCK_HOURS.includes(h));
    const best = varies
      ? day === "today"
        ? cheapestBlock(prices, today, timeZone, chosenHours, nowHours, nowHours + 24)
        : cheapestBlock(prices, tomorrow, timeZone, chosenHours)
      : null;
    // A start on another day than the one shown carries its weekday ("Thu 00:00–02:00").
    const bestDay = best && localParts(best.start, timeZone).day !== (day === "today" ? today : tomorrow)
      ? `${new Intl.DateTimeFormat(hass.locale?.language || "en", { timeZone, weekday: "short" }).format(best.start)} `
      : "";
    const bestRow = varies
      ? `<div class="best"><span class="label">${t("best_time")}</span>
           <span class="durations" role="group" aria-label="${t("best_time")}">${BLOCK_HOURS.map((h) => `<button type="button" data-hours="${h}" aria-pressed="${h === chosenHours}">${h} ${t("hours")}</button>`).join("")}</span>
           <span class="value">${best ? `${bestDay}${clock(localParts(best.start, timeZone).hours)}–${clock(localParts(best.end, timeZone).hours)} · ${this._price(best.average, currency)}` : "–"}</span>
         </div>`
      : "";

    const tabs = `<div class="tabs" role="tablist">
        <button role="tab" data-day="today" aria-selected="${day === "today"}">${t("today")}</button>
        <button role="tab" data-day="tomorrow" aria-selected="${day === "tomorrow"}" ${tomorrowReady ? "" : "disabled"}>${t("tomorrow")}</button>
      </div>`;

    const chart = periods.length ? this._chart(periods, summary, day === "today" ? nowHours : null, selected, currency, peakEvents, best) : `<div class="empty">${t("no_data")}</div>`;
    const detail = selected
      ? `<div class="detail">${clock(selected.from)}–${clock(selected.to)} · <strong>${this._price(selected.price, currency)}</strong>${summary && priceWords(t, selected.price, summary) ? ` · ${priceWords(t, selected.price, summary)}` : ""}${selected.is_active ? ` · ${t("planned_run")}` : ""}${typeof selected.feed_in_price === "number" ? ` · ${t("feed_in")} ${this._price(selected.feed_in_price, currency)}` : ""}</div>`
      : "";
    const note = !tomorrowReady ? `<div class="note">${t("not_published")}</div>` : "";

    this.shadowRoot.innerHTML = `${STYLE}
      <ha-card>
        <div class="header"><span class="title">${title}</span>${tabs}</div>
        ${day === "today" ? headline : ""}
        ${chips}
        ${bestRow}
        ${chart}
        ${detail}
        <div class="legend">
          ${varies ? `<span class="scale">${t("cheapest")}<i class="cheap"></i><i class="medium"></i><i class="expensive"></i>${t("most_expensive")}</span>` : ""}
          ${summary && summary.negativeHours > 0 ? `<span><i class="paid"></i>${t("negative_hours")}</span>` : ""}
          ${periods.some((p) => p.is_active) ? `<span><i class="run"></i>${t("planned_run")}</span>` : ""}
          ${feed ? `<span><i class="feedline"></i>${t("feed_in")}</span>` : ""}
          ${feed && feed.negative.length ? `<span><i class="feednegative"></i>${t("negative_feed_in")}</span>` : ""}
          ${peakEvents.length ? `<span><i class="peak"></i>${t("critical_peak")}</span>` : ""}
          ${best && best.from < 24 ? `<span><i class="best"></i>${t("best_time")}</span>` : ""}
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
    this.shadowRoot.querySelectorAll("button[data-hours]").forEach((button) => {
      button.addEventListener("click", () => {
        this._hours = Number(button.dataset.hours);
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

  _chart(periods, summary, nowHours, selected, currency, peakEvents = [], best = null) {
    const t = (key) => text(this._hass, key);
    const width = 480;
    // Hour labels sit under the graph as text, so a narrow card doesn't squeeze them.
    const height = 144;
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
      const kind = level(p.price, summary);
      const words = priceWords(t, p.price, summary);
      const tip = `${clock(p.from)}–${clock(p.to)} · ${this._price(p.price, currency)}${words ? ` · ${words}` : ""}`;
      // Middle and expensive bars carry dots and stripes too, for whoever can't tell the colours apart.
      const overlay = kind === "medium" || kind === "expensive"
        ? `<rect class="texture ${kind}" x="${x0}" y="${yTop}" width="${w}" height="${h}" rx="2"></rect>`
        : "";
      return `<g><rect data-index="${index}" tabindex="0" class="bar ${kind}${isSelected ? " selected" : ""}" x="${x0}" y="${yTop}" width="${w}" height="${h}" rx="2"><title>${tip}</title></rect>${overlay}</g>`;
    }).join("");

    // Known for every day on a time-of-use plan; a dynamic one plans today only.
    const runs = periods.filter((p) => p.is_active)
      .map((p) => `<rect class="runbar" x="${x(p.from) + 0.5}" y="${bottom + 4}" width="${Math.max(x(p.to) - x(p.from) - 1, 1)}" height="4" rx="2"></rect>`)
      .join("");

    const feedLine = feedIn.length
      ? `<path class="feedin" d="${feedIn.map((p, i) => `${i ? "L" : "M"}${x(p.from)},${y(p.feed_in_price)} L${x(p.to)},${y(p.feed_in_price)}`).join(" ")}"></path>`
        // Hours in which exporting costs money, on their own line under Planned Run.
        + feedIn.filter((p) => p.feed_in_price < 0)
          .map((p) => `<rect class="feednegative" x="${x(p.from) + 0.5}" y="${bottom + 10}" width="${Math.max(x(p.to) - x(p.from) - 1, 1)}" height="3" rx="1.5"><title>${clock(p.from)}–${clock(p.to)} · ${t("negative_feed_in")} ${this._price(p.feed_in_price, currency)}</title></rect>`)
          .join("")
      : "";

    // Over the bars, see-through: the hours of a critical peak event, with a solid top edge.
    const peakBands = peakEvents
      .map((e) => {
        const x0 = x(Math.max(e.from, 0));
        const w = Math.max(x(Math.min(e.to, 24)) - x0, 1);
        return `<rect class="peakband" x="${x0}" y="${top - 6}" width="${w}" height="${bottom - top + 6}"></rect>`
          + `<rect class="peakedge" x="${x0}" y="${top - 6}" width="${w}" height="3" rx="1.5"></rect>`;
      })
      .join("");

    // The best time to run, as a dashed frame around its bars (cut at midnight when it runs on).
    const bestFrame = best && best.from < 24
      ? `<rect class="bestframe" x="${x(best.from) + 0.75}" y="${top - 5}" width="${Math.max(x(Math.min(best.to, 24)) - x(best.from) - 1.5, 1)}" height="${bottom - top + 5}" rx="3"></rect>`
      : "";

    const nowLine = nowHours !== null
      ? `<line class="nowline" x1="${x(nowHours)}" x2="${x(nowHours)}" y1="${top - 4}" y2="${bottom}"></line>`
      : "";

    // The chart in one sentence, for screen readers.
    const described = summary.highest - summary.lowest > 1e-9
      ? `${t("cheapest")} ${windowsText(summary.lowestWindows)} ${this._price(summary.lowest, currency)}; ${t("most_expensive")} ${windowsText(summary.highestWindows)} ${this._price(summary.highest, currency)}`
      : `${t("average")} ${this._price(summary.average, currency)}`;

    return `<svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" role="img" aria-label="${described}">
        <defs>
          <pattern id="selectra-dots" width="6" height="6" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1.1"></circle></pattern>
          <pattern id="selectra-stripes" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="2" height="6"></rect></pattern>
        </defs>
        ${min < 0 ? `<line class="zero" x1="0" x2="${width}" y1="${zero}" y2="${zero}"></line>` : ""}
        ${bars}${peakBands}${bestFrame}${feedLine}${nowLine}${runs}
      </svg>
      <div class="ticks" aria-hidden="true">${[0, 6, 12, 18, 24].map((h) => `<span style="left:${(h / 24) * 100}%">${String(h).padStart(2, "0")}:00</span>`).join("")}</div>`;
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
  .chip.medium { border-left-color: var(--selectra-medium); }
  .chip.paid { border-left-color: var(--selectra-paid); }
  .chip.run { border-left-color: var(--selectra-run); }
  svg { width: 100%; height: 144px; display: block; overflow: visible; }
  .bar { cursor: pointer; transition: opacity .15s; }
  .bar.cheap { fill: var(--selectra-cheap); }
  .bar.medium { fill: var(--selectra-medium); }
  .bar.expensive { fill: var(--selectra-expensive); }
  .bar.paid { fill: var(--selectra-paid); }
  .bar.flat { fill: var(--selectra-run); }
  .bar.selected { stroke: var(--primary-text-color); stroke-width: 1.5; }
  .bar:focus-visible { outline: none; stroke: var(--primary-text-color); stroke-width: 2; }
  .texture { pointer-events: none; }
  .texture.medium { fill: url(#selectra-dots); }
  .texture.expensive { fill: url(#selectra-stripes); }
  pattern circle, pattern rect { fill: rgba(0, 0, 0, .28); }
  .feednegative { fill: var(--primary-text-color); }
  .chip.feed { border-left-color: var(--secondary-text-color); }
  .chip.cost { border-left-color: var(--primary-color); }
  .chip.feed-negative { border-left-color: var(--primary-text-color); }
  .legend i.feedline { width: 14px; height: 0; border-radius: 0; border-top: 2px dashed var(--secondary-text-color); vertical-align: 3px; }
  .legend i.feednegative { height: 3px; vertical-align: 2px; border-radius: 1.5px; background: var(--primary-text-color); }
  .legend .scale i.medium { background-image: radial-gradient(rgba(0,0,0,.28) 1px, transparent 1.3px); background-size: 4px 4px; }
  .legend .scale i.expensive { background-image: repeating-linear-gradient(45deg, rgba(0,0,0,.28) 0 1.5px, transparent 1.5px 4px); }
  .runbar { fill: var(--selectra-run); }
  .peakband { fill: var(--primary-text-color); opacity: .12; pointer-events: none; }
  .peakedge { fill: var(--selectra-expensive); pointer-events: none; }
  .feedin { fill: none; stroke: var(--secondary-text-color); stroke-width: 1.5; stroke-dasharray: 4 3; }
  .nowline { stroke: var(--primary-text-color); stroke-width: 1.5; stroke-dasharray: 2 2; }
  .zero { stroke: var(--divider-color); stroke-width: 1; }
  .ticks { position: relative; height: 14px; margin-top: 2px; font-size: 11px; color: var(--secondary-text-color); }
  .ticks span { position: absolute; transform: translateX(-50%); white-space: nowrap; }
  .ticks span:first-child { transform: none; }
  .ticks span:last-child { transform: translateX(-100%); }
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
  .legend i.peak { background: var(--selectra-expensive); }
  .bestframe { fill: none; stroke: var(--primary-text-color); stroke-width: 1.5; stroke-dasharray: 5 3; pointer-events: none; }
  .legend i.best { background: none; border: 1.5px dashed var(--primary-text-color); box-sizing: border-box; }
  .best { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 10px; margin-bottom: 10px; font-size: 13px; }
  .best .label { color: var(--secondary-text-color); }
  .best .value { color: var(--primary-text-color); font-weight: 500; }
  .durations { display: inline-flex; background: var(--secondary-background-color); border-radius: 14px; padding: 2px; }
  .durations button { border: 0; background: none; color: var(--secondary-text-color); font: inherit; font-size: 12px; padding: 2px 9px; border-radius: 12px; cursor: pointer; min-height: 24px; }
  .durations button[aria-pressed="true"] { background: var(--card-background-color); color: var(--primary-text-color); box-shadow: 0 1px 2px rgba(0,0,0,.2); }
  .durations button:focus-visible, .tabs button:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 1px; }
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
      this._form.computeLabel = (schema) => text(this._hass, { entity: "planned_run", price_unit: "price_unit", meter: "meter" }[schema.name] || "title");
      this._form.addEventListener("value-changed", (event) => {
        const config = { ...event.detail.value };
        // Only the smaller unit is a choice worth storing; the main unit is what shows anyway.
        if (config.price_unit !== "minor") delete config.price_unit;
        if (!config.meter) delete config.meter;
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    const language = this._hass.locale?.language || this._hass.language;
    const units = priceUnitChoice(this._hass.states[this._config.entity]?.attributes?.currency, language);
    this._form.hass = this._hass;
    this._form.data = { ...this._config, price_unit: this._config.price_unit === "minor" ? "minor" : "main" };
    this._form.schema = [
      { name: "entity", required: true, selector: { entity: { integration: "selectra", domain: "binary_sensor" } } },
      // A tile feature has no title of its own: the tile has one.
      ...(this.feature ? [] : [{ name: "title", selector: { text: {} } }]),
      // Only for currencies whose bills show the smaller unit (ct, ¢, p, øre…).
      ...(units ? [{ name: "price_unit", selector: { select: { mode: "list", options: units } } }] : []),
      // The card only: a badge or a tile feature has no room for the cost.
      ...(this.badge || this.feature ? [] : [{ name: "meter", selector: { entity: METER_SELECTOR } }]),
    ];
  }
}

/* ---------------------------------------------------------------------------
 * The ready-made dashboard, the section and the price badge.
 *
 * All three are built from the same blocks per contract. Which blocks show is
 * the user's choice: Edit dashboard (or Edit section) lists them as switches.
 * ------------------------------------------------------------------------- */

/** The blocks of one contract, in the order they appear, and whether each shows when nobody chose. */
const BLOCKS = [
  { key: "show_card", default: () => true },
  // A flat or time-of-use price repeats itself day after day; only a dynamic one changes.
  { key: "show_price_history", default: (contract) => contract.dynamic },
  { key: "show_run_history", default: () => true },
  // Only a contract on a published peak-day calendar has these sensors.
  { key: "show_peak_days", default: (contract) => Boolean(contract.entities.peak_day_today), needs: "peak_day_today" },
  { key: "show_details", default: () => false },
];

/** The blocks a contract can show: a block needing sensors it lacks is left out. */
function blocksOf(contract) {
  return BLOCKS.filter((block) => !block.needs || (contract && contract.entities[block.needs]));
}

/** What a block shows when this contract has no choice of its own: the page's choice, else the default. */
function blockDefault(config, contract, key) {
  const value = config?.[key];
  return value === undefined ? BLOCKS.find((b) => b.key === key).default(contract) : Boolean(value);
}

/** Whether a block shows for this contract: its own choice, else the page's, else the default. */
function shows(config, contract, key) {
  const own = config?.per_contract?.[contract.deviceId]?.[key];
  return own === undefined ? blockDefault(config, contract, key) : Boolean(own);
}

/** Keep only the choices that differ from what would show anyway, so later defaults still apply. */
function choicesOf(config, contract, values) {
  const choices = {};
  for (const block of BLOCKS) {
    if (values[block.key] !== undefined && Boolean(values[block.key]) !== blockDefault(config, contract, block.key)) {
      choices[block.key] = Boolean(values[block.key]);
    }
  }
  return choices;
}

/** Each Selectra contract, with its entities by what they are. */
function selectraContracts(hass) {
  const contracts = new Map();
  for (const entity of Object.values(hass.entities || {})) {
    if (entity.platform !== "selectra" || !entity.device_id || !entity.translation_key) continue;
    if (!contracts.has(entity.device_id)) {
      const device = hass.devices?.[entity.device_id];
      contracts.set(entity.device_id, {
        deviceId: entity.device_id,
        name: device?.name_by_user || device?.name || "Selectra",
        provider: device?.manufacturer || "",
        entities: {},
      });
    }
    contracts.get(entity.device_id).entities[entity.translation_key] = entity.entity_id;
  }
  return [...contracts.values()]
    .filter((c) => c.entities.planned_run)
    .map((c) => ({ ...c, dynamic: hass.states?.[c.entities.planned_run]?.attributes?.mode === "dynamic" }))
    .sort((a, b) => a.name.localeCompare(b.name));
}

function pickContracts(hass, deviceIds) {
  const all = selectraContracts(hass);
  if (!deviceIds || !deviceIds.length) return all;
  return all.filter((c) => deviceIds.includes(c.deviceId));
}

/** An entity row without the contract name in front ("Provider", not "Octopus - Tarifa … Provider"). */
function row(hass, contract, entityId) {
  const full = hass.states?.[entityId]?.attributes?.friendly_name || "";
  const short = full.startsWith(contract.name) ? full.slice(contract.name.length).trim() : "";
  return short ? { entity: entityId, name: short } : { entity: entityId };
}

/** The cards of one contract, in the order the user reads them. */
function contractCards(hass, contract, config) {
  const t = (key) => text(hass, key);
  const e = contract.entities;
  const rows = (ids) => ids.filter(Boolean).map((id) => row(hass, contract, id));
  const cards = [];
  if (shows(config, contract, "show_card")) {
    // The dashboard keeps a meter per contract; the section, for its one contract, on top.
    const meter = config?.per_contract?.[contract.deviceId]?.meter || config?.meter;
    cards.push({ type: "custom:selectra-card", entity: e.planned_run, ...unitOf(config), ...(meter ? { meter } : {}) });
  } else {
    cards.push({ type: "heading", heading: contract.name, icon: "mdi:flash" });
  }
  if (shows(config, contract, "show_price_history") && e.current_price) {
    cards.push({
      type: "history-graph",
      title: t("price_history"),
      hours_to_show: 168,
      entities: rows([e.current_price, e.feed_in_price]),
    });
  }
  if (shows(config, contract, "show_run_history")) {
    cards.push({
      type: "history-graph",
      title: t("run_history"),
      hours_to_show: 48,
      entities: rows([e.planned_run]),
    });
  }
  if (shows(config, contract, "show_peak_days") && e.peak_day_today) {
    cards.push({
      type: "entities",
      title: t("peak_days"),
      entities: rows([e.peak_day_today, e.peak_day_tomorrow, e.peak_day_forecast, e.critical_peak_now]),
    });
  }
  if (shows(config, contract, "show_details")) {
    cards.push({
      type: "entities",
      title: t("details"),
      entities: rows([e.provider, e.offer, e.option, e.next_planned_run]),
    });
  }
  return cards;
}

/** The page's price unit, handed to its cards and badges; currencies without a smaller unit ignore it. */
function unitOf(config) {
  return config?.price_unit === "minor" ? { price_unit: "minor" } : {};
}

/**
 * The price unit choice of a page, worded with every currency on it that has
 * a smaller unit: "€/kWh · $/kWh" or "ct/kWh · ¢/kWh". Each card then shows
 * its own contract's currency; null when none of them has a smaller unit.
 */
function pageUnitChoice(hass, contracts) {
  const language = hass.locale?.language || hass.language;
  const main = new Set();
  const minor = new Set();
  for (const contract of contracts) {
    const units = priceUnitChoice(hass.states?.[contract.entities.planned_run]?.attributes?.currency, language);
    if (units) {
      main.add(units[0].label);
      minor.add(units[1].label);
    }
  }
  if (!main.size) return null;
  return [{ value: "main", label: [...main].join(" · ") }, { value: "minor", label: [...minor].join(" · ") }];
}

function noContractCard(hass) {
  return { type: "markdown", content: text(hass, "no_contract") };
}

/** Settings → Dashboards → Add dashboard → Selectra. */
class SelectraDashboardStrategy extends HTMLElement {
  static async generate(config, hass) {
    const contracts = pickContracts(hass, config.contracts);
    const badges = config.show_badges === false
      ? []
      : contracts.map((c) => ({ type: "custom:selectra-price-badge", entity: c.entities.planned_run, ...unitOf(config) }));
    const sections = contracts.length
      ? contracts.map((c) => ({ type: "grid", cards: contractCards(hass, c, config) }))
      : [{ type: "grid", cards: [noContractCard(hass)] }];
    return {
      title: config.title || "Selectra",
      views: [{
        title: text(hass, "prices"),
        path: "prices",
        icon: "mdi:flash",
        type: "sections",
        max_columns: 3,
        badges,
        sections,
      }],
    };
  }

  static getConfigElement() {
    return document.createElement("selectra-strategy-editor");
  }
}

/** Add section → Selectra: one contract inside any dashboard. */
class SelectraSectionStrategy extends HTMLElement {
  static async generate(config, hass) {
    // The contract is picked by its Planned Run sensor, like the card and the badge.
    const all = selectraContracts(hass);
    const contract = all.find((c) => c.entities.planned_run === config.entity) || all[0];
    return {
      type: "grid",
      cards: contract ? contractCards(hass, contract, config) : [noContractCard(hass)],
    };
  }

  static getConfigElement() {
    const editor = document.createElement("selectra-strategy-editor");
    editor.section = true;
    return editor;
  }
}

/** The switches behind Edit dashboard and Edit section. */
class SelectraStrategyEditor extends HTMLElement {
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
      // The section picks one contract, so its picker is labelled with the singular word ("details" is "Contract").
      this._form.computeLabel = (schema) => text(this._hass, schema.name === "entity" ? "details" : schema.name);
      this._form.addEventListener("value-changed", (event) => this._changed(event.detail.value));
      this.appendChild(this._form);
    }
    const switchesOf = (contract) => blocksOf(contract).map((block) => ({ name: block.key, selector: { boolean: {} } }));
    const data = {};
    let schema;
    let units = null;
    if (this.section) {
      // One contract: its switches sit right under the picker.
      const all = selectraContracts(this._hass);
      const contract = all.find((c) => c.entities.planned_run === this._config.entity) || all[0];
      data.entity = this._config.entity;
      for (const block of blocksOf(contract)) data[block.key] = contract ? shows(this._config, contract, block.key) : false;
      data.meter = this._config.meter || "";
      schema = [
        { name: "entity", selector: { entity: { integration: "selectra", domain: "binary_sensor" } } },
        ...switchesOf(contract),
        { name: "meter", selector: { entity: METER_SELECTOR } },
      ];
      units = pageUnitChoice(this._hass, contract ? [contract] : []);
    } else {
      // Every contract gets its own fold with the same switches, so one can differ from the others.
      const contracts = pickContracts(this._hass, this._config.contracts);
      data.contracts = this._config.contracts || [];
      data.show_badges = this._config.show_badges !== false;
      schema = [
        { name: "contracts", selector: { device: { multiple: true, filter: { integration: "selectra" } } } },
        { name: "show_badges", selector: { boolean: {} } },
      ];
      for (const contract of contracts) {
        data[contract.deviceId] = {
          ...Object.fromEntries(blocksOf(contract).map((b) => [b.key, shows(this._config, contract, b.key)])),
          meter: this._config.per_contract?.[contract.deviceId]?.meter || "",
        };
        schema.push({
          type: "expandable", name: contract.deviceId, title: contract.name, icon: "mdi:flash",
          schema: [...switchesOf(contract), { name: "meter", selector: { entity: METER_SELECTOR } }],
        });
      }
      units = pageUnitChoice(this._hass, contracts);
    }
    if (units) {
      data.price_unit = this._config.price_unit === "minor" ? "minor" : "main";
      schema.push({ name: "price_unit", selector: { select: { mode: "list", options: units } } });
    }
    this._form.hass = this._hass;
    this._form.data = data;
    this._form.schema = schema;
  }

  /** Turn what the form shows back into a config that stores only real choices. */
  _changed(value) {
    const config = { ...this._config };
    if (this.section) {
      config.entity = value.entity;
      const all = selectraContracts(this._hass);
      const contract = all.find((c) => c.entities.planned_run === value.entity) || all[0];
      for (const block of BLOCKS) delete config[block.key];
      if (contract) Object.assign(config, choicesOf({}, contract, value));
      if (value.meter) config.meter = value.meter;
      else delete config.meter;
    } else {
      config.contracts = value.contracts || [];
      if (value.show_badges === false) config.show_badges = false;
      else delete config.show_badges;
      const perContract = {};
      for (const contract of pickContracts(this._hass, config.contracts)) {
        const choices = choicesOf(config, contract, value[contract.deviceId] || {});
        const meter = value[contract.deviceId]?.meter;
        if (meter) choices.meter = meter;
        if (Object.keys(choices).length) perContract[contract.deviceId] = choices;
      }
      if (Object.keys(perContract).length) config.per_contract = perContract;
      else delete config.per_contract;
    }
    if (!config.contracts?.length) delete config.contracts;
    if (value.price_unit === "minor") config.price_unit = "minor";
    else delete config.price_unit;
    this.dispatchEvent(new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }));
  }
}

/** A dashboard badge: the price now, coloured by how it compares with the day. */
class SelectraPriceBadge extends HTMLElement {
  static getStubConfig(hass) {
    const contract = selectraContracts(hass)[0];
    return { type: "custom:selectra-price-badge", entity: contract ? contract.entities.planned_run : "" };
  }

  static getConfigElement() {
    const editor = document.createElement("selectra-card-editor");
    editor.badge = true;
    return editor;
  }

  setConfig(config) {
    if (!config || !config.entity) {
      throw new Error("Pick the Planned Run sensor of a Selectra contract (entity).");
    }
    this._config = config;
    this._render();
  }

  set hass(hass) {
    const previous = this._hass;
    this._hass = hass;
    if (!previous || previous.states[this._config?.entity] !== hass.states[this._config?.entity]) {
      this._render();
    }
  }

  connectedCallback() {
    this._timer = setInterval(() => this._render(), 60 * 1000);
  }

  disconnectedCallback() {
    clearInterval(this._timer);
  }

  _render() {
    if (!this._config || !this._hass) return;
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.addEventListener("click", () => {
        const own = this._hass.entities?.[this._config.entity];
        const price = own && selectraContracts(this._hass).find((c) => c.deviceId === own.device_id)?.entities.current_price;
        this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId: price || this._config.entity }, bubbles: true, composed: true }));
      });
    }
    const hass = this._hass;
    const state = hass.states[this._config.entity];
    const own = hass.entities?.[this._config.entity];
    const device = own && hass.devices?.[own.device_id];
    const label = this._config.title || device?.manufacturer || device?.name_by_user || device?.name || "Selectra";
    let value = "–";
    let mood = "none";
    if (state) {
      const { currency, periods, current } = pricesToday(hass, state);
      if (current) {
        value = formatPrice(hass, current.price, currency, this._config.price_unit);
        mood = level(current.price, summarize(periods));
      }
    }
    this.shadowRoot.innerHTML = `<style>
        :host { display: inline-block; cursor: pointer;
          --selectra-cheap: var(--success-color, #43a047); --selectra-medium: var(--warning-color, #ffa600);
          --selectra-expensive: var(--error-color, #db4437); --selectra-paid: var(--info-color, #039be5);
          --selectra-flat: var(--primary-color, #03a9f4); }
        .badge { display: inline-flex; align-items: center; gap: 8px; height: var(--ha-badge-size, 36px); box-sizing: border-box;
          padding: 0 16px 0 8px; border-radius: var(--ha-badge-border-radius, 18px);
          background: var(--ha-card-background, var(--card-background-color, #fff));
          border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color, #e0e0e0));
          box-shadow: var(--ha-card-box-shadow, none); }
        ha-icon { --mdc-icon-size: 18px; color: var(--secondary-text-color); }
        .cheap ha-icon { color: var(--selectra-cheap); } .medium ha-icon { color: var(--selectra-medium); }
        .expensive ha-icon { color: var(--selectra-expensive); } .paid ha-icon { color: var(--selectra-paid); }
        .flat ha-icon { color: var(--selectra-flat); }
        .text { display: flex; flex-direction: column; line-height: 1.15; }
        .label { font-size: 10px; color: var(--secondary-text-color); white-space: nowrap; }
        .value { font-size: 12px; font-weight: 500; color: var(--primary-text-color); white-space: nowrap; }
      </style>
      <div class="badge ${mood}" title="${label}">
        <ha-icon icon="mdi:flash"></ha-icon>
        <span class="text"><span class="label">${label}</span><span class="value">${value}</span></span>
      </div>`;
  }
}

/**
 * A tile feature: today's prices as a thin bar chart inside any tile (Edit
 * tile → Features → Add feature → Selectra price today). It follows the
 * tile's own contract when the tile is a Selectra entity; under any other
 * tile, such as a washing machine's plug, it follows the contract picked.
 */
class SelectraPriceBarFeature extends HTMLElement {
  static getStubConfig(hass, context) {
    const contracts = selectraContracts(hass);
    const own = context?.entity_id && hass.entities?.[context.entity_id];
    const contract = contracts.find((c) => own && c.deviceId === own.device_id) || contracts[0];
    return { type: "custom:selectra-price-bar", entity: contract ? contract.entities.planned_run : "" };
  }

  static getConfigElement() {
    const editor = document.createElement("selectra-card-editor");
    editor.feature = true;
    return editor;
  }

  setConfig(config) {
    if (!config) throw new Error("Invalid configuration");
    this._config = config;
    this._render();
  }

  set hass(hass) {
    const previous = this._hass;
    this._hass = hass;
    const id = this._entityId();
    if (!previous || !id || previous.states[id] !== hass.states[id]) this._render();
  }

  set context(context) {
    this._context = context;
    this._render();
  }

  connectedCallback() {
    this._timer = setInterval(() => this._render(), 60 * 1000);
  }

  disconnectedCallback() {
    clearInterval(this._timer);
  }

  /** The Planned Run sensor to read: the one picked, else the tile's own contract's. */
  _entityId() {
    if (this._config?.entity) return this._config.entity;
    const own = this._context?.entity_id && this._hass?.entities?.[this._context.entity_id];
    const contract = own && selectraContracts(this._hass).find((c) => c.deviceId === own.device_id);
    return contract ? contract.entities.planned_run : null;
  }

  _render() {
    if (!this._config || !this._hass) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    const hass = this._hass;
    const state = hass.states[this._entityId()];
    let body = `<span class="value">–</span>`;
    if (state) {
      const { currency, nowHours, periods, current } = pricesToday(hass, state);
      const summary = summarize(periods);
      if (summary) {
        const price = (value) => formatPrice(hass, value, currency, this._config.price_unit);
        const t = (key) => text(hass, key);
        const min = Math.min(summary.lowest, 0);
        const span = summary.highest - min || 1;
        const x = (hours) => (hours / 24) * 240;
        const bars = periods.map((p) => {
          const h = Math.max(((p.price - min) / span) * 26, 2);
          const kind = level(p.price, summary);
          return `<rect class="${kind}" x="${x(p.from) + 0.3}" y="${28 - h}" width="${Math.max(x(p.to) - x(p.from) - 0.6, 0.6)}" height="${h}" rx="1"><title>${clock(p.from)}–${clock(p.to)} · ${price(p.price)}</title></rect>`;
        }).join("");
        const described = summary.highest - summary.lowest > 1e-9
          ? `${t("cheapest")} ${windowsText(summary.lowestWindows)}; ${t("most_expensive")} ${windowsText(summary.highestWindows)}`
          : `${t("average")} ${price(summary.average)}`;
        body = `<span class="value ${current ? level(current.price, summary) : ""}">${current ? price(current.price) : "–"}</span>
          <svg viewBox="0 0 240 30" preserveAspectRatio="none" role="img" aria-label="${described}">
            ${bars}<line class="now" x1="${x(nowHours)}" x2="${x(nowHours)}" y1="0" y2="30"></line>
          </svg>`;
      }
    }
    this.shadowRoot.innerHTML = `<style>
        :host { display: flex; align-items: center; gap: 10px; height: var(--feature-height, 42px); padding: 0 12px; box-sizing: border-box;
          --selectra-cheap: var(--success-color, #43a047); --selectra-medium: var(--warning-color, #ffa600);
          --selectra-expensive: var(--error-color, #db4437); --selectra-paid: var(--info-color, #039be5); --selectra-flat: var(--primary-color, #03a9f4); }
        .value { font-size: 13px; font-weight: 500; white-space: nowrap; color: var(--primary-text-color); }
        .value.cheap { color: var(--selectra-cheap); } .value.medium { color: var(--selectra-medium); }
        .value.expensive { color: var(--selectra-expensive); } .value.paid { color: var(--selectra-paid); }
        svg { flex: 1; height: 30px; min-width: 0; display: block; }
        .cheap { fill: var(--selectra-cheap); } .medium { fill: var(--selectra-medium); }
        .expensive { fill: var(--selectra-expensive); } .paid { fill: var(--selectra-paid); } .flat { fill: var(--selectra-flat); }
        .now { stroke: var(--primary-text-color); stroke-width: 1.5; stroke-dasharray: 2 2; vector-effect: non-scaling-stroke; }
      </style>${body}`;
  }
}

/** Registered under the language of the browser: Home Assistant shows these names before a dashboard exists. */
function browserText(key) {
  const lang = (document.documentElement.lang || navigator.language || "en").slice(0, 2).toLowerCase();
  return text({ language: lang }, key);
}

if (!customElements.get("selectra-card")) {
  customElements.define("selectra-card", SelectraCard);
  customElements.define("selectra-card-editor", SelectraCardEditor);
  customElements.define("ll-strategy-dashboard-selectra", SelectraDashboardStrategy);
  customElements.define("ll-strategy-section-selectra", SelectraSectionStrategy);
  customElements.define("selectra-strategy-editor", SelectraStrategyEditor);
  customElements.define("selectra-price-badge", SelectraPriceBadge);
  customElements.define("selectra-price-bar", SelectraPriceBarFeature);
  window.customCardFeatures = window.customCardFeatures || [];
  window.customCardFeatures.push({
    type: "selectra-price-bar",
    name: browserText("price_bar"),
    // Offered under any tile while there is a Selectra contract: a plug's tile can show the price too.
    isSupported: (hass) => selectraContracts(hass).length > 0,
    configurable: true,
  });
  window.customStrategies = window.customStrategies || [];
  window.customStrategies.push(
    { type: "selectra", strategyType: "dashboard", name: "Selectra", description: browserText("dashboard_description"), documentationURL: "https://github.com/Selectra-Dev/selectra-ha#-visualization" },
    { type: "selectra", strategyType: "section", name: "Selectra", description: browserText("section_description"), documentationURL: "https://github.com/Selectra-Dev/selectra-ha#-visualization" },
  );
  window.customBadges = window.customBadges || [];
  window.customBadges.push({
    type: "selectra-price-badge",
    name: "Selectra",
    description: browserText("badge_description"),
    preview: true,
  });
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
