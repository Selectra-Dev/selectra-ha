"""Config flow for the Selectra integration."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    SOURCE_REAUTH,
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
    TimeSelector,
    TimeSelectorConfig,
)
from homeassistant.helpers.translation import async_get_translations

from .api import SelectraApiClient, SelectraApiError, SelectraAuthError, SelectraRateLimitError
from .const import (
    CATEGORY_DYNAMIC,
    CATEGORY_FLAT_RATE,
    CONF_CATEGORY,
    CONF_MODE,
    CONF_QUALIFICATION_INPUTS,
    CONF_SELECTED_PERIODS,
    CONF_RUN_WHEN_NEGATIVE,
    CONF_STRATEGY,
    CONF_STRATEGY_VALUE,
    CONF_TOKEN,
    DOMAIN,
    FEED_IN_FIELD,
    FEED_IN_RATE_ID_FIELD,
    MODE_CLASSIC,
    MODE_DYNAMIC,
    MODE_FLAT,
    STRATEGY_CHEAPEST_CONSECUTIVE,
    STRATEGY_CHEAPEST_PERCENT,
    contract_unique_id,
    resolve_localized_name,
)

_LOGGER = logging.getLogger(__name__)

MAX_OFF_PEAK_SLOTS = 3
CUSTOM_OFF_PEAK_FIELD = "custom_off_peak_hours"

# Two-option questions worth showing as a radio list rather than a dropdown,
# so both answers are visible at a glance.
LIST_RENDERED_FIELDS = (CUSTOM_OFF_PEAK_FIELD, FEED_IN_FIELD)

# Fields with a label in strings.json. Any other field the API asks for
# (tier_id, distributor_id, metering_system...) has no translation key, and
# Home Assistant would print its raw name, so it is keyed on the API label
# instead — which the API already localizes to the HA language.
TRANSLATED_FIELDS = frozenset(
    {
        "country_code",
        "postcode",
        "zipcode",
        "provider_id",
        "offer_id",
        "option_id",
        "province_id",
        "off_peak_hours_id",
        "power_id",
        CUSTOM_OFF_PEAK_FIELD,
        FEED_IN_FIELD,
        "feed_in_year",
        "feed_in_month",
        "feed_in_kwp",
        "feed_in_plant_type",
        "feed_in_value_type",
        "feed_in_mode",
        "feed_in_basis",
        "feed_in_production",
        "feed_in_price",
        "feed_in_tariff_id",
        "feed_in_grid_id",
    }
)


# The contract answers: everything a change of offer asks again. Whatever is
# not listed here (country, postcode, area, distributor, province, city...)
# describes where the home is, and is kept.
CONTRACT_FIELDS = frozenset(
    {
        "provider_id",
        "offer_id",
        "offer_name",
        "option_id",
        "option_name",
        "power_id",
        "tier_id",
        "off_peak_hours_id",
        "off_peak_hours",
        CUSTOM_OFF_PEAK_FIELD,
        "chosen_day",
        "free_hours",
        "metering_system",
        "custom_prices",
    }
)


def _is_feed_in_field(key: str) -> bool:
    """A solar answer: feed_in_*, a country's own (fr_feed_in_tariff_id), DE's rate."""
    return FEED_IN_FIELD in key or key == FEED_IN_RATE_ID_FIELD


def _is_feed_in_rate_choice(key: str) -> bool:
    """A solar answer that names a rate, which belongs to the old offer.

    The installation's own facts (year, peak power, kind of plant...) stay
    true whatever the offer; a chosen tariff, period or price does not.
    """
    return _is_feed_in_field(key) and (
        key == FEED_IN_RATE_ID_FIELD
        or key.endswith(("_tariff_id", "_grid_id", "_price"))
    )


def _inputs_for_offer_change(inputs: dict[str, Any]) -> dict[str, Any]:
    """Keep where the home is and its solar facts; drop the contract."""
    return {
        k: v
        for k, v in inputs.items()
        if k != "lang" and k not in CONTRACT_FIELDS and not _is_feed_in_rate_choice(k)
    }


def _inputs_for_feed_in_change(inputs: dict[str, Any]) -> dict[str, Any]:
    """Keep the whole contract; drop every solar answer."""
    return {
        k: v for k, v in inputs.items() if k != "lang" and not _is_feed_in_field(k)
    }


def _get_ha_language(hass: HomeAssistant) -> str:
    """Get the 2-letter language code from HA config."""
    lang = hass.config.language
    if lang and len(lang) >= 2:
        return lang[:2].lower()
    return "en"


def _collect_off_peak_ranges(
    user_input: dict[str, Any],
) -> list[dict[str, str]] | None:
    """Collect time-range pairs from form fields and format for the API.

    Pops off_peak_start_N / off_peak_end_N keys from user_input and returns
    a list of {"start": "HH:MM", "end": "HH:MM"} dicts, or None if no
    complete pair was found.
    """
    ranges: list[dict[str, str]] = []
    for i in range(1, MAX_OFF_PEAK_SLOTS + 1):
        start = user_input.pop(f"off_peak_start_{i}", None)
        end = user_input.pop(f"off_peak_end_{i}", None)
        if start and end:
            # TimeSelector returns "HH:MM:SS" — trim to "HH:MM"
            ranges.append({"start": start[:5], "end": end[:5]})
    return ranges if ranges else None


def _clean_question_label(question: dict[str, Any]) -> str | None:
    """Normalize an API label for display in HA."""
    raw_label = question.get("label")
    if not raw_label:
        return None

    cleaned_label = (
        raw_label.replace("<br>", "\n")
        .replace("<br/>", "\n")
        .replace("<br />", "\n")
    )
    api_placeholder = question.get("placeholder")
    if api_placeholder:
        # The API words its example itself, in the user's language ("e.g. 1010").
        cleaned_label += f" ({api_placeholder})"
    return cleaned_label


def _clean_question_hint(question: dict[str, Any]) -> str | None:
    """Normalize the optional explanatory hint attached to a question.

    Feed-in questions lean on hints to explain what is being asked (which
    year counts as commissioning, what the compensation basis means...), so
    the text is shown under the label in the step description.
    """
    raw_hint = question.get("hint")
    if not raw_hint:
        return None

    return (
        raw_hint.replace("<br>", "\n")
        .replace("<br/>", "\n")
        .replace("<br />", "\n")
    )


def _make_unique_schema_key(base_key: str, used_keys: set[str]) -> str:
    """Ensure a schema key is unique within the current HA form."""
    schema_key = base_key
    suffix = 2
    while schema_key in used_keys:
        schema_key = f"{base_key} ({suffix})"
        suffix += 1
    used_keys.add(schema_key)
    return schema_key


def _build_schema_from_questions(
    questions: list[dict[str, Any]],
) -> tuple[vol.Schema, dict[str, str], dict[str, str]]:
    """Build a voluptuous schema from API questions using HA selectors.

    Returns a tuple of (schema, description_placeholders, field_key_mapping).
    Placeholders contain question labels from the API so they can be shown in
    the step description. Field mappings translate dynamic form keys back to
    the original API field names before submission.
    """
    schema: dict = {}
    labels: list[str] = []
    field_key_mapping: dict[str, str] = {}
    used_schema_keys: set[str] = set()
    for question in questions:
        q_type = question.get("type", "text")
        field = question["field"]
        cleaned_label = _clean_question_label(question)
        schema_key = field

        # Collect the API label for display in the step description
        if cleaned_label:
            hint = _clean_question_hint(question)
            labels.append(f"{cleaned_label}\n{hint}" if hint else cleaned_label)

        # Fields without a translation key (including dynamic ones such as
        # "prices:5") use the API label directly as the raw field label.
        if field not in TRANSLATED_FIELDS and cleaned_label:
            schema_key = cleaned_label

        schema_key = _make_unique_schema_key(schema_key, used_schema_keys)
        if schema_key != field:
            field_key_mapping[schema_key] = field

        if q_type == "select":
            options = question.get("options", [])
            select_options: list[SelectOptionDict] = []

            if isinstance(options, dict):
                for key, opt_label in options.items():
                    select_options.append(
                        SelectOptionDict(value=str(key), label=opt_label)
                    )
            elif isinstance(options, list):
                for opt in options:
                    if isinstance(opt, dict):
                        select_options.append(
                            SelectOptionDict(
                                value=str(opt.get("value", "")),
                                label=opt.get("label", str(opt.get("value", ""))),
                            )
                        )
                    else:
                        select_options.append(
                            SelectOptionDict(value=str(opt), label=str(opt))
                        )

            if field in LIST_RENDERED_FIELDS:
                schema[vol.Required(schema_key)] = SelectSelector(
                    SelectSelectorConfig(
                        options=select_options,
                        mode=SelectSelectorMode.LIST,
                    )
                )
            else:
                schema[vol.Required(schema_key)] = SelectSelector(
                    SelectSelectorConfig(options=select_options)
                )

        elif q_type == "checkbox":
            schema[vol.Optional(schema_key, default=False)] = BooleanSelector()

        else:
            schema[vol.Required(schema_key)] = TextSelector()

    placeholders = {"question_labels": "\n".join(labels)}
    return vol.Schema(schema), placeholders, field_key_mapping


def _question_error(questions: list[dict[str, Any]]) -> str | None:
    """Return the first error the API attached to a question, if any.

    The API re-asks a question it rejected (a postcode with no distributor,
    for one) and explains why in the question's `error`.
    """
    for question in questions:
        error = question.get("error")
        if error:
            return str(error)
    return None


def _cast_select_values(
    user_input: dict[str, Any], questions: list[dict[str, Any]]
) -> dict[str, Any]:
    """Cast string values from select fields back to int for _id fields."""
    select_fields = {q["field"] for q in questions if q.get("type") == "select"}
    result: dict[str, Any] = {}
    for key, value in user_input.items():
        if key in select_fields and isinstance(value, str):
            # _id fields should be int, except off_peak_hours_id
            if key.endswith("_id") and key != "off_peak_hours_id":
                try:
                    result[key] = int(value)
                except ValueError:
                    try:
                        result[key] = float(value)
                    except ValueError:
                        result[key] = value
            else:
                result[key] = value
        else:
            result[key] = value
    return result


def _periods_schema(
    features: list[dict[str, Any]], default: list[str] | None = None
) -> vol.Schema:
    """The period choice, offered as line keys with their names as labels.

    The choice is stored as line keys, which no language or renamed line
    changes; the price slots carry the same key. Some catalogues leave a
    feature unnamed (display_name NULL, in Australia for one): its key is
    shown instead, or the form cannot render.
    """
    period_options: list[SelectOptionDict] = []
    for f in features:
        name = f.get("name") or f.get("key")
        value = f.get("key") or name
        if value and value not in {o["value"] for o in period_options}:
            period_options.append(SelectOptionDict(value=value, label=name))

    known = {o["value"] for o in period_options}
    marker = (
        vol.Required("selected_periods", default=[v for v in default if v in known])
        if default
        else vol.Required("selected_periods")
    )
    return vol.Schema(
        {
            marker: SelectSelector(
                SelectSelectorConfig(
                    options=period_options,
                    multiple=True,
                    mode=SelectSelectorMode.LIST,
                )
            )
        }
    )


def _strategy_schema(
    default: str | None = None, run_when_negative: bool | None = None
) -> vol.Schema:
    """The choice between the two dynamic strategies.

    With it, whether Planned Run also runs in every negative-price hour: a
    strategy of the 3 cheapest hours in a row would otherwise leave out the
    rest of a 6-hour stretch in which using power earns money.
    """
    marker = (
        vol.Required("strategy", default=default)
        if default
        else vol.Required("strategy")
    )
    return vol.Schema(
        {
            marker: SelectSelector(
                SelectSelectorConfig(
                    options=[
                        STRATEGY_CHEAPEST_PERCENT,
                        STRATEGY_CHEAPEST_CONSECUTIVE,
                    ],
                    translation_key="strategy",
                )
            ),
            vol.Required(
                CONF_RUN_WHEN_NEGATIVE,
                default=True if run_when_negative is None else run_when_negative,
            ): BooleanSelector(),
        }
    )


def _strategy_value_error(strategy: str, value: int) -> str | None:
    """The error key for a value out of range for the strategy, if any."""
    if strategy == STRATEGY_CHEAPEST_PERCENT:
        return None if 1 <= value <= 100 else "invalid_percent"
    return None if 1 <= value <= 24 else "invalid_hours"


async def _async_strategy_value_form(
    hass: HomeAssistant, strategy: str, default: int | None = None
) -> tuple[vol.Schema, dict[str, str]]:
    """The value field for the strategy, and the text that explains it."""
    if strategy == STRATEGY_CHEAPEST_PERCENT:
        max_val = 100
        default_val = 30
    else:
        max_val = 24
        default_val = 6
    # Both strategies share one step, so its text comes in as a placeholder.
    translations = await async_get_translations(
        hass, hass.config.language, "selector", {DOMAIN}
    )
    value_description = translations.get(
        f"component.{DOMAIN}.selector.strategy_value.options.{strategy}", ""
    )

    if default is not None and 1 <= default <= max_val:
        default_val = default

    schema = vol.Schema(
        {
            vol.Required("strategy_value", default=default_val): NumberSelector(
                NumberSelectorConfig(
                    min=1,
                    max=max_val,
                    step=1,
                    mode=NumberSelectorMode.BOX,
                )
            )
        }
    )
    return schema, {"value_description": value_description}


class SelectraConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Selectra."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the config flow."""
        self._token: str = ""
        self._qualification_inputs: dict[str, Any] = {}
        self._questions: list[dict[str, Any]] = []
        self._mode: str = ""
        self._consumption_features: list[dict[str, Any]] = []
        self._details: dict[str, Any] = {}
        self._strategy: str = ""
        self._pending_qualification_input: dict[str, Any] = {}
        self._field_key_mapping: dict[str, str] = {}
        self._feed_in_answer: str | None = None
        self._is_reconfigure: bool = False

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> SelectraOptionsFlow:
        """The Configure screen: what Planned Run follows, no API call."""
        return SelectraOptionsFlow()

    def _get_client(self) -> SelectraApiClient:
        """Create an API client."""
        session = async_get_clientsession(self.hass)
        return SelectraApiClient(self._token, session)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle step 1: API token entry."""
        errors: dict[str, str] = {}

        if user_input is not None:
            self._token = user_input[CONF_TOKEN]
            client = self._get_client()
            lang = _get_ha_language(self.hass)
            try:
                result = await client.qualify({}, lang=lang)
            except SelectraAuthError:
                errors["base"] = "invalid_auth"
            except SelectraRateLimitError:
                errors["base"] = "rate_limited"
            except SelectraApiError:
                errors["base"] = "cannot_connect"
            else:
                self._qualification_inputs = result.get("inputs", {})
                self._questions = result.get("questions", [])

                if result.get("done"):
                    return await self._async_step_detect_mode()

                return await self.async_step_qualification()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required(CONF_TOKEN): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))}
            ),
            errors=errors,
            description_placeholders={
                "register_url": "https://api.selectra.com/ha/register",
                "support_email": "support.home-assistant@selectra.info",
            },
        )

    async def async_step_qualification(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle dynamic qualification steps."""
        errors: dict[str, str] = {}

        if user_input is not None:
            if self._field_key_mapping:
                user_input = {
                    self._field_key_mapping.get(key, key): value
                    for key, value in user_input.items()
                }

            if FEED_IN_FIELD in user_input:
                self._feed_in_answer = user_input[FEED_IN_FIELD]

            previous_inputs = dict(self._qualification_inputs)

            # Handle off-peak hours customization choice
            if user_input.get(CUSTOM_OFF_PEAK_FIELD) == "yes":
                user_input.pop(CUSTOM_OFF_PEAK_FIELD)
                self._pending_qualification_input = dict(user_input)
                return await self.async_step_custom_off_peak()

            try:
                casted = _cast_select_values(user_input, self._questions)
                self._qualification_inputs.update(casted)

                client = self._get_client()
                lang = _get_ha_language(self.hass)
                result = await client.qualify(self._qualification_inputs, lang=lang)

                if not isinstance(result, dict):
                    self._qualification_inputs = previous_inputs
                    _LOGGER.warning("Unexpected API response: %s", result)
                    errors["base"] = "qualification_error"
                elif result.get("message"):
                    self._qualification_inputs = previous_inputs
                    _LOGGER.warning("Qualification API message: %s", result["message"])
                    errors["base"] = "qualification_error"
                elif result.get("done"):
                    self._apply_inputs(
                        result.get("inputs", self._qualification_inputs)
                    )
                    return await self._async_step_detect_mode()
                else:
                    answered = set(user_input)
                    self._apply_inputs(result.get("inputs", {}))
                    self._questions = result.get("questions", [])
                    asked = {q.get("field") for q in self._questions}

                    # The API re-asks what it rejected: say so, rather than
                    # redrawing the same form as if nothing happened.
                    question_error = _question_error(self._questions)
                    if question_error:
                        errors["base"] = "question_error"
                    elif asked and asked <= answered:
                        errors["base"] = "invalid_answer"

            except SelectraRateLimitError:
                self._qualification_inputs = previous_inputs
                errors["base"] = "rate_limited"
            except SelectraApiError as err:
                self._qualification_inputs = previous_inputs
                _LOGGER.warning("Qualification API error: %s", err)
                errors["base"] = "qualification_error"

        if not self._questions:
            return self.async_abort(reason="no_questions")

        schema, placeholders, self._field_key_mapping = _build_schema_from_questions(
            self._questions
        )
        if errors.get("base") == "question_error":
            placeholders["question_error"] = _question_error(self._questions) or ""

        return self.async_show_form(
            step_id="qualification",
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )

    def _apply_inputs(self, new_inputs: dict[str, Any]) -> None:
        """Adopt the inputs returned by the API, keeping the feed-in answer.

        Each qualification response replaces the inputs wholesale. Most
        country sub-flows echo the feed-in opt-in back, but Germany resolves
        it to an `eeg_rate_id` and drops the flag, so re-stamp the answer:
        /planning/prices only decorates the series with injection rates when
        it sees the opt-in.
        """
        self._qualification_inputs = new_inputs
        if self._feed_in_answer is not None:
            self._qualification_inputs.setdefault(
                FEED_IN_FIELD, self._feed_in_answer
            )

    async def async_step_custom_off_peak(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle custom off-peak hours entry with time range selectors."""
        errors: dict[str, str] = {}

        if user_input is not None:
            # Validate: if start is set, end must be too
            for i in range(1, MAX_OFF_PEAK_SLOTS + 1):
                start = user_input.get(f"off_peak_start_{i}")
                end = user_input.get(f"off_peak_end_{i}")
                if bool(start) != bool(end):
                    errors["base"] = "incomplete_off_peak_range"
                    break

            if not errors:
                off_peak_ranges = _collect_off_peak_ranges(user_input)
                # Merge with pending qualification input and resume
                merged = dict(self._pending_qualification_input)
                merged["off_peak_hours"] = off_peak_ranges or []
                return await self.async_step_qualification(merged)

        schema: dict = {}
        for i in range(1, MAX_OFF_PEAK_SLOTS + 1):
            start_key = f"off_peak_start_{i}"
            end_key = f"off_peak_end_{i}"
            if i == 1:
                schema[vol.Required(start_key)] = TimeSelector(
                    TimeSelectorConfig()
                )
                schema[vol.Required(end_key)] = TimeSelector(
                    TimeSelectorConfig()
                )
            else:
                schema[vol.Optional(start_key)] = TimeSelector(
                    TimeSelectorConfig()
                )
                schema[vol.Optional(end_key)] = TimeSelector(
                    TimeSelectorConfig()
                )

        return self.async_show_form(
            step_id="custom_off_peak",
            data_schema=vol.Schema(schema),
            errors=errors,
        )

    async def _async_step_detect_mode(self) -> ConfigFlowResult:
        """Detect mode from the category field in the details response."""
        client = self._get_client()

        try:
            self._details = await client.get_details(self._qualification_inputs)
        except SelectraRateLimitError:
            return self.async_abort(reason="rate_limited")
        except SelectraApiError as err:
            _LOGGER.error("Details API error: %s", err)
            return self.async_abort(reason="api_error")

        category = self._details.get("category")

        if category == CATEGORY_FLAT_RATE:
            self._mode = MODE_FLAT
            return await self._create_entry()
        elif category == CATEGORY_DYNAMIC:
            self._mode = MODE_DYNAMIC
            return await self.async_step_strategy()
        else:
            # time_of_use, demand_response, or unknown — classic mode with period selection
            self._mode = MODE_CLASSIC
            features = self._details.get("features", [])
            self._consumption_features = [
                f for f in features if f.get("type") == "consumption"
            ]
            return await self.async_step_select_periods()

    async def async_step_select_periods(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Classic mode: let user select which consumption periods to use."""
        if user_input is not None:
            selected = user_input.get("selected_periods", [])
            return await self._create_entry(selected_periods=selected)

        return self.async_show_form(
            step_id="select_periods",
            data_schema=_periods_schema(
                self._consumption_features,
                self._reconfigure_setting(CONF_SELECTED_PERIODS),
            ),
        )

    async def async_step_strategy(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Dynamic mode step A: choose strategy."""
        if user_input is not None:
            self._strategy = user_input["strategy"]
            self._run_when_negative = user_input.get(CONF_RUN_WHEN_NEGATIVE, True)
            return await self.async_step_strategy_value()

        return self.async_show_form(
            step_id="strategy",
            data_schema=_strategy_schema(
                self._reconfigure_setting(CONF_STRATEGY),
                self._reconfigure_setting(CONF_RUN_WHEN_NEGATIVE),
            ),
        )

    async def async_step_strategy_value(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Dynamic mode step B: enter strategy parameter value."""
        errors: dict[str, str] = {}

        if user_input is not None:
            value = user_input.get("strategy_value", 0)
            if isinstance(value, float):
                value = int(value)
            error = _strategy_value_error(self._strategy, value)
            if error is None:
                return await self._create_entry(strategy_value=value)
            errors["base"] = error

        default = (
            self._reconfigure_setting(CONF_STRATEGY_VALUE)
            if self._strategy == self._reconfigure_setting(CONF_STRATEGY)
            else None
        )
        schema, placeholders = await _async_strategy_value_form(
            self.hass, self._strategy, default
        )
        return self.async_show_form(
            step_id="strategy_value",
            data_schema=schema,
            description_placeholders=placeholders,
            errors=errors,
        )

    async def _create_entry(
        self,
        selected_periods: list[str] | None = None,
        strategy_value: int | None = None,
    ) -> ConfigFlowResult:
        """Create the config entry with all collected data."""
        data: dict[str, Any] = {
            CONF_TOKEN: self._token,
            CONF_QUALIFICATION_INPUTS: self._qualification_inputs,
            CONF_MODE: self._mode,
            CONF_CATEGORY: self._details.get("category"),
        }

        if self._mode == MODE_CLASSIC:
            data[CONF_SELECTED_PERIODS] = selected_periods or []
        elif self._mode == MODE_DYNAMIC:
            data[CONF_STRATEGY] = self._strategy
            data[CONF_STRATEGY_VALUE] = strategy_value or 0
            data[CONF_RUN_WHEN_NEGATIVE] = getattr(self, "_run_when_negative", True)
        # MODE_FLAT: no additional config needed

        # Build title from offer details
        lang = _get_ha_language(self.hass)
        offer = self._details.get("offer", {})
        provider = resolve_localized_name(offer.get("provider_name", "Selectra"), lang)
        offer_name = resolve_localized_name(offer.get("name", ""), lang)
        title = f"{provider} - {offer_name}" if offer_name else provider

        unique_id = contract_unique_id(self._qualification_inputs)

        if self._is_reconfigure:
            entry = self._get_reconfigure_entry()
            holder = self.hass.config_entries.async_entry_for_domain_unique_id(
                DOMAIN, unique_id
            )
            if holder is not None and holder.entry_id != entry.entry_id:
                # Someone who already has this contract twice can still change
                # its other answers; switching to one set up elsewhere cannot.
                if unique_id != contract_unique_id(entry.data[CONF_QUALIFICATION_INPUTS]):
                    return self.async_abort(reason="already_configured")
                unique_id = entry.unique_id
            # A new setup brings its own periods or strategy: whatever the
            # Configure screen saved for the old contract must not override it.
            return self.async_update_reload_and_abort(
                entry,
                unique_id=unique_id,
                title=title,
                data=data,
                options={},
            )

        await self.async_set_unique_id(unique_id)
        self._abort_if_unique_id_configured()

        return self.async_create_entry(title=title, data=data)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask what changed, so only those questions are asked again.

        Every screen of questions is an API call against the user's monthly
        allowance: a new offer at the same address skips the address, new
        solar answers skip the whole contract.
        """
        self._is_reconfigure = True
        self._token = self._get_reconfigure_entry().data[CONF_TOKEN]
        return self.async_show_menu(
            step_id="reconfigure",
            menu_options=["change_offer", "change_feed_in", "start_over"],
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """The API token stopped working: ask for a new one, keep the rest."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Check the new token, then hand it to every contract that used the old one."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            self._token = user_input[CONF_TOKEN]
            try:
                await self._get_client().qualify({}, lang=_get_ha_language(self.hass))
            except SelectraAuthError:
                errors["base"] = "invalid_auth"
            except SelectraRateLimitError:
                errors["base"] = "rate_limited"
            except SelectraApiError:
                errors["base"] = "cannot_connect"
            else:
                self._share_new_token(entry, self._token)
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_TOKEN: self._token}
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {vol.Required(CONF_TOKEN): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))}
            ),
            errors=errors,
            description_placeholders={
                "title": entry.title,
                "register_url": "https://api.selectra.com/ha/register",
                "support_email": "support.home-assistant@selectra.info",
            },
        )

    def _share_new_token(self, entry: ConfigEntry, token: str) -> None:
        """One token usually serves every contract: renew them all at once.

        Their own re-authenticate requests are closed, so the user is not
        asked again for each contract.
        """
        old_token = entry.data[CONF_TOKEN]
        renewed: set[str] = set()
        for other in self.hass.config_entries.async_entries(DOMAIN):
            if other.entry_id == entry.entry_id or other.data.get(CONF_TOKEN) != old_token:
                continue
            self.hass.config_entries.async_update_entry(
                other, data={**other.data, CONF_TOKEN: token}
            )
            self.hass.config_entries.async_schedule_reload(other.entry_id)
            renewed.add(other.entry_id)

        for flow in self.hass.config_entries.flow.async_progress_by_handler(
            DOMAIN, match_context={"source": SOURCE_REAUTH}
        ):
            if flow["context"].get("entry_id") in renewed:
                self.hass.config_entries.flow.async_abort(flow["flow_id"])

    async def async_step_change_offer(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """New offer, same home: keep the address and the solar facts."""
        stored = self._get_reconfigure_entry().data.get(CONF_QUALIFICATION_INPUTS, {})
        if stored.get(FEED_IN_FIELD) is not None:
            self._feed_in_answer = stored[FEED_IN_FIELD]
        return await self._async_restart_qualification(_inputs_for_offer_change(stored))

    async def async_step_change_feed_in(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Same contract, new solar answers: only the feed-in questions."""
        stored = self._get_reconfigure_entry().data.get(CONF_QUALIFICATION_INPUTS, {})
        return await self._async_restart_qualification(
            _inputs_for_feed_in_change(stored), expect_feed_in=True
        )

    async def async_step_start_over(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Everything again, from the country."""
        return await self._async_restart_qualification({})

    async def _async_restart_qualification(
        self, inputs: dict[str, Any], expect_feed_in: bool = False
    ) -> ConfigFlowResult:
        """Send the answers kept and carry on from the first question left."""
        client = self._get_client()
        lang = _get_ha_language(self.hass)
        try:
            result = await client.qualify(inputs, lang=lang)
        except SelectraRateLimitError:
            return self.async_abort(reason="rate_limited")
        except SelectraApiError:
            return self.async_abort(reason="cannot_connect")

        self._qualification_inputs = result.get("inputs", {})
        self._questions = result.get("questions", [])

        # The API asks the solar question only where the country and the
        # token's plan have feed-in tariffs; without it there is nothing to
        # change, and the contract stays as it was.
        if expect_feed_in and not any(
            q.get("field") == FEED_IN_FIELD for q in self._questions
        ):
            return self.async_abort(reason="feed_in_not_available")

        if result.get("done"):
            return await self._async_step_detect_mode()

        return await self.async_step_qualification()

    def _reconfigure_setting(self, key: str) -> Any:
        """On a reconfigure, the entry's current choice, to start the form from."""
        if not self._is_reconfigure:
            return None
        entry = self._get_reconfigure_entry()
        return entry.options.get(key, entry.data.get(key))


class SelectraOptionsFlow(OptionsFlowWithReload):
    """The Configure screen: change what Planned Run follows.

    Time-of-use offers pick their active periods again, dynamic offers their
    strategy. Both come from what the integration already holds (the offer's
    lines are in the cached /details), so nothing here calls the API or
    re-runs the qualification. Saving reloads the entry.
    """

    def __init__(self) -> None:
        """Initialize the options flow."""
        self._strategy: str = ""

    def _setting(self, key: str, default: Any = None) -> Any:
        """The current value: from this screen if saved, else from setup."""
        entry = self.config_entry
        return entry.options.get(key, entry.data.get(key, default))

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Send each kind of offer to the screen it can change."""
        mode = self.config_entry.data.get(CONF_MODE, MODE_CLASSIC)
        if mode == MODE_FLAT:
            return self.async_abort(reason="nothing_to_configure")
        if mode == MODE_DYNAMIC:
            return await self.async_step_strategy()
        return await self.async_step_select_periods()

    async def async_step_select_periods(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Time-of-use: the periods during which Planned Run is on."""
        if user_input is not None:
            return self.async_create_entry(
                data={
                    **self.config_entry.options,
                    CONF_SELECTED_PERIODS: user_input.get("selected_periods", []),
                }
            )

        coordinator = self.hass.data.get(DOMAIN, {}).get(self.config_entry.entry_id)
        if coordinator is None:
            return self.async_abort(reason="not_loaded")
        features = [
            f
            for f in coordinator.details.get("features", [])
            if f.get("type") == "consumption"
        ]
        if not features:
            return self.async_abort(reason="not_loaded")

        return self.async_show_form(
            step_id="select_periods",
            data_schema=_periods_schema(
                features, self._setting(CONF_SELECTED_PERIODS, [])
            ),
        )

    async def async_step_strategy(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Dynamic: which strategy picks the cheap hours."""
        if user_input is not None:
            self._strategy = user_input["strategy"]
            self._run_when_negative = user_input.get(CONF_RUN_WHEN_NEGATIVE, True)
            return await self.async_step_strategy_value()

        return self.async_show_form(
            step_id="strategy",
            data_schema=_strategy_schema(
                self._setting(CONF_STRATEGY, STRATEGY_CHEAPEST_PERCENT),
                self._setting(CONF_RUN_WHEN_NEGATIVE, True),
            ),
        )

    async def async_step_strategy_value(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Dynamic: how many hours, or which share of the day."""
        errors: dict[str, str] = {}

        if user_input is not None:
            value = user_input.get("strategy_value", 0)
            if isinstance(value, float):
                value = int(value)
            error = _strategy_value_error(self._strategy, value)
            if error is None:
                return self.async_create_entry(
                    data={
                        **self.config_entry.options,
                        CONF_STRATEGY: self._strategy,
                        CONF_STRATEGY_VALUE: value,
                        CONF_RUN_WHEN_NEGATIVE: self._run_when_negative,
                    }
                )
            errors["base"] = error

        # The saved value only makes sense for the strategy it was saved for.
        default = (
            self._setting(CONF_STRATEGY_VALUE)
            if self._strategy == self._setting(CONF_STRATEGY)
            else None
        )
        schema, placeholders = await _async_strategy_value_form(
            self.hass, self._strategy, default
        )
        return self.async_show_form(
            step_id="strategy_value",
            data_schema=schema,
            description_placeholders=placeholders,
            errors=errors,
        )
