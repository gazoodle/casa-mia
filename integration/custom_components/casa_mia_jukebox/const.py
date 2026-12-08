"""Jukebox's names, shared by its files."""

DOMAIN = "casa_mia_jukebox"
TITLE = "Jukebox"
ANNOUNCE = "announce"
PLAY = "play"
CONTROL = "control"
FAVOURITES = "favourites"
SEARCH = "search"
OPEN = "open"
QUEUE = "queue"
# Fired after each announcement, with what was asked and each room's result.
EVENT = "casa_mia_jukebox_announced"
# The Casa Mia app's, when a start changed any component's files (its components.py).
INSTALLED_EVENT = "casa_mia_components_installed"

CONF_PLAYERS = "players"
CONF_TTS = "tts"
# The engine's language and voice for announcements. Without them the engine uses its own
# default, which Assist shares (a Piper app's, a Home Assistant Cloud account's).
CONF_LANGUAGE = "language"
CONF_VOICE = "voice"
CONF_CHIME = "chime"
CONF_QUIET = "quiet"
CONF_SIDEBAR = "sidebar"
# Logins (Home Assistant user ids): who may run a party, and the screens they may open up
# during one (may.py).
CONF_HOSTS = "hosts"
CONF_SCREENS = "screens"

# Where www/ is served, and the chime that comes with Jukebox (tools/jukebox_chime.py).
URL = f"/{DOMAIN}"
CHIME = f"{URL}/chime.wav"
# A room's announcement volume until its number is set.
DEFAULT_VOLUME = 25
