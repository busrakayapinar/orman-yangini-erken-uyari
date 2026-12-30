"""Gonullu/STK fotografli ihbar yukleme, EXIF temizleme ve CNN/YOLO on dogrulama testleri."""

import io
import sys
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.audit import clear_audit_events, get_audit_events  # noqa: E402
from app.core.rate_limit import get_rate_limiter  # noqa: E402
from app.core.security import create_access_token  # noqa: E402
from app.main import app  # noqa: E402
from app.schemas.auth import AuditAction, UserRole  # noqa: E402
from app.services import account_store  # noqa: E402
from app.services.vision_verifier import (  # noqa: E402
    clear_reports_store,
    validate_and_sanitize_image,
)
from tests.auth_helpers import register_and_verify  # noqa: E402

client = TestClient(app)

VALID_TC = "10000000146"  # Bilinen test numarasi
OTHER_VALID_TC = "23456789060"


def setup_function() -> None:
    clear_audit_events()
    clear_reports_store()
    account_store.clear_all()
    get_rate_limiter().reset()


def _encode_image(rgb: np.ndarray, fmt: str = "PNG", exif_bytes: bytes | None = None) -> bytes:
    img = Image.fromarray(rgb, mode="RGB")
    buf = io.BytesIO()
    if exif_bytes is not None:
        img.save(buf, format=fmt, exif=exif_bytes)
    else:
        img.save(buf, format=fmt)
    return buf.getvalue()


def _make_smoke_forest_image() -> bytes:
    """Yesil orman zemininde yogun gri-beyaz duman sutunu iceren test gorseli uretir."""
    h, w = 128, 128
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    # Orman yesili arka plan
    arr[:, :, 0] = 28
    arr[:, :, 1] = 105
    arr[:, :, 2] = 36

    # Ust ve orta bolgede dokulu gri-beyaz duman bulutu (~%55 alan)
    yy, xx = np.mgrid[0:h, 0:w]
    plume = (yy < 84) & (xx > 18) & (xx < 112)
    gradient = (165 + ((xx + yy) % 45)).astype(np.uint8)
    arr[plume, 0] = gradient[plume]
    arr[plume, 1] = np.clip(gradient[plume].astype(np.int16) + 4, 0, 255).astype(np.uint8)
    arr[plume, 2] = np.clip(gradient[plume].astype(np.int16) + 8, 0, 255).astype(np.uint8)
    return _encode_image(arr, fmt="PNG")


def _make_clear_forest_image() -> bytes:
    """Duman veya ates icermeyen temiz orman + mavi gokyuzu gorseli uretir."""
    h, w = 128, 128
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    arr[:48, :, :] = [65, 135, 225]  # Mavi gokyuzu
    arr[48:, :, :] = [30, 110, 38]   # Yesil orman
    return _encode_image(arr, fmt="PNG")


def _make_fire_and_smoke_image() -> bytes:
    """Alev cekirdegi ve duman iceren test gorseli uretir."""
    h, w = 128, 128
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    arr[:, :] = [25, 90, 30]
    arr[10:70, 25:105] = [195, 198, 202]  # Duman
    arr[70:105, 45:85] = [245, 95, 20]    # Alev
    return _encode_image(arr, fmt="PNG")


def test_rejects_invalid_mime_type_and_oversized_file() -> None:
    """Kabul kriteri: Gecersiz dosya tipi veya 5 MB ustu gorsel reddedilir."""
    ngo_token = create_access_token(subject="ngo-1", role=UserRole.NGO_VOLUNTEER, organization="AKUT")
    headers = {"Authorization": f"Bearer {ngo_token}"}

    # 1) Gecersiz MIME tipi (text/plain) -> 415
    resp_bad_mime = client.post(
        "/api/v1/reports",
        headers=headers,
        data={"tc_no": VALID_TC, "lat": "36.862", "lon": "28.280", "description": "Test"},
        files={"image": ("note.txt", b"not an image", "text/plain")},
    )
    assert resp_bad_mime.status_code == 415

    # 2) Sahte MIME basligi (PNG icerigi JPEG olarak gonderilirse) -> 415
    png_bytes = _make_clear_forest_image()
    resp_spoofed = client.post(
        "/api/v1/reports",
        headers=headers,
        data={"tc_no": VALID_TC, "lat": "36.862", "lon": "28.280"},
        files={"image": ("spoof.jpg", png_bytes, "image/jpeg")},
    )
    assert resp_spoofed.status_code == 415

    # 3) 5 MB ustu dosya -> 413
    oversized = b"0" * (5 * 1024 * 1024 + 1)
    resp_big = client.post(
        "/api/v1/reports",
        headers=headers,
        data={"tc_no": VALID_TC, "lat": "36.862", "lon": "28.280"},
        files={"image": ("huge.jpg", oversized, "image/jpeg")},
    )
    assert resp_big.status_code == 413

    # 4) Turkiye sinirlari disindaki GPS koordinati -> 422
    resp_coords = client.post(
        "/api/v1/reports",
        headers=headers,
        data={"tc_no": VALID_TC, "lat": "48.8566", "lon": "2.3522"},
        files={"image": ("clear.png", png_bytes, "image/png")},
    )
    assert resp_coords.status_code == 422


