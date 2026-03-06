import json
import os
import sqlite3
import time
import hashlib
import uuid
import re

from flask import Flask, jsonify, request, send_file
from werkzeug.utils import secure_filename
import paho.mqtt.client as mqtt
from preset_data_ac_fullstate import AC_FULLSTATE_PRESETS

try:
    from preset_data_tv_auto import load_tv_protocol_map
except Exception:
    load_tv_protocol_map = None

DB_PATH = os.getenv("DB_PATH", "smartir.db")
OFFLINE_SECS = int(os.getenv("OFFLINE_SECS", "30"))
# MQTT config should come from environment variables.
MQTT_HOST = os.getenv("MQTT_HOST", "")
MQTT_PORT = int(os.getenv("MQTT_PORT", "8883"))
MQTT_USER = os.getenv("MQTT_USER", "")
MQTT_PASS = os.getenv("MQTT_PASS", "")
MQTT_TLS_INSECURE = os.getenv("MQTT_TLS_INSECURE", "1") == "1"
AUTO_INIT_DB = os.getenv("AUTO_INIT_DB", "1") == "1"
AUTO_START_MQTT = os.getenv("AUTO_START_MQTT", "1") == "1"
AUTO_BOOTSTRAP = os.getenv("AUTO_BOOTSTRAP", "1") == "1" 

# OTA Config
FIRMWARE_FOLDER = os.path.join(os.path.dirname(__file__), "firmware_files")
os.makedirs(FIRMWARE_FOLDER, exist_ok=True)

app = Flask(__name__)
AC_FULLSTATE_BY_MODEL = {
    p.get("model"): p
    for p in AC_FULLSTATE_PRESETS
    if isinstance(p, dict) and p.get("model")
}
AUTO_MAP_COMMAND_KEY = "__auto_protocol__"
AUTO_MAP_DEVICE_PREFIX = "__auto_map__:"
AUTO_MAP_TYPE_AC = "ac"
AUTO_MAP_TYPE_TV = "tv"
AUTO_MAP_STATUS_WAITING = "waiting"
AUTO_MAP_STATUS_MATCHED = "matched"
AUTO_MAP_STATUS_NOT_FOUND = "not_found"
AUTO_MAP_STATUS_ERROR = "error"
AUTO_MAP_STATUS_CANCELLED = "cancelled"
POWER_ON_COMMAND_CANDIDATES = ("power_on", "turn_on", "on")
POWER_OFF_COMMAND_CANDIDATES = ("power_off", "turn_off", "off")


def get_fullstate_meta_for_model(model):
    if not model:
        return None
    preset = AC_FULLSTATE_BY_MODEL.get(model)
    if not preset:
        return None
    mode_values = preset.get("mode_values") or preset.get("modes") or {}
    fan_values = preset.get("fan_values") or preset.get("fans") or {}
    return {
        "features": preset.get("features") or {},
        "swing_v_positions": preset.get("swing_v_positions") or {},
        "swing_h_positions": preset.get("swing_h_positions") or {},
        "special_commands": preset.get("special_commands") or {},
        "mode_values": mode_values,
        "fan_values": fan_values,
        "modes": mode_values,
        "fans": fan_values,
        "temp_range": preset.get("temp_range") or {},
    }


_FEATURE_ALIASES = {
    "quiet": ("quiet", "silent"),
    "turbo": ("turbo",),
    "powerful": ("powerful",),
    "econo": ("econo", "eco"),
    "light": ("light",),
    "filter": ("filter",),
    "health": ("health",),
    "clean": ("clean", "self_clean"),
    "sleep": ("sleep",),
}

_DIRECT_BOOL_FIELD_MAP = {
    "quiet": "quiet",
    "silent": "quiet",
    "turbo": "turbo",
    "powerful": "powerful",
    "econo": "econo",
    "eco": "econo",
    "light": "light",
    "filter": "filter",
    "health": "health",
    "clean": "clean",
    "sleep": "sleep",
}

_DIRECT_TEXT_FIELDS = ("swing_v", "swing_h")
_DIRECT_INT_FIELDS = (
    "mode_value",
    "fan_value",
    "button_code",
    "cmd_code",
    "display_temp",
    "fan_special",
    "humidity",
    "power_special",
    "special",
)
_SEND_EXTRA_BOOL_FIELDS = ("power", *tuple(_FEATURE_ALIASES.keys()))
_SEND_EXTRA_INT_FIELDS = _DIRECT_INT_FIELDS
_SEND_EXTRA_ALL_FIELDS = (
    "swing_v",
    "swing_h",
    *_SEND_EXTRA_INT_FIELDS,
    *_SEND_EXTRA_BOOL_FIELDS,
    "sleep_minutes",
)
_SWING_V_HINTS = ("swing_v", "swingv", "vertical", "vert")
_SWING_H_HINTS = ("swing_h", "swingh", "horizontal", "horiz")


def _normalize_token(value):
    text = "" if value is None else str(value).strip().lower()
    if not text:
        return ""
    return "_".join(re.findall(r"[a-z0-9]+", text))


def _key_contains_token(key_norm, token_norm):
    if not key_norm or not token_norm:
        return False
    return (
        key_norm == token_norm
        or key_norm.startswith(f"{token_norm}_")
        or key_norm.endswith(f"_{token_norm}")
        or f"_{token_norm}_" in key_norm
    )


def _to_optional_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"1", "true", "on", "yes", "y", "enabled"}:
            return True
        if normalized in {"0", "false", "off", "no", "n", "disabled"}:
            return False
    return None


def _to_optional_int(value):
    if value is None:
        return None
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            return int(text, 0)
        except ValueError:
            try:
                return int(float(text))
            except ValueError:
                return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _normalize_protocol(value):
    token = _normalize_token(value)
    return token.upper() if token else ""


def _protocol_family(protocol):
    token = _normalize_protocol(protocol)
    if not token:
        return ""
    first = token.split("_", 1)[0]
    match = re.match(r"[A-Z]+", first)
    if match:
        return match.group(0)
    return first


def _normalize_auto_map_type(value):
    token = _normalize_token(value)
    if token in {AUTO_MAP_TYPE_AC, AUTO_MAP_TYPE_TV}:
        return token
    return AUTO_MAP_TYPE_AC


def _load_tv_auto_protocol_payload():
    if not callable(load_tv_protocol_map):
        return {}
    try:
        payload = load_tv_protocol_map()
    except Exception:
        return {}
    return payload if isinstance(payload, dict) else {}


def _build_tv_auto_protocol_indexes(payload):
    brand_to_protocols = {}
    protocol_to_brands = {}
    nbits_hints = {}
    if not isinstance(payload, dict):
        return brand_to_protocols, protocol_to_brands, nbits_hints

    raw_hints = payload.get("nbits_hints") or {}
    if isinstance(raw_hints, dict):
        for key, value in raw_hints.items():
            protocol = _normalize_protocol(key)
            bits = _to_optional_int(value)
            if protocol and bits is not None:
                nbits_hints[protocol] = bits

    brands = payload.get("brands") or []
    if not isinstance(brands, list):
        return brand_to_protocols, protocol_to_brands, nbits_hints

    for item in brands:
        if not isinstance(item, dict):
            continue
        brand = str(item.get("brand") or "").strip().lower()
        if not brand:
            continue
        raw_protocols = item.get("protocols") or []
        if not isinstance(raw_protocols, list):
            raw_protocols = []
        protocols = []
        for raw in raw_protocols:
            protocol = _normalize_protocol(raw)
            if not protocol or protocol in protocols:
                continue
            protocols.append(protocol)
            protocol_to_brands.setdefault(protocol, set()).add(brand)
            family = _protocol_family(protocol)
            if family and family != protocol:
                protocol_to_brands.setdefault(family, set()).add(brand)
        if protocols:
            brand_to_protocols[brand] = protocols

    return brand_to_protocols, protocol_to_brands, nbits_hints


TV_AUTO_PROTOCOL_PAYLOAD = _load_tv_auto_protocol_payload()
TV_AUTO_BRAND_PROTOCOLS, TV_AUTO_PROTOCOL_BRANDS, TV_AUTO_NBITS_HINTS = (
    _build_tv_auto_protocol_indexes(TV_AUTO_PROTOCOL_PAYLOAD)
)


def _build_fullstate_protocol_catalog():
    catalog = []
    for preset in AC_FULLSTATE_PRESETS:
        if not isinstance(preset, dict):
            continue
        model = str(preset.get("model") or "").strip()
        protocol = _normalize_protocol(preset.get("protocol"))
        if not model or not protocol:
            continue
        family = _protocol_family(protocol)
        aliases = {protocol}
        if family:
            aliases.add(family)
        nbits = _to_optional_int(preset.get("nbits"))
        catalog.append(
            {
                "model": model,
                "protocol": protocol,
                "family": family,
                "nbits": nbits,
                "aliases": aliases,
            }
        )
    return catalog


FULLSTATE_PROTOCOL_CATALOG = _build_fullstate_protocol_catalog()


