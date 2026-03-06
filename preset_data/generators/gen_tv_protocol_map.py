#!/usr/bin/env python3
"""
Generate TV protocol mapping candidates from IRremoteESP8266 source comments.

Input:
  - preset_data/src/ir_*.h
  - preset_data/src/ir_*.cpp

Output:
  - demo_flask/tv_protocol_map_auto.json

The output contains:
  - strict_protocols: protocols found on models that explicitly mention TV.
  - candidate_protocols: AV/remote-like models (soundbar/projector/remote/etc.)
    that are not marked as A/C.
"""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


BRAND_MODEL_RE = re.compile(
    r"Brand:\s*(?P<brand>[^,]+),\s*Model:\s*(?P<model>.+)$", re.IGNORECASE
)
PROTOCOL_TOKEN_RE = re.compile(r"\(([A-Z0-9_]+)")

TV_RE = re.compile(
    r"\b(?:tv|television)\b|android\s*tv|smart\s*tv|lcd\s*tv|oled\s*tv|qled\s*tv|apple\s*tv",
    re.IGNORECASE,
)
AV_RE = re.compile(
    r"\bremote\b|soundbar|projector|blu[\s-]?ray|\bdvd\b|\breceiver\b|set[\s-]?top|media\s*box",
    re.IGNORECASE,
)
AC_RE = re.compile(
    r"\ba/?c\b|air\s*condition(?:er|ing)?|heatpump|hvac",
    re.IGNORECASE,
)

# Candidate-only filter to avoid AC-heavy noise.
COMMON_TV_PROTOCOLS = {
    "AIWA_RC_T501",
    "BOSE",
    "DENON",
    "JVC",
    "LG",
    "LG2",
    "METZ",
    "MITSUBISHI",
    "MITSUBISHI2",
    "NEC",
    "NIKAI",
    "PANASONIC",
    "PIONEER",
    "RC5",
    "RC6",
    "SAMSUNG",
    "SAMSUNG36",
    "SANYO",
    "SHARP",
    "SONY",
    "SONY_38K",
}

PROTO_NBITS_HINT = {
    "AIWA_RC_T501": 15,
    "BOSE": 32,
    "DENON": 15,
    "JVC": 16,
    "LG": 32,
    "LG2": 28,
    "METZ": 32,
    "MITSUBISHI": 16,
    "MITSUBISHI2": 16,
    "NEC": 32,
    "NIKAI": 24,
    "PANASONIC": 48,
    "PIONEER": 64,
    "RC5": 13,
    "RC6": 20,
    "SAMSUNG": 32,
    "SAMSUNG36": 36,
    "SANYO": 12,
    "SHARP": 15,
    "SONY": 12,
    "SONY_38K": 12,
}


@dataclass(frozen=True)
class Evidence:
    brand: str
    model: str
    protocol: str
    source_file: str
    line: int
    confidence: str  # "strict" or "candidate"


def _normalize_token(value: str) -> str:
    return "".join(ch for ch in value.lower() if ch.isalnum())


def _clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _normalize_protocol(token: str) -> str:
    return _clean_text(token).upper().replace("-", "_")


def _infer_protocol_from_filename(path: Path) -> str:
    stem = path.stem
    if not stem.startswith("ir_"):
        return ""
    inferred = stem[3:].upper()
    if inferred in {"RC5_RC6"}:
        return ""
    return inferred


def _extract_protocol(model_text: str, path: Path, valid_protocols: set[str]) -> str:
    for match in PROTOCOL_TOKEN_RE.finditer(model_text):
        token = _normalize_protocol(match.group(1))
        if token in valid_protocols or token in COMMON_TV_PROTOCOLS:
            return token
    return _infer_protocol_from_filename(path)


def _looks_like_ac(model_text: str, protocol: str) -> bool:
    if AC_RE.search(model_text):
        return True
    return "_AC" in protocol or protocol.endswith("AC")


def _confidence_from_model(model_text: str) -> str | None:
    if TV_RE.search(model_text):
        return "strict"
    if AV_RE.search(model_text):
        return "candidate"
    return None


def _iter_ir_source_files(src_dir: Path) -> Iterable[Path]:
    patterns = ("ir_*.h", "ir_*.cpp")
    files: list[Path] = []
    for pattern in patterns:
        files.extend(src_dir.glob(pattern))
    return sorted(files)


def _parse_valid_protocols(src_dir: Path) -> set[str]:
    header = src_dir / "IRremoteESP8266.h"
    if not header.exists():
        return set()
    text = header.read_text(encoding="utf-8", errors="ignore")
    return set(
        _normalize_protocol(m.group(1))
        for m in re.finditer(r"#ifndef\s+DECODE_([A-Z0-9_]+)", text)
    )


