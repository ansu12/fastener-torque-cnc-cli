#!/usr/bin/env python3
"""Deterministic Fastener Torque (ISO 898-1 / ASME B1.1) and CNC Speeds & Feeds CLI.

Zero-dependency engineering command-line utility implementing:
  1. Tensile stress area, clamp preload, and torque-tension (T = K * d * Fi)
  2. 60-degree internal thread tap drill diameter & thread engagement %
  3. CNC spindle RPM, radial chip thinning factor (CTF), feed rate, MRR,
     cutting power, torque, and cantilever tool deflection.

Interactive web reference & 970+ precomputed tables:
  https://torqueandfeed.com/
"""

from __future__ import annotations

import argparse
import json
import math
from typing import Dict

NM_TO_FT_LBS = 0.737562149
NM_TO_IN_LBS = 8.85074579
NM_TO_KGF_M = 0.101971621
N_TO_LBF = 0.224808943
MM_TO_IN = 0.0393700787
IN_TO_MM = 25.4
KW_TO_HP = 1.34102209
CM3_TO_IN3 = 0.0610237441
IMPERIAL_RPM_CONST = 3.8197186  # 12 / pi

# Standard ISO 898-1 / SAE J429 proof stresses (MPa)
PROOF_STRESS_MPA: Dict[str, float] = {
    "class-8-8": 600.0,
    "class-10-9": 830.0,
    "class-12-9": 970.0,
    "a2-70": 450.0,
    "a4-80": 600.0,
    "grade-5": 586.0,
    "grade-8": 827.0,
}

FRICTION_K_FACTORS: Dict[str, float] = {
    "dry": 0.20,
    "zinc": 0.18,
    "lubricated": 0.15,
    "anti-seize": 0.12,
}


def tensile_stress_area_mm2(diameter_mm: float, pitch_mm: float, system: str = "metric") -> float:
    """Compute tensile stress area As in mm^2 per ISO 898-1 or ASME B1.1."""
    if diameter_mm <= 0 or pitch_mm <= 0:
        raise ValueError("diameter and pitch must be positive")
    if system == "imperial":
        d_in = diameter_mm * MM_TO_IN
        tpi = IN_TO_MM / pitch_mm
        eff_in = d_in - (0.9743 / tpi)
        return (math.pi / 4.0) * (eff_in ** 2) * 645.16
    eff_mm = diameter_mm - (0.9382 * pitch_mm)
    return (math.pi / 4.0) * (eff_mm ** 2)


def compute_fastener_torque(
    diameter_mm: float,
    pitch_mm: float,
    proof_stress_mpa: float,
    k_factor: float = 0.20,
    preload_ratio: float = 0.75,
    system: str = "metric",
) -> dict:
    """Return clamp preload, proof load, and tightening torque across standard units."""
    if not (0.1 <= preload_ratio <= 1.0):
        raise ValueError("preload_ratio must be between 0.1 and 1.0")
    if k_factor <= 0:
        raise ValueError("k_factor must be positive")

    area_mm2 = tensile_stress_area_mm2(diameter_mm, pitch_mm, system=system)
    proof_load_n = area_mm2 * proof_stress_mpa
    preload_n = proof_load_n * preload_ratio
    torque_nm = (k_factor * diameter_mm * preload_n) / 1000.0

    return {
        "tensile_stress_area_mm2": round(area_mm2, 3),
        "proof_load_kN": round(proof_load_n / 1000.0, 3),
        "clamp_preload_kN": round(preload_n / 1000.0, 3),
        "clamp_preload_lbf": round(preload_n * N_TO_LBF, 1),
        "k_factor": k_factor,
        "preload_ratio": preload_ratio,
        "torque_nm": round(torque_nm, 3),
        "torque_ft_lbs": round(torque_nm * NM_TO_FT_LBS, 3),
        "torque_in_lbs": round(torque_nm * NM_TO_IN_LBS, 2),
        "torque_kgf_m": round(torque_nm * NM_TO_KGF_M, 4),
    }