def _score_fullstate_candidate(detected_protocol, detected_bits, item):
    candidate_protocol = item["protocol"]
    candidate_family = item["family"]
    candidate_bits = item["nbits"]
    detected_family = _protocol_family(detected_protocol)

    score = 0
    reasons = []
    protocol_exact = False

    if detected_protocol == candidate_protocol:
        score += 140
        protocol_exact = True
        reasons.append("protocol_exact")
    elif detected_protocol in item["aliases"]:
        score += 120
        reasons.append("protocol_alias")
    elif detected_family and detected_family == candidate_protocol:
        score += 110
        reasons.append("family_to_protocol")
    elif detected_family and detected_family == candidate_family:
        score += 90
        reasons.append("family_match")
    elif candidate_protocol.startswith(f"{detected_protocol}_"):
        score += 80
        reasons.append("protocol_prefix")
    elif detected_protocol.startswith(f"{candidate_protocol}_"):
        score += 70
        reasons.append("protocol_reverse_prefix")

    bits_exact = False
    if detected_bits is not None and candidate_bits is not None:
        if detected_bits == candidate_bits:
            score += 35
            bits_exact = True
            reasons.append("bits_exact")
        else:
            diff = abs(detected_bits - candidate_bits)
            if diff <= 8:
                score += 8
                reasons.append("bits_near")
            elif diff <= 24:
                score -= 6
                reasons.append("bits_close")
            else:
                score -= min(30, diff // 8)
                reasons.append("bits_diff")

    return {
        "score": score,
        "reasons": reasons,
        "protocol_exact": protocol_exact,
        "bits_exact": bits_exact,
    }


def _resolve_fullstate_protocol_candidates(con, protocol, bits=None, limit=5):
    detected_protocol = _normalize_protocol(protocol)
    if not detected_protocol:
        return []

    detected_bits = _to_optional_int(bits)
    rows = con.execute(
        """
        SELECT id, brand, model, display_name, layout_version
        FROM presets
        WHERE type='ac'
        """
    ).fetchall()
    preset_by_model = {}
    for row in rows:
        model = str(row["model"] or "").strip()
        layout_version = str(row["layout_version"] or "").strip().lower()
        if not model:
            continue
        if model not in AC_FULLSTATE_BY_MODEL and "full_state" not in layout_version:
            continue
        preset_by_model[model] = row

    scored = []
    for item in FULLSTATE_PROTOCOL_CATALOG:
        row = preset_by_model.get(item["model"])
        if row is None:
            continue
        scored_item = _score_fullstate_candidate(detected_protocol, detected_bits, item)
        if scored_item["score"] <= 0:
            continue
        scored.append(
            {
                "presetId": row["id"],
                "brand": row["brand"],
                "model": row["model"],
                "displayName": row["display_name"],
                "layoutVersion": row["layout_version"],
                "protocol": item["protocol"],
                "nbits": item["nbits"],
                "score": scored_item["score"],
                "reasons": scored_item["reasons"],
                "protocolExact": scored_item["protocol_exact"],
                "bitsExact": scored_item["bits_exact"],
            }
        )

    scored.sort(
        key=lambda x: (
            x["score"],
            1 if x["protocolExact"] else 0,
            1 if x["bitsExact"] else 0,
            len(str(x["protocol"] or "")),
        ),
        reverse=True,
    )
    return scored[: max(1, limit)]


def _choose_best_bits(detected_bits, bits_values, protocol=""):
    values = sorted({value for value in bits_values if value is not None})
    if detected_bits is not None and values:
        return min(values, key=lambda value: abs(value - detected_bits))
    if values:
        return values[0]
    normalized_protocol = _normalize_protocol(protocol)
    if normalized_protocol in TV_AUTO_NBITS_HINTS:
        return TV_AUTO_NBITS_HINTS[normalized_protocol]
    family = _protocol_family(normalized_protocol)
    if family in TV_AUTO_NBITS_HINTS:
        return TV_AUTO_NBITS_HINTS[family]
    return None


def _resolve_tv_protocol_candidates(con, protocol, bits=None, limit=8):
    detected_protocol = _normalize_protocol(protocol)
    if not detected_protocol:
        return []
    detected_bits = _to_optional_int(bits)

    rows = con.execute(
        """
        SELECT p.id, p.brand, p.model, p.display_name, p.layout_version,
               pc.protocol, pc.nbits
        FROM presets p
        LEFT JOIN preset_commands pc ON pc.preset_id=p.id
        WHERE p.type='tv'
        """
    ).fetchall()

    by_preset = {}
    for row in rows:
        preset_id = row["id"]
        if preset_id is None:
            continue
        item = by_preset.setdefault(
            preset_id,
            {
                "presetId": preset_id,
                "brand": row["brand"],
                "model": row["model"],
                "displayName": row["display_name"],
                "layoutVersion": row["layout_version"],
                "protocols": [],
                "aliases": set(),
                "bitsByProtocol": {},
            },
        )

        protocol_token = _normalize_protocol(row["protocol"])
        bits_token = _to_optional_int(row["nbits"])
        if protocol_token:
            if protocol_token not in item["protocols"]:
                item["protocols"].append(protocol_token)
            item["aliases"].add(protocol_token)
            family = _protocol_family(protocol_token)
            if family:
                item["aliases"].add(family)
            if bits_token is not None:
                bits_bucket = item["bitsByProtocol"].setdefault(protocol_token, set())
                bits_bucket.add(bits_token)

    for item in by_preset.values():
        brand_key = str(item.get("brand") or "").strip().lower()
        for protocol_token in TV_AUTO_BRAND_PROTOCOLS.get(brand_key, []):
            if protocol_token not in item["protocols"]:
                item["protocols"].append(protocol_token)
            item["aliases"].add(protocol_token)
            family = _protocol_family(protocol_token)
            if family:
                item["aliases"].add(family)

    scored = []
    for item in by_preset.values():
        aliases = set(item["aliases"])
        protocols = item["protocols"] or []
        if not aliases and not protocols:
            continue

        if detected_protocol in aliases:
            chosen_protocol = detected_protocol
        elif protocols:
            chosen_protocol = protocols[0]
        else:
            chosen_protocol = sorted(aliases)[0]

        family = _protocol_family(chosen_protocol)
        bits_bucket = item["bitsByProtocol"].get(chosen_protocol, set())
        if not bits_bucket:
            bits_bucket = item["bitsByProtocol"].get(family, set())
        chosen_bits = _choose_best_bits(
            detected_bits,
            bits_bucket,
            protocol=chosen_protocol,
        )
        score_item = _score_fullstate_candidate(
            detected_protocol,
            detected_bits,
            {
                "protocol": chosen_protocol,
                "family": family,
                "nbits": chosen_bits,
                "aliases": aliases | set(protocols),
            },
        )
        if score_item["score"] <= 0:
            continue
        scored.append(
            {
                "presetId": item["presetId"],
                "brand": item["brand"],
                "model": item["model"],
                "displayName": item["displayName"],
                "layoutVersion": item["layoutVersion"],
                "protocol": chosen_protocol,
                "nbits": chosen_bits,
                "score": score_item["score"],
                "reasons": score_item["reasons"],
                "protocolExact": score_item["protocol_exact"],
                "bitsExact": score_item["bits_exact"],
            }
        )

    scored.sort(
        key=lambda x: (
            x["score"],
            1 if x["protocolExact"] else 0,
            1 if x["bitsExact"] else 0,
            len(str(x["protocol"] or "")),
        ),
        reverse=True,
    )
    return scored[: max(1, limit)]


def _safe_json_loads(raw, fallback):
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except Exception:
        return fallback


def _format_auto_map_result(row):
    if not row:
        return None
    candidates = _safe_json_loads(row["candidates_json"], [])
    payload = _safe_json_loads(row["payload"], None)
    matched_preset = None
    matched_id = row["matched_preset_id"]
    if matched_id is not None:
        for candidate in candidates:
            if str(candidate.get("presetId")) == str(matched_id):
                matched_preset = candidate
                break
    if matched_preset is None and candidates:
        matched_preset = candidates[0]

    return {
        "hubId": row["hub_id"],
        "requestId": row["request_id"],
        "mapType": _normalize_auto_map_type(row["map_type"] if "map_type" in row.keys() else None),
        "commandKey": row["command_key"],
        "status": row["status"],
        "protocol": row["protocol"],
        "bits": row["bits"],
        "error": row["error"],
        "updated_at": row["updated_at"],
        "payload": payload,
        "candidates": candidates,
        "matchedPreset": matched_preset,
    }


def _normalize_extra_field(key, value):
    if key == "power":
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"1", "true", "on", "yes", "y", "enabled"}:
                return True
            if normalized in {"0", "false", "off", "no", "n", "disabled"}:
                return False
            parsed = _to_optional_int(value)
            if parsed in (0, 1):
                return bool(parsed)
            return None
        parsed = _to_optional_int(value)
        if parsed in (0, 1):
            return bool(parsed)
        return None
    if key in ("swing_v", "swing_h"):
        bool_value = _to_optional_bool(value)
        if bool_value is not None:
            return "on" if bool_value else "off"
        int_value = _to_optional_int(value)
        if int_value is not None:
            return str(int_value)
        text = str(value).strip()
        return text or None
    if key == "sleep_minutes" or key in _SEND_EXTRA_INT_FIELDS:
        return _to_optional_int(value)
    return _to_optional_bool(value)


def _normalize_extra_map(raw):
    if not isinstance(raw, dict):
        return {}

    normalized = {}
    for key, value in raw.items():
        field = str(key).strip()
        if not field or field not in _SEND_EXTRA_ALL_FIELDS:
            continue
        normalized_value = _normalize_extra_field(field, value)
        if normalized_value is not None:
            normalized[field] = normalized_value
    return normalized


def _pick_named_position(positions, preferred_names):
    if not isinstance(positions, dict):
        return None
    normalized_map = {}
    for name in positions.keys():
        token = _normalize_token(name)
        if token and token not in normalized_map:
            normalized_map[token] = str(name)
    for candidate in preferred_names:
        token = _normalize_token(candidate)
        if token in normalized_map:
            return normalized_map[token]
    return None


def _infer_position_from_key(key_norm, positions):
    if not isinstance(positions, dict) or not positions:
        return None
    best = None
    best_len = -1
    for name in positions.keys():
        token = _normalize_token(name)
        if not token:
            continue
        if not _key_contains_token(key_norm, token):
            continue
        if len(token) > best_len:
            best_len = len(token)
            best = str(name)
    return best


def _infer_feature_state_from_key(command_key, fullstate_meta=None):
    key_norm = _normalize_token(command_key)
    if not key_norm:
        return {}

    extras = {}
    on_suffix = key_norm.endswith("_on")
    off_suffix = key_norm.endswith("_off")
    base_key = key_norm
    if on_suffix:
        base_key = key_norm[:-3].rstrip("_")
    elif off_suffix:
        base_key = key_norm[:-4].rstrip("_")

    for prefix in ("cmd_", "btn_", "button_", "toggle_"):
        if base_key.startswith(prefix):
            base_key = base_key[len(prefix):]
            break

    def match_features(state):
        for field, aliases in _FEATURE_ALIASES.items():
            if field in extras:
                continue
            for alias in aliases:
                if _key_contains_token(base_key, _normalize_token(alias)):
                    extras[field] = state
                    break

    if on_suffix or off_suffix:
        match_features(on_suffix)
    elif key_norm.startswith(("cmd_", "btn_", "button_")):
        match_features(True)

    sleep_minutes_match = re.search(
        r"(?:^|_)sleep_(\d{1,3})(?:m|min|mins|minute|minutes)?(?:_|$)",
        key_norm,
    )
    if sleep_minutes_match:
        extras.setdefault("sleep", True)
        extras["sleep_minutes"] = int(sleep_minutes_match.group(1))

    meta = fullstate_meta if isinstance(fullstate_meta, dict) else {}
    swing_v_positions = meta.get("swing_v_positions") or {}
    swing_h_positions = meta.get("swing_h_positions") or {}
    has_v_hint = any(
        _key_contains_token(key_norm, _normalize_token(hint)) for hint in _SWING_V_HINTS
    )
    has_h_hint = any(
        _key_contains_token(key_norm, _normalize_token(hint)) for hint in _SWING_H_HINTS
    )
    has_swing_hint = _key_contains_token(key_norm, "swing")

    if "swing_v" not in extras and (
        has_v_hint or (has_swing_hint and swing_v_positions and not swing_h_positions)
    ):
        inferred = _infer_position_from_key(key_norm, swing_v_positions)
        if not inferred and off_suffix:
            inferred = _pick_named_position(swing_v_positions, ("off",))
        if not inferred and on_suffix:
            inferred = _pick_named_position(swing_v_positions, ("auto", "on", "swing"))
        if inferred:
            extras["swing_v"] = inferred
        elif on_suffix:
            extras["swing_v"] = "on"
        elif off_suffix:
            extras["swing_v"] = "off"

    if "swing_h" not in extras and (
        has_h_hint or (has_swing_hint and swing_h_positions and not swing_v_positions)
    ):
        inferred = _infer_position_from_key(key_norm, swing_h_positions)
        if not inferred and off_suffix:
            inferred = _pick_named_position(swing_h_positions, ("off",))
        if not inferred and on_suffix:
            inferred = _pick_named_position(swing_h_positions, ("auto", "on", "swing"))
        if inferred:
            extras["swing_h"] = inferred
        elif on_suffix:
            extras["swing_h"] = "on"
        elif off_suffix:
            extras["swing_h"] = "off"

    return extras


def _build_command_extra(command_key, cmd, fullstate_meta=None):
    extras = {}
    if isinstance(cmd, dict):
        for field in _DIRECT_TEXT_FIELDS:
            value = cmd.get(field)
            if value is None:
                continue
            text = str(value).strip()
            if text:
                extras[field] = text
        for src_field, dst_field in _DIRECT_BOOL_FIELD_MAP.items():
            if src_field not in cmd:
                continue
            bool_value = _to_optional_bool(cmd.get(src_field))
            if bool_value is not None:
                extras[dst_field] = bool_value
        if "power" in cmd:
            power_value = _normalize_extra_field("power", cmd.get("power"))
            if power_value is not None:
                extras["power"] = power_value
        for field in _DIRECT_INT_FIELDS:
            if field not in cmd:
                continue
            int_value = _to_optional_int(cmd.get(field))
            if int_value is not None:
                extras[field] = int_value
        if "sleep_minutes" in cmd:
            minutes = _to_optional_int(cmd.get("sleep_minutes"))
            if minutes is not None:
                extras["sleep_minutes"] = minutes

    inferred = _infer_feature_state_from_key(command_key, fullstate_meta=fullstate_meta)
    for key, value in inferred.items():
        extras.setdefault(key, value)

    normalized = {}
    for key in _SEND_EXTRA_ALL_FIELDS:
        if key not in extras:
            continue
        normalized_value = _normalize_extra_field(key, extras[key])
        if normalized_value is not None:
            normalized[key] = normalized_value
    return normalized


def _encode_command_extra(command_key, cmd, fullstate_meta=None):
    extra = _build_command_extra(command_key, cmd, fullstate_meta=fullstate_meta)
    if not extra:
        return None
    return json.dumps(extra, separators=(",", ":"))


def _decode_row_extra(row):
    if not row:
        return {}
    try:
        raw = row["extra_json"]
    except Exception:
        return {}
    if not raw:
        return {}
    try:
        extra = json.loads(raw)
    except Exception:
        return {}
    return _normalize_extra_map(extra)


# ---------------- DB ----------------