def collect_evidence(src_dir: Path, valid_protocols: set[str]) -> list[Evidence]:
    evidences: list[Evidence] = []
    for path in _iter_ir_source_files(src_dir):
        try:
            lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue

        for idx, line in enumerate(lines, start=1):
            if "Brand:" not in line or "Model:" not in line:
                continue
            m = BRAND_MODEL_RE.search(line)
            if not m:
                continue

            brand = _clean_text(m.group("brand"))
            model = _clean_text(m.group("model"))
            protocol = _extract_protocol(model, path, valid_protocols=valid_protocols)
            if not brand or not model or not protocol:
                continue
            if (
                valid_protocols
                and protocol not in valid_protocols
                and protocol not in COMMON_TV_PROTOCOLS
            ):
                continue
            if _looks_like_ac(model, protocol):
                continue

            confidence = _confidence_from_model(model)
            if not confidence:
                continue

            evidences.append(
                Evidence(
                    brand=brand,
                    model=model,
                    protocol=protocol,
                    source_file=path.name,
                    line=idx,
                    confidence=confidence,
                )
            )
    return evidences


def _source_matches_brand(ev: Evidence) -> bool:
    brand_token = _normalize_token(ev.brand)
    file_token = _normalize_token(Path(ev.source_file).stem.replace("ir_", ""))
    if not brand_token or not file_token:
        return False
    return brand_token in file_token or file_token in brand_token


def build_mapping(evidences: list[Evidence]) -> dict:
    strict_by_brand: dict[str, set[str]] = {}
    candidate_by_brand: dict[str, set[str]] = {}
    by_brand_evidence: dict[str, list[Evidence]] = {}

    strict_protocols_global: set[str] = set()

    for ev in evidences:
        by_brand_evidence.setdefault(ev.brand, []).append(ev)
        if ev.confidence == "strict":
            strict_by_brand.setdefault(ev.brand, set()).add(ev.protocol)
            strict_protocols_global.add(ev.protocol)

    for ev in evidences:
        if ev.confidence != "candidate":
            continue
        protocol_ok = (
            ev.protocol in COMMON_TV_PROTOCOLS
            or ev.protocol in strict_protocols_global
        )
        if not protocol_ok:
            continue

        source_ok = _source_matches_brand(ev) or (
            ev.brand.casefold() == "philips" and ev.protocol in {"RC5", "RC6"}
        )
        if not source_ok:
            continue

        candidate_by_brand.setdefault(ev.brand, set()).add(ev.protocol)

    brands = sorted(by_brand_evidence.keys(), key=str.casefold)
    items = []
    protocol_to_brands: dict[str, set[str]] = {}

    for brand in brands:
        strict_list = sorted(strict_by_brand.get(brand, set()))
        candidate_list = sorted(candidate_by_brand.get(brand, set()) - set(strict_list))
        protocols = strict_list + candidate_list
        if not protocols:
            continue

        ev_rows = sorted(
            by_brand_evidence.get(brand, []),
            key=lambda e: (0 if e.confidence == "strict" else 1, e.protocol, e.source_file, e.line),
        )

        for proto in protocols:
            protocol_to_brands.setdefault(proto, set()).add(brand)

        items.append(
            {
                "brand": brand,
                "protocols": protocols,
                "strict_protocols": strict_list,
                "candidate_protocols": candidate_list,
                "default_protocol": strict_list[0] if strict_list else protocols[0],
                "default_nbits_hint": PROTO_NBITS_HINT.get(
                    strict_list[0] if strict_list else protocols[0]
                ),
                "evidence": [
                    {
                        "protocol": ev.protocol,
                        "model": ev.model,
                        "source": f"{ev.source_file}:{ev.line}",
                        "confidence": ev.confidence,
                    }
                    for ev in ev_rows[:16]
                ],
            }
        )

    protocol_index = [
        {"protocol": proto, "brands": sorted(list(brands_set))}
        for proto, brands_set in sorted(protocol_to_brands.items())
    ]

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "brands": len(items),
            "protocols": len(protocol_index),
            "evidence_rows": len(evidences),
        },
        "rules": {
            "strict": "Model mentions TV/television and does not look like A/C.",
            "candidate": (
                "Model looks AV/remote-like (soundbar/projector/remote/etc.), "
                "not A/C, and protocol passes candidate filter."
            ),
        },
        "nbits_hints": PROTO_NBITS_HINT,
        "brands": items,
        "protocol_index": protocol_index,
    }


def write_json(payload: dict, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def parse_args() -> argparse.Namespace:
    project_root = Path(__file__).resolve().parents[2]
    default_src = project_root / "preset_data" / "src"
    default_out = project_root / "demo_flask" / "tv_protocol_map_auto.json"

    parser = argparse.ArgumentParser(description="Generate TV protocol map from IR source.")
    parser.add_argument(
        "--src-dir",
        default=str(default_src),
        help=f"Path to IRremoteESP8266 source directory (default: {default_src})",
    )
    parser.add_argument(
        "--out",
        default=str(default_out),
        help=f"Output JSON path (default: {default_out})",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    src_dir = Path(args.src_dir).resolve()
    out_path = Path(args.out).resolve()

    if not src_dir.exists():
        raise FileNotFoundError(f"Source directory not found: {src_dir}")

    valid_protocols = _parse_valid_protocols(src_dir)
    evidences = collect_evidence(src_dir, valid_protocols=valid_protocols)
    payload = build_mapping(evidences)
    payload["source_dir"] = str(src_dir)

    write_json(payload, out_path)

    summary = payload["summary"]
    print(
        f"[tv-map] brands={summary['brands']} protocols={summary['protocols']} "
        f"evidence={summary['evidence_rows']}"
    )
    print(f"[tv-map] wrote: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
