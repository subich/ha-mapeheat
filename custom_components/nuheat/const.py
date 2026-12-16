"""Constants for the NuHeat integration."""

from datetime import timedelta

DOMAIN = "nuheat"
CONF_PUSH_UPDATES = "enable_push_updates"
CONF_SERIAL_NUMBER = "serial_number"
# MapeHeat fork: Mapei accounts live on their own Chemelex identity server and
# API host. The API docs at api.mymapeheat.com name identity.mymapeheat.com.
AUTHORIZE_URL = "https://identity.mymapeheat.com/connect/authorize"
TOKEN_URL = "https://identity.mymapeheat.com/connect/token"
API_BASE_URL = "https://api.mymapeheat.com"
OAUTH_SCOPES = ("openid", "openapi", "offline_access")

SCAN_INTERVAL = timedelta(minutes=5)
SETPOINT_RECONCILE_DELAY = 2
SETPOINT_RECONCILE_RETRY = 8
SETPOINT_RECONCILE_TIMEOUT = 30

MIN_TEMP_C = 5.0
MAX_TEMP_C = 35.0

PRESET_RUN = "run_schedule"
PRESET_TEMPORARY_HOLD = "temporary_hold"
PRESET_PERMANENT_HOLD = "permanent_hold"
PRESET_MODES = [
    PRESET_RUN,
    PRESET_TEMPORARY_HOLD,
    PRESET_PERMANENT_HOLD,
]