def init_db():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS ir_hubs (
            hub_id TEXT PRIMARY KEY,
            name TEXT,
            mqtt_topic TEXT,
            last_seen INTEGER NOT NULL,
            status_payload TEXT,
            added INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    # Migrate ir_hubs table if old schema is missing columns
    cur.execute("PRAGMA table_info(ir_hubs)")
    hub_cols = {r[1] for r in cur.fetchall()}
    if "added" not in hub_cols:
        cur.execute("ALTER TABLE ir_hubs ADD COLUMN added INTEGER NOT NULL DEFAULT 0")
        # Legacy heuristic:
        # - hubs added via API had name/mqtt_topic set (often empty string, but not NULL)
        # - hubs discovered from MQTT telemetry had NULL name/mqtt_topic
        cur.execute(
            "UPDATE ir_hubs SET added=1 WHERE name IS NOT NULL OR mqtt_topic IS NOT NULL"
        )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS devices (
            device_id TEXT PRIMARY KEY,
            name TEXT,
            type TEXT,
            room TEXT,
            preset_id INTEGER,
            hub_id TEXT,
            last_seen INTEGER NOT NULL,
            status_payload TEXT
        )
        """
    )
    # Migrate devices table if old schema is missing columns
    cur.execute("PRAGMA table_info(devices)")
    device_cols = {r[1] for r in cur.fetchall()}
    if "name" not in device_cols:
        cur.execute("ALTER TABLE devices ADD COLUMN name TEXT")
    if "type" not in device_cols:
        cur.execute("ALTER TABLE devices ADD COLUMN type TEXT")
    if "room" not in device_cols:
        cur.execute("ALTER TABLE devices ADD COLUMN room TEXT")
    if "preset_id" not in device_cols:
        cur.execute("ALTER TABLE devices ADD COLUMN preset_id INTEGER")
    if "hub_id" not in device_cols:
        cur.execute("ALTER TABLE devices ADD COLUMN hub_id TEXT")
    cur.execute("UPDATE devices SET hub_id = device_id WHERE hub_id IS NULL OR hub_id = ''")
    # Any hub referenced by devices should be treated as "added".
    cur.execute(
        "UPDATE ir_hubs SET added=1 WHERE hub_id IN (SELECT DISTINCT hub_id FROM devices)"
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS presets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL,
            brand TEXT,
            model TEXT,
            display_name TEXT,
            layout_version TEXT
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS preset_commands (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            preset_id INTEGER NOT NULL,
            button_key TEXT NOT NULL,
            label_vi TEXT,
            ir_format TEXT NOT NULL,
            protocol TEXT,
            nbits INTEGER,
            address INTEGER,
            command INTEGER,
            value INTEGER,
            raw_data_json TEXT,
            state_hex TEXT,
            freq_khz INTEGER,
            repeat INTEGER,
            mode TEXT,
            temp INTEGER,
            fan TEXT,
            extra_json TEXT,
            UNIQUE(preset_id, button_key)
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS device_commands (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id TEXT NOT NULL,
            command_key TEXT NOT NULL,
            source TEXT NOT NULL,
            ir_format TEXT NOT NULL,
            protocol TEXT,
            nbits INTEGER,
            address INTEGER,
            command INTEGER,
            value INTEGER,
            raw_data_json TEXT,
            state_hex TEXT,
            freq_khz INTEGER,
            repeat INTEGER,
            mode TEXT,
            temp INTEGER,
            fan TEXT,
            extra_json TEXT,
            updated_at INTEGER NOT NULL,
            UNIQUE(device_id, command_key)
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS device_button_map (
            device_id TEXT NOT NULL,
            button_key TEXT NOT NULL,
            command_key TEXT NOT NULL,
            PRIMARY KEY (device_id, button_key)
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS button_templates (
            type TEXT NOT NULL,
            button_key TEXT NOT NULL,
            label_vi TEXT,
            grp TEXT,
            order_index INTEGER,
            PRIMARY KEY (type, button_key)
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS ack (
            device_id TEXT PRIMARY KEY,
            payload TEXT NOT NULL,
            updated_at INTEGER NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS learn_result (
            device_id TEXT NOT NULL,
            command_key TEXT NOT NULL,
            payload TEXT NOT NULL,
            updated_at INTEGER NOT NULL,
            PRIMARY KEY (device_id, command_key)
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS learn_requests (
            hub_id TEXT NOT NULL,
            device_id TEXT NOT NULL,
            command_key TEXT NOT NULL,
            request_id TEXT,
            updated_at INTEGER NOT NULL,
            PRIMARY KEY (hub_id, command_key)
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fullstate_auto_map (
            hub_id TEXT NOT NULL,
            request_id TEXT NOT NULL,
            map_type TEXT NOT NULL DEFAULT 'ac',
            command_key TEXT NOT NULL,
            status TEXT NOT NULL,
            protocol TEXT,
            bits INTEGER,
            payload TEXT,
            matched_preset_id INTEGER,
            matched_model TEXT,
            matched_score INTEGER,
            candidates_json TEXT,
            error TEXT,
            updated_at INTEGER NOT NULL,
            PRIMARY KEY (hub_id, request_id)
        )
        """
    )
    cur.execute("PRAGMA table_info(fullstate_auto_map)")
    fs_cols = {r[1] for r in cur.fetchall()}
    if "map_type" not in fs_cols:
        cur.execute("ALTER TABLE fullstate_auto_map ADD COLUMN map_type TEXT")
        cur.execute(
            "UPDATE fullstate_auto_map SET map_type=? WHERE map_type IS NULL OR map_type=''",
            (AUTO_MAP_TYPE_AC,),
        )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS voice_map (
            hub_id TEXT PRIMARY KEY,
            device_id TEXT NOT NULL,
            voice_on_key TEXT NOT NULL,
            voice_off_key TEXT NOT NULL,
            updated_at INTEGER NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS ack_history (
            hub_id TEXT NOT NULL,
            request_id TEXT NOT NULL,
            payload TEXT NOT NULL,
            updated_at INTEGER NOT NULL,
            PRIMARY KEY (hub_id, request_id)
        )
        """
    )
    # Migrate device_commands table if old schema is missing columns
    cur.execute("PRAGMA table_info(device_commands)")
    dc_cols = {r[1] for r in cur.fetchall()}
    if "freq_khz" not in dc_cols:
        cur.execute("ALTER TABLE device_commands ADD COLUMN freq_khz INTEGER")
    if "repeat" not in dc_cols:
        cur.execute("ALTER TABLE device_commands ADD COLUMN repeat INTEGER")
    if "mode" not in dc_cols:
        cur.execute("ALTER TABLE device_commands ADD COLUMN mode TEXT")
    if "temp" not in dc_cols:
        cur.execute("ALTER TABLE device_commands ADD COLUMN temp INTEGER")
    if "fan" not in dc_cols:
        cur.execute("ALTER TABLE device_commands ADD COLUMN fan TEXT")
    if "extra_json" not in dc_cols:
        cur.execute("ALTER TABLE device_commands ADD COLUMN extra_json TEXT")
    # Migrate preset_commands table if old schema is missing columns
    cur.execute("PRAGMA table_info(preset_commands)")
    pc_cols = {r[1] for r in cur.fetchall()}
    if "freq_khz" not in pc_cols:
        cur.execute("ALTER TABLE preset_commands ADD COLUMN freq_khz INTEGER")
    if "repeat" not in pc_cols:
        cur.execute("ALTER TABLE preset_commands ADD COLUMN repeat INTEGER")
    if "mode" not in pc_cols:
        cur.execute("ALTER TABLE preset_commands ADD COLUMN mode TEXT")
    if "temp" not in pc_cols:
        cur.execute("ALTER TABLE preset_commands ADD COLUMN temp INTEGER")
    if "fan" not in pc_cols:
        cur.execute("ALTER TABLE preset_commands ADD COLUMN fan TEXT")
    if "extra_json" not in pc_cols:
        cur.execute("ALTER TABLE preset_commands ADD COLUMN extra_json TEXT")
    if os.getenv("SEED_SIMPLE_PRESETS", "0") == "1":
        seed_presets(cur)
    ensure_fullstate_presets(cur)
    con.commit()
    con.close()


def seed_presets(cur):
    brands = [
        "Daikin",
        "Panasonic",
        "LG",
        "Samsung",
        "Toshiba",
        "Sharp",
        "Mitsubishi",
        "Midea",
        "Gree",
        "Casper",
        "Aqua",
        "Sanyo",
        "Funiki",
        "Hitachi",
        "Sony",
        "TCL",
    ]

    type_commands = {
        "fan": [
            {"button_key": "power", "label_vi": "Nguon", "value": "0x20DF10EF"},
            {"button_key": "mode", "label_vi": "Che do", "value": "0x20DF906F"},
            {"button_key": "speed_up", "label_vi": "Toc do +", "value": "0x20DF40BF"},
            {"button_key": "speed_down", "label_vi": "Toc do -", "value": "0x20DFC03F"},
            {"button_key": "swing", "label_vi": "Dao gio", "value": "0x20DFE01F"},
            {"button_key": "timer", "label_vi": "Hen gio", "value": "0x20DF20DF"},
        ],
        "ac": [
            {"button_key": "power", "label_vi": "Nguon", "value": "0x10EF38C7"},
            {"button_key": "temp_up", "label_vi": "Tang nhiet", "value": "0x10EF18E7"},
            {"button_key": "temp_down", "label_vi": "Giam nhiet", "value": "0x10EF58A7"},
            {"button_key": "mode", "label_vi": "Che do", "value": "0x10EF9867"},
            {"button_key": "fan_speed", "label_vi": "Toc do quat", "value": "0x10EF28D7"},
            {"button_key": "swing", "label_vi": "Huong gio", "value": "0x10EFA857"},
        ],
        "tv": [
            {"button_key": "power", "label_vi": "Power", "value": "0x20DF10EF"},
            {"button_key": "mute", "label_vi": "Mute", "value": "0x20DF906F"},
            {"button_key": "vol_up", "label_vi": "Vol +", "value": "0x20DF40BF"},
            {"button_key": "vol_down", "label_vi": "Vol -", "value": "0x20DFC03F"},
            {"button_key": "ch_up", "label_vi": "CH +", "value": "0x20DF00FF"},
            {"button_key": "ch_down", "label_vi": "CH -", "value": "0x20DF807F"},
            {"button_key": "up", "label_vi": "Len", "value": "0x20DF02FD"},
            {"button_key": "down", "label_vi": "Xuong", "value": "0x20DF827D"},
            {"button_key": "left", "label_vi": "Trai", "value": "0x20DFE01F"},
            {"button_key": "right", "label_vi": "Phai", "value": "0x20DF609F"},
            {"button_key": "ok", "label_vi": "OK", "value": "0x20DF22DD"},
            {"button_key": "menu", "label_vi": "Menu", "value": "0x20DFC23D"},
            {"button_key": "home", "label_vi": "Home", "value": "0x20DF3AC5"},
            {"button_key": "back", "label_vi": "Back", "value": "0x20DF14EB"},
        ],
    }

    existing = cur.execute("SELECT type, brand, model FROM presets").fetchall()
    existing_keys = {(r[0], r[1], r[2]) for r in existing}

    for brand in brands:
        brand_key = brand.lower().replace(" ", "")
        for typ, commands in type_commands.items():
            model = f"{typ.upper()}-{brand_key}"
            key = (typ, brand, model)
            if key in existing_keys:
                continue
            display_name = f"{brand} {typ.upper()}"
            cur.execute(
                """
                INSERT INTO presets(type, brand, model, display_name, layout_version)
                VALUES(?,?,?,?,?)
                """,
                (
                    typ,
                    brand,
                    model,
                    display_name,
                    "v1",
                ),
            )
            preset_id = cur.lastrowid
            for cmd in commands:
                cur.execute(
                    """
                    INSERT INTO preset_commands(
                      preset_id, button_key, label_vi, ir_format, protocol, nbits,
                      address, command, value, raw_data_json, state_hex, freq_khz, repeat,
                      mode, temp, fan, extra_json
                    ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        preset_id,
                        cmd["button_key"],
                        cmd["label_vi"],
                        "protocol",
                        "NEC",
                        32,
                        None,
                        None,
                        cmd["value"],
                        None,
                        None,
                        38,
                        0,
                        None,
                        None,
                        None,
                        None,
                    ),
                )

    # done