def compute_tap_drill(diameter_mm: float, pitch_mm: float, engagement_pct: float = 75.0) -> dict:
    """Compute tap drill diameter (mm & inch) for standard 60-degree threads."""
    if diameter_mm <= 0 or pitch_mm <= 0:
        raise ValueError("diameter_mm and pitch_mm must be positive")
    if not (25.0 <= engagement_pct <= 95.0):
        raise ValueError("engagement_pct must be between 25 and 95")

    if math.isclose(engagement_pct, 75.0, abs_tol=1e-6):
        drill_mm = diameter_mm - pitch_mm
    else:
        drill_mm = diameter_mm - (engagement_pct / 100.0) * 1.08253175 * pitch_mm

    return {
        "engagement_pct": engagement_pct,
        "tap_drill_mm": round(drill_mm, 3),
        "tap_drill_in": round(drill_mm * MM_TO_IN, 4),
    }


def compute_engagement_percentage(diameter_mm: float, pitch_mm: float, drill_mm: float) -> dict:
    """Compute actual thread engagement %% and minimum engagement depth per parent material."""
    if diameter_mm <= 0 or pitch_mm <= 0 or drill_mm <= 0 or drill_mm >= diameter_mm:
        raise ValueError("Invalid diameter, pitch, or drill_mm (drill must be smaller than diameter)")
    pct = ((diameter_mm - drill_mm) / (1.08253175 * pitch_mm)) * 100.0
    pct_clamped = round(min(100.0, max(0.0, pct)), 1)
    return {
        "nominal_diameter_mm": diameter_mm,
        "pitch_mm": pitch_mm,
        "drill_mm": drill_mm,
        "thread_engagement_pct": pct_clamped,
        "min_depth_steel_in_steel_mm": round(1.0 * diameter_mm, 2),
        "min_depth_cast_iron_mm": round(1.25 * diameter_mm, 2),
        "min_depth_aluminum_mm": round(1.75 * diameter_mm, 2),
    }


def convert_torque(value: float, from_unit: str) -> dict:
    """Convert torque cleanly across N·m, ft-lbs, in-lbs, and kgf·m."""
    if value < 0:
        raise ValueError("Torque value cannot be negative")
    to_nm = {
        "nm": 1.0,
        "ft-lbs": 1.0 / NM_TO_FT_LBS,
        "in-lbs": 1.0 / NM_TO_IN_LBS,
        "kgf-m": 1.0 / NM_TO_KGF_M,
    }
    nm = value * to_nm[from_unit]
    return {
        "nm": round(nm, 3),
        "ft_lbs": round(nm * NM_TO_FT_LBS, 3),
        "in_lbs": round(nm * NM_TO_IN_LBS, 2),
        "kgf_m": round(nm * NM_TO_KGF_M, 4),
    }


# Verified against ISO 4017 / ISO 4762 / ISO 273 / ASME B18.2.1 / ASME B18.3
FASTENER_HARDWARE_TABLE: Dict[str, dict] = {
    "m3": {"tap_drill": "2.5 mm", "clearance_mm": 3.4, "hex_wrench": "5.5 mm", "hex_key": "2.5 mm"},
    "m4": {"tap_drill": "3.3 mm", "clearance_mm": 4.5, "hex_wrench": "7.0 mm", "hex_key": "3.0 mm"},
    "m5": {"tap_drill": "4.2 mm", "clearance_mm": 5.5, "hex_wrench": "8.0 mm", "hex_key": "4.0 mm"},
    "m6": {"tap_drill": "5.0 mm", "clearance_mm": 6.6, "hex_wrench": "10.0 mm", "hex_key": "5.0 mm"},
    "m8": {"tap_drill": "6.8 mm", "clearance_mm": 9.0, "hex_wrench": "13.0 mm", "hex_key": "6.0 mm"},
    "m10": {"tap_drill": "8.5 mm", "clearance_mm": 11.0, "hex_wrench": "16.0 mm (DIN 17 mm)", "hex_key": "8.0 mm"},
    "m12": {"tap_drill": "10.2 mm", "clearance_mm": 13.5, "hex_wrench": "18.0 mm (DIN 19 mm)", "hex_key": "10.0 mm"},
    "m14": {"tap_drill": "12 mm", "clearance_mm": 15.5, "hex_wrench": "21.0 mm (DIN 22 mm)", "hex_key": "12.0 mm"},
    "m16": {"tap_drill": "14 mm", "clearance_mm": 17.5, "hex_wrench": "24.0 mm", "hex_key": "14.0 mm"},
    "m20": {"tap_drill": "17.5 mm", "clearance_mm": 22.0, "hex_wrench": "30.0 mm", "hex_key": "17.0 mm"},
    "m24": {"tap_drill": "21 mm", "clearance_mm": 26.0, "hex_wrench": "36.0 mm", "hex_key": "19.0 mm"},
    "1/4-20": {"tap_drill": "#7 (0.2010 in)", "clearance_mm": 6.756, "hex_wrench": "7/16 in (0.4375\")", "hex_key": "3/16 in (0.1875\")"},
    "5/16-18": {"tap_drill": "F (0.2570 in)", "clearance_mm": 8.433, "hex_wrench": "1/2 in (0.5000\")", "hex_key": "1/4 in (0.2500\")"},
    "3/8-16": {"tap_drill": "5/16 in (0.3125 in)", "clearance_mm": 10.084, "hex_wrench": "9/16 in (0.5625\")", "hex_key": "5/16 in (0.3125\")"},
    "1/2-13": {"tap_drill": "27/64 in (0.4219 in)", "clearance_mm": 13.487, "hex_wrench": "3/4 in (0.7500\")", "hex_key": "3/8 in (0.3750\")"},
    "3/4-10": {"tap_drill": "21/32 in (0.6562 in)", "clearance_mm": 19.837, "hex_wrench": "1-1/8 in (1.1250\")", "hex_key": "5/8 in (0.6250\")"},
}


