"""ICRP 103 / AAPM Report 96 CT & Chest X-Ray radiation dose & DRL compliance auditor."""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any

# ICRP 103 / Deak et al. k-factors in mSv / (mGy * cm) by region and age bracket
ICRP103_K_FACTORS: dict[str, dict[str, str]] = {
    "HEAD": {"0y": "0.0110", "1y": "0.0067", "5y": "0.0040", "10y": "0.0032", "adult": "0.0021"},
    "NECK": {"0y": "0.0170", "1y": "0.0120", "5y": "0.0110", "10y": "0.0079", "adult": "0.0059"},
    "CHEST": {"0y": "0.0390", "1y": "0.0260", "5y": "0.0180", "10y": "0.0130", "adult": "0.0140"},
    "ABDOMEN_PELVIS": {"0y": "0.0490", "1y": "0.0300", "5y": "0.0200", "10y": "0.0150", "adult": "0.0150"},
}

# Adult 75th-percentile Diagnostic Reference Levels (SFDA / FANR / IAEA harmonized baseline)
ADULT_CT_DRL: dict[str, tuple[Decimal, Decimal]] = {
    "HEAD": (Decimal("60.0"), Decimal("1000.0")),
    "NECK": (Decimal("25.0"), Decimal("500.0")),
    "CHEST": (Decimal("12.0"), Decimal("450.0")),
    "ABDOMEN_PELVIS": (Decimal("15.0"), Decimal("700.0")),
}


def _age_bucket(age_years: float) -> str:
    if age_years < 1.0:
        return "0y"
    if age_years < 5.0:
        return "1y"
    if age_years < 10.0:
        return "5y"
    if age_years < 16.0:
        return "10y"
    return "adult"


def audit_ct_dose(*, region: str, age_years: float, ctdi_vol_mgy: str | Decimal, dlp_mgy_cm: str | Decimal) -> dict[str, Any]:
    reg = region.upper()
    if reg not in ICRP103_K_FACTORS:
        raise ValueError(f"Unsupported region {region}")
    bucket = _age_bucket(age_years)
    k = Decimal(ICRP103_K_FACTORS[reg][bucket])
    ctdi = Decimal(str(ctdi_vol_mgy))
    dlp = Decimal(str(dlp_mgy_cm))
    eff_msv = (dlp * k).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    drl_ctdi, drl_dlp = ADULT_CT_DRL[reg]
    if bucket != "adult":
        # Pediatric conservative scaling factor (50% of adult DRL)
        drl_ctdi = drl_ctdi * Decimal("0.50")
        drl_dlp = drl_dlp * Decimal("0.50")
    status = "PASS"
    if ctdi >= drl_ctdi * Decimal("2.0") or dlp >= drl_dlp * Decimal("2.0"):
        status = "SENTINEL_DOSE_ALERT"
    elif ctdi > drl_ctdi or dlp > drl_dlp:
        status = "DRL_EXCEEDED_75TH"
    return {
        "region": reg,
        "age_bucket": bucket,
        "k_factor": format(k, "f"),
        "effective_dose_msv": format(eff_msv, "f"),
        "drl_ctdi_vol_mgy": format(drl_ctdi, "f"),
        "drl_dlp_mgy_cm": format(drl_dlp, "f"),
        "status": status,
    }


def audit_cxr_esak(*, projection: str = "PA", esak_mgy: str | Decimal) -> dict[str, Any]:
    proj = projection.upper()
    drl_map = {"PA": Decimal("0.40"), "AP": Decimal("0.50"), "LAT": Decimal("1.50")}
    if proj not in drl_map:
        raise ValueError(f"Unsupported CXR projection {projection}")
    val = Decimal(str(esak_mgy))
    drl = drl_map[proj]
    eff_msv = (val * Decimal("0.12")).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    return {
        "projection": proj,
        "esak_mgy": format(val, "f"),
        "drl_esak_mgy": format(drl, "f"),
        "effective_dose_msv": format(eff_msv, "f"),
        "status": "PASS" if val <= drl else "DRL_EXCEEDED_75TH",
    }