def ensure_fullstate_presets(cur):
    for preset in AC_FULLSTATE_PRESETS:
        brand = preset.get("brand", "Coolix")
        model = preset.get("model", "AC-COOLIX-FULLSTATE")
        display_name = preset.get("display_name", f"{brand} AC Full state")
        layout_version = preset.get("layout_version", "full_state_v1")
        protocol = preset.get("protocol", "COOLIX")
        nbits = preset.get("nbits")
        freq_khz = preset.get("freq_khz", 38)
        repeat = preset.get("repeat", 1)
        fullstate_meta = {
            "features": preset.get("features") or {},
            "swing_v_positions": preset.get("swing_v_positions") or {},
            "swing_h_positions": preset.get("swing_h_positions") or {},
        }

        row = cur.execute(
            "SELECT id FROM presets WHERE type=? AND model=? LIMIT 1",
            ("ac", model),
        ).fetchone()

        if row:
            preset_id = row[0]
            cur.execute(
                """
                UPDATE presets
                SET brand=?, display_name=?, layout_version=?
                WHERE id=?
                """,
                (brand, display_name, layout_version, preset_id),
            )
            cur.execute("DELETE FROM preset_commands WHERE preset_id=?", (preset_id,))
        else:
            cur.execute(
                """
                INSERT INTO presets(type, brand, model, display_name, layout_version)
                VALUES(?,?,?,?,?)
                """,
                ("ac", brand, model, display_name, layout_version),
            )
            preset_id = cur.lastrowid

        for command_key, cmd in preset.get("commands", {}).items():
            label_vi = cmd.get("label_vi", command_key)
            value = cmd.get("value")
            state_hex = cmd.get("state_hex")
            raw_data = cmd.get("raw_data")
            mode = cmd.get("mode")
            temp = cmd.get("temp")
            fan = cmd.get("fan")
            extra_json = _encode_command_extra(
                command_key,
                cmd,
                fullstate_meta=fullstate_meta,
            )
            ir_format = "raw" if raw_data else "protocol"
            raw_json = json.dumps(raw_data) if raw_data else None
            cur.execute(
                """
                INSERT OR REPLACE INTO preset_commands(
                  preset_id, button_key, label_vi, ir_format, protocol, nbits,
                  address, command, value, raw_data_json, state_hex, freq_khz, repeat,
                  mode, temp, fan, extra_json
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    preset_id,
                    command_key,
                    label_vi,
                    ir_format,
                    protocol,
                    nbits,
                    None,
                    None,
                    value,
                    raw_json,
                    state_hex,
                    freq_khz,
                    repeat,
                    mode,
                    temp,
                    fan,
                    extra_json,
                ),
            )


def db_connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def now_ts():
    return int(time.time())


# ---------------- MQTT ----------------

try:
    mqtt_client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
except Exception:
    mqtt_client = mqtt.Client()


def on_connect(client, userdata, flags, reason_code, properties=None):
    if reason_code == 0:
        print("MQTT connected")
        client.subscribe("smartir/+/tele/ack")
        client.subscribe("smartir/+/tele/learn_result")
        client.subscribe("smartir/+/tele/status")
    else:
        print("MQTT connect failed rc=", reason_code)


def on_message(client, userdata, msg):
    topic = msg.topic
    payload = msg.payload.decode(errors="ignore")

    parts = topic.split("/")
    # smartir/<deviceId>/tele/<type>
    if len(parts) < 4 or parts[0] != "smartir" or parts[2] != "tele":
        return

    hub_id = parts[1]
    typ = parts[3]
    ts = now_ts()

    try:
        data = json.loads(payload)
    except Exception:
        data = None

    con = db_connect()
    cur = con.cursor()

    if typ == "ack":
        cur.execute(
            "INSERT OR REPLACE INTO ack(device_id, payload, updated_at) VALUES(?,?,?)",
            (hub_id, payload, ts),
        )
        request_id = ""
        if isinstance(data, dict):
            request_id = str(data.get("requestId") or "")
        if request_id:
            cur.execute(
                """
                INSERT OR REPLACE INTO ack_history(hub_id, request_id, payload, updated_at)
                VALUES(?,?,?,?)
                """,
                (hub_id, request_id, payload, ts),
            )
        con.commit()
        cur.execute(
            """
            INSERT OR IGNORE INTO ir_hubs(hub_id, name, mqtt_topic, last_seen, status_payload)
            VALUES(?,?,?,?,?)
            """,
            (hub_id, None, None, ts, None),
        )
        cur.execute(
            "UPDATE ir_hubs SET last_seen=?, status_payload=? WHERE hub_id=?",
            (ts, None, hub_id),
        )
        con.commit()
        cur.execute(
            "UPDATE devices SET last_seen=? WHERE hub_id=?",
            (ts, hub_id),
        )
        con.commit()
    elif typ == "learn_result":
        command_key = ""
        request_id = ""
        raw_data = []
        protocol = None
        nbits = None
        if isinstance(data, dict):
            command_key = str(data.get("commandKey") or "")
            request_id = str(data.get("requestId") or "")
            raw_data = data.get("raw_data") or []
            protocol = data.get("protocol")
            nbits = data.get("bits")
        row = None
        if command_key:
            row = cur.execute(
                "SELECT device_id FROM learn_requests WHERE hub_id=? AND command_key=? ORDER BY updated_at DESC LIMIT 1",
                (hub_id, command_key),
            ).fetchone()
        if row is None and request_id:
            row = cur.execute(
                "SELECT device_id FROM learn_requests WHERE hub_id=? AND request_id=? ORDER BY updated_at DESC LIMIT 1",
                (hub_id, request_id),
            ).fetchone()
        if row is None:
            row = cur.execute(
                "SELECT device_id FROM learn_requests WHERE hub_id=? ORDER BY updated_at DESC LIMIT 1",
                (hub_id,),
            ).fetchone()
        device_id = row["device_id"] if row else hub_id
        cur.execute(
            "INSERT OR REPLACE INTO learn_result(device_id, command_key, payload, updated_at) VALUES(?,?,?,?)",
            (device_id, command_key, payload, ts),
        )
        con.commit()

        auto_row = None
        if request_id:
            auto_row = cur.execute(
                """
                SELECT hub_id, request_id, map_type, command_key, status
                FROM fullstate_auto_map
                WHERE hub_id=? AND request_id=? AND status=?
                LIMIT 1
                """,
                (hub_id, request_id, AUTO_MAP_STATUS_WAITING),
            ).fetchone()
        if auto_row is None and command_key == AUTO_MAP_COMMAND_KEY:
            auto_row = cur.execute(
                """
                SELECT hub_id, request_id, map_type, command_key, status
                FROM fullstate_auto_map
                WHERE hub_id=? AND command_key=? AND status=?
                ORDER BY updated_at DESC
                LIMIT 1
                """,
                (hub_id, AUTO_MAP_COMMAND_KEY, AUTO_MAP_STATUS_WAITING),
            ).fetchone()

        if auto_row:
            normalized_protocol = _normalize_protocol(protocol)
            normalized_bits = _to_optional_int(nbits)
            map_type = _normalize_auto_map_type(auto_row["map_type"])
            if map_type == AUTO_MAP_TYPE_TV:
                candidates = _resolve_tv_protocol_candidates(
                    con,
                    normalized_protocol,
                    normalized_bits,
                    limit=8,
                )
                not_found_error = "Khong tim thay preset TV phu hop"
            else:
                candidates = _resolve_fullstate_protocol_candidates(
                    con,
                    normalized_protocol,
                    normalized_bits,
                    limit=6,
                )
                not_found_error = "Khong tim thay preset full-state phu hop"
            matched = candidates[0] if candidates else None
            status = AUTO_MAP_STATUS_MATCHED if matched else AUTO_MAP_STATUS_NOT_FOUND
            error_text = None if matched else not_found_error
            candidates_json = json.dumps(candidates, separators=(",", ":"))
            cur.execute(
                """
                UPDATE fullstate_auto_map
                SET map_type=?, command_key=?, status=?, protocol=?, bits=?, payload=?,
                    matched_preset_id=?, matched_model=?, matched_score=?,
                    candidates_json=?, error=?, updated_at=?
                WHERE hub_id=? AND request_id=?
                """,
                (
                    map_type,
                    command_key or AUTO_MAP_COMMAND_KEY,
                    status,
                    normalized_protocol or None,
                    normalized_bits,
                    payload,
                    matched["presetId"] if matched else None,
                    matched["model"] if matched else None,
                    matched["score"] if matched else None,
                    candidates_json,
                    error_text,
                    ts,
                    hub_id,
                    auto_row["request_id"],
                ),
            )
            con.commit()

        is_auto_map = str(device_id).startswith(AUTO_MAP_DEVICE_PREFIX)
        if not is_auto_map:
            # Store into device_commands (raw by default)
            ir_format = (
                "raw" if isinstance(raw_data, list) and len(raw_data) > 0 else "protocol"
            )
            raw_json = json.dumps(raw_data) if isinstance(raw_data, list) else None
            cur.execute(
                """
                INSERT OR REPLACE INTO device_commands(
                  device_id, command_key, source, ir_format, protocol, nbits,
                  raw_data_json, freq_khz, repeat, updated_at
                ) VALUES(?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    device_id,
                    command_key,
                    "learned",
                    ir_format,
                    protocol,
                    nbits,
                    raw_json,
                    None,
                    None,
                    ts,
                ),
            )
            con.commit()
            if command_key:
                cur.execute(
                    """
                    INSERT OR REPLACE INTO device_button_map(device_id, button_key, command_key)
                    VALUES(?,?,?)
                    """,
                    (device_id, command_key, command_key),
                )
                con.commit()
        cur.execute(
            """
            INSERT OR IGNORE INTO ir_hubs(hub_id, name, mqtt_topic, last_seen, status_payload)
            VALUES(?,?,?,?,?)
            """,
            (hub_id, None, None, ts, None),
        )
        cur.execute(
            "UPDATE ir_hubs SET last_seen=?, status_payload=? WHERE hub_id=?",
            (ts, None, hub_id),
        )
        con.commit()
        cur.execute(
            "UPDATE devices SET last_seen=? WHERE hub_id=?",
            (ts, hub_id),
        )
        con.commit()
    elif typ == "status":
        cur.execute(
            """
            INSERT OR IGNORE INTO ir_hubs(hub_id, name, mqtt_topic, last_seen, status_payload)
            VALUES(?,?,?,?,?)
            """,
            (hub_id, None, None, ts, payload),
        )
        cur.execute(
            "UPDATE ir_hubs SET last_seen=?, status_payload=? WHERE hub_id=?",
            (ts, payload, hub_id),
        )
        con.commit()
        cur.execute(
            "UPDATE devices SET last_seen=? WHERE hub_id=?",
            (ts, hub_id),
        )
        con.commit()

    con.close()


def start_mqtt():
    if not MQTT_HOST:
        raise RuntimeError("MQTT_HOST is required")

    mqtt_client.on_connect = on_connect
    mqtt_client.on_message = on_message

    if MQTT_USER:
        mqtt_client.username_pw_set(MQTT_USER, MQTT_PASS)

    if MQTT_PORT == 8883:
        mqtt_client.tls_set()
        if MQTT_TLS_INSECURE:
            mqtt_client.tls_insecure_set(True)

    mqtt_client.connect(MQTT_HOST, MQTT_PORT, 60)
    mqtt_client.loop_start()


def mqtt_publish(topic, payload):
    mqtt_client.publish(topic, json.dumps(payload))


def _find_preset_command_row(con, preset_id, candidates):
    if not preset_id:
        return None
    for candidate in candidates:
        row = con.execute(
            """
            SELECT button_key, ir_format, protocol, nbits, address, command, value,
                   raw_data_json, state_hex, freq_khz, repeat, mode, temp, fan, extra_json
            FROM preset_commands
            WHERE preset_id=? AND lower(button_key)=?
            LIMIT 1
            """,
            (preset_id, str(candidate).lower()),
        ).fetchone()
        if row:
            return row
    return None


