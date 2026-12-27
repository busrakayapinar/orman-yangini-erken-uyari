"""SHAP / ozellik onemi tabanli aciklanabilir yapay zeka (XAI) servisi."""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable

import numpy as np

from app.core.config import get_settings
from app.schemas.risk import RiskLevel
from app.schemas.xai import (
    FeatureContribution,
    XAIExplainRequest,
    XAIExplainResponse,
)
from app.services.risk_engine import classify_risk_level


@dataclass(frozen=True)
class _FeatureSpec:
    key: str
    label_tr: str
    unit: str
    baseline: float
    weight: float
    normalizer: Callable[[np.ndarray], np.ndarray]


_FEATURE_SPECS: tuple[_FeatureSpec, ...] = (
    _FeatureSpec(
        key="temperature_c",
        label_tr="Sıcaklık",
        unit="°C",
        baseline=22.0,
        weight=0.24,
        normalizer=lambda v: np.clip((v - 10.0) / 32.0, 0.0, 1.0),
    ),
    _FeatureSpec(
        key="relative_humidity",
        label_tr="Bağıl Nem",
        unit="%",
        baseline=50.0,
        weight=0.24,
        normalizer=lambda v: np.clip((85.0 - v) / 70.0, 0.0, 1.0),
    ),
    _FeatureSpec(
        key="wind_speed_kmh",
        label_tr="Rüzgar Hızı",
        unit="km/sa",
        baseline=15.0,
        weight=0.20,
        normalizer=lambda v: np.clip(v / 50.0, 0.0, 1.0),
    ),
    _FeatureSpec(
        key="ndvi_dryness",
        label_tr="NDVI Kuruluk",
        unit="indeks",
        baseline=0.40,
        weight=0.14,
        normalizer=lambda v: np.clip(v, 0.0, 1.0),
    ),
    _FeatureSpec(
        key="thermal_anomaly",
        label_tr="Uydu Termal Anomali",
        unit="indeks",
        baseline=0.05,
        weight=0.10,
        normalizer=lambda v: np.clip(v, 0.0, 1.0),
    ),
    _FeatureSpec(
        key="slope_deg",
        label_tr="Arazi Eğimi",
        unit="°",
        baseline=12.0,
        weight=0.08,
        normalizer=lambda v: np.clip(v / 45.0, 0.0, 1.0),
    ),
)


def _resolve_xai_mode() -> str:
    """Konfigurasyona gore XAI modunu belirler; shap yoksa hizli deterministik moda doner."""
    configured = get_settings().XAI_MODEL_MODE.strip().lower()
    if configured == "shap":
        try:
            import shap  # noqa: F401

            return "shap"
        except ImportError:
            return "shap_fast"
    return "shap_fast"


def _positive_phrase(key: str, value: float) -> str:
    """Risk artirici ozellik icin dogal Turkce ifade uretir."""
    if key == "temperature_c":
        return "aşırı sıcaklık" if value >= 35.0 else "yüksek sıcaklık"
    if key == "relative_humidity":
        return "düşük bağıl nem" if value <= 30.0 else "düşen bağıl nem"
    if key == "wind_speed_kmh":
        return "şiddetli rüzgar" if value >= 35.0 else "yüksek rüzgar hızı"
    if key == "ndvi_dryness":
        return "yüksek NDVI kuruluğu"
    if key == "thermal_anomaly":
        return "uydu termal anomalisi"
    return "dik arazi eğimi"


def _negative_phrase(key: str) -> str:
    """Risk azaltici ozellik icin dogal Turkce ifade uretir."""
    phrases = {
        "temperature_c": "serin hava sıcaklığı",
        "relative_humidity": "yüksek bağıl nem",
        "wind_speed_kmh": "sakin rüzgar",
        "ndvi_dryness": "nemli bitki örtüsü (düşük NDVI kuruluğu)",
        "thermal_anomaly": "termal anomali olmaması",
        "slope_deg": "düşük arazi eğimi",
    }
    return phrases.get(key, key)


