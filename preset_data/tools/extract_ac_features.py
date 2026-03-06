#!/usr/bin/env python3
"""Extract A/C protocol features from IR library headers/sources."""

from __future__ import annotations

import csv
import json
import re
from collections import OrderedDict, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Set, Tuple


SCRIPT_DIR = Path(__file__).resolve().parent
PRESET_DIR = SCRIPT_DIR.parent
SRC_DIR = PRESET_DIR / "src"
OUT_DIR = PRESET_DIR / "generated"

IRAC_CPP = SRC_DIR / "IRac.cpp"
IRREMOTE_H = SRC_DIR / "IRremoteESP8266.h"

OUT_JSON = OUT_DIR / "ac_protocol_features.json"
OUT_CSV = OUT_DIR / "ac_protocol_feature_matrix.csv"
OUT_MD = OUT_DIR / "ac_protocol_features.md"


CANONICAL_FEATURES = [
    "power",
    "mode",
    "temperature",
    "temperature_unit",
    "fan",
    "swing_vertical",
    "swing_horizontal",
    "swing",
    "quiet",
    "turbo",
    "econo",
    "light",
    "filter",
    "clean",
    "sleep",
    "timer",
    "clock",
    "sensor",
    "ifeel",
    "beep",
    "model",
    "command",
    "humidity",
    "wifi",
    "channel",
    "weekly_timer",
    "vane",
    "raw",
]


IRAC_FIELD_TO_FEATURE = {
    "power": "power",
    "mode": "mode",
    "degrees": "temperature",
    "celsius": "temperature_unit",
    "fanspeed": "fan",
    "fan": "fan",
    "swingv": "swing_vertical",
    "swingh": "swing_horizontal",
    "quiet": "quiet",
    "turbo": "turbo",
    "econo": "econo",
    "light": "light",
    "filter": "filter",
    "clean": "clean",
    "beep": "beep",
    "sleep": "sleep",
    "clock": "clock",
    "model": "model",
    "sensortemp": "sensor",
    "ifeel": "ifeel",
}