def _upsert_device_command_from_preset_row(con, device_id, command_key, row, ts):
    con.execute(
        """
        INSERT OR REPLACE INTO device_commands(
          device_id, command_key, source, ir_format, protocol, nbits, address, command, value,
          raw_data_json, state_hex, freq_khz, repeat, mode, temp, fan, extra_json, updated_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            device_id,
            command_key,
            "preset",
            row["ir_format"],
            row["protocol"],
            row["nbits"],
            row["address"],
            row["command"],
            row["value"],
            row["raw_data_json"],
            row["state_hex"],
            row["freq_khz"],
            row["repeat"],
            row["mode"],
            row["temp"],
            row["fan"],
            row["extra_json"],
            ts,
        ),
    )
    con.execute(
        """
        INSERT OR REPLACE INTO device_button_map(device_id, button_key, command_key)
        VALUES(?,?,?)
        """,
        (device_id, command_key, command_key),
    )


def _ensure_device_power_commands(con, device_id, ts=None):
    if not device_id:
        return False

    row = con.execute(
        """
        SELECT d.preset_id, p.layout_version
        FROM devices d
        LEFT JOIN presets p ON p.id = d.preset_id
        WHERE d.device_id=?
        LIMIT 1
        """,
        (device_id,),
    ).fetchone()
    if not row or not row["preset_id"]:
        return False
    if (row["layout_version"] or "").strip().lower() != "full_state_v1":
        return False

    existing_rows = con.execute(
        """
        SELECT command_key
        FROM device_commands
        WHERE device_id=?
          AND lower(command_key) IN ('power_on', 'turn_on', 'on', 'power_off', 'turn_off', 'off')
        """,
        (device_id,),
    ).fetchall()
    existing = {str(r["command_key"]).lower() for r in existing_rows}

    has_on = any(key in existing for key in POWER_ON_COMMAND_CANDIDATES)
    has_off = any(key in existing for key in POWER_OFF_COMMAND_CANDIDATES)
    if has_on and has_off:
        return False

    preset_id = row["preset_id"]
    now_value = ts if ts is not None else now_ts()
    changed = False

    if not has_on:
        on_row = _find_preset_command_row(con, preset_id, POWER_ON_COMMAND_CANDIDATES)
        if on_row:
            _upsert_device_command_from_preset_row(
                con,
                device_id,
                "power_on",
                on_row,
                now_value,
            )
            changed = True

    if not has_off:
        off_row = _find_preset_command_row(con, preset_id, POWER_OFF_COMMAND_CANDIDATES)
        if off_row:
            _upsert_device_command_from_preset_row(
                con,
                device_id,
                "power_off",
                off_row,
                now_value,
            )
            changed = True

    if changed:
        con.commit()
    return changed


def build_send_payload(row, request_id, command_key, ts):
    extra_payload = _decode_row_extra(row)
    if row and row["ir_format"] == "raw" and row["raw_data_json"]:
        raw_data = json.loads(row["raw_data_json"])
        payload = {
            "requestId": request_id,
            "commandKey": command_key,
            "ts": ts,
            "raw_data": raw_data,
        }
        if row["freq_khz"] is not None:
            payload["freq_khz"] = row["freq_khz"]
        if row["repeat"] is not None:
            payload["repeat"] = row["repeat"]
        return "send_raw", payload

    payload = {"requestId": request_id, "commandKey": command_key, "ts": ts}
    if row and row["ir_format"] == "protocol":
        payload["protocol"] = row["protocol"]
        payload["nbits"] = row["nbits"]
        payload["address"] = row["address"]
        payload["command"] = row["command"]
        payload["value"] = row["value"]
        if row["mode"] is not None:
            payload["mode"] = row["mode"]
        if row["temp"] is not None:
            payload["temp"] = row["temp"]
        if row["fan"] is not None:
            payload["fan"] = row["fan"]
        if row["freq_khz"] is not None:
            payload["freq_khz"] = row["freq_khz"]
        if row["repeat"] is not None:
            payload["repeat"] = row["repeat"]
        if extra_payload:
            payload.update(extra_payload)
    return "send", payload


# ---------------- REST API ----------------

@app.post("/api/fullstate/auto_map/start")
def api_fullstate_auto_map_start():
    body = request.get_json(force=True, silent=True) or {}
    hub_id = str(body.get("hubId") or body.get("hub_id") or "").strip()
    request_id = str(body.get("requestId") or "").strip()
    map_type = _normalize_auto_map_type(body.get("mapType") or body.get("map_type"))
    command_key = str(body.get("commandKey") or "").strip() or AUTO_MAP_COMMAND_KEY

    if not hub_id:
        return jsonify({"error": "hubId required"}), 400

    if not request_id:
        request_id = f"auto-{uuid.uuid4().hex[:12]}"
    ts = now_ts()
    pseudo_device_id = f"{AUTO_MAP_DEVICE_PREFIX}{hub_id}"

    con = db_connect()
    con.execute(
        """
        INSERT OR REPLACE INTO fullstate_auto_map(
          hub_id, request_id, map_type, command_key, status, protocol, bits, payload,
          matched_preset_id, matched_model, matched_score, candidates_json,
          error, updated_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            hub_id,
            request_id,
            map_type,
            command_key,
            AUTO_MAP_STATUS_WAITING,
            None,
            None,
            None,
            None,
            None,
            None,
            "[]",
            None,
            ts,
        ),
    )
    con.execute(
        """
        INSERT OR REPLACE INTO learn_requests(
          hub_id, device_id, command_key, request_id, updated_at
        ) VALUES(?,?,?,?,?)
        """,
        (hub_id, pseudo_device_id, command_key, request_id, ts),
    )
    con.commit()
    con.close()

    topic = f"smartir/{hub_id}/cmd/learn_start"
    payload = {"requestId": request_id, "commandKey": command_key}
    mqtt_publish(topic, payload)

    return jsonify(
        {
            "ok": True,
            "hubId": hub_id,
            "requestId": request_id,
            "mapType": map_type,
            "commandKey": command_key,
            "topic": topic,
            "payload": payload,
        }
    )


@app.post("/api/fullstate/auto_map/stop")
def api_fullstate_auto_map_stop():
    body = request.get_json(force=True, silent=True) or {}
    hub_id = str(body.get("hubId") or body.get("hub_id") or "").strip()
    request_id = str(body.get("requestId") or "").strip()
    map_type = _normalize_auto_map_type(body.get("mapType") or body.get("map_type"))
    ts = now_ts()

    if not hub_id:
        return jsonify({"error": "hubId required"}), 400

    con = db_connect()
    target_request_id = request_id
    if not target_request_id:
        row = con.execute(
            """
            SELECT request_id
            FROM fullstate_auto_map
            WHERE hub_id=? AND map_type=? AND status=?
            ORDER BY updated_at DESC
            LIMIT 1
            """,
            (hub_id, map_type, AUTO_MAP_STATUS_WAITING),
        ).fetchone()
        if row:
            target_request_id = row["request_id"]

    if target_request_id:
        con.execute(
            """
            UPDATE fullstate_auto_map
            SET status=?, error=?, updated_at=?
            WHERE hub_id=? AND request_id=? AND map_type=? AND status=?
            """,
            (
                AUTO_MAP_STATUS_CANCELLED,
                "cancelled_by_user",
                ts,
                hub_id,
                target_request_id,
                map_type,
                AUTO_MAP_STATUS_WAITING,
            ),
        )
    con.commit()
    con.close()

    mqtt_request_id = target_request_id or f"stop-{uuid.uuid4().hex[:10]}"
    topic = f"smartir/{hub_id}/cmd/learn_stop"
    payload = {"requestId": mqtt_request_id}
    mqtt_publish(topic, payload)

    return jsonify(
        {
            "ok": True,
            "hubId": hub_id,
            "requestId": target_request_id,
            "mapType": map_type,
            "topic": topic,
            "payload": payload,
        }
    )


@app.get("/api/fullstate/auto_map/result")
def api_fullstate_auto_map_result():
    hub_id = str(request.args.get("hubId") or "").strip()
    request_id = str(request.args.get("requestId") or "").strip()
    map_type = _normalize_auto_map_type(request.args.get("mapType"))
    if not hub_id:
        return jsonify({"error": "hubId required"}), 400

    con = db_connect()
    if request_id:
        row = con.execute(
            """
            SELECT *
            FROM fullstate_auto_map
            WHERE hub_id=? AND request_id=? AND map_type=?
            LIMIT 1
            """,
            (hub_id, request_id, map_type),
        ).fetchone()
    else:
        row = con.execute(
            """
            SELECT *
            FROM fullstate_auto_map
            WHERE hub_id=? AND map_type=?
            ORDER BY updated_at DESC
            LIMIT 1
            """,
            (hub_id, map_type),
        ).fetchone()
    con.close()

    data = _format_auto_map_result(row)
    return jsonify(
        {
            "hubId": hub_id,
            "mapType": map_type,
            "requestId": data["requestId"] if data else (request_id or None),
            "data": data,
        }
    )


@app.post("/api/send")
def api_send():
    body = request.get_json(force=True, silent=True) or {}
    device_id = body.get("deviceId", "")
    command_key = body.get("commandKey", "")
    request_id = body.get("requestId") or f"req-{int(time.time() * 1000)}"
    ts = int(body.get("ts") or now_ts())
    body_extra = _normalize_extra_map(body.get("extra"))

    if not device_id or not command_key:
        return jsonify({"error": "deviceId and commandKey required"}), 400
    # Try send by stored command (raw/protocol)
    con = db_connect()
    _ensure_device_power_commands(con, device_id, ts=ts)
    hub_row = con.execute(
        "SELECT hub_id FROM devices WHERE device_id=?",
        (device_id,),
    ).fetchone()
    hub_id = hub_row["hub_id"] if hub_row and hub_row["hub_id"] else device_id
    row = con.execute(
        """
        SELECT ir_format, raw_data_json, protocol, nbits, address, command, value,
               freq_khz, repeat, mode, temp, fan, extra_json
        FROM device_commands WHERE device_id=? AND command_key=?
        """,
        (device_id, command_key),
    ).fetchone()
    con.close()

    if not row:
        return jsonify({"error": "commandKey not found"}), 404

    topic_suffix, payload = build_send_payload(row, request_id, command_key, ts)
    if body_extra:
        payload.update(body_extra)
    topic = f"smartir/{hub_id}/cmd/{topic_suffix}"
    mqtt_publish(topic, payload)
    return jsonify({"ok": True, "topic": topic, "payload": payload})


@app.post("/api/learn_start")
def api_learn_start():
    body = request.get_json(force=True, silent=True) or {}
    device_id = body.get("deviceId", "")
    command_key = body.get("commandKey", "")
    request_id = body.get("requestId") or f"req-{int(time.time() * 1000)}"

    if not device_id or not command_key:
        return jsonify({"error": "deviceId and commandKey required"}), 400

    con = db_connect()
    hub_row = con.execute(
        "SELECT hub_id FROM devices WHERE device_id=?",
        (device_id,),
    ).fetchone()
    hub_id = hub_row["hub_id"] if hub_row and hub_row["hub_id"] else device_id
    con.execute(
        """
        INSERT OR REPLACE INTO learn_requests(hub_id, device_id, command_key, request_id, updated_at)
        VALUES(?,?,?,?,?)
        """,
        (hub_id, device_id, command_key, request_id, now_ts()),
    )
    con.commit()
    con.close()

    topic = f"smartir/{hub_id}/cmd/learn_start"
    payload = {"requestId": request_id, "commandKey": command_key}
    mqtt_publish(topic, payload)
    return jsonify({"ok": True, "topic": topic, "payload": payload})


@app.post("/api/learn_stop")
def api_learn_stop():
    body = request.get_json(force=True, silent=True) or {}
    device_id = body.get("deviceId", "")
    request_id = body.get("requestId") or f"req-{int(time.time() * 1000)}"

    if not device_id:
        return jsonify({"error": "deviceId required"}), 400

    con = db_connect()
    hub_row = con.execute(
        "SELECT hub_id FROM devices WHERE device_id=?",
        (device_id,),
    ).fetchone()
    con.close()
    hub_id = hub_row["hub_id"] if hub_row and hub_row["hub_id"] else device_id
    topic = f"smartir/{hub_id}/cmd/learn_stop"
    payload = {"requestId": request_id}
    mqtt_publish(topic, payload)
    return jsonify({"ok": True, "topic": topic, "payload": payload})


