# -*- coding: utf-8 -*-
"""Full-state preset data loader for AC protocols."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


_BASE_DIR = Path(__file__).resolve().parent
_DATA_DIR = _BASE_DIR / "ac_presets_v2"
_POWER_ON_KEYS = ("power_on", "turn_on", "on")
_POWER_OFF_KEYS = ("power_off", "turn_off", "off")
_PREFERRED_POWER_SOURCE_KEYS = (
    "cool_24c_fan_auto",
    "cool_25c_fan_auto",
    "cool_26c_fan_auto",
    "auto_24c_fan_auto",
    "auto_25c_fan_auto",
    "heat_24c_fan_auto",
)


def _as_str(value: Any, default: str = "") -> str:
    if value is None:
        return default
    text = str(value).strip()
    return text or default


def _normalize_brands(raw_brands: Any, fallback: str) -> list[str]:
    items = raw_brands if isinstance(raw_brands, list) else []
    normalized: list[str] = []
    seen: set[str] = set()
    for item in items:
        brand = _as_str(item)
        if not brand:
            continue
        key = brand.casefold()
        if key in seen:
            continue
        seen.add(key)
        normalized.append(brand)
    if not normalized:
        normalized.append(fallback)
    return normalized


def _normalize_command(command_key: str, cmd: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(cmd)
    normalized["label_vi"] = _as_str(cmd.get("label_vi"), command_key)
    return normalized


def _normalize_key_name(value: Any) -> str:
    token = _as_str(value).casefold()
    return token.replace("-", "_").replace(" ", "_")


def _pick_existing_command_key(
    commands: dict[str, dict[str, Any]], candidates: tuple[str, ...]
) -> str | None:
    for candidate in candidates:
        if candidate in commands:
            return candidate

    normalized_map = {_normalize_key_name(key): key for key in commands.keys()}
    for candidate in candidates:
        resolved = normalized_map.get(_normalize_key_name(candidate))
        if resolved:
            return resolved
    return None


def _pick_power_source_command(
    commands: dict[str, Any],
) -> tuple[str, dict[str, Any]] | tuple[None, None]:
    if not isinstance(commands, dict):
        return None, None

    for key in _PREFERRED_POWER_SOURCE_KEYS:
        cmd = commands.get(key)
        if isinstance(cmd, dict):
            return key, cmd

    preferred_prefixes = ("cool_", "auto_", "heat_", "dry_", "fan_")
    for key, cmd in commands.items():
        if not isinstance(cmd, dict):
            continue
        if key.startswith(preferred_prefixes):
            return key, cmd

    for key, cmd in commands.items():
        if isinstance(cmd, dict):
            return key, cmd
    return None, None


def _build_synth_power_command(
    command_key: str,
    source_cmd: dict[str, Any],
) -> dict[str, Any]:
    synthesized = dict(source_cmd)
    synthesized["label_vi"] = "Bat nguon" if command_key == "power_on" else "Tat nguon"
    synthesized["power"] = command_key == "power_on"
    return synthesized


def _extract_feature_power_values(payload: dict[str, Any]) -> tuple[Any, Any]:
    features = payload.get("features")
    if not isinstance(features, dict):
        return None, None
    power = features.get("power")
    if not isinstance(power, dict):
        return None, None
    values = power.get("values")
    if not isinstance(values, dict):
        return None, None

    on_value = None
    off_value = None
    normalized_values = {_normalize_key_name(k): v for k, v in values.items()}

    for key in ("on", "true", "enabled", "1"):
        token = _normalize_key_name(key)
        if token in normalized_values:
            on_value = normalized_values[token]
            break

    for key in ("off", "false", "disabled", "0"):
        token = _normalize_key_name(key)
        if token in normalized_values:
            off_value = normalized_values[token]
            break

    return on_value, off_value


def _build_state_power_commands(payload: dict[str, Any]) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    _, source_cmd = _pick_power_source_command(payload.get("commands") or {})
    if source_cmd is None:
        return None, None

    on_value, off_value = _extract_feature_power_values(payload)

    power_on_cmd = dict(source_cmd)
    power_on_cmd["label_vi"] = "Bat nguon"
    if on_value is not None:
        power_on_cmd["power"] = on_value

    power_off_cmd = dict(source_cmd)
    power_off_cmd["label_vi"] = "Tat nguon"
    power_off_cmd["power"] = False if off_value is None else off_value

    return power_on_cmd, power_off_cmd


def _ensure_power_commands(payload: dict[str, Any], commands: dict[str, dict[str, Any]]) -> None:
    if not commands:
        return

    payload_type = _normalize_key_name(payload.get("type"))
    if payload_type == "state":
        power_on_cmd, power_off_cmd = _build_state_power_commands(payload)
        if power_on_cmd is not None:
            commands["power_on"] = _normalize_command("power_on", power_on_cmd)
        if power_off_cmd is not None:
            commands["power_off"] = _normalize_command("power_off", power_off_cmd)
        if "power_on" in commands and "power_off" in commands:
            return

    existing_on = _pick_existing_command_key(commands, _POWER_ON_KEYS)
    existing_off = _pick_existing_command_key(commands, _POWER_OFF_KEYS)

    if "power_on" not in commands and existing_on:
        commands["power_on"] = _normalize_command("power_on", commands[existing_on])
    if "power_off" not in commands and existing_off:
        commands["power_off"] = _normalize_command("power_off", commands[existing_off])

    if "power_on" in commands and "power_off" in commands:
        return

    source_key, source_cmd = _pick_power_source_command(payload.get("commands") or {})
    if source_cmd is None:
        source_key, source_cmd = _pick_power_source_command(commands)
    if source_cmd is None:
        return

    if "power_on" not in commands:
        commands["power_on"] = _normalize_command(
            "power_on",
            _build_synth_power_command("power_on", source_cmd),
        )

    if "power_off" not in commands:
        commands["power_off"] = _normalize_command(
            "power_off",
            _build_synth_power_command("power_off", source_cmd),
        )


def _build_preset_from_payload(source_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    protocol = _as_str(payload.get("protocol")).upper()
    if not protocol:
        return {}

    brand_list = _normalize_brands(payload.get("brands"), protocol)
    brand = brand_list[0]

    model = _as_str(payload.get("model"), f"AC-{protocol}-FULLSTATE")
    display_name = _as_str(payload.get("display_name"), f"{protocol} AC Full state")
    layout_version = _as_str(payload.get("layout_version"), "full_state_v1")

    commands: dict[str, dict[str, Any]] = {}

    for command_key, cmd in (payload.get("commands") or {}).items():
        if isinstance(cmd, dict):
            commands[command_key] = _normalize_command(command_key, cmd)

    for command_key, cmd in (payload.get("special_commands") or {}).items():
        if isinstance(cmd, dict):
            commands[command_key] = _normalize_command(command_key, cmd)

    _ensure_power_commands(payload, commands)

    if not commands:
        return {}

    mode_values = payload.get("mode_values")
    if mode_values is None:
        mode_values = payload.get("modes")

    fan_values = payload.get("fan_values")
    if fan_values is None:
        fan_values = payload.get("fans")

    return {
        "brand": brand,
        "model": model,
        "display_name": display_name,
        "layout_version": layout_version,
        "protocol": protocol,
        "nbits": payload.get("nbits"),
        "freq_khz": payload.get("freq_khz", 38),
        "repeat": payload.get("repeat", 1),
        "type": payload.get("type"),
        "state_length": payload.get("state_length"),
        "mode_values": mode_values,
        "fan_values": fan_values,
        "modes": mode_values,
        "fans": fan_values,
        "temp_range": payload.get("temp_range"),
        "features": payload.get("features"),
        "swing_v_positions": payload.get("swing_v_positions"),
        "swing_h_positions": payload.get("swing_h_positions"),
        "special_commands": payload.get("special_commands"),
        "brands": brand_list,
        "commands": commands,
        "source_file": source_name,
    }


def _load_all_fullstate_presets() -> list[dict[str, Any]]:
    if not _DATA_DIR.exists():
        return []

    presets: list[dict[str, Any]] = []
    for preset_file in sorted(_DATA_DIR.glob("*_full_preset.json")):
        try:
            with preset_file.open("r", encoding="utf-8") as fh:
                payload = json.load(fh)
        except Exception:
            continue

        if not isinstance(payload, dict):
            continue

        preset = _build_preset_from_payload(preset_file.name, payload)
        if preset:
            presets.append(preset)

    return presets


AC_FULLSTATE_PRESETS = _load_all_fullstate_presets()