def test_exif_metadata_is_stripped_before_inference() -> None:
    """Yuklenen JPEG icindeki EXIF meta verileri isleme oncesinde temizlenmelidir."""
    arr = np.full((64, 64, 3), 120, dtype=np.uint8)
    exif = Image.Exif()
    exif[0x010F] = "TestCameraMaker"  # Make
    exif[0x0110] = "TestModelX"       # Model
    raw_with_exif = _encode_image(arr, fmt="JPEG", exif_bytes=exif.tobytes())

    assert len(Image.open(io.BytesIO(raw_with_exif)).getexif()) >= 2

    sanitized_bytes, _, info = validate_and_sanitize_image(
        raw_bytes=raw_with_exif,
        declared_mime="image/jpeg",
    )
    assert info.exif_stripped is True
    assert info.mime_type == "image/jpeg"
    assert len(Image.open(io.BytesIO(sanitized_bytes)).getexif()) == 0


def test_smoke_dense_image_returns_verified_smoke_and_clear_is_filtered() -> None:
    """Kabul kriteri: Duman yogunluklu test gorselinde guven skoru ve durum etiketi doner."""
    ngo_token = create_access_token(subject="ngo-akut-7", role=UserRole.NGO_VOLUNTEER, organization="AKUT")
    headers = {"Authorization": f"Bearer {ngo_token}"}

    # Yogun dumanli gorsel -> VERIFIED_SMOKE
    smoke_bytes = _make_smoke_forest_image()
    resp_smoke = client.post(
        "/api/v1/reports",
        headers=headers,
        data={"tc_no": VALID_TC, "lat": "36.865", "lon": "28.285", "description": "Marmaris sirtlarinda yogun duman"},
        files={"image": ("smoke.png", smoke_bytes, "image/png")},
    )
    assert resp_smoke.status_code == 201
    smoke_data = resp_smoke.json()
    assert smoke_data["report_id"].startswith("RPT-")
    assert smoke_data["image"]["exif_stripped"] is True
    assert smoke_data["verification"]["model_mode"] == "lightweight"
    assert smoke_data["verification"]["confidence_score"] >= 0.70
    assert smoke_data["verification"]["status"] == "VERIFIED_SMOKE"
    assert smoke_data["verification"]["detected_class"] == "smoke"

    # Alev + duman gorseli -> fire_and_smoke
    fire_bytes = _make_fire_and_smoke_image()
    resp_fire = client.post(
        "/api/v1/reports",
        headers=headers,
        data={"tc_no": VALID_TC, "lat": "37.034", "lon": "27.430"},
        files={"image": ("fire.png", fire_bytes, "image/png")},
    )
    assert resp_fire.status_code == 201
    assert resp_fire.json()["verification"]["status"] == "VERIFIED_SMOKE"
    assert resp_fire.json()["verification"]["detected_class"] == "fire_and_smoke"

    # Temiz orman/gokyuzu gorseli -> LOW_CONFIDENCE_FILTERED
    clear_bytes = _make_clear_forest_image()
    resp_clear = client.post(
        "/api/v1/reports",
        headers=headers,
        data={"tc_no": VALID_TC, "lat": "36.900", "lon": "28.300"},
        files={"image": ("clear.png", clear_bytes, "image/png")},
    )
    assert resp_clear.status_code == 201
    clear_data = resp_clear.json()
    assert clear_data["verification"]["confidence_score"] < 0.40
    assert clear_data["verification"]["status"] == "LOW_CONFIDENCE_FILTERED"