@app.post("/api/send_learned")
def api_send_learned():
    body = request.get_json(force=True, silent=True) or {}
    device_id = body.get("deviceId", "")
    command_key = body.get("commandKey", "")
    request_id = body.get("requestId") or f"req-{int(time.time() * 1000)}"
    ts = int(body.get("ts") or now_ts())

    if not device_id or not command_key:
        return jsonify({"error": "deviceId and commandKey required"}), 400

    con = db_connect()
    hub_row = con.execute(
        "SELECT hub_id FROM devices WHERE device_id=?",
        (device_id,),
    ).fetchone()
    hub_id = hub_row["hub_id"] if hub_row and hub_row["hub_id"] else device_id
    row = con.execute(
        "SELECT ir_format, raw_data_json FROM device_commands WHERE device_id=? AND command_key=?",
        (device_id, command_key),
    ).fetchone()
    con.close()

    if not row:
        return jsonify({"error": "commandKey not found"}), 404

    if row["ir_format"] != "raw" or not row["raw_data_json"]:
        return jsonify({"error": "raw_data not available"}), 400

    raw_data = json.loads(row["raw_data_json"])
    if not isinstance(raw_data, list) or len(raw_data) == 0:
        return jsonify({"error": "raw_data empty"}), 400

    topic = f"smartir/{hub_id}/cmd/send_raw"
    payload = {
        "requestId": request_id,
        "commandKey": command_key,
        "ts": ts,
        "raw_data": raw_data,
    }
    mqtt_publish(topic, payload)
    return jsonify({"ok": True, "topic": topic, "payload": payload})


@app.post("/api/voice_map")
def api_voice_map_save():
    body = request.get_json(force=True, silent=True) or {}
    device_id = body.get("deviceId", "")
    voice_on_key = body.get("voiceOnCommandKey", "")
    voice_off_key = body.get("voiceOffCommandKey", "")
    request_id = body.get("requestId") or f"req-{int(time.time() * 1000)}"
    ts = int(body.get("ts") or now_ts())

    if not device_id or not voice_on_key or not voice_off_key:
        return (
            jsonify(
                {
                    "error": "deviceId, voiceOnCommandKey and voiceOffCommandKey required"
                }
            ),
            400,
        )

    con = db_connect()
    hub_row = con.execute(
        "SELECT hub_id FROM devices WHERE device_id=?",
        (device_id,),
    ).fetchone()
    if not hub_row:
        con.close()
        return jsonify({"error": "device not found"}), 404

    hub_id = hub_row["hub_id"] if hub_row["hub_id"] else device_id
    _ensure_device_power_commands(con, device_id, ts=ts)
    rows = con.execute(
        """
        SELECT command_key, ir_format, raw_data_json, protocol, nbits, address,
               command, value, freq_khz, repeat, mode, temp, fan, extra_json
        FROM device_commands
        WHERE device_id=? AND command_key IN (?, ?)
        """,
        (device_id, voice_on_key, voice_off_key),
    ).fetchall()
    command_map = {r["command_key"]: r for r in rows}

    def resolve_voice_alias(requested_key):
        if requested_key in command_map:
            return requested_key

        rows_all = con.execute(
            """
            SELECT command_key, ir_format, raw_data_json, protocol, nbits, address,
                   command, value, freq_khz, repeat, mode, temp, fan, extra_json
            FROM device_commands
            WHERE device_id=?
            """,
            (device_id,),
        ).fetchall()
        all_map = {r["command_key"]: r for r in rows_all}
        key_lc = (requested_key or "").strip().lower()

        def pick_first(candidates):
            for c in candidates:
                if c in all_map:
                    return c
            return None

        if key_lc in {"power_on", "on", "turn_on"}:
            resolved = pick_first(
                [
                    "power_on",
                    "turn_on",
                    "on",
                    "cool_24c_fan_auto",
                    "cool_25c_fan_auto",
                    "cool_26c_fan_auto",
                    "cool_23c_fan_auto",
                ]
            )
            if not resolved:
                for ck in all_map.keys():
                    if ck.startswith("cool_"):
                        resolved = ck
                        break
            if not resolved:
                for ck in all_map.keys():
                    if ck not in {"power_off", "turn_off", "off"}:
                        resolved = ck
                        break
            if resolved:
                command_map[resolved] = all_map[resolved]
                return resolved

        if key_lc in {"power_off", "off", "turn_off"}:
            resolved = pick_first(["power_off", "turn_off", "off"])
            if resolved:
                command_map[resolved] = all_map[resolved]
                return resolved

        return None

    resolved_on_key = resolve_voice_alias(voice_on_key)
    resolved_off_key = resolve_voice_alias(voice_off_key)
    missing = []
    if not resolved_on_key:
        missing.append(voice_on_key)
    if not resolved_off_key:
        missing.append(voice_off_key)
    if missing:
        con.close()
        return jsonify({"error": f"command not found: {', '.join(missing)}"}), 404

    def build_voice_payload(row, command_key):
        ir_format = row["ir_format"] or ""
        payload = {"commandKey": command_key}
        extra_payload = _decode_row_extra(row)

        if ir_format == "raw":
            raw_json = row["raw_data_json"]
            if not raw_json:
                return None, f"{command_key} raw_data missing"
            try:
                raw_data = json.loads(raw_json)
            except Exception:
                return None, f"{command_key} raw_data invalid json"
            if not isinstance(raw_data, list) or len(raw_data) == 0:
                return None, f"{command_key} raw_data empty"
            payload["raw_data"] = raw_data
            if row["freq_khz"] is not None:
                payload["freq_khz"] = row["freq_khz"]
            if row["repeat"] is not None:
                payload["repeat"] = row["repeat"]
            return payload, None

        if ir_format == "protocol":
            protocol = row["protocol"] or ""
            if not protocol:
                return None, f"{command_key} protocol missing"
            payload["protocol"] = protocol
            if row["nbits"] is not None:
                payload["nbits"] = row["nbits"]
            if row["address"] is not None:
                payload["address"] = row["address"]
            if row["command"] is not None:
                payload["command"] = row["command"]
            if row["value"] is not None:
                payload["value"] = row["value"]
            if row["mode"] is not None:
                payload["mode"] = row["mode"]
            if row["temp"] is not None:
                payload["temp"] = row["temp"]
            if row["fan"] is not None:
                payload["fan"] = row["fan"]
            if row["freq_khz"] is not None:
                payload["freq_khz"] = row["freq_khz"]
            if row["repeat"] is not None:
                payload["repeat"] = row["repeat"]
            if extra_payload:
                payload.update(extra_payload)
            if (
                row["value"] is None
                and row["address"] is None
                and row["command"] is None
                and row["mode"] is None
                and row["temp"] is None
                and row["fan"] is None
                and not extra_payload
            ):
                return None, f"{command_key} protocol payload missing"
            return payload, None

        return None, f"{command_key} unsupported ir_format={ir_format}"

    voice_on_payload, err_on = build_voice_payload(
        command_map[resolved_on_key], resolved_on_key
    )
    if err_on:
        con.close()
        return jsonify({"error": err_on}), 400

    voice_off_payload, err_off = build_voice_payload(
        command_map[resolved_off_key], resolved_off_key
    )
    if err_off:
        con.close()
        return jsonify({"error": err_off}), 400

    con.execute(
        """
        INSERT OR REPLACE INTO voice_map(hub_id, device_id, voice_on_key, voice_off_key, updated_at)
        VALUES(?,?,?,?,?)
        """,
        (hub_id, device_id, resolved_on_key, resolved_off_key, ts),
    )
    con.commit()
    con.close()

    topic = f"smartir/{hub_id}/cmd/voice_map"
    payload = {
        "requestId": request_id,
        "ts": ts,
        "voiceOn": voice_on_payload,
        "voiceOff": voice_off_payload,
    }
    mqtt_publish(topic, payload)

    return jsonify(
        {
            "ok": True,
            "hubId": hub_id,
            "requestId": request_id,
            "mapping": {
                "deviceId": device_id,
                "voiceOnCommandKey": resolved_on_key,
                "voiceOffCommandKey": resolved_off_key,
                "updated_at": ts,
            },
        }
    )


@app.get("/api/voice_map")
def api_voice_map_get():
    hub_id = request.args.get("hubId", "")
    if not hub_id:
        return jsonify({"error": "hubId required"}), 400

    con = db_connect()
    row = con.execute(
        """
        SELECT hub_id, device_id, voice_on_key, voice_off_key, updated_at
        FROM voice_map
        WHERE hub_id=?
        """,
        (hub_id,),
    ).fetchone()
    con.close()

    if not row:
        return jsonify({"hubId": hub_id, "data": None})

    return jsonify(
        {
            "hubId": hub_id,
            "data": {
                "deviceId": row["device_id"],
                "voiceOnCommandKey": row["voice_on_key"],
                "voiceOffCommandKey": row["voice_off_key"],
                "updated_at": row["updated_at"],
            },
        }
    )


@app.get("/api/ack")
def api_ack():
    device_id = request.args.get("deviceId", "")
    if not device_id:
        return jsonify({"error": "deviceId required"}), 400

    con = db_connect()
    row = con.execute(
        "SELECT payload, updated_at FROM ack WHERE device_id=?",
        (device_id,),
    ).fetchone()
    con.close()

    if not row:
        return jsonify({"deviceId": device_id, "data": None})

    try:
        data = json.loads(row["payload"])
    except Exception:
        data = row["payload"]

    return jsonify({"deviceId": device_id, "data": data, "updated_at": row["updated_at"]})


@app.get("/api/ack/request")
def api_ack_by_request():
    device_id = request.args.get("deviceId", "")
    request_id = request.args.get("requestId", "")
    if not device_id or not request_id:
        return jsonify({"error": "deviceId and requestId required"}), 400

    con = db_connect()
    row = con.execute(
        "SELECT payload, updated_at FROM ack_history WHERE hub_id=? AND request_id=?",
        (device_id, request_id),
    ).fetchone()
    con.close()

    if not row:
        return jsonify(
            {
                "deviceId": device_id,
                "requestId": request_id,
                "data": None,
            }
        )

    try:
        data = json.loads(row["payload"])
    except Exception:
        data = row["payload"]

    return jsonify(
        {
            "deviceId": device_id,
            "requestId": request_id,
            "data": data,
            "updated_at": row["updated_at"],
        }
    )


@app.get("/api/learn_result")
def api_learn_result():
    device_id = request.args.get("deviceId", "")
    if not device_id:
        return jsonify({"error": "deviceId required"}), 400

    con = db_connect()
    row = con.execute(
        "SELECT payload, updated_at FROM learn_result WHERE device_id=? ORDER BY updated_at DESC LIMIT 1",
        (device_id,),
    ).fetchone()
    con.close()

    if not row:
        return jsonify({"deviceId": device_id, "data": None})

    try:
        data = json.loads(row["payload"])
    except Exception:
        data = row["payload"]

    return jsonify({"deviceId": device_id, "data": data, "updated_at": row["updated_at"]})


@app.get("/api/commands")
def api_commands():
    device_id = request.args.get("deviceId", "")
    if not device_id:
        return jsonify({"error": "deviceId required"}), 400

    con = db_connect()
    _ensure_device_power_commands(con, device_id)
    rows = con.execute(
        "SELECT command_key, updated_at, source, ir_format FROM device_commands WHERE device_id=? ORDER BY updated_at DESC",
        (device_id,),
    ).fetchall()
    con.close()

    items = [
        {
            "commandKey": r["command_key"],
            "updated_at": r["updated_at"],
            "source": r["source"],
            "irFormat": r["ir_format"],
        }
        for r in rows
    ]
    return jsonify({"deviceId": device_id, "items": items})


@app.get("/api/ir_hubs")
def api_ir_hubs():
    con = db_connect()
    rows = con.execute(
        "SELECT hub_id, name, mqtt_topic, last_seen, status_payload FROM ir_hubs WHERE added=1 ORDER BY last_seen DESC"
    ).fetchall()
    con.close()

    now = now_ts()
    items = []
    for r in rows:
        last_seen = r["last_seen"] or 0
        online = last_seen > 0 and (now - last_seen) <= OFFLINE_SECS
        status = None
        if r["status_payload"]:
            try:
                status = json.loads(r["status_payload"])
            except Exception:
                status = r["status_payload"]
        items.append(
            {
                "hubId": r["hub_id"],
                "hub_id": r["hub_id"],
                "name": r["name"],
                "mqtt_topic": r["mqtt_topic"],
                "last_seen": None if last_seen <= 0 else last_seen,
                "online": online,
                "status": status,
            }
        )
    return jsonify({"items": items, "offline_secs": OFFLINE_SECS})


