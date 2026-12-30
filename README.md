# ⚡ Selectra for Home Assistant

![Home Assistant](https://img.shields.io/badge/Home%20Assistant-Integration-blue)
![License](https://img.shields.io/badge/License-Apache%202.0-green)
![Free](https://img.shields.io/badge/Price-Free-brightgreen)

**An electricity price integration for Home Assistant from [Selectra](https://selectra.com).**

The price you really pay for each hour — for your own supplier and offer, with grid fees and taxes included. Run your devices when electricity is cheapest, see what your solar panels earn, and follow your costs in the Energy dashboard.

![The Selectra dashboard in Home Assistant](docs/images/dashboard.png)

---

## ✨ Features

- **Your own price, hour by hour** — Current and upcoming prices for your provider, offer and option, with grid fees and taxes included.
- **A ready-to-automate "Planned Run" signal** — A single binary sensor that turns `on` when it's a good time to run your devices, whatever your tariff type.
- **A ready-made dashboard** — Today's and tomorrow's prices as coloured bars, the best time to run a device, today's energy cost from your meter, and the price history. Also as a card, a section, a badge and a price bar under any tile. See [Visualization](#-visualization).
- **Your day at a glance** — Today's and tomorrow's lowest, highest and average price, the hours they apply, and when Planned Run next turns on, on time-of-use and dynamic plans.
- **Peak days** — On offers with a published peak-day calendar, today's and tomorrow's peak day as soon as it is announced, and a signal during critical peak events. Your prices and Planned Run follow them.
- **Avoid peak hours in two minutes** — A ready-made automation switches plugs off, turns thermostats down and puts water heaters in eco mode while electricity is expensive, then puts everything back. See [below](#avoid-peak-hours-ready-made).
- **The Energy dashboard** — Use the price in Home Assistant's own Energy dashboard to see what your electricity costs. See [below](#-use-it-in-the-energy-dashboard).
- **Feed-in tariffs** — If you have solar panels, track what your exported kWh earn you, right next to what you pay.
- **Change it later without starting over** — Other hours under **Configure**, a new offer or new solar panels under **Reconfigure**, with only the questions that changed.
- **Light on the API** — Responses are cached for as long as they stay valid, so restarting Home Assistant costs you nothing against your rate limit.
- **Massive coverage** — 210 countries and territories, 4,500+ energy providers, and 33,000+ electricity offers supported today.
- **Always free** — This integration is and will remain free to use. Feedback, bug reports and ideas are welcome: [open an issue](../../issues).

## 🌍 Coverage

| | Covered today |
|---|---|
| **Countries** | 210 |
| **Energy providers** | 4,500+ |
| **Electricity offers** | 33,000+ |

Can't find your provider or plan? [Open an issue](../../issues) and we'll look into adding it.

## ✅ Requirements

- **Home Assistant 2025.12.0 or newer.**
- A **free Selectra API token** — see [Data Source & API Access](#-data-source--api-access).

## 📦 Installation

### From the Marketplace (recommended)

[Open Selectra in your Home Assistant](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Selectra-Dev&repository=selectra-ha&category=integration)

1. In Home Assistant, open **Settings** → **Marketplace**.
2. Search for **Selectra** and install it.
3. Restart Home Assistant.
4. Go to **Settings** → **Devices & Services** → **Add Integration** → search for **Selectra**.

On a version before 2026.11, do the same in **HACS**.

> Selectra is a **custom integration**: it is made and supported by Selectra, not by the Home Assistant project, and Home Assistant says so when you install it. Questions go to **support.home-assistant@selectra.info** or the [issues](../../issues).

### Manual installation

1. Download the latest release from the [Releases](../../releases) page.
2. Copy the `custom_components/selectra` folder into your Home Assistant `config/custom_components/` directory.
3. Restart Home Assistant.
4. Go to **Settings** → **Devices & Services** → **Add Integration** → search for **Selectra**.

## 🔄 Upgrading

Updating through the Marketplace (or HACS before 2026.11) brings the new code, but **it does not re-run your setup**. Anything that depends on a question you were never asked needs a reconfiguration.

**Feed-in tariffs (new in v1.2.0)** are the case in point: your contract was qualified before that question existed, so it won't appear on its own.

To get it:

1. **Settings** → **Devices & Services**, then open the **Selectra** entry.
2. **⋮ menu** → **Reconfigure** → **My solar panels only**.
3. Your contract is kept and **your API token is not asked for again**: only the solar questions come up.
4. Answer **yes** to the feed-in question, then complete the follow-up questions about your installation.

What to expect:

- **Only the solar questions are asked.** On a **classic** plan you then confirm your active periods, on a **dynamic** one your strategy; your current choice is already filled in.
- **Your entities and their history are kept.** Reconfiguring updates the existing entry, so every entity keeps its identity and its recorded history. The new **Feed-in Price** sensor is simply added.
- **No solar panels?** Answer **no**, or don't reconfigure at all. Nothing else changes.

Improvements that don't depend on your answers — caching, bug fixes — apply on their own after the restart that follows an update.

## ⚙️ Configuration

Everything is configured through the Home Assistant UI — no YAML required. After adding the integration you'll go through a short guided setup:

1. **API token** — Paste your free Selectra API token (see [below](#-data-source--api-access)).
2. **Qualification** — Identify your exact contract: country, postal code, electricity provider, offer, pricing option, subscribed power, and off-peak hours where applicable. Where feed-in tariffs are available you'll also be asked whether you export solar power, and if so a few questions about your installation (see [Feed-in tariffs](#-feed-in-tariffs)).
3. **Behaviour** — For **classic** (multi-period) and **dynamic** plans, you'll then either:
   - **pick the active periods** (classic plans, e.g. peak / off-peak), or
   - **choose an optimization strategy** (dynamic plans).

   **Flat-rate plans skip this step** — the integration is ready as soon as qualification is done. Where the network charges more at certain hours, as in Denmark, your price still changes during the day: you then choose a strategy too.

> **Only want different hours?** Select the integration → **Configure**. On a classic plan you pick your active periods again, on a dynamic one your strategy. Nothing else is asked, it uses none of your API calls, and Planned Run follows straight away.
>
> **Changed contract?** Select the integration → **⋮ menu → Reconfigure**, and say what changed:
> - **My offer** — same home: your country and address (and your solar installation, if any) are kept; the questions start at your provider.
> - **My solar panels only** — your contract is kept; only the feed-in questions are asked.
> - **Everything** — the whole setup again, from the country.
>
> Your API token is never asked again, and since every screen of questions uses one of your monthly API calls, the first two choices cost fewer of them. Your current periods or strategy are filled in at the end. Reconfiguring replaces what you chose under **Configure**.

## 🧠 How it works — operating modes

The integration adapts to your tariff. The **Planned Run** binary sensor turns `on` according to one of three modes:

| Mode | For which plans | When `Planned Run` is `on` |
|---|---|---|
| **Flat** | Single flat-rate tariffs, without network hours | Always `on` (the price never changes). |
| **Classic** | Multi-period plans (e.g. peak / off-peak) | During the **periods you selected** at setup. |
| **Dynamic** | Dynamic / spot-price plans, and flat-rate plans on a network that charges by the hour | During the cheapest hours, based on your chosen **strategy**. |

For **dynamic** plans, two strategies are available:

- **Cheapest X% of the day** — the sensor is `on` during the cheapest `X%` of today's hours (e.g. the cheapest 30%).
- **Cheapest X consecutive hours** — the sensor is `on` during the single cheapest uninterrupted window of `X` hours (great for EV charging or a dishwasher run).

On a dynamic plan, Planned Run is also `on` in **every hour with a negative price**, even outside the hours the strategy picked: using power then earns money. Turn this off under **Configure** if a device should keep to the strategy alone.

## 📟 Entities

Each contract you add becomes a **device**, named after it (for example *EDF - Tempo*). Open it under **Settings → Devices & Services → Selectra** to see all its values on one page, or to add them to a dashboard in one go. It holds the following entities:

| Entity | Type | Description |
|---|---|---|
| **Planned Run** | `binary_sensor` | The core entity. `on` = good time to run your devices (see modes above). |
| **Current Price** | `sensor` | The current electricity price per kWh, in your currency. |
| **Feed-in Price** | `sensor` *(optional)* | What you are paid per kWh exported. Only created if you qualified with a feed-in tariff. |
| **Today Lowest / Highest / Average Price** | `sensor` *(time-of-use and dynamic plans)* | Today's prices summed up, per kWh. The average is weighted by time: a one-hour peak counts for one hour. |
| **Tomorrow Lowest / Highest / Average Price** | `sensor` *(time-of-use and dynamic plans)* | The same for tomorrow. On a dynamic plan they stay `unknown` until the day-ahead prices are out (around 13:00 in Europe). |
| **Today / Tomorrow Cheapest Hours** | `sensor` *(time-of-use and dynamic plans)* | When the lowest price applies, as text such as `00:00–08:00, 22:00–24:00`. |
| **Today / Tomorrow Most Expensive Hours** | `sensor` *(time-of-use and dynamic plans)* | When the highest price applies. |
| **Today / Tomorrow Negative Hours** | `sensor` *(dynamic plans)* | How many hours of the day have a price below zero; `0` on a day without any. The stretches are in the `windows` attribute. |
| **Negative Price** | `binary_sensor` *(dynamic plans)* | `on` while the price is below zero. |
| **Negative Feed-in Price** | `binary_sensor` *(with a feed-in tariff)* | `on` while exporting costs money: a signal to stop exporting or charge a battery instead. |
| **Next Planned Run** | `sensor` *(time-of-use and dynamic plans)* | When Planned Run next turns `on`. |
| **Peak Day Today / Tomorrow** | `sensor` *(offers with a published peak-day calendar)* | The day on your offer's calendar, such as a colour, a level, or `event` / `no_event`. `unknown` until the day is announced. |
| **Peak Day Forecast** | `sensor` *(Tempo and Octopus Tempo)* | The most likely colour of the next day not announced yet: `blue`, `white` or `red`. The days after are in the `days` attribute, up to a week ahead. |
| **Critical Peak Now** | `binary_sensor` *(calendars that give event hours)* | `on` during a critical peak event: a signal to switch heavy devices off. |
| **Provider** | `sensor` *(diagnostic)* | Your electricity provider. |
| **Offer** | `sensor` *(diagnostic)* | Your offer/plan. Carries rich attributes (category, distributor, off-peak hours, features…). |
| **Option** | `sensor` *(diagnostic)* | Your pricing option. |

> **⚠️ Entity IDs are built from the device name and the entity name in your Home Assistant language.** For a contract called *EDF - Tempo*, an English instance gets `binary_sensor.edf_tempo_planned_run` and `sensor.edf_tempo_current_price`; a French one, `binary_sensor.edf_tempo_marche_planifiee` and `sensor.edf_tempo_prix_actuel`.
>
> Set up before version 1.3.0? Your entities keep the IDs they had, without the device name (`binary_sensor.planned_run`), so your automations keep working. Entities added since, such as the day summary, do carry it.
>
> The examples below use the English IDs of *EDF - Tempo*. **Check your own** on the device page, and adapt them — an automation pointing at an entity that doesn't exist fails silently.

### Useful attributes

**`Planned Run`** exposes, among others:

- `current_period_name`, `current_price`, `currency`
- `next_change` — when the sensor will next switch on/off
- `prices` — the full list of upcoming price periods, each with `name`, `price`, `start`, `end`, and `is_active`. Ideal for building charts (see [Visualization](#-visualization)). Periods also carry `feed_in_price` when you have a feed-in tariff.

**`Current Price`** exposes `period_name`, `period_start`, `period_end`, `next_update`, `price_status` (`final`, or `estimated` when the price stands in for one not published yet, such as a market price not out yet) and `prices_last_checked`, the date your offer's prices were last checked against their source. **`Feed-in Price`** has `feed_in_price_status` the same way.

**`Today` / `Tomorrow Lowest, Highest and Average Price`** expose `contains_estimated_prices`: `true` when the day holds an estimated price. The figures are still the best known.

**`Cheapest Hours`** and **`Most Expensive Hours`** expose `windows`: each stretch as a `start` and `end` timestamp, for templates and automations.

The day sensors and **`Next Planned Run`** are worked out from the prices the integration already holds: they make no API calls. They move on at midnight.

**`Peak Day Today / Tomorrow`** expose `calendar`, `date` and, for an event, `events` (each with `start`, `end` and `level`). **`Critical Peak Now`** exposes `start` and `end` of the event going on, else the next one announced. Only offers whose calendar is published get them: an offer whose customers are only told by email or text message has nothing to read. All contracts share one API call, made only when a day can have been announced (around the time the calendar announces tomorrow), so about one a day.

**`Peak Day Forecast`** exposes, for the day in its state, `date`, `chance_blue`, `chance_white`, `chance_red` and `reliability` (`forecast` up to three days ahead, `trend` further out), plus `days` with the same for every day forecast and `updated_at`. It comes with the peak days' call, so it costs nothing extra. Once tomorrow is announced, the forecast moves on to the day after.

**`Feed-in Price`** exposes `period_name` plus whatever extras your market defines — grid fees (`feed_in_monthly_fee`, `feed_in_yearly_fee`, `feed_in_yearly_fee_per_kw`), the scheme or band you fall under, and any free-form conditions (`feed_in_extra_text`).

## ☀️ Feed-in tariffs

If you export solar power to the grid, the integration can also track what that export earns you.

During setup you'll be asked whether you have a feed-in tariff. Say yes and the integration asks a few follow-up questions about your installation — which ones depends on your country: commissioning date, peak power (kWp/kWc), whether you sell your surplus or your full production, which compensation scheme applies, or simply which tariff you're on.

You then get a **Feed-in Price** sensor holding your current export rate per kWh, and every period in the `prices` attribute gains a `feed_in_price`.

> **Already had the integration installed?** The question only appears when the setup runs again — see [Upgrading](#-upgrading).

> **Not asked about it?** Feed-in tariffs are available on a subset of countries and API tokens. If the question doesn't appear, your token or your country isn't covered yet — [open an issue](../../issues) and we'll tell you where it stands. Saying no, or never being asked, leaves everything else unchanged.

**Charge the home battery from the grid only when importing costs less than exporting pays:**

```yaml
automation:
  - alias: "Battery — charge while import beats export"
    trigger:
      - platform: state
        entity_id: sensor.edf_tempo_current_price
    condition:
      - condition: template
        value_template: >
          {{ states('sensor.edf_tempo_current_price') | float
             < states('sensor.edf_tempo_feed_in_price') | float }}
    action:
      - action: switch.turn_on
        target:
          entity_id: switch.battery_grid_charge
```

## 🤖 Automation examples

### Avoid peak hours (ready-made)

[![Open your Home Assistant instance and show the blueprint import dialog with this blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FSelectra-Dev%2Fselectra-ha%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fselectra%2Favoid_peak_hours.yaml)

Click the button, then **Create automation** and fill in the form. No YAML needed.

1. **Expensive when** — pick one:
   - **A peak event is announced** (US and Canada): pick your *Critical peak now* sensor.
   - **Outside my chosen hours** (every country): pick your *Planned Run* sensor. In another language the sensors have translated names, such as *Gepland gebruik* in Dutch. Expensive is every hour you didn't mark as cheap or OK.
   - **The price is above an amount**: pick your *Current Price* sensor and enter the amount per kWh.
2. **What to do** — the devices to handle while it's expensive:
   - plugs and switches are switched off (EV chargers usually show up as a switch too);
   - thermostats are turned down by the degrees you choose (up when they're cooling, and on auto their range is widened);
   - water heaters go to eco mode.
3. **Message** (optional) — a notify action such as `notify.mobile_app_my_phone` sends a message when the expensive period starts and ends.

When the expensive period ends, every device goes back to how it was.

> **Good to know**
> - If Home Assistant restarts during an expensive period, the devices are not put back automatically.
> - It acts when the expensive period starts or ends. An automation you create while it is already expensive waits for the next change.
> - A device you change by hand during the expensive period is set back to how it was before, once the period ends.
> - Don't add devices that must never go off, such as a freezer or medical equipment.
> - Needs Home Assistant 2024.10 or later.

### Write your own

> **Your entity IDs differ from the examples below.** Check the real IDs on your Selectra device under **Settings → Devices & Services → Selectra** and adjust the automations and chart config accordingly.

**Run your water heater during the planned (cheap) periods:**

```yaml
automation:
  - alias: "Water heater — cheap hours only"
    trigger:
      - platform: state
        entity_id: binary_sensor.edf_tempo_planned_run
        to: "on"
    action:
      - action: switch.turn_on
        target:
          entity_id: switch.water_heater
  - alias: "Water heater — off outside cheap hours"
    trigger:
      - platform: state
        entity_id: binary_sensor.edf_tempo_planned_run
        to: "off"
    action:
      - action: switch.turn_off
        target:
          entity_id: switch.water_heater
```

**Charge the EV only when the price drops below a threshold:**

```yaml
automation:
  - alias: "EV charging — below 0.15 /kWh"
    trigger:
      - platform: numeric_state
        entity_id: sensor.edf_tempo_current_price
        below: 0.15
    action:
      - action: switch.turn_on
        target:
          entity_id: switch.ev_charger
```

## ⚡ Use it in the Energy dashboard

Home Assistant can work out what your electricity costs — and what your solar export earns — with the Selectra price.

You need a sensor that measures your grid import in kWh (from your smart meter, P1 reader or energy monitor). Selectra gives the price, not the consumption.

1. **Settings** → **Dashboards** → **Energy**.
2. Under **Electricity grid**, select **Add grid connection** (or **Edit grid connection** if you already have one).
3. Under **Energy imported from grid**, pick your meter's import sensor.
4. Under **Cost tracking**, choose **Use an entity with current price** and pick **Current Price** (e.g. `sensor.edf_tempo_current_price`).
5. With solar panels: under **Energy exported to grid**, pick your meter's export sensor. Then under **Export compensation**, choose **Use an entity with current rate** and pick **Feed-in Price** (e.g. `sensor.edf_tempo_feed_in_price`).

Good to know:

- Home Assistant calculates costs in the currency set under **Settings → System → General**. Make sure it is the currency of your contract.
- When no price is known yet, Home Assistant skips the cost for that moment.
- New data can take up to 2 hours to show in the Energy dashboard.
- Keep the price unit of the sensors as it is (for example €/kWh): the Energy dashboard needs it. The ct/kWh setting of the card only changes what the card shows.

## 📊 Visualization

### The Selectra card

![The Selectra card](docs/images/card.png)

The integration comes with its own dashboard card, nothing else to install. Edit a dashboard → **Add card** → search for **Selectra**, and pick your contract's **Planned Run** sensor.

It shows, for today and (once published) tomorrow:

- **the price now**, coloured by how it compares with the rest of the day;
- **the average**, **the cheapest and most expensive price with their hours**, the **negative-price hours** if there are any, and **the next planned run**;
- **the peak day**, on an offer with a peak-day calendar: the day's colour or status, or a critical peak event with its hours. An event's hours are shaded over the bars, under a red line;
- **the best time to run**: pick 1, 2, 3 or 4 hours and the card names the cheapest start for that block, with its average price, framed in the graph. On today it looks at the next 24 hours from now (a start tomorrow carries its weekday); on tomorrow, at any start that day. Not shown on a flat price;
- **a bar per price period**: green for the cheap third of the day, orange in between, red for the expensive third, blue below zero. Planned Run is marked under the bars and a dotted line shows the time now. Tap or hover a bar for its hours and price; a dashed line follows your feed-in rate if you have one.

```yaml
type: custom:selectra-card
entity: binary_sensor.edf_tempo_planned_run
title: My electricity   # optional; defaults to the contract's name
price_unit: minor       # optional; prices in ct/kWh instead of €/kWh
best_time_hours: 3      # optional; the block the best time starts on (1–4, default 2)
meter: sensor.p1_energy_import   # optional; shows today's energy cost
```

**Energy cost today.** Pick an energy meter (a kWh counter from a smart meter, P1 reader, energy monitor or smart plug, with `device_class: energy`) and the card shows what today's use has cost so far: each 5 minutes of use (or each hour, if Home Assistant only keeps hourly figures for it) at the price of that time. It is the energy part only: standing charges and other fixed parts of the bill are not in it. The figure lags a few minutes behind and is worked out again every 5 minutes. For a full history of what you spend, use Home Assistant's Energy dashboard with the Current Price sensor.

**Price unit.** Where bills show the smaller unit, the card (and the badge, dashboard and section) can show prices in it: ct or c€ for the euro, ¢ for the US, Canadian, Singapore and Hong Kong dollar, p for the pound, c for the Australian and New Zealand dollar and the rand, øre/öre for the Nordic crowns, Rp./ct. for the Swiss franc and gr for the złoty. Other currencies keep their main unit, and the choice isn't offered for them. Only what the card shows changes: the sensors stay in the main unit, which the Energy dashboard needs.

### A ready-made Selectra dashboard

**Settings → Dashboards → Add dashboard → Selectra** (under *Community dashboards*) builds a page with every contract side by side: a price badge per contract at the top, then for each contract the Selectra card, its price over the last 7 days (on dynamic plans; a flat or time-of-use price repeats itself every day) and Planned Run over the last 2 days. It follows your contracts by itself: add or remove one and the page changes with it.

Open the dashboard and select ✏️ to choose what it shows: which contracts (empty means all of them), the badges, and per contract each block on or off — the card, the price history, the Planned Run history, the peak days (on contracts with a peak-day calendar) and a list with the contract's provider, offer and option (off by default).

```yaml
strategy:
  type: custom:selectra
  contracts: []              # device IDs; empty = every contract
  show_badges: true
  show_details: true         # optional: a block for every contract at once
  price_unit: minor          # optional: ct/kWh, ¢/kWh… on every card and badge
  per_contract:              # optional: one contract's own choice
    <device_id>:
      show_price_history: true
      meter: sensor.p1_energy_import   # optional: this contract's energy cost today
```

The blocks are `show_card`, `show_price_history`, `show_run_history`, `show_peak_days` and `show_details`.

### A Selectra section

In a dashboard of the *Sections* kind, the same blocks for one contract: edit the dashboard → **Create section** → **Automatic section** → **Selectra**, pick the contract and switch blocks on or off. The price badges are left out, as badges sit at the top of a page, not in a section.

### The price badge

Edit a dashboard → **Add badge** → **By badge** → **Selectra**: a small pill with the price now, its flash icon coloured from cheap to expensive like the card. Tap it for the price history.

```yaml
type: custom:selectra-price-badge
entity: binary_sensor.edf_tempo_planned_run
title: EDF   # optional; defaults to the provider
```

### The price bar in a tile

Any **tile** on any dashboard can show today's prices as a thin bar chart, with the price now and a line for the time now: edit the tile → **Features** → **Add feature** → **Selectra price today**. Under a Selectra tile it follows that contract; under any other tile — your washing machine's plug, the EV charger — pick the contract, so you see when power is cheap right where you switch the device.

![The Selectra price bar under a tile](docs/images/tile.png)

```yaml
type: tile
entity: switch.washing_machine
features:
  - type: custom:selectra-price-bar
    entity: binary_sensor.edf_tempo_planned_run
    price_unit: minor   # optional; ct/kWh, ¢/kWh…
```

### Your own cards

The sensors work in any card. **An Entities card** with the day summary:

```yaml
type: entities
title: Electricity today
entities:
  - entity: sensor.edf_tempo_current_price
    name: Now
  - entity: sensor.edf_tempo_today_lowest_price
    name: Lowest today
  - entity: sensor.edf_tempo_today_cheapest_hours
    name: Cheapest hours
  - entity: sensor.edf_tempo_today_highest_price
    name: Highest today
  - entity: sensor.edf_tempo_today_most_expensive_hours
    name: Most expensive hours
  - entity: sensor.edf_tempo_next_planned_run
    name: Next planned run
    format: relative
```

**A price chart**, from the `prices` attribute of the **Planned Run** sensor, for example with the popular [ApexCharts card](https://github.com/RomRider/apexcharts-card):

```yaml
type: custom:apexcharts-card
header:
  title: Electricity prices today
series:
  - entity: binary_sensor.edf_tempo_planned_run
    name: Price
    type: column
    data_generator: |
      return entity.attributes.prices.map(p => [new Date(p.start).getTime(), p.price]);
```

With a feed-in tariff you can plot both sides at once by adding a second series:

```yaml
  - entity: binary_sensor.edf_tempo_planned_run
    name: Feed-in
    type: line
    data_generator: |
      return entity.attributes.prices
        .filter(p => p.feed_in_price != null)
        .map(p => [new Date(p.start).getTime(), p.feed_in_price]);
```

## 📡 Data Source & API Access

All electricity pricing data is provided by the Selectra Electricity Planning API.

This integration requires an API token. To get one:

1. Visit the [Selectra Electricity Planning API](https://api.selectra.com/ha/register) registration page.
2. Follow the instructions to request your **free** API key.
3. Paste the token during the integration's setup (first step).

Need help? Contact us at **support.home-assistant@selectra.info**.

## ❓ FAQ & Troubleshooting

**"<contract> needs new answers" under Settings → Repairs / entities show as `unavailable`.**
Selectra can no longer price that contract, for example because the offer ended or the provider changed it. Open the entry under **Settings → Repairs**: it says why, and **Submit** takes you to **Reconfigure**, where you only answer what changed. (On Home Assistant before 2026.3 it tells you where to find Reconfigure instead.) The entry disappears by itself once prices come back.

**The Selectra integration asks for attention: "Your API token no longer works".**
Select the button next to the contract and enter a new token: your answers stay as they are, and every contract that used the old token gets the new one in one go. No token? Register at the [API page](https://api.selectra.com/ha/register).

**"Invalid or missing API key" during setup.**
Double-check the token, or register for a free one at the [API page](https://api.selectra.com/ha/register). Still stuck? Email **support.home-assistant@selectra.info**.

**"Too many requests" / rate limited.**
The Selectra API applies rate limits. Wait a few minutes and try again — the integration also backs off automatically and retries on its own.

**`Current Price` or `Planned Run` shows `unknown` / no data.**
This can happen when no price data is available yet for the current day. The integration polls regularly and will populate the values as soon as data is published.

**I updated but there's no feed-in question and no Feed-in Price sensor.**
Updating doesn't re-run your setup. Reconfigure the integration to be asked — see [Upgrading](#-upgrading). If the question still doesn't appear after reconfiguring, your token's plan or your country isn't covered yet; email **support.home-assistant@selectra.info** and we'll tell you where it stands.

**My automation does nothing, even though the sensor looks right.**
Check the entity ID. IDs are generated from the device name and the entity name in your Home Assistant language — a French instance with *EDF - Tempo* has `binary_sensor.edf_tempo_marche_planifiee`, not `binary_sensor.selectra_planned_run`; installations from before 1.3.0 keep their IDs without the device name. An automation pointing at a non-existent entity fails silently. Your real IDs are on your Selectra device under **Settings → Devices & Services → Selectra**.

**How often does it update?**
Polling is dynamic: the integration follows the API's `next_update` hint (at most once a minute, ~every 15 minutes by default) and recalculates the `Planned Run` state locally at each period boundary — so transitions are on time without hammering the API.

**Does it re-download everything when I restart Home Assistant?**
No. Responses are cached on disk: your contract details for a day, and prices until the `next_update` the API returns with them. A restart reuses what is still valid, so restarting often costs you nothing against your rate limit. Reconfiguring, or removing the integration, clears the cache.

## 🤝 Contributing

We welcome contributions of all kinds! Here's how you can help:

- **🐛 Report bugs** — [Open an issue](../../issues) with steps to reproduce. Please attach the contract's diagnostics: **Settings → Devices & Services → Selectra → ⋮ next to the contract → Download diagnostics**. The file holds your answers, offer and recent prices, with your API token and address left out.
- **💡 Suggest features** — We're very open to ideas and requests. Tell us what would make this integration more useful for you.
- **🔧 Submit a PR** — Fork the repo, make your changes, and open a pull request.

Running the tests:

```bash
pip install -r requirements-test.txt
pytest
```

> Home Assistant doesn't run on Windows — use WSL or Linux.

## 📄 License

This project is licensed under the [Apache License 2.0](LICENSE.txt).

---

<p align="center">
  Made with ⚡ by <a href="https://selectra.com">Selectra</a>
</p>