def test_operator_override_requires_rbac_and_records_audit() -> None:
    """Operator ihbar durumunu guncelleyebilir; STK gonullusu 403 alir ve denetim kaydi olusur."""
    ngo_token = create_access_token(subject="ngo-2", role=UserRole.NGO_VOLUNTEER, organization="TEMA")
    ogm_token = create_access_token(subject="ogm-op-5", role=UserRole.OGM_OPERATOR, organization="OGM")

    create_resp = client.post(
        "/api/v1/reports",
        headers={"Authorization": f"Bearer {ngo_token}"},
        data={"tc_no": VALID_TC, "lat": "36.862", "lon": "28.280"},
        files={"image": ("clear.png", _make_clear_forest_image(), "image/png")},
    )
    assert create_resp.status_code == 201
    report_id = create_resp.json()["report_id"]

    # STK gonullusu override yapamaz -> 403 + AUTH_ACCESS_DENIED
    ngo_override = client.post(
        f"/api/v1/reports/{report_id}/override",
        headers={"Authorization": f"Bearer {ngo_token}"},
        json={"status": "VERIFIED_SMOKE", "note": "Gonullu onay denemesi"},
    )
    assert ngo_override.status_code == 403
    assert len(get_audit_events(action=AuditAction.AUTH_ACCESS_DENIED)) == 1

    # OGM_OPERATOR override yapabilir -> 200 + REPORT_VERIFICATION_OVERRIDE
    ogm_override = client.post(
        f"/api/v1/reports/{report_id}/override",
        headers={"Authorization": f"Bearer {ogm_token}"},
        json={"status": "NEEDS_OPERATOR_REVIEW", "note": "Termal kamera ile teyit bekleniyor"},
    )
    assert ogm_override.status_code == 200
    overridden = ogm_override.json()
    assert overridden["verification"]["status"] == "NEEDS_OPERATOR_REVIEW"
    assert overridden["overridden_by"] == "ogm-op-5"

    overrides = get_audit_events(action=AuditAction.REPORT_VERIFICATION_OVERRIDE)
    assert len(overrides) == 1
    assert overrides[0].details["report_id"] == report_id
    assert overrides[0].details["new_status"] == "NEEDS_OPERATOR_REVIEW"


def _submit(token: str, **extra):
    return client.post(
        "/api/v1/reports",
        headers={"Authorization": f"Bearer {token}"},
        data={"lat": "36.862", "lon": "28.280", **extra},
        files={"image": ("clear.png", _make_clear_forest_image(), "image/png")},
    )


def test_report_requires_valid_tc_no() -> None:
    token = create_access_token(subject="ngo-tc", role=UserRole.NGO_VOLUNTEER)
    assert _submit(token).status_code == 422
    for bad in ("", "123", "12345678901", "01234567890", "abcdefghijk"):
        assert _submit(token, tc_no=bad).status_code == 422, bad

    ok = _submit(token, tc_no=VALID_TC)
    assert ok.status_code == 201
    assert ok.json()["tc_masked"] == "100******46"
    assert VALID_TC not in ok.text


def test_report_tc_must_match_account_and_is_hidden_from_other_volunteers() -> None:
    reg = register_and_verify(
        client,
        {
            "full_name": "Ihbar Eden",
            "tc_no": VALID_TC,
            "phone": "05321112233",
            "email": "ihbar@example.com",
            "password": "gucluSifre123",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    assert _submit(token, tc_no=OTHER_VALID_TC).status_code == 403
    assert _submit(token, tc_no=VALID_TC).status_code == 201

    def listed_tc(auth_token: str):
        resp = client.get("/api/v1/reports", headers={"Authorization": f"Bearer {auth_token}"})
        assert len(resp.json()) == 1
        return resp.json()[0]["tc_masked"]

    assert listed_tc(token) == "100******46"
    assert listed_tc(create_access_token(subject="ogm", role=UserRole.OGM_OPERATOR)) == "100******46"
    assert listed_tc(create_access_token(subject="baska", role=UserRole.NGO_VOLUNTEER)) is None