@app.get("/api/ir_hubs/scan")
def api_ir_hubs_scan():
    include_added = (
        str(request.args.get("includeAdded") or request.args.get("include_added") or "0")
        .strip()
        .lower()
        in ("1", "true", "yes")
    )
    now = now_ts()
    cutoff = now - OFFLINE_SECS

    con = db_connect()
    if include_added:
        rows = con.execute(
            """
            SELECT hub_id, name, mqtt_topic, last_seen, status_payload, added
            FROM ir_hubs
            WHERE last_seen >= ?
            ORDER BY last_seen DESC
            """,
            (cutoff,),
        ).fetchall()
    else:
        rows = con.execute(
            """
            SELECT hub_id, name, mqtt_topic, last_seen, status_payload, added
            FROM ir_hubs
            WHERE last_seen >= ? AND added=0
            ORDER BY last_seen DESC
            """,
            (cutoff,),
        ).fetchall()
    con.close()

    items = []
    for r in rows:
        last_seen = r["last_seen"] or 0
        online = last_seen > 0 and (now - last_seen) <= OFFLINE_SECS
        status = None
        if r["status_payload"]:
            try:
                status = json.loads(r["status_payload"])
            except Exception:
                status = r["status_payload"]
        items.append(
            {
                "hubId": r["hub_id"],
                "hub_id": r["hub_id"],
                "name": r["name"],
                "mqtt_topic": r["mqtt_topic"],
                "last_seen": None if last_seen <= 0 else last_seen,
                "online": online,
                "status": status,
                "added": bool(r["added"]),
            }
        )

    return jsonify({"items": items, "offline_secs": OFFLINE_SECS})


@app.post("/api/ir_hubs")
def api_ir_hubs_create():
    body = request.get_json(force=True, silent=True) or {}
    hub_id = body.get("hubId") or body.get("hub_id") or ""
    mqtt_topic = body.get("mqttTopic") or body.get("mqtt_topic") or ""
    name = body.get("name", "")

    if not hub_id:
        return jsonify({"error": "hubId required"}), 400

    con = db_connect()
    cur = con.cursor()

    existing = cur.execute(
        "SELECT last_seen, status_payload FROM ir_hubs WHERE hub_id=? LIMIT 1",
        (hub_id,),
    ).fetchone()

    if existing:
        last_seen = existing["last_seen"] or 0
        cur.execute(
            "UPDATE ir_hubs SET name=?, mqtt_topic=?, added=1 WHERE hub_id=?",
            (name, mqtt_topic, hub_id),
        )
    else:
        # Keep last_seen=0 until we actually see telemetry from MQTT.
        last_seen = 0
        cur.execute(
            """
            INSERT INTO ir_hubs(hub_id, name, mqtt_topic, last_seen, status_payload, added)
            VALUES(?,?,?,?,?,?)
            """,
            (hub_id, name, mqtt_topic, last_seen, None, 1),
        )
    con.commit()
    con.close()
    return jsonify(
        {
            "hubId": hub_id,
            "name": name,
            "mqtt_topic": mqtt_topic,
            "last_seen": None if last_seen <= 0 else last_seen,
        }
    )


@app.delete("/api/ir_hubs/<hub_id>")
def api_ir_hubs_delete(hub_id: str):
    hub_id = (hub_id or "").strip()
    if not hub_id:
        return jsonify({"error": "hubId required"}), 400

    pseudo_device_id = f"{AUTO_MAP_DEVICE_PREFIX}{hub_id}"

    con = db_connect()
    cur = con.cursor()
    rows = cur.execute(
        "SELECT device_id FROM devices WHERE hub_id=?",
        (hub_id,),
    ).fetchall()
    device_ids = [r["device_id"] for r in rows if r["device_id"]]

    for device_id in device_ids:
        cur.execute("DELETE FROM devices WHERE device_id=?", (device_id,))
        cur.execute("DELETE FROM device_commands WHERE device_id=?", (device_id,))
        cur.execute("DELETE FROM device_button_map WHERE device_id=?", (device_id,))
        cur.execute("DELETE FROM voice_map WHERE device_id=?", (device_id,))
        cur.execute("DELETE FROM ack WHERE device_id=?", (device_id,))
        cur.execute("DELETE FROM learn_result WHERE device_id=?", (device_id,))

    cur.execute("DELETE FROM ir_hubs WHERE hub_id=?", (hub_id,))
    cur.execute("DELETE FROM learn_requests WHERE hub_id=?", (hub_id,))
    cur.execute("DELETE FROM fullstate_auto_map WHERE hub_id=?", (hub_id,))
    cur.execute("DELETE FROM voice_map WHERE hub_id=?", (hub_id,))
    cur.execute("DELETE FROM ack_history WHERE hub_id=?", (hub_id,))
    cur.execute("DELETE FROM ack WHERE device_id=?", (hub_id,))
    cur.execute("DELETE FROM learn_result WHERE device_id=?", (hub_id,))
    cur.execute("DELETE FROM devices WHERE device_id=?", (pseudo_device_id,))
    cur.execute("DELETE FROM device_commands WHERE device_id=?", (pseudo_device_id,))
    cur.execute("DELETE FROM device_button_map WHERE device_id=?", (pseudo_device_id,))
    cur.execute("DELETE FROM ack WHERE device_id=?", (pseudo_device_id,))
    cur.execute("DELETE FROM learn_result WHERE device_id=?", (pseudo_device_id,))

    con.commit()
    con.close()
    return jsonify({"ok": True, "hubId": hub_id, "deletedDevices": device_ids})


@app.get("/api/devices")
def api_devices():
    hub_id = request.args.get("hubId", "")
    device_id = request.args.get("deviceId", "")
    con = db_connect()
    q = """
        SELECT d.device_id, d.name, d.type, d.room, d.preset_id, d.hub_id,
               d.last_seen, d.status_payload,
               h.last_seen AS hub_last_seen, h.status_payload AS hub_status
        FROM devices d
        LEFT JOIN ir_hubs h ON h.hub_id = d.hub_id
        WHERE 1=1
    """
    params = []
    if hub_id:
        q += " AND d.hub_id=?"
        params.append(hub_id)
    if device_id:
        q += " AND d.device_id=?"
        params.append(device_id)
    q += " ORDER BY COALESCE(h.last_seen, d.last_seen) DESC"
    rows = con.execute(q, params).fetchall()
    con.close()

    now = now_ts()
    items = []
    for r in rows:
        last_seen = r["hub_last_seen"] if r["hub_last_seen"] else r["last_seen"]
        online = last_seen is not None and (now - last_seen) <= OFFLINE_SECS
        status_payload = r["hub_status"] if r["hub_status"] else r["status_payload"]
        status = None
        if status_payload:
            try:
                status = json.loads(status_payload)
            except Exception:
                status = status_payload
        items.append(
            {
                "deviceId": r["device_id"],
                "name": r["name"],
                "type": r["type"],
                "room": r["room"],
                "presetId": r["preset_id"],
                "hubId": r["hub_id"] or r["device_id"],
                "last_seen": last_seen,
                "online": online,
                "status": status,
            }
        )
    return jsonify({"items": items, "offline_secs": OFFLINE_SECS})


@app.patch("/api/devices/<device_id>")
def api_update_device(device_id: str):
    body = request.get_json(force=True, silent=True) or {}
    name = body.get("name")
    room = body.get("room")

    fields = []
    params = []
    if name is not None:
        fields.append("name=?")
        params.append(name)
    if room is not None:
        fields.append("room=?")
        params.append(room)

    if not fields:
        return jsonify({"error": "name or room required"}), 400

    con = db_connect()
    con.execute(
        f"UPDATE devices SET {', '.join(fields)} WHERE device_id=?",
        (*params, device_id),
    )
    con.commit()
    con.close()
    return jsonify({"ok": True, "deviceId": device_id})


@app.delete("/api/devices/<device_id>")
def api_delete_device(device_id: str):
    con = db_connect()
    cur = con.cursor()
    cur.execute("DELETE FROM devices WHERE device_id=?", (device_id,))
    cur.execute("DELETE FROM device_commands WHERE device_id=?", (device_id,))
    cur.execute("DELETE FROM device_button_map WHERE device_id=?", (device_id,))
    cur.execute("DELETE FROM voice_map WHERE device_id=?", (device_id,))
    cur.execute("DELETE FROM ack WHERE device_id=?", (device_id,))
    cur.execute("DELETE FROM learn_result WHERE device_id=?", (device_id,))
    con.commit()
    con.close()
    return jsonify({"ok": True, "deviceId": device_id})


@app.get("/api/devices/<device_id>/button_map")
def api_device_button_map(device_id: str):
    con = db_connect()
    rows = con.execute(
        """
        SELECT dbm.button_key, dbm.command_key, dc.source, dc.updated_at
        FROM device_button_map dbm
        LEFT JOIN device_commands dc
          ON dc.device_id=dbm.device_id AND dc.command_key=dbm.command_key
        WHERE dbm.device_id=?
        """,
        (device_id,),
    ).fetchall()
    con.close()
    items = [
        {
            "buttonKey": r["button_key"],
            "commandKey": r["command_key"],
            "source": r["source"],
            "updated_at": r["updated_at"],
        }
        for r in rows
    ]
    return jsonify({"deviceId": device_id, "items": items})


@app.put("/api/devices/<device_id>/button_map")
def api_device_button_map_put(device_id: str):
    body = request.get_json(force=True, silent=True) or {}
    button_key = body.get("buttonKey", "")
    command_key = body.get("commandKey", "")

    if not button_key:
        return jsonify({"error": "buttonKey required"}), 400

    con = db_connect()
    cur = con.cursor()
    if not command_key:
        cur.execute(
            "DELETE FROM device_button_map WHERE device_id=? AND button_key=?",
            (device_id, button_key),
        )
        con.commit()
        con.close()
        return jsonify({"ok": True, "deviceId": device_id, "buttonKey": button_key})

    cur.execute(
        """
        INSERT OR REPLACE INTO device_button_map(device_id, button_key, command_key)
        VALUES(?,?,?)
        """,
        (device_id, button_key, command_key),
    )
    con.commit()
    con.close()
    return jsonify(
        {
            "ok": True,
            "deviceId": device_id,
            "buttonKey": button_key,
            "commandKey": command_key,
        }
    )


@app.get("/api/presets")
def api_presets():
    typ = request.args.get("type", "")
    brand = request.args.get("brand", "")
    layout_version = request.args.get("layoutVersion", "")
    con = db_connect()
    q = "SELECT id, type, brand, model, display_name, layout_version FROM presets WHERE 1=1"
    params = []
    if typ:
        q += " AND type=?"
        params.append(typ)
    if brand:
        q += " AND brand=?"
        params.append(brand)
    if layout_version:
        q += " AND layout_version=?"
        params.append(layout_version)
    rows = con.execute(q, params).fetchall()
    con.close()
    items = [dict(r) for r in rows]
    return jsonify({"items": items})


@app.get("/api/presets/<int:preset_id>")
def api_preset_detail(preset_id: int):
    con = db_connect()
    preset = con.execute(
        "SELECT id, type, brand, model, display_name, layout_version FROM presets WHERE id=?",
        (preset_id,),
    ).fetchone()
    if not preset:
        con.close()
        return jsonify({"error": "preset not found"}), 404
    commands = con.execute(
        """
        SELECT button_key, label_vi, ir_format, protocol, nbits, address, command, value,
               raw_data_json, state_hex, freq_khz, repeat, mode, temp, fan, extra_json
        FROM preset_commands WHERE preset_id=?
        """,
        (preset_id,),
    ).fetchall()
    fullstate_meta = None
    if preset["layout_version"] == "full_state_v1":
        fullstate_meta = get_fullstate_meta_for_model(preset["model"])
    con.close()
    return jsonify(
        {
            "preset": dict(preset),
            "commands": [dict(r) for r in commands],
            "fullstate_meta": fullstate_meta,
        }
    )


