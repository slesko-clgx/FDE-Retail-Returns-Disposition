from __future__ import annotations

import io

from PIL import Image

from triage.config import Config
from triage.models import Photo, ReturnItem

_REQUIRED_VIEWS = ("FRONT", "BACK", "LABEL")


def _is_jpeg(data: bytes) -> bool:
    try:
        with Image.open(io.BytesIO(data)) as img:
            return img.format == "JPEG"
    except Exception:
        return False


def _view_gap(
    view: str, photos: list[Photo], photo_bytes: dict[str, bytes], config: Config
) -> str | None:
    view_photos = [p for p in photos if p.view == view]
    if not view_photos:
        return f"{view}: missing"

    for photo in view_photos:
        data = photo_bytes.get(photo.photo_id)
        if data is not None and _is_jpeg(data):
            long_edge = max(photo.width_px, photo.height_px)
            if long_edge >= config.min_photo_long_edge_px:
                return None

    first = view_photos[0]
    data = photo_bytes.get(first.photo_id)
    if data is None or not _is_jpeg(data):
        return f"{view}: not a JPEG"
    long_edge = max(first.width_px, first.height_px)
    return f"{view}: {long_edge} px"


def check_evidence(
    item: ReturnItem, photo_bytes: dict[str, bytes], config: Config
) -> list[str]:
    gaps: list[str] = []

    if item.tag_status is None:
        gaps.append("tag_status: missing")
    if item.inspection_result is None:
        gaps.append("inspection_result: missing")
    if item.unit_price_paid is None:
        gaps.append("unit_price_paid: missing")

    for view in _REQUIRED_VIEWS:
        gap = _view_gap(view, item.photos, photo_bytes, config)
        if gap is not None:
            gaps.append(gap)

    return gaps