def lookup_hardware(size_key: str) -> dict:
    """Return tap drill, ISO/ASME clearance hole, hex wrench, and socket hex key sizes."""
    normalized = size_key.strip().lower()
    if normalized not in FASTENER_HARDWARE_TABLE:
        supported = ", ".join(FASTENER_HARDWARE_TABLE.keys())
        raise ValueError(f"Unsupported size '{size_key}'. Supported: {supported}")
    return {"size": normalized, **FASTENER_HARDWARE_TABLE[normalized]}


def chip_thinning_factor(ae_mm: float, diameter_mm: float, max_ctf: float = 4.0) -> float:
    """Compute radial chip thinning multiplier CTF for ae < 0.5 * D."""
    if ae_mm <= 0 or diameter_mm <= 0:
        raise ValueError("ae_mm and diameter_mm must be positive")
    ratio = ae_mm / diameter_mm
    if ratio >= 0.50:
        return 1.0
    radical = 1.0 - (1.0 - 2.0 * ratio) ** 2
    if radical <= 1e-4:
        return max_ctf
    return round(min(max_ctf, max(1.0, 1.0 / math.sqrt(radical))), 4)


def compute_cnc_milling(
    vc_mpm: float,
    diameter_mm: float,
    flutes: int,
    fz_mm: float,
    ae_mm: float,
    ap_mm: float,
    kc_mpa: float = 700.0,
    eta: float = 0.80,
    overhang_mm: float = 35.0,
) -> dict:
    """Compute spindle RPM, CTF-adjusted chip load, feed, MRR, spindle power, and deflection."""
    if min(vc_mpm, diameter_mm, flutes, fz_mm, ae_mm, ap_mm, kc_mpa, eta) <= 0:
        raise ValueError("All CNC machining inputs must be positive")

    rpm = round((vc_mpm * 1000.0) / (math.pi * diameter_mm))
    ctf = chip_thinning_factor(ae_mm, diameter_mm)
    fz_adj = round(fz_mm * ctf, 5)
    feed_mm_min = round(rpm * flutes * fz_adj)
    mrr_cm3_min = round((ap_mm * ae_mm * feed_mm_min) / 1000.0, 2)

    cutting_kw = (mrr_cm3_min * kc_mpa) / 60000.0
    spindle_kw = cutting_kw / eta
    torque_nm = (cutting_kw * 9548.8) / rpm if rpm > 0 else 0.0
    force_n = (torque_nm * 2000.0) / diameter_mm

    core_d = diameter_mm * 0.75
    inertia_i = (math.pi * (core_d ** 4)) / 64.0
    deflection_mm = (force_n * (overhang_mm ** 3)) / (3.0 * 600000.0 * inertia_i)

    return {
        "spindle_rpm": rpm,
        "chip_thinning_factor": ctf,
        "adjusted_chip_load_mm": fz_adj,
        "feed_rate_mm_min": feed_mm_min,
        "feed_rate_ipm": round(feed_mm_min * MM_TO_IN, 1),
        "mrr_cm3_min": mrr_cm3_min,
        "mrr_in3_min": round(mrr_cm3_min * CM3_TO_IN3, 2),
        "spindle_power_kw": round(spindle_kw, 2),
        "spindle_power_hp": round(spindle_kw * KW_TO_HP, 2),
        "tangential_force_n": round(force_n, 1),
        "deflection_microns": round(deflection_mm * 1000.0, 1),
    }


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Deterministic Fastener Torque (ISO 898-1) & CNC Milling Calculator"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_torque = sub.add_parser("torque", help="Calculate fastener clamp preload and torque")
    p_torque.add_argument("--diameter", type=float, required=True, help="Nominal bolt diameter (mm)")
    p_torque.add_argument("--pitch", type=float, required=True, help="Thread pitch (mm)")
    p_torque.add_argument(
        "--grade",
        choices=sorted(PROOF_STRESS_MPA.keys()),
        default="class-10-9",
        help="Property class or SAE grade",
    )
    p_torque.add_argument("--k-factor", type=float, default=0.20, help="Nut friction factor K (default: 0.20 dry)")
    p_torque.add_argument("--preload", type=float, default=0.75, help="Proof load fraction (default: 0.75)")
    p_torque.add_argument("--system", choices=["metric", "imperial"], default="metric")

    p_tap = sub.add_parser("tap", help="Calculate 60-degree internal tap drill size")
    p_tap.add_argument("--diameter", type=float, required=True, help="Nominal diameter (mm)")
    p_tap.add_argument("--pitch", type=float, required=True, help="Thread pitch (mm)")
    p_tap.add_argument("--engagement", type=float, default=75.0, help="Thread engagement %% (default: 75)")

    p_cnc = sub.add_parser("cnc", help="Calculate CNC RPM, CTF-adjusted feed rate, MRR & power")
    p_cnc.add_argument("--vc", type=float, required=True, help="Cutting speed Vc (m/min)")
    p_cnc.add_argument("--diameter", type=float, required=True, help="Cutter diameter D (mm)")
    p_cnc.add_argument("--flutes", type=int, required=True, help="Number of flutes z")
    p_cnc.add_argument("--fz", type=float, required=True, help="Base chip load fz (mm/tooth)")
    p_cnc.add_argument("--ae", type=float, required=True, help="Radial stepover ae / WOC (mm)")
    p_cnc.add_argument("--ap", type=float, required=True, help="Axial depth ap / DOC (mm)")
    p_cnc.add_argument("--kc", type=float, default=700.0, help="Specific cutting force kc (MPa)")
    p_cnc.add_argument("--overhang", type=float, default=35.0, help="Tool stickout L (mm)")

    p_engage = sub.add_parser("engage", help="Calculate actual %% thread engagement for a measured drill bit")
    p_engage.add_argument("--diameter", type=float, required=True, help="Nominal diameter (mm)")
    p_engage.add_argument("--pitch", type=float, required=True, help="Thread pitch (mm)")
    p_engage.add_argument("--drill", type=float, required=True, help="Drill diameter (mm)")

    p_convert = sub.add_parser("convert", help="Convert torque between Nm, ft-lbs, in-lbs, and kgf-m")
    p_convert.add_argument("--value", type=float, required=True, help="Torque magnitude")
    p_convert.add_argument("--unit", choices=["nm", "ft-lbs", "in-lbs", "kgf-m"], default="nm")

    p_wrench = sub.add_parser("wrench", help="Lookup bolt wrench, Allen key, tap drill & clearance size")
    p_wrench.add_argument("size", help="e.g., m8, m12, 1/4-20, 3/8-16, 1/2-13")

    return parser


def main() -> int:
    """CLI entry point."""
    args = build_parser().parse_args()
    if args.command == "torque":
        res = compute_fastener_torque(
            diameter_mm=args.diameter,
            pitch_mm=args.pitch,
            proof_stress_mpa=PROOF_STRESS_MPA[args.grade],
            k_factor=args.k_factor,
            preload_ratio=args.preload,
            system=args.system,
        )
    elif args.command == "tap":
        res = compute_tap_drill(args.diameter, args.pitch, args.engagement)
    elif args.command == "engage":
        res = compute_engagement_percentage(args.diameter, args.pitch, args.drill)
    elif args.command == "convert":
        res = convert_torque(args.value, args.unit)
    elif args.command == "wrench":
        res = lookup_hardware(args.size)
    else:
        res = compute_cnc_milling(
            vc_mpm=args.vc,
            diameter_mm=args.diameter,
            flutes=args.flutes,
            fz_mm=args.fz,
            ae_mm=args.ae,
            ap_mm=args.ap,
            kc_mpa=args.kc,
            overhang_mm=args.overhang,
        )
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