PROTOCOL_STEM_MAP = {
    "AIRTON": ["Airton"],
    "AIRWELL": ["Airwell"],
    "AMCOR": ["Amcor"],
    "ARGO": ["Argo"],
    "BLUESTARHEAVY": ["BluestarHeavy"],
    "BOSCH144": ["Bosch"],
    "CARRIER_AC": ["Carrier"],
    "CARRIER_AC40": ["Carrier"],
    "CARRIER_AC64": ["Carrier"],
    "CARRIER_AC84": ["Carrier"],
    "CARRIER_AC128": ["Carrier"],
    "CLIMABUTLER": ["ClimaButler"],
    "COOLIX": ["Coolix"],
    "COOLIX48": ["Coolix"],
    "CORONA_AC": ["Corona"],
    "DAIKIN": ["Daikin"],
    "DAIKIN2": ["Daikin"],
    "DAIKIN64": ["Daikin"],
    "DAIKIN128": ["Daikin"],
    "DAIKIN152": ["Daikin"],
    "DAIKIN160": ["Daikin"],
    "DAIKIN176": ["Daikin"],
    "DAIKIN200": ["Daikin"],
    "DAIKIN216": ["Daikin"],
    "DAIKIN312": ["Daikin"],
    "DELONGHI_AC": ["Delonghi"],
    "ECOCLIM": ["Ecoclim"],
    "ELECTRA_AC": ["Electra"],
    "EUROM": ["Eurom"],
    "FUJITSU_AC": ["Fujitsu"],
    "GOODWEATHER": ["Goodweather"],
    "GREE": ["Gree"],
    "HAIER_AC": ["Haier"],
    "HAIER_AC_YRW02": ["Haier"],
    "HAIER_AC160": ["Haier"],
    "HAIER_AC176": ["Haier"],
    "HITACHI_AC": ["Hitachi"],
    "HITACHI_AC1": ["Hitachi"],
    "HITACHI_AC2": ["Hitachi"],
    "HITACHI_AC3": ["Hitachi"],
    "HITACHI_AC264": ["Hitachi"],
    "HITACHI_AC296": ["Hitachi"],
    "HITACHI_AC344": ["Hitachi"],
    "HITACHI_AC424": ["Hitachi"],
    "KELON": ["Kelon"],
    "KELON168": ["Kelon"],
    "KELVINATOR": ["Kelvinator"],
    "LG": ["LG"],
    "LG2": ["LG"],
    "MIDEA": ["Midea"],
    "MIDEA24": ["Midea"],
    "MIRAGE": ["Mirage"],
    "MITSUBISHI_AC": ["Mitsubishi"],
    "MITSUBISHI112": ["Mitsubishi"],
    "MITSUBISHI136": ["Mitsubishi"],
    "MITSUBISHI_HEAVY_88": ["MitsubishiHeavy"],
    "MITSUBISHI_HEAVY_152": ["MitsubishiHeavy"],
    "MITSUBISHIHEAVY": ["MitsubishiHeavy"],
    "NEOCLIMA": ["Neoclima"],
    "PANASONIC_AC": ["Panasonic"],
    "PANASONIC_AC32": ["Panasonic"],
    "RHOSS": ["Rhoss"],
    "SAMSUNG_AC": ["Samsung"],
    "SANYO_AC": ["Sanyo"],
    "SANYO_AC88": ["Sanyo"],
    "SANYO_AC152": ["Sanyo"],
    "SHARP_AC": ["Sharp"],
    "TCL96AC": ["Tcl"],
    "TCL112AC": ["Tcl"],
    "TECHNIBEL_AC": ["Technibel"],
    "TECO": ["Teco"],
    "TEKNOPOINT": ["Teknopoint", "Tcl"],
    "TOSHIBA_AC": ["Toshiba"],
    "TRANSCOLD": ["Transcold"],
    "TROTEC": ["Trotec"],
    "TROTEC_3550": ["Trotec"],
    "TRUMA": ["Truma"],
    "VESTEL_AC": ["Vestel"],
    "VOLTAS": ["Voltas"],
    "WHIRLPOOL_AC": ["Whirlpool"],
    "WHYNTER": ["Whynter"],
    "YORK": ["York"],
}


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def unique_preserve(items: Iterable[str]) -> List[str]:
    seen: Set[str] = set()
    out: List[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def extract_block_after_anchor(text: str, anchor: str) -> str:
    start = text.find(anchor)
    if start < 0:
        return ""
    brace_pos = text.find("{", start)
    if brace_pos < 0:
        return ""
    depth = 0
    for idx in range(brace_pos, len(text)):
        ch = text[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[brace_pos + 1 : idx]
    return ""


def extract_irac_supported_protocols(irac_cpp: str) -> List[str]:
    body = extract_block_after_anchor(
        irac_cpp, "bool IRac::isProtocolSupported(const decode_type_t protocol)"
    )
    return unique_preserve(re.findall(r"case\s+decode_type_t::([A-Z0-9_]+)\s*:", body))


def extract_irac_case_fields(irac_cpp: str) -> Dict[str, List[str]]:
    fn_body = extract_block_after_anchor(
        irac_cpp,
        "bool IRac::sendAc(const stdAc::state_t desired, const stdAc::state_t *prev)",
    )
    switch_body = extract_block_after_anchor(fn_body, "switch (send.protocol)")
    case_fields: Dict[str, Set[str]] = defaultdict(set)
    entries: List[Tuple[List[str], str]] = []
    current_cases: List[str] = []
    current_block: List[str] = []
    depth = 0

    def flush_current() -> None:
        nonlocal current_cases, current_block
        if current_cases and current_block:
            entries.append((current_cases[:], "\n".join(current_block)))
        current_cases = []
        current_block = []

    for raw_line in switch_body.splitlines():
        line = raw_line.split("//")[0]
        case_match = re.match(r"\s*case\s+([A-Z0-9_]+)\s*:\s*(.*)$", line)
        default_match = re.match(r"\s*default\s*:\s*(.*)$", line)

        if depth == 0 and case_match:
            rest = case_match.group(2)
            if current_cases and not current_block:
                current_cases.append(case_match.group(1))
            else:
                flush_current()
                current_cases = [case_match.group(1)]
            if rest.strip():
                current_block.append(rest)
            depth += rest.count("{") - rest.count("}")
            continue

        if depth == 0 and default_match:
            flush_current()
            rest = default_match.group(1)
            depth += rest.count("{") - rest.count("}")
            continue

        if current_cases:
            current_block.append(line)

        depth += line.count("{") - line.count("}")

    flush_current()

    for cases, block in entries:
        send_fields = re.findall(r"\bsend\.([A-Za-z_][A-Za-z0-9_]*)", block)
        prev_fields = re.findall(r"\bprev->([A-Za-z_][A-Za-z0-9_]*)", block)
        for case_name in cases:
            for f in send_fields:
                case_fields[case_name].add(f)
            for f in prev_fields:
                case_fields[case_name].add(f"prev_{f}")
    return {k: sorted(v) for k, v in case_fields.items()}


def extract_decode_ac_protocols(irremote_h: str) -> List[str]:
    m = re.search(r"#if\s*\(DECODE_ARGO[\s\S]*?false\)", irremote_h)
    if not m:
        return []
    tokens = re.findall(r"DECODE_([A-Z0-9_]+)", m.group(0))
    protocols = [t for t in tokens if t not in {"MWM"}]
    return unique_preserve(protocols)


def resolve_protocol_files(protocol: str, src_dir: Path) -> List[Path]:
    stems = PROTOCOL_STEM_MAP.get(protocol, [])
    files: List[Path] = []
    for stem in stems:
        for ext in (".h", ".cpp"):
            p = src_dir / f"ir_{stem}{ext}"
            if p.exists():
                files.append(p)
    return sorted(unique_preserve([f.as_posix() for f in files]))


def extract_class_blocks(header_text: str) -> List[Tuple[str, str]]:
    blocks: List[Tuple[str, str]] = []
    for m in re.finditer(r"\bclass\s+([A-Za-z_]\w*)[^{;]*\{", header_text):
        class_name = m.group(1)
        brace_start = m.end() - 1
        depth = 0
        end_idx = -1
        for idx in range(brace_start, len(header_text)):
            if header_text[idx] == "{":
                depth += 1
            elif header_text[idx] == "}":
                depth -= 1
                if depth == 0:
                    end_idx = idx
                    break
        if end_idx > 0:
            blocks.append((class_name, header_text[brace_start + 1 : end_idx]))
    return blocks


def extract_public_text(class_body: str) -> str:
    lines = class_body.splitlines()
    public = False
    out: List[str] = []
    for line in lines:
        stripped = re.sub(r"//.*", "", line)
        if re.search(r"^\s*public\s*:", stripped):
            public = True
            continue
        if re.search(r"^\s*(private|protected)\s*:", stripped):
            public = False
            continue
        if public:
            out.append(stripped)
    return "\n".join(out)


def normalize_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip())


def extract_methods_from_public_text(public_text: str) -> List[Dict[str, str]]:
    pattern = re.compile(
        r"""
        (?:(?:virtual|static|inline|constexpr|explicit|friend)\s+)*
        [~A-Za-z_][\w:\<\>\,\s\*&]*?
        \b([A-Za-z_]\w*)\s*
        \(
          ([^{};]*?)
        \)\s*
        (?:const\s*)?
        (?:=\s*0\s*)?
        (?:;|\{)
        """,
        re.VERBOSE | re.DOTALL,
    )
    methods: List[Dict[str, str]] = []
    for m in pattern.finditer(public_text):
        name = m.group(1)
        params = normalize_ws(m.group(2))
        if not (
            name.startswith("set")
            or name.startswith("get")
            or name.startswith("is")
            or name in {"on", "off", "stateReset"}
        ):
            continue
        methods.append({"name": name, "params": params})
    return methods


def method_to_feature(name: str) -> str:
    low = name.lower()
    if low in {"on", "off"} or "power" in low:
        return "power"
    if "ifeel" in low:
        return "ifeel"
    if "sensor" in low:
        return "sensor"
    if "humidity" in low:
        return "humidity"
    if "beep" in low:
        return "beep"
    if "model" in low:
        return "model"
    if "command" in low or "message" in low:
        return "command"
    if "wifi" in low:
        return "wifi"
    if "channel" in low:
        return "channel"
    if "week" in low:
        return "weekly_timer"
    if "clock" in low or low in {"settime", "gettime"} or "currenttime" in low:
        return "clock"
    if "timer" in low:
        return "timer"
    if "tempunit" in low or "fahrenheit" in low or "celsius" in low:
        return "temperature_unit"
    if "temp" in low:
        return "temperature"
    if "mode" in low:
        return "mode"
    if "fan" in low or "speed" in low:
        return "fan"
    if "swingh" in low or "horizontal" in low or "widevane" in low:
        return "swing_horizontal"
    if "swingv" in low or "vertical" in low or "flap" in low:
        return "swing_vertical"
    if "swing" in low:
        return "swing"
    if "vane" in low:
        return "vane"
    if "quiet" in low:
        return "quiet"
    if "turbo" in low or "powerful" in low or "super" in low or low in {
        "setmax",
        "getmax",
    }:
        return "turbo"
    if "econo" in low or low.startswith("seteco") or low.startswith("geteco"):
        return "econo"
    if "light" in low or "display" in low:
        return "light"
    if "filter" in low or "health" in low or "ion" in low or "purify" in low:
        return "filter"
    if "clean" in low or "mold" in low:
        return "clean"
    if "sleep" in low or "night" in low:
        return "sleep"
    if "raw" in low:
        return "raw"
    return ""


def extract_constants(path: Path) -> Dict[str, List[str]]:
    if path.suffix != ".h":
        return {}
    text = read_text(path)
    constants = re.findall(
        r"const\s+[A-Za-z0-9_:<>\s\*]+\s+(k[A-Za-z0-9_]+)\s*=\s*([^;]+);", text
    )
    grouped: Dict[str, List[str]] = defaultdict(list)
    for name, value in constants:
        feature = method_to_feature(name)
        if not feature:
            continue
        grouped[feature].append(f"{name}={normalize_ws(value)}")
    for key in list(grouped.keys()):
        grouped[key] = sorted(unique_preserve(grouped[key]))
    return dict(grouped)


def collect_protocol_data() -> Dict[str, object]:
    irac_cpp_text = read_text(IRAC_CPP)
    irremote_text = read_text(IRREMOTE_H)

    irac_protocols = extract_irac_supported_protocols(irac_cpp_text)
    irac_case_fields = extract_irac_case_fields(irac_cpp_text)
    decode_ac_protocols = extract_decode_ac_protocols(irremote_text)

    extras = [
        "WHYNTER",
        "CLIMABUTLER",
        "COOLIX48",
        "CARRIER_AC",
        "CARRIER_AC40",
    ]
    all_protocols = unique_preserve(irac_protocols + decode_ac_protocols + extras)

    protocols_payload: List[Dict[str, object]] = []
    for protocol in all_protocols:
        file_paths = [Path(p) for p in resolve_protocol_files(protocol, SRC_DIR)]
        class_entries: List[Dict[str, object]] = []
        protocol_features: Set[str] = set()
        constants_by_feature: Dict[str, Set[str]] = defaultdict(set)

        for path in file_paths:
            if path.suffix != ".h":
                continue
            header_text = read_text(path)
            for class_name, class_body in extract_class_blocks(header_text):
                public_text = extract_public_text(class_body)
                methods = extract_methods_from_public_text(public_text)
                if not methods:
                    continue
                class_feature_set: Set[str] = set()
                for method in methods:
                    feat = method_to_feature(method["name"])
                    if feat:
                        class_feature_set.add(feat)
                        protocol_features.add(feat)
                class_entries.append(
                    {
                        "class_name": class_name,
                        "features": sorted(class_feature_set),
                        "methods": methods,
                    }
                )

            for feat, constants in extract_constants(path).items():
                for item in constants:
                    constants_by_feature[feat].add(item)
                protocol_features.add(feat)

        irac_fields = irac_case_fields.get(protocol, [])
        irac_features = sorted(
            {
                IRAC_FIELD_TO_FEATURE[f.lower()]
                for f in irac_fields
                if f.lower() in IRAC_FIELD_TO_FEATURE
            }
        )
        protocol_features.update(irac_features)

        protocols_payload.append(
            {
                "protocol": protocol,
                "irac_supported": protocol in irac_protocols,
                "source_files": [p.as_posix() for p in file_paths],
                "irac_state_fields": irac_fields,
                "irac_features": irac_features,
                "features": sorted(protocol_features),
                "classes": class_entries,
                "constants": {
                    k: sorted(v) for k, v in sorted(constants_by_feature.items())
                },
            }
        )

    payload = OrderedDict(
        {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "source_dir": SRC_DIR.as_posix(),
            "protocol_count": len(protocols_payload),
            "canonical_features": CANONICAL_FEATURES,
            "protocols": protocols_payload,
        }
    )
    return payload


def write_json(payload: Dict[str, object], path: Path) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def write_csv(payload: Dict[str, object], path: Path) -> None:
    protocols = payload["protocols"]  # type: ignore[index]
    fields = ["protocol", "irac_supported", "source_files"] + CANONICAL_FEATURES
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for p in protocols:  # type: ignore[assignment]
            feats = set(p["features"])  # type: ignore[index]
            row = {
                "protocol": p["protocol"],  # type: ignore[index]
                "irac_supported": p["irac_supported"],  # type: ignore[index]
                "source_files": ", ".join(p["source_files"]),  # type: ignore[index]
            }
            for c in CANONICAL_FEATURES:
                row[c] = 1 if c in feats else 0
            writer.writerow(row)


def write_markdown(payload: Dict[str, object], path: Path) -> None:
    lines: List[str] = []
    lines.append("# A/C Protocol Feature Extraction")
    lines.append("")
    lines.append(f"- Generated at: `{payload['generated_at_utc']}`")
    lines.append(f"- Source: `{payload['source_dir']}`")
    lines.append(f"- Protocol count: `{payload['protocol_count']}`")
    lines.append("")
    lines.append("## Protocols")
    lines.append("")

    for p in payload["protocols"]:  # type: ignore[index]
        lines.append(f"### {p['protocol']}")
        lines.append(f"- IRac supported: `{p['irac_supported']}`")
        src_files = p["source_files"]  # type: ignore[index]
        lines.append(f"- Files: `{', '.join(src_files) if src_files else '-'}`")
        feats = p["features"]  # type: ignore[index]
        lines.append(f"- Features: `{', '.join(feats) if feats else '-'}`")
        irac_state_fields = p["irac_state_fields"]  # type: ignore[index]
        if irac_state_fields:
            lines.append(f"- IRac fields: `{', '.join(irac_state_fields)}`")
        lines.append("")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    payload = collect_protocol_data()
    write_json(payload, OUT_JSON)
    write_csv(payload, OUT_CSV)
    write_markdown(payload, OUT_MD)
    print(f"Wrote: {OUT_JSON.as_posix()}")
    print(f"Wrote: {OUT_CSV.as_posix()}")
    print(f"Wrote: {OUT_MD.as_posix()}")


if __name__ == "__main__":
    main()
