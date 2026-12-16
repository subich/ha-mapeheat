"""OAuth config flow for Mapeheat."""

from collections.abc import Mapping
import logging
from typing import Any, override

from chemelex_nuheat import (
    NuHeatApiError,
    NuHeatAuthError,
    NuHeatPermissionError,
    NuHeatRateLimitError,
    NuHeatClient,
    NuHeatDataError,
)
from probatio import Optional, Schema

from homeassistant.config_entries import (
    SOURCE_REAUTH,
    ConfigEntry,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.const import CONF_ACCESS_TOKEN, CONF_TOKEN
from homeassistant.helpers import config_entry_oauth2_flow
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.config_entry_oauth2_flow import (
    ImplementationUnavailableError,
)

from .account_identity import (
    InvalidAccountSubjectError,
    account_subject_from_entry_data,
)
from .application_credentials import CommunityOAuth2Implementation
from .const import API_BASE_URL, CONF_PUSH_UPDATES, DOMAIN, OAUTH_SCOPES
from .oauth_setup import async_ensure_community_credentials

_LOGGER = logging.getLogger(__name__)


class MapeheatConfigFlow(
    config_entry_oauth2_flow.AbstractOAuth2FlowHandler, domain=DOMAIN
):
    """Handle Mapeheat OAuth2 setup and reauthentication."""

    DOMAIN = DOMAIN
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Offer optional push without modifying account credentials."""
        return MapeheatOptionsFlow()

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Start with any HA-registered local or cloud OAuth provider."""
        if user_input is None:
            community_provider = await async_ensure_community_credentials(self.hass)
            try:
                implementations = (
                    await config_entry_oauth2_flow.async_get_implementations(
                        self.hass, DOMAIN
                    )
                )
            except ImplementationUnavailableError:
                return self.async_abort(reason="oauth_implementation_unavailable")
            if not implementations:
                return self.async_abort(reason="missing_oauth_credentials")
            # Reauth keeps the entry's provider. With multiple providers, a
            # fresh flow lets the user choose their own registration.
            provider = None
            if self.source == SOURCE_REAUTH:
                provider = self._get_reauth_entry().data.get("auth_implementation")
            elif len(implementations) == 1:
                provider = community_provider
            if provider in implementations:
                user_input = {"implementation": provider}
        return await super().async_step_user(user_input)

    @override
    async def async_step_auth(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Require the supported My return path before community authorization."""
        if (
            user_input is None
            and isinstance(self.flow_impl, CommunityOAuth2Implementation)
            and "my" not in self.hass.config.components
        ):
            return self.async_abort(reason="my_required")
        return await super().async_step_auth(user_input)

    @property
    @override
    def logger(self) -> logging.Logger:
        return _LOGGER

    @property
    @override
    def extra_authorize_data(self) -> dict[str, str]:
        return {"scope": " ".join(OAUTH_SCOPES)}

    @override
    async def async_oauth_create_entry(self, data: dict[str, Any]) -> ConfigFlowResult:
        token = data[CONF_TOKEN]

        try:
            unique_id = account_subject_from_entry_data(data)
        except InvalidAccountSubjectError:
            return self.async_abort(reason="invalid_account_identity")

        async def async_access_token(force_refresh: bool) -> str:
            return token[CONF_ACCESS_TOKEN]

        api = NuHeatClient(
            async_get_clientsession(self.hass),
            async_access_token,
            base_url=API_BASE_URL,
        )
        try:
            account = await api.get_account()
            # Prove the token can read thermostats before storing the entry.
            await api.list_thermostats()
        except NuHeatAuthError:
            return self.async_abort(reason="invalid_auth")
        except NuHeatPermissionError:
            return self.async_abort(reason="permission_denied")
        except NuHeatRateLimitError:
            return self.async_abort(reason="rate_limited")
        except NuHeatApiError, NuHeatDataError:
            return self.async_abort(reason="cannot_connect")

        account_title = account.username or "Mapeheat"
        await self.async_set_unique_id(unique_id)

        if self.source == SOURCE_REAUTH:
            self._abort_if_unique_id_mismatch(reason="reauth_account_mismatch")
            return self.async_update_reload_and_abort(
                self._get_reauth_entry(), title=account_title, data=data
            )

        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=account_title, data=data)

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Start reauthentication."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask the user to relink the existing account."""
        entry = self._get_reauth_entry()
        if user_input is None:
            return self.async_show_form(
                step_id="reauth_confirm",
                data_schema=Schema({}),
                description_placeholders={"account": entry.title},
            )
        return await self.async_step_user()


class MapeheatOptionsFlow(OptionsFlow):
    """Configure only the optional account listener."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(
                title="", data={**self.config_entry.options, **user_input}
            )
        return self.async_show_form(
            step_id="init",
            data_schema=Schema(
                {
                    Optional(
                        CONF_PUSH_UPDATES,
                        default=self.config_entry.options.get(CONF_PUSH_UPDATES, False),
                    ): bool
                }
            ),
        )