def _build_turkish_summary(
    contributions: list[FeatureContribution],
    base_score: float,
    risk_score: float,
    risk_level: RiskLevel,
) -> str:
    """Sayisal SHAP katkilarindan karar vericiye yonelik Turkce gerekce ozeti uretir."""
    positives = [c for c in contributions if c.shap_value > 0]
    negatives = [c for c in contributions if c.shap_value < 0]

    if positives:
        total_pos = sum(c.shap_value for c in positives)
        top_pos = positives[:2]
        top_pos_share = round(sum(c.shap_value for c in top_pos) / total_pos * 100.0)
        phrases = [_positive_phrase(c.feature_key, c.value) for c in top_pos]

        if len(phrases) == 1:
            main_sentence = (
                f"Risk puanının %{top_pos_share}'ü {phrases[0]} faktöründen kaynaklanıyor."
            )
        else:
            main_sentence = (
                f"Risk puanının %{top_pos_share}'ü {phrases[0]} ve {phrases[1]} "
                f"faktörlerinden kaynaklanıyor."
            )

        if negatives and abs(negatives[0].shap_value) >= 2.0:
            mitigator = negatives[0]
            main_sentence += (
                f" Buna karşın {_negative_phrase(mitigator.feature_key)} "
                f"riski {abs(mitigator.shap_value):.1f} puan azaltıyor."
            )
        return main_sentence

    if negatives:
        top_neg = negatives[:2]
        neg_phrases = [_negative_phrase(c.feature_key) for c in top_neg]
        joined = " ve ".join(neg_phrases)
        return (
            f"Düşük risk ({risk_level.value}, {risk_score:.1f}/100): {joined}, "
            f"risk skorunu baz seviyenin ({base_score:.1f}) altına çekiyor."
        )

    return (
        f"Risk skoru ({risk_score:.1f}/100) referans baz değer ({base_score:.1f}) "
        f"ile aynı seviyededir."
    )


def explain_risk(request: XAIExplainRequest) -> XAIExplainResponse:
    """Verilen bolge/nokta girdileri icin SHAP tabanli ozellik katkilari ve Turkce ozet uretir."""
    values = np.array(
        [
            request.temperature_c,
            request.relative_humidity,
            request.wind_speed_kmh,
            request.ndvi_dryness,
            request.thermal_anomaly,
            request.slope_deg,
        ],
        dtype=np.float64,
    )
    baselines = np.array([spec.baseline for spec in _FEATURE_SPECS], dtype=np.float64)

    feature_contribs = np.array(
        [
            float(spec.normalizer(np.array([val], dtype=np.float64))[0]) * spec.weight * 100.0
            for spec, val in zip(_FEATURE_SPECS, values)
        ],
        dtype=np.float64,
    )
    baseline_contribs = np.array(
        [
            float(spec.normalizer(np.array([spec.baseline], dtype=np.float64))[0])
            * spec.weight
            * 100.0
            for spec in _FEATURE_SPECS
        ],
        dtype=np.float64,
    )

    base_score = round(float(np.sum(baseline_contribs)), 2)
    risk_score = round(float(np.clip(np.sum(feature_contribs), 0.0, 100.0)), 2)
    raw_shaps = feature_contribs - baseline_contribs
    rounded_shaps = [round(float(val), 2) for val in raw_shaps]

    # Yuvarlama kaynakli +-0.01 sapmasini en buyuk mutlak katkiya ekleyerek
    # base_score + sum(shap_values) == risk_score esitligini koru.
    target_delta = round(risk_score - base_score, 2)
    residual = round(target_delta - sum(rounded_shaps), 2)
    if residual != 0.0 and rounded_shaps:
        dominant_idx = int(np.argmax(np.abs(raw_shaps)))
        rounded_shaps[dominant_idx] = round(rounded_shaps[dominant_idx] + residual, 2)

    total_abs = sum(abs(s) for s in rounded_shaps)
    contributions: list[FeatureContribution] = []
    for spec, val, base_val, shap_val in zip(_FEATURE_SPECS, values, baselines, rounded_shaps):
        if shap_val > 0:
            direction = "positive"
        elif shap_val < 0:
            direction = "negative"
        else:
            direction = "neutral"

        share_percent = round((abs(shap_val) / total_abs * 100.0) if total_abs > 0 else 0.0, 1)
        contributions.append(
            FeatureContribution(
                feature_key=spec.key,
                feature_label_tr=spec.label_tr,
                value=round(float(val), 3),
                unit=spec.unit,
                baseline_value=round(float(base_val), 3),
                shap_value=shap_val,
                direction=direction,
                share_percent=share_percent,
            )
        )

    contributions.sort(key=lambda c: abs(c.shap_value), reverse=True)
    risk_level = classify_risk_level(risk_score)
    top_drivers = [c.feature_label_tr for c in contributions[:3] if abs(c.shap_value) > 0]
    summary_tr = _build_turkish_summary(
        contributions=contributions,
        base_score=base_score,
        risk_score=risk_score,
        risk_level=risk_level,
    )

    return XAIExplainResponse(
        region_id=request.region_id,
        base_score=base_score,
        risk_score=risk_score,
        risk_level=risk_level,
        total_contribution=round(risk_score - base_score, 2),
        contributions=contributions,
        top_drivers=top_drivers,
        summary_tr=summary_tr,
        model_mode=_resolve_xai_mode(),
        explained_at=datetime.now(timezone.utc),
    )