@app.post("/api/devices")
def api_create_device():
    body = request.get_json(force=True, silent=True) or {}
    device_id = body.get("deviceId") or body.get("device_id") or ""
    name = body.get("name", "")
    typ = body.get("type", "")
    room = body.get("room", "")
    preset_id = body.get("presetId")
    hub_id = body.get("hubId") or body.get("hub_id") or ""

    if not hub_id and device_id:
        hub_id = device_id

    ts = now_ts()
    if not device_id and hub_id:
        device_id = f"{hub_id}_{ts}"

    if not device_id or not typ or not hub_id:
        return jsonify({"error": "deviceId, hubId and type required"}), 400

    con = db_connect()
    cur = con.cursor()
    cur.execute(
        """
        INSERT OR IGNORE INTO ir_hubs(hub_id, name, mqtt_topic, last_seen, status_payload)
        VALUES(?,?,?,?,?)
        """,
        (hub_id, None, None, ts, None),
    )
    cur.execute(
        """
        INSERT OR REPLACE INTO devices(device_id, name, type, room, preset_id, hub_id, last_seen, status_payload)
        VALUES(?,?,?,?,?,?,?,?)
        """,
        (device_id, name, typ, room, preset_id, hub_id, ts, None),
    )

    if preset_id:
        preset_cmds = cur.execute(
            "SELECT * FROM preset_commands WHERE preset_id=?",
            (preset_id,),
        ).fetchall()
        for r in preset_cmds:
            cur.execute(
                """
                INSERT OR REPLACE INTO device_commands(
                  device_id, command_key, source, ir_format, protocol, nbits, address, command, value,
                  raw_data_json, state_hex, freq_khz, repeat, mode, temp, fan, extra_json, updated_at
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    device_id,
                    r["button_key"],
                    "preset",
                    r["ir_format"],
                    r["protocol"],
                    r["nbits"],
                    r["address"],
                    r["command"],
                    r["value"],
                    r["raw_data_json"],
                    r["state_hex"],
                    r["freq_khz"],
                    r["repeat"],
                    r["mode"],
                    r["temp"],
                    r["fan"],
                    r["extra_json"],
                    ts,
                ),
            )
            cur.execute(
                """
                INSERT OR REPLACE INTO device_button_map(device_id, button_key, command_key)
                VALUES(?,?,?)
                """,
                (device_id, r["button_key"], r["button_key"]),
            )

    con.commit()
    con.close()
    return jsonify({"ok": True, "deviceId": device_id, "hubId": hub_id})


@app.post("/api/devices/custom")
def api_create_device_custom():
    body = request.get_json(force=True, silent=True) or {}
    device_id = body.get("deviceId") or body.get("device_id") or ""
    name = body.get("name", "")
    typ = body.get("type", "")
    room = body.get("room", "")
    hub_id = body.get("hubId") or body.get("hub_id") or ""

    if not hub_id and device_id:
        hub_id = device_id

    ts = now_ts()
    if not device_id and hub_id:
        device_id = f"{hub_id}_{ts}"

    if not device_id or not typ or not hub_id:
        return jsonify({"error": "deviceId, hubId and type required"}), 400

    con = db_connect()
    con.execute(
        """
        INSERT OR IGNORE INTO ir_hubs(hub_id, name, mqtt_topic, last_seen, status_payload)
        VALUES(?,?,?,?,?)
        """,
        (hub_id, None, None, ts, None),
    )
    con.execute(
        """
        INSERT OR REPLACE INTO devices(device_id, name, type, room, preset_id, hub_id, last_seen, status_payload)
        VALUES(?,?,?,?,?,?,?,?)
        """,
        (device_id, name, typ, room, None, hub_id, ts, None),
    )
    con.commit()
    con.close()
    return jsonify({"ok": True, "deviceId": device_id, "hubId": hub_id})


# Backward-compatible endpoints (as per design spec)
@app.post("/api/device_from_preset")
def api_create_device_from_preset_alias():
    return api_create_device()


@app.post("/api/device_custom")
def api_create_device_custom_alias():
    return api_create_device_custom()


@app.post("/api/send_button")
def api_send_button():
    body = request.get_json(force=True, silent=True) or {}
    device_id = body.get("deviceId", "")
    button_key = body.get("buttonKey", "")
    request_id = body.get("requestId") or f"req-{int(time.time() * 1000)}"
    ts = int(body.get("ts") or now_ts())
    body_extra = _normalize_extra_map(body.get("extra"))

    if not device_id or not button_key:
        return jsonify({"error": "deviceId and buttonKey required"}), 400

    con = db_connect()
    hub_row = con.execute(
        "SELECT hub_id FROM devices WHERE device_id=?",
        (device_id,),
    ).fetchone()
    hub_id = hub_row["hub_id"] if hub_row and hub_row["hub_id"] else device_id
    row = con.execute(
        """
        SELECT dc.ir_format, dc.raw_data_json, dc.protocol, dc.nbits, dc.address,
               dc.command, dc.value, dc.freq_khz, dc.repeat, dc.mode, dc.temp,
               dc.fan, dc.extra_json, dbm.command_key
        FROM device_button_map dbm
        JOIN device_commands dc
          ON dc.device_id=dbm.device_id AND dc.command_key=dbm.command_key
        WHERE dbm.device_id=? AND dbm.button_key=?
        """,
        (device_id, button_key),
    ).fetchone()
    con.close()

    if not row:
        return jsonify({"error": "mapping not found"}), 404

    command_key = row["command_key"]
    topic_suffix, payload = build_send_payload(row, request_id, command_key, ts)
    if body_extra:
        payload.update(body_extra)
    topic = f"smartir/{hub_id}/cmd/{topic_suffix}"
    mqtt_publish(topic, payload)
    return jsonify({"ok": True, "topic": topic, "payload": payload})


# ================== OTA Endpoints ==================

def get_file_md5(filepath):
    """Tính MD5 hash của file"""
    hash_md5 = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()


@app.route("/api/ota/upload", methods=["POST"])
def ota_upload():
    """
    Upload firmware file lên server
    POST /api/ota/upload
    Form-data: file=firmware.bin, version=1.0.0 (optional)
    """
    if "file" not in request.files:
        return jsonify({"success": False, "error": "No file provided"}), 400

    file = request.files["file"]
    version = request.form.get("version", "latest")

    if file.filename == "":
        return jsonify({"success": False, "error": "No file selected"}), 400

    if not file.filename.endswith(".bin"):
        return jsonify({"success": False, "error": "Only .bin files allowed"}), 400

    # Lưu file với tên theo version
    filename = f"firmware_v{version}.bin"
    filepath = os.path.join(FIRMWARE_FOLDER, secure_filename(filename))
    file.save(filepath)

    # Tính MD5 để verify
    md5_hash = get_file_md5(filepath)
    file_size = os.path.getsize(filepath)

    return jsonify({
        "success": True,
        "filename": filename,
        "version": version,
        "size": file_size,
        "md5": md5_hash,
        "download_url": f"/api/ota/download/{filename}"
    })


@app.route("/api/ota/download/<filename>", methods=["GET"])
def ota_download(filename):
    """
    ESP32 gọi endpoint này để tải firmware
    GET /api/ota/download/firmware_v1.0.0.bin
    """
    filepath = os.path.join(FIRMWARE_FOLDER, secure_filename(filename))

    if not os.path.exists(filepath):
        return jsonify({"error": "Firmware not found"}), 404

    return send_file(
        filepath,
        mimetype="application/octet-stream",
        as_attachment=True,
        download_name=filename
    )


@app.route("/api/ota/download/latest", methods=["GET"])
def ota_download_latest():
    """
    Tải firmware version mới nhất
    GET /api/ota/download/latest
    """
    files = [f for f in os.listdir(FIRMWARE_FOLDER) if f.endswith(".bin")]
    if not files:
        return jsonify({"error": "No firmware available"}), 404

    latest = max(files, key=lambda f: os.path.getmtime(os.path.join(FIRMWARE_FOLDER, f)))
    filepath = os.path.join(FIRMWARE_FOLDER, latest)

    return send_file(
        filepath,
        mimetype="application/octet-stream",
        as_attachment=True,
        download_name=latest
    )


@app.route("/api/ota/list", methods=["GET"])
def ota_list():
    """
    Liệt kê các firmware có sẵn
    GET /api/ota/list
    """
    files = []
    for filename in os.listdir(FIRMWARE_FOLDER):
        if filename.endswith(".bin"):
            filepath = os.path.join(FIRMWARE_FOLDER, filename)
            files.append({
                "filename": filename,
                "size": os.path.getsize(filepath),
                "md5": get_file_md5(filepath),
                "modified": os.path.getmtime(filepath)
            })

    # Sắp xếp theo thời gian mới nhất
    files.sort(key=lambda x: x["modified"], reverse=True)
    return jsonify({"success": True, "files": files})


@app.route("/api/ota/trigger/<device_id>", methods=["POST"])
def ota_trigger(device_id):
    """
    Gửi lệnh OTA đến device qua MQTT
    POST /api/ota/trigger/ir_hub_001
    Body: {"version": "1.0.0"} hoặc {"filename": "firmware_v1.0.0.bin"}
    Optional override:
      - server_url: "http://13.239.118.81" (preferred)
      - server_ip + server_port (+ server_proto)
    """
    data = request.get_json() or {}

    # Xác định file firmware
    if "filename" in data:
        filename = data["filename"]
    elif "version" in data:
        filename = f"firmware_v{data['version']}.bin"
    else:
        filename = None  # Sẽ dùng latest

    # Kiểm tra file tồn tại
    if filename:
        filepath = os.path.join(FIRMWARE_FOLDER, secure_filename(filename))
        if not os.path.exists(filepath):
            return jsonify({"success": False, "error": f"Firmware {filename} not found"}), 404
        download_path = f"/api/ota/download/{filename}"
    else:
        # Tìm firmware mới nhất
        files = [f for f in os.listdir(FIRMWARE_FOLDER) if f.endswith(".bin")]
        if not files:
            return jsonify({"success": False, "error": "No firmware available"}), 404
        filename = max(files, key=lambda f: os.path.getmtime(os.path.join(FIRMWARE_FOLDER, f)))
        filepath = os.path.join(FIRMWARE_FOLDER, filename)
        download_path = f"/api/ota/download/{filename}"

    # Lấy MD5 của firmware
    md5_hash = get_file_md5(filepath)

    # Tạo URL OTA tải firmware.
    # Ưu tiên server_url do client truyền vào để tránh sai host/port khi đi qua proxy/nginx.
    server_url = (data.get("server_url") or "").strip()
    if server_url:
        base_url = server_url.rstrip("/")
    else:
        server_proto = (
            (data.get("server_proto") or "").strip()
            or request.headers.get("X-Forwarded-Proto", "").strip()
            or request.scheme
            or "http"
        )
        server_proto = server_proto.lower()
        if server_proto not in ("http", "https"):
            server_proto = "http"

        if data.get("server_ip"):
            server_ip = str(data["server_ip"]).strip()
            server_port = str(
                data.get("server_port")
                or ("443" if server_proto == "https" else "80")
            ).strip()
            host_part = f"{server_ip}:{server_port}"
        else:
            # request.host / X-Forwarded-Host đã bao gồm port nếu cần
            host_part = (
                request.headers.get("X-Forwarded-Host", "").strip()
                or request.host
            )

        base_url = f"{server_proto}://{host_part}"

    full_url = f"{base_url}{download_path}"

    # Tạo request_id
    request_id = f"ota-{uuid.uuid4().hex[:8]}"

    # Gửi MQTT command
    topic = f"smartir/{device_id}/cmd/ota"
    payload = {
        "requestId": request_id,
        "url": full_url,
        "md5": md5_hash
    }

    mqtt_publish(topic, payload)

    return jsonify({
        "success": True,
        "request_id": request_id,
        "device_id": device_id,
        "firmware_url": full_url,
        "firmware_file": filename,
        "md5": md5_hash
    })


@app.route("/api/ota/delete/<filename>", methods=["DELETE"])
def ota_delete(filename):
    """
    Xóa firmware file
    DELETE /api/ota/delete/firmware_v1.0.0.bin
    """
    filepath = os.path.join(FIRMWARE_FOLDER, secure_filename(filename))

    if not os.path.exists(filepath):
        return jsonify({"success": False, "error": "File not found"}), 404

    os.remove(filepath)
    return jsonify({"success": True, "deleted": filename})


_BOOTSTRAPPED = False


def bootstrap():
    global _BOOTSTRAPPED
    if _BOOTSTRAPPED:
        return
    _BOOTSTRAPPED = True
    if AUTO_INIT_DB:
        init_db()
    if AUTO_START_MQTT:
        start_mqtt()


if AUTO_BOOTSTRAP:
    bootstrap()


if __name__ == "__main__":
    bootstrap()
    app.run(
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "0") == "1",
        use_reloader=False,
    )
