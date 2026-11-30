"""Where Jukebox signs in to Spotify (config_flow.py), for Home Assistant's own store
of application credentials: a Spotify developer app's client ID and secret."""

from homeassistant.components.application_credentials import AuthorizationServer
from homeassistant.core import HomeAssistant


async def async_get_authorization_server(hass: HomeAssistant) -> AuthorizationServer:
    return AuthorizationServer(
        authorize_url="https://accounts.spotify.com/authorize",
        token_url="https://accounts.spotify.com/api/token",
    )


async def async_get_description_placeholders(hass: HomeAssistant) -> dict[str, str]:
    """The dialog's addresses: hassfest refuses one written in a translation."""
    return {"redirect_url": "https://my.home-assistant.io/redirect/oauth"}
