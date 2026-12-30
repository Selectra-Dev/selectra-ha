# Changelog

## [Unreleased]

### Added

- **Five more languages.** Czech, Finnish, Hungarian, Norwegian and Swedish, in the setup, the sensors and the Selectra card and dashboard.

### Fixed

- **Planned Run on a flat price with network hours.** With a flat-rate offer in a place where the network charges more at certain hours (Denmark and Slovenia, for example), Planned Run was always on. The setup now asks for a strategy, as on a dynamic plan, and Planned Run waits for the cheapest hours; the day's lowest, highest and average price and the cheapest hours are there too. Contracts already set up keep working as they do now: choose Reconfigure → My offer to switch.
- **The same offer at a second address.** It was refused as "already set up", because the address was not looked at. Contracts already set up need nothing.
- **Offer details stay up to date.** Names, price lines and the date the prices were last checked were only read when Home Assistant started. They are now read once a day, which is one API call a day per contract. If that call fails, the prices are not affected.
- **Names in English when your language has none.** An offer or provider name without a translation could show up in another language, such as Arabic.

## [1.4.0] - 2026-12-29

The French peak-day forecast, final or estimated prices, and when your prices were last checked.

### Added

- **Peak Day Forecast.** Tempo and Octopus Tempo contracts get a sensor with the most likely colour of the next day not announced yet, and the chance of a blue, white or red day for each day up to a week ahead in its attributes. Up to three days ahead it is a forecast, further out a trend. It comes with the peak days' call, so it uses no extra calls.
- **Final or estimated.** **Current Price** says whether its price is `final` or `estimated` (`price_status`), for example while a market price is not published yet; **Feed-in Price** does the same (`feed_in_price_status`). The day summary sensors say when the day holds an estimated price (`contains_estimated_prices`).
- **Last checked.** **Current Price** shows when the offer's prices were last checked against their source (`prices_last_checked`). It comes with the offer details the integration already holds, so it uses no extra calls.

### Fixed

- **Peak days after a slow answer.** When the API took too long twice in a row, the peak-day sensors stopped updating until Home Assistant restarted. They now ask again an hour later. During setup, a slow answer shows "cannot connect" instead of an unknown error.
- **Planned Run when the clock changes.** On the last Sunday of March and of October one hour counted double or not at all, so a dynamic plan's Planned Run could pick the wrong number of hours.
- **Changing your contract.** After Reconfigure moved an entry to another contract, the old one could not be added again and the new one could be added twice. Entries changed earlier are put right by themselves. Moving an entry to a contract that is already set up is now refused.
- **Setup texts in your language.** The explanation of the strategy value was only in English and French; it is now in all 27 languages. Examples after a question no longer start with the French "Ex :".

## [1.3.0] - 2026-12-17

Out of beta. Install it from Home Assistant's Marketplace, follow your costs in the Energy dashboard, and see your prices on a ready-made dashboard.

### Added

