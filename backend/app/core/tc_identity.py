"""TC Kimlik No bicim/kontrol basamagi dogrulamasi ve maskeleme."""

import re


def is_valid_tc_no(value: str) -> bool:
    """11 hane ve resmi kontrol basamaklarini denetler; numaranin kime ait oldugunu dogrulamaz."""
    if not re.fullmatch(r"[1-9][0-9]{10}", value):
        return False
    digits = [int(ch) for ch in value]
    tenth = (sum(digits[0:9:2]) * 7 - sum(digits[1:8:2])) % 10
    return digits[9] == tenth and digits[10] == sum(digits[:10]) % 10


def mask_tc_no(value: str) -> str:
    """TC Kimlik No'yu yanit ve kayitlarda kullanilacak maskeli bicime cevirir."""
    return f"{value[:3]}******{value[-2:]}"