- **Configure screen.** Select the integration → **Configure** to change what Planned Run follows without setting up again: the active periods on a classic plan, the strategy and its value on a dynamic one. It reads the offer the integration already holds, so it makes no API call, and Planned Run follows as soon as you save. A flat-rate plan has nothing to set and says so. Reconfiguring the contract replaces what was chosen here.
- **Reconfigure asks what changed.** It opens with a choice: **My offer** keeps the country, address and solar installation and starts at the provider; **My solar panels only** keeps the whole contract and asks the feed-in questions alone; **Everything** starts again from the country, as before. Each screen of questions is one API call, so the first two use fewer of the monthly allowance. The periods or strategy step opens with the current choice filled in. Where feed-in tariffs are not offered for the country or token, the solar choice says so and changes nothing.
- **Daily price summary.** On time-of-use and dynamic plans: **Today** and **Tomorrow Lowest, Highest and Average Price**, **Cheapest Hours** and **Most Expensive Hours** (when that price applies, as text such as `00:00–08:00, 22:00–24:00`, each window also an attribute), and **Next Planned Run**, a timestamp of when Planned Run next turns on. The average is weighted by how long each price lasts. A day that is not fully priced, such as a dynamic plan's tomorrow before the day-ahead prices are out, shows `unknown` rather than a summary of a few hours. They are worked out from the prices already held, so they make no API calls, and move on at midnight even when midnight falls inside a period. Flat-rate plans do not get them.
- **Each contract is a device.** All of an entry's entities now sit on one device, named after the contract and shown as "<offer> by <provider>", so its values can be read on one page under Settings → Devices & Services → Selectra instead of opening each entity from the full list. Two contracts no longer mix their sensors, told apart by `_2`.
- **The Selectra card.** A dashboard card that ships with the integration (Add card → Selectra): the price now, the day's average, cheapest and most expensive price with their hours, negative-price hours and the next planned run, above a bar per price period coloured cheap / medium / expensive / below zero, with Planned Run marked and a line for the time now. Today and tomorrow, in all the integration's languages. Loaded automatically; nothing to install.
- **A ready-made Selectra dashboard** (Settings → Dashboards → Add dashboard → Selectra): every contract side by side, with a price badge each and, per contract, the card, the price over 7 days (dynamic plans) and Planned Run over 2 days. ✏️ chooses the contracts and switches each block on or off per contract, including a list of provider, offer and option.
- **Feed-in in the card.** With a feed-in tariff, the card shows what exporting earns (now on today, the day's average on tomorrow), a legend for the dashed feed-in line, and the hours in which exporting costs money, as a chip and a dark line under the graph.
- **Not only colour.** Middle-priced bars carry dots and the most expensive ones stripes, also in the legend. Each bar names its hours and price on hover (and to screen readers), with "cheapest" or "most expensive" where that applies, and the graph is described in one sentence for screen readers. The hour labels are text under the graph, so they stay sharp on a narrow phone screen.
- **Best time to run.** The card names the cheapest time to start a block of 1, 2, 3 or 4 hours (a dishwasher, a washing machine) with its average price, and frames it in the graph. On today it looks at the next 24 hours, on tomorrow at the whole day. Worked out in the card from the prices already held.
- **Energy cost today.** Pick an energy meter in the card (or per contract in the Selectra dashboard and section) and the card shows what today's use has cost so far, each 5 minutes of use at the price of that time, from Home Assistant's own statistics. Energy only, without fixed charges.
- **Prices in ct/kWh.** The card, badge, dashboard and section can show prices in the currency's smaller unit where bills do (ct, c€, ¢, p, c, øre, öre, Rp., gr). Currencies without one keep their main unit and don't get the choice. The sensors are unchanged.
- **The price in any tile.** A tile feature, **Selectra price today** (edit a tile → Features → Add feature), shows today's prices as a thin bar chart with the price now, under a Selectra tile or any other, such as a washing machine's plug.
- **A Selectra section** for *Sections* dashboards (Create section → Automatic section → Selectra), with the same blocks for one contract, and a **Selectra price badge** (Add badge → Selectra) with the price now, coloured from cheap to expensive.
- **Negative prices.** On dynamic plans: a **Negative Price** sensor that is on while the price is below zero, and **Today** / **Tomorrow Negative Hours**, how many hours of the day are below zero, with each stretch as an attribute. With a feed-in tariff, **Negative Feed-in Price** is on while exporting costs money. Planned Run is now also on in every negative hour, even outside the hours the strategy picked; a new option on the strategy screen (and under Configure) turns that off.
- **Peak days.** Offers that follow a published peak-day calendar get **Peak Day Today** and **Peak Day Tomorrow**: the day's colour, status or level on the offer's calendar, in your language and `unknown` until announced. Calendars that give event hours also get **Critical Peak Now**, on during an event. All contracts share one API call, about one a day, and a newly announced day makes the contract fetch its prices again. Offers whose customers are only told by email or text message get no peak sensors. The Selectra card shows the day, with an event's hours shaded over the bars, and the Selectra dashboard has a **Peak days** block per contract that can be switched off.
- **Icons for every sensor**, so the device page and dashboards tell prices, lowest, highest, average and the next run apart at a glance.
- **Re-authenticate.** When the API token stops working, the integration page asks for attention, and its button opens a screen for a new token that keeps every answer. Every contract that used the old token gets the new one, and their own requests to re-authenticate are closed. Before, the button led nowhere and the only way out was to delete and add the contract again.
- **Errors in your language.** Why a contract failed (token no longer valid, too many requests, API unavailable) shows on the integration page in Home Assistant's language instead of in English.
- **Every setup screen in every language.** The solar (feed-in) questions, the custom off-peak hours screen, the "too many requests" message and the Feed-in Price sensor were only in English, French and Japanese; they are now in all 27 languages.
- **Download diagnostics** in each contract's ⋮ menu: one file to attach to a GitHub issue, with the answers, settings, offer, prices and last error, and the API token and address fields left out.

### Changed

- **Out of beta.** The beta notice and badge are gone. The README explains installing from the Marketplace (Settings → Marketplace, or HACS before Home Assistant 2026.11) and has a new **Use it in the Energy dashboard** section: Current Price as the import price and Feed-in Price as the export rate. It also has screenshots of the dashboard, the card and the price bar in a tile.
- **A contract that can no longer be priced shows up under Settings → Repairs**, named after it, instead of in a notification shared by all contracts. **Submit** opens Reconfigure on Home Assistant 2026.3 and later. The entry goes away by itself once prices are back, and with the contract if it is deleted.
- **New entity IDs start with the device name**, as is the rule for entities on a device: `sensor.edf_tempo_current_price` rather than `sensor.current_price`. Entities that already exist keep their IDs, so automations keep working; only entities created from now on, the day summary included, carry the device name. The README examples and the Entities card example use the new form.

---

## [1.2.4] - 2026-11-20

### Fixed

- **Planned Run never turned on when the contract was set up in another language than the country's.** `/planning/prices` names each slot by the stored line name ("Tarif haut" on a Swiss contract), while `/planning/details`, which the period step lists, translates it ("Hochtarif" in German); the two never matched. Slots are now matched to their line by the `key` the API gives both, which no language changes. Responses without a slot key are matched by its translated `label`.
- **The chosen periods are stored as line keys.** A choice saved as names stopped matching the day a name was translated or corrected. Existing choices are converted the first time the entry refreshes; nothing needs reconfiguring.
- **The Recorder no longer warns that Planned Run's attributes exceed 16,384 bytes** ([#16](https://github.com/Selectra-Dev/selectra-ha/issues/16)). The `prices` attribute holds the whole upcoming series, which can run past 36 KB; the Recorder then dropped every attribute of the entity from history, not just that one. `prices` is now excluded from the Recorder, so `current_price`, `next_change` and the other attributes are recorded again. It is still on the live state, so dashboards, templates and the ApexCharts example keep working unchanged.

### Changed

- The Planned Run sensor's `prices` attribute carries each slot's `key`.

---

## [1.2.3] - 2026-09-29

### Fixed

- **Setup could not get past the period step when the API left a feature unnamed.** Some catalogues (Australia's, for one) send `name: null`; the integration used it as an option value, which Home Assistant rejects, so the step failed to render. Such features are now listed by their key.

### Internal

- **Replay tests against real API responses.** `scripts/record_api_fixtures.py` walks the setup dialog of each scenario in `tests/fixtures/api/scenarios.json` against the API and records every exchange; `tests/test_api_replay.py` plays them through the real config flow, coordinator and entities. Each scenario must finish setup, list at least one period that matches a priced one, and come up with the provider name and a current price.
- **Nightly contract check.** The `API contract` workflow re-records from the production API and replays, so a change on the API side fails CI within a day instead of reaching users. It needs the `SELECTRA_API_TOKEN` repository secret.

---

## [1.2.2] - 2026-09-29

### Fixed

- **The "Select active periods" step had nothing to tick and could not be submitted** for time-of-use offers outside France, Switzerland and Germany (reported on a Japanese contract). Since July, the API answers those countries' `/planning/details` in its v2 envelope, which moves the features under `supply.features`. The integration still read the top-level `features`, found none, and showed a required field with no choices. The v2 keys are now mapped back to the ones the integration reads, and the same change brings back the provider name (and so the entry title), the logo and the distributor for those countries. Details already cached on disk are mapped on load.

---

## [1.2.1] - 2026-09-28

### Fixed

- **The setup dialog showed the questions only in English and French.** The other 25 languages dropped the `{question_labels}` slot from the qualification step, so a Home Assistant set to Japanese, German, Spanish... displayed bare fields with nothing saying what they asked for. Every translation now carries it.
- **Fields the integration has no label for showed their raw name.** The API asks for more than `strings.json` labels — `tier_id` in almost every country, `distributor_id`, `metering_system`, `city_id`... — and Home Assistant printed those keys as they are. Such fields are now labelled with the question text the API sends, already in the Home Assistant language.
- **A rejected answer redrew the same form without a word.** When the API re-asks a question (a Japanese postcode with no distributor, for one), the reason it attaches is now shown as the form error; when it re-asks with no reason, the form says the answer was not accepted.
- Japanese gained the strings it was missing: rate-limit errors, custom off-peak hours, the feed-in questions and the `Feed-in Price` sensor name.

### Internal

- The price fixtures are built around the current time. Their dates were fixed to 2026-08-28, so the entity tests failed on every later day: the period had ended and the current price was `unknown`.

---

## [1.2.0] - 2026-08-28

### Added

- **Feed-in (injection) tariffs.** Tokens whose team carries the feed-in feature now get an extra qualification question — "do you have solar panels / a feed-in tariff?" — followed by the country's own sub-flow (commissioning date, peak power, feed-in mode, compensation model, tariff choice...). Answering opts the contract into injection pricing; declining leaves the flow exactly as it was.
- **`Feed-in Price` sensor**, created only for contracts that qualified with an injection tariff. State is the current feed-in rate per kWh in the contract currency; the country-specific extras the API attaches (grid fees, scheme, band, tier, free-form conditions) are exposed as attributes.
- **`feed_in_price` on the `prices` attribute** of `Planned Run`, alongside `price`, so consumption and injection can be charted from the same series. The key is only present on periods the API priced.
- **Responses are cached on disk.** `/planning/details` is kept for 48 hours and `/planning/prices` until the `next_update` the API itself returns. The cache survives a restart, which is where it pays: previously every Home Assistant restart re-fetched the contract details and fired a price poll immediately, however recent the last one was.
- Question **hints** returned by the API are now shown under the label in the qualification step. The feed-in questions rely on them to explain what is being asked.

### Changed

- The feed-in opt-in question renders as a radio list rather than a dropdown, so both answers are visible at a glance — the same treatment custom off-peak hours already got.
- Field labels for every feed-in question (`feed_in`, `feed_in_year`, `feed_in_month`, `feed_in_kwp`, `feed_in_plant_type`, `feed_in_value_type`, `feed_in_mode`, `feed_in_basis`, `feed_in_production`, `feed_in_price`, `feed_in_tariff_id`, `feed_in_grid_id`, `zipcode`) added to `strings.json`, `en.json` and `fr.json`. Other languages fall back to English.
- Cache entries are keyed on a fingerprint of the qualification inputs, so reconfiguring to another contract fetches fresh data instead of serving the previous one's.
- Removing the integration deletes its cache store; nothing is left behind in `.storage/`.

### Internal

- **First test suite.** `tests/` runs against real Home Assistant via `pytest-homeassistant-custom-component`, covering the feed-in config flow (question shown with its hint, opt-in sub-flow, the Germany re-stamp, opting out), the entities (rate as state, extras as attributes, no entity without an opt-in, `prices` attribute in both shapes) and the cache (both retention windows, invalidation, cleanup). A `Tests` workflow runs them on push and pull request. Home Assistant cannot run on Windows — see `requirements-test.txt`.
- New `cache.py` wrapping one Home Assistant `Store` per config entry. Nothing secret is written to it — it holds the two API payloads, their deadline and the inputs fingerprint, never the token.
- Cached prices are ignored when every period in them has already ended. `next_update` normally falls well before a series runs out, but an offer that only refreshes monthly plus a multi-day outage can leave an unexpired payload with nothing left to report — which would have pinned the entities to `unknown` until the deadline.
- `_parse_price_periods()` carries every `feed_in*` key from a price row through to the entities instead of allow-listing them, so a new country decoration surfaces without a client release.
- The config flow remembers the feed-in answer and re-stamps it onto the inputs each qualification response replaces. Germany resolves the opt-in to an `eeg_rate_id` and drops the `feed_in` flag, which would otherwise leave `/planning/prices` without the opt-in it needs to return injection rates.
- `SelectraData` gained `has_feed_in`, set when any period in the current payload carries a rate.
- `next_update` is parsed once per update and used both to pace the polling and to set the cache deadline.

---

## [1.1.5] - 2026-04-30

### Fixed

- Integration spamming the Selectra API with hundreds of retries when the API is rate-limiting (429) or down (503). The initial fetch error path was swallowing exceptions and not signaling Home Assistant properly, causing the config entry to be retried in a tight loop without backoff.

### Changed

- Aligned error handling with Home Assistant 2025.12+ patterns. Server errors (5xx) and rate limits (429) now properly propagate as `UpdateFailed` with `retry_after`, letting Home Assistant schedule the next attempt correctly.
- HTTP 5xx responses are now detected before attempting to parse the response body as JSON, preventing spurious `ContentTypeError` when the API returns an HTML error page.
- Enforce minimum Home Assistant version `2025.12.0` in `hacs.json` (required for `UpdateFailed(retry_after=...)`).
- Auth, rate-limit and server-error logs in `_async_update_data` moved from `warning`/`error` to `debug` to avoid duplicating HA's native "log once when unavailable / log once when recovered" pattern.
- "No price data available for today" log moved from `warning` to `debug` to prevent log spam on persistent empty payloads.

### Internal

- Replaced the custom `async_setup()` method with the official `_async_setup()` hook of `DataUpdateCoordinator`. Home Assistant now wraps this call correctly and converts `UpdateFailed` into `ConfigEntryNotReady` with its own backoff schedule.
- Removed manual exponential backoff (`_consecutive_failures` counter, `update_interval` override) in favor of the native `retry_after` mechanism (HA 2025.12+).
- `SelectraRateLimitError` now parses and exposes the `Retry-After` response header.
- `Retry-After` parsing now also accepts the HTTP-date format (RFC 9110), in addition to integer seconds.
- New `SelectraServerError` exception class for 5xx responses, distinct from application-level 4xx errors.

---

## [1.1.4] - 2026-04-14

### Fixed

- Missing `state_class` on `prix_actuel` sensor, causing Home Assistant to lose long-term statistics tracking.
- Removed incorrect `device_class=MONETARY` (incompatible with `EUR/kWh` unit).

---

## [1.1.0] - 2026-02-26

### Descriptions & email de support (2026-03-02)

#### Descriptions ajoutées/améliorées dans toutes les étapes

- **Step `user` (token)** : ajout de "Don't have an API token? Contact support.home-assistant@selectra.info" dans la description (28 langues)
- **Step `qualification`** : ajout d'une description courte et neutre — "Renseignez les informations de votre contrat d'électricité." (28 langues)
- **Step `select_periods`** : description enrichie pour mentionner le capteur — "Cochez les périodes pendant lesquelles vos appareils doivent fonctionner. Le capteur 'Marche planifiée' sera actif pendant ces périodes." (28 langues)

#### Correction de l'email de support

Remplacement de `ha-support@selectra.info` par `support.home-assistant@selectra.info` dans tous les fichiers de traduction (step `user` description + erreur `invalid_auth`).

#### Suppression de `README_EN.md`

Fichier supprimé du repo et ajouté au `.gitignore`.

---

### Traductions & UX du config flow

#### 1. `custom_components/selectra/translations/fr.json` — Modifié

**Pourquoi :** Remplir les labels des champs dynamiques de qualification pour que l'UI affiche des noms lisibles au lieu des noms techniques bruts. Améliorer le wording "Token API" → "Clé API" pour être plus naturel en français.

| Section | Avant | Après | Raison |
|---|---|---|---|
| `config.step.user.title` | `"Token API Selectra"` | `"Clé API Selectra"` | "Clé API" est plus idiomatique en français |
| `config.step.user.description` | `"Entrez votre token API Selectra pour commencer."` | `"Entrez votre clé API Selectra pour commencer."` | Cohérence avec le changement de titre |
| `config.step.user.data.token` | `"Token API"` | `"Clé API"` | Cohérence |
| `config.step.qualification.data` | `{}` | `{"country_code": "Pays", "postcode": "Code postal", "provider_id": "Fournisseur d'électricité", "offer_id": "Offre", "option_id": "Option tarifaire", "off_peak_hours_id": "Plage heures creuses", "power_id": "Puissance souscrite"}` | Labels user-friendly pour les champs dynamiques |
| `config.error.invalid_auth` | `"Token API invalide. Envoyez un email à api@selectra.info pour obtenir le vôtre."` | `"Clé API invalide. Envoyez un email à api@selectra.info pour obtenir la vôtre."` | Cohérence + accord féminin ("la vôtre" pour "clé") |

---

#### 2. `custom_components/selectra/translations/en.json` — Modifié

**Pourquoi :** Ajouter les labels de qualification en anglais pour les utilisateurs anglophones. Pas de changement de wording nécessaire ("API Token" est correct en anglais).

| Section | Avant | Après | Raison |
|---|---|---|---|
| `config.step.qualification.data` | `{}` | `{"country_code": "Country", "postcode": "Postal code", "provider_id": "Electricity provider", "offer_id": "Offer", "option_id": "Pricing option", "off_peak_hours_id": "Off-peak hours", "power_id": "Subscribed power"}` | Labels user-friendly pour les champs dynamiques |

---

#### 3. `custom_components/selectra/translations/es.json` — Créé

**Pourquoi :** Ajouter le support de l'espagnol, pertinent puisque l'intégration gère des offres espagnoles (Endesa, PVPC). Même structure que `en.json` et `fr.json`.

Contenu complet :
- `config.step.user` → "Token de API Selectra" / "Introduce tu token de API Selectra para empezar."
- `config.step.qualification.data` → `country_code`: "País", `postcode`: "Código postal", `provider_id`: "Proveedor de electricidad", `offer_id`: "Oferta", `option_id`: "Opción tarifaria", `off_peak_hours_id`: "Franja de horas valle", `power_id`: "Potencia contratada"
- `config.step.select_periods` → "Seleccionar periodos activos"
- `config.step.strategy` → "Estrategia de optimización"
- `config.step.strategy_value` → "Configuración de la estrategia"
- `config.error.*` → Messages d'erreur traduits en espagnol
- `config.abort.*` → Messages d'abandon traduits en espagnol
- `selector.strategy.options` → "X% más baratos del día" / "X horas consecutivas más baratas"
- `entity.binary_sensor.planned_run` → "Funcionamiento planificado"
- `entity.sensor.*` → "Precio actual", "Proveedor", "Oferta", "Opción"

---

#### 4. `custom_components/selectra/strings.json` — Modifié

**Pourquoi :** `strings.json` est le fichier de référence (fallback anglais) utilisé par HA pour générer les traductions par défaut. Il doit rester cohérent avec `en.json`.

| Section | Avant | Après | Raison |
|---|---|---|---|
| `config.step.qualification.data` | `{}` | `{"country_code": "Country", "postcode": "Postal code", "provider_id": "Electricity provider", "offer_id": "Offer", "option_id": "Pricing option", "off_peak_hours_id": "Off-peak hours", "power_id": "Subscribed power"}` | Cohérence avec `en.json` |

---

### Icône de l'intégration

#### 5. `custom_components/selectra/logo.png` — Créé

**Pourquoi :** Certaines vues de l'UI HA (page des intégrations, panneau de configuration) utilisent `logo.png` au lieu de `icon.png`. L'absence de ce fichier cause le "icon not available".

| Action | Détail |
|---|---|
| Source | `icon.png` (39 KB, déjà existant) |
| Destination | `logo.png` (copie identique) |

---

### Correctifs post-livraison

#### 6. `custom_components/selectra/config_flow.py` — Modifié (ligne 217)

**Pourquoi :** Quand l'API ne renvoie pas de `label` pour une question (ou renvoie le nom brut du champ comme label), le `question_label` affiché dans la description du step qualification montrait des noms techniques comme "country_code", "provider_id", etc. au lieu d'un texte user-friendly.

| Section | Avant | Après | Raison |
|---|---|---|---|
| `async_step_qualification()` lignes 217-219 | `question_label = ", ".join(q.get("label", q["field"]) for q in self._questions)` | Filtre les questions : n'inclut que celles dont `label` existe ET diffère de `field`. Si aucun label pertinent, `question_label` est une chaîne vide. | Évite d'afficher des noms de champs bruts (ex: "country_code") dans la description du formulaire |

---

#### 7. `custom_components/selectra/logo.png` — Recréé

**Pourquoi :** Le `logo.png` précédent faisait 1.4 KB au lieu de 39 KB (fichier corrompu). Remplacement par une copie binaire correcte de `icon.png`.

| Action | Détail |
|---|---|
| Source | `icon.png` (39 KB) |
| Destination | `logo.png` (39 KB — copie identique vérifiée) |

---

### Audit icônes pour PR `home-assistant/brands`

#### 8. Vérification des fichiers `icon.png`, `icon@2x.png`, `logo.png`

**Pourquoi :** Les icônes des custom integrations sont servies depuis `brands.home-assistant.io`, pas depuis les fichiers locaux. Il faudra soumettre un PR sur `github.com/home-assistant/brands` dans `custom_integrations/selectra/`. Les fichiers doivent respecter les specs du repo brands.

| Fichier | Dimensions | Taille | Format | Spec attendue | Statut |
|---|---|---|---|---|---|
| `icon.png` | 256x256 | 38.7 KB | PNG 32bpp ARGB (transparence) | 256x256, carré, PNG, transparence | **Conforme** |
| `icon@2x.png` | 512x512 | 105.8 KB | PNG 32bpp ARGB | 512x512, carré, PNG | **Conforme** |
| `logo.png` | 256x256 | 38.7 KB | PNG 32bpp ARGB | Paysage, côté court 128-256px | **Acceptable** (copie de icon, fallback valide) |

**Conclusion :** Aucune correction nécessaire. Les 3 fichiers sont prêts pour le PR brands. Un logo paysage dédié serait un plus mais n'est pas bloquant.

---

#### 9. Suppression de la description du step qualification

**Pourquoi :** Le `question_label` dans la description était redondant avec les labels des champs eux-mêmes (désormais traduits). Suppression du calcul `question_label`, du `description_placeholders` dans `config_flow.py`, et de la clé `description` dans les 4 fichiers de traductions.

| Fichier | Modification |
|---|---|
| `config_flow.py` (lignes 217-224) | Supprimé : calcul de `meaningful_labels`, `question_label`, gestion de `api_error_message` dans le label, et `description_placeholders` dans `async_show_form()` |
| `translations/fr.json` | Supprimé : `"description": "{question_label}"` du step `qualification` |
| `translations/en.json` | Supprimé : `"description": "{question_label}"` du step `qualification` |
| `translations/es.json` | Supprimé : `"description": "{question_label}"` du step `qualification` |
| `strings.json` | Supprimé : `"description": "{question_label}"` du step `qualification` |

---

#### 10. Ajout du champ `province_id` dans les traductions

**Pourquoi :** Champ manquant renvoyé par l'API pour le marché espagnol (sélection de la province/zone de distribution). Audit des `_id` dans le code pour vérifier la couverture complète.

Champs couverts après ajout (9 au total) :

| Champ | FR | EN | ES | Source |
|---|---|---|---|---|
| `country_code` | Pays | Country | País | qualification |
| `postcode` | Code postal | Postal code | Código postal | qualification |
| `provider_id` | Fournisseur d'électricité | Electricity provider | Proveedor de electricidad | qualification |
| `offer_id` | Offre | Offer | Oferta | qualification |
| `option_id` | Option tarifaire | Pricing option | Opción tarifaria | qualification |
| `province_id` | **Province / Zone** | **Province / Area** | **Provincia / Zona** | **qualification (nouveau)** |
| `off_peak_hours_id` | Plage heures creuses | Off-peak hours | Franja de horas valle | qualification |
| `power_id` | Puissance souscrite | Subscribed power | Potencia contratada | qualification |

Fichiers modifiés : `translations/fr.json`, `translations/en.json`, `translations/es.json`, `strings.json`.

**Audit :** Aucun autre champ `_id` manquant identifié dans le code (`config_flow.py`, `api.py`, `const.py`). Les champs sont dynamiques côté API, donc de nouveaux champs pourraient apparaître à l'avenir sans traduction — ils s'afficheront alors avec le nom brut.

---

### Bugfix : `planned_run` bloqué sur OFF en mode classic

#### 11. `custom_components/selectra/config_flow.py` — Modifié (lignes 259-274)

**Pourquoi :** L'API `/planning/details` renvoie des noms descriptifs pour les périodes (ex : `"Heures Pleines Jour Bleu"`), tandis que `/planning/prices` utilise des clés techniques (ex : `"price kwh bleu hp"`). L'intégration stockait le `name` dans `CONF_SELECTED_PERIODS` et comparait avec le `name` des prix au runtime — les deux ne matchaient jamais, donc `planned_run` restait bloqué sur OFF.

L'API `/planning/details` a été mise à jour et expose maintenant un champ `key` sur chaque feature, correspondant aux noms utilisés dans `/planning/prices`.

| Section | Avant | Après | Raison |
|---|---|---|---|
| `async_step_select_periods()` ligne 259 | `period_names = [f["name"] for f in self._consumption_features]` puis `options=period_names` (liste de strings) | `SelectOptionDict(value=f.get("key", f["name"]), label=f["name"])` pour chaque feature | Affiche le `name` lisible à l'utilisateur, stocke le `key` technique dans `CONF_SELECTED_PERIODS`. Fallback sur `name` si `key` absent (rétrocompatibilité). |

**Effet :** `CONF_SELECTED_PERIODS` contient maintenant `["price kwh bleu hp", "price kwh bleu hc"]` au lieu de `["Heures Pleines Jour Bleu", "Heures Creuses Jour Bleu"]`. La comparaison avec `p["name"]` dans `_compute_classic_active()` matchera correctement au runtime.

> **Note :** Les utilisateurs existants devront reconfigurer l'intégration (Paramètres → Appareils et services → Selectra → ⋮ → Reconfigurer) pour que les nouvelles clés soient stockées.

---

### Bugfix : `is_active` incorrect en mode dynamic (cheapest_consecutive / cheapest_percent)

#### 12. `custom_components/selectra/coordinator.py` — Modifié (lignes 201-213)

**Pourquoi :** Le marquage `is_active` sur chaque slot de `data.prices` comparait des chaînes `.isoformat()` entre les `active_periods` (converties en TZ locale par `_get_day_periods()`) et les prix originaux de l'API (en UTC). Les représentations textuelles d'un même instant diffèrent selon le fuseau (`"2026-02-26T03:00:00+01:00"` ≠ `"2026-02-26T02:00:00+00:00"`), ce qui faisait échouer le matching pour la quasi-totalité des slots.

**Conséquence :** Avec par exemple 4h consécutives configurées, seul ~1 slot (voire 0) était marqué `is_active: true` au lieu des 4 attendus. Le `binary_state` était correct (calculé via `_is_in_active_periods()` avec des comparaisons datetime), mais les attributs exposés aux entités étaient faux.

| Section | Avant | Après | Raison |
|---|---|---|---|
| Marquage `is_active` (lignes 201-213) | Comparaison par `p["start"].isoformat()` (string) entre `active_periods` (TZ locale) et `data.prices` (TZ API/UTC) | Comparaison par `p["start"].astimezone(dt_util.UTC)` (objet datetime normalisé UTC) | Deux datetimes représentant le même instant sont égales quel que soit leur tzinfo d'origine |

---

### Résumé

| Fichier | Action |
|---|---|
| `translations/fr.json` | Modifié — labels qualification + wording "Clé API" + `province_id` |
| `translations/en.json` | Modifié — labels qualification ajoutés + `province_id` |
| `translations/es.json` | **Créé** — traduction espagnole complète + `province_id` |
| `strings.json` | Modifié — labels qualification (cohérence avec en.json) + `province_id` |
| `logo.png` | **Créé** puis **recréé** (39 KB, copie correcte de icon.png) |
| `config_flow.py` | Modifié — suppression description qualification + **fix `planned_run` OFF** (stocke `key` au lieu de `name`) |
| `coordinator.py` | Modifié — **fix `is_active` incorrect en mode dynamic** (comparaison UTC au lieu d'isoformat string) |
| `icon.png` | Vérifié — 256x256, conforme specs brands |
| `icon@2x.png` | Vérifié — 512x512, conforme specs brands |
