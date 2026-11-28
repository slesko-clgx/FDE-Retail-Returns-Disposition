from __future__ import annotations

from decimal import Decimal

from triage.evidence import check_evidence
from triage.models import Photo

from .conftest import base_item, make_jpeg_bytes, make_png_bytes


def photo_bytes_for(item, **extra) -> dict[str, bytes]:
    data = {p.photo_id: make_jpeg_bytes(p.width_px, p.height_px) for p in item.photos}
    data.update(extra)
    return data


def test_passes_with_all_evidence_present(config):
    item = base_item()
    gaps = check_evidence(item, photo_bytes_for(item), config)
    assert gaps == []


def test_missing_label_photo_gives_single_gap(config):
    item = base_item(photos=[Photo("p-front", "FRONT", 1200, 1200), Photo("p-back", "BACK", 1200, 1200)])
    gaps = check_evidence(item, photo_bytes_for(item), config)
    assert gaps == ["LABEL: missing"]


def test_small_photo_gives_px_gap(config):
    item = base_item(photos=[Photo("p-front", "FRONT", 800, 600), Photo("p-back", "BACK", 1200, 1200), Photo("p-label", "LABEL", 1200, 1200)])
    gaps = check_evidence(item, photo_bytes_for(item), config)
    assert gaps == ["FRONT: 800 px"]


def test_non_jpeg_photo_gives_jpeg_gap(config):
    item = base_item()
    photo_bytes = photo_bytes_for(item)
    photo_bytes["p-front"] = make_png_bytes(1200, 1200)
    gaps = check_evidence(item, photo_bytes, config)
    assert gaps == ["FRONT: not a JPEG"]


def test_photo_bytes_missing_from_dict_treated_as_not_a_jpeg(config):
    item = base_item()
    photo_bytes = photo_bytes_for(item)
    del photo_bytes["p-label"]
    gaps = check_evidence(item, photo_bytes, config)
    assert gaps == ["LABEL: not a JPEG"]


def test_any_usable_photo_for_view_is_enough(config):
    item = base_item(
        photos=[
            Photo("p-front-bad", "FRONT", 800, 600),
            Photo("p-front-good", "FRONT", 1200, 1200),
            Photo("p-back", "BACK", 1200, 1200),
            Photo("p-label", "LABEL", 1200, 1200),
        ]
    )
    photo_bytes = photo_bytes_for(item)
    gaps = check_evidence(item, photo_bytes, config)
    assert gaps == []


def test_tag_status_null_gives_gap(config):
    item = base_item(tag_status=None)
    gaps = check_evidence(item, photo_bytes_for(item), config)
    assert gaps == ["tag_status: missing"]


def test_inspection_result_null_gives_gap(config):
    item = base_item(inspection_result=None)
    gaps = check_evidence(item, photo_bytes_for(item), config)
    assert gaps == ["inspection_result: missing"]


def test_unit_price_paid_null_gives_gap(config):
    item = base_item(unit_price_paid=None)
    gaps = check_evidence(item, photo_bytes_for(item), config)
    assert gaps == ["unit_price_paid: missing"]


def test_multiple_gaps_in_fixed_order(config):
    item = base_item(
        tag_status=None,
        unit_price_paid=None,
        photos=[Photo("p-back", "BACK", 1200, 1200)],
    )
    gaps = check_evidence(item, photo_bytes_for(item), config)
    assert gaps == [
        "tag_status: missing",
        "unit_price_paid: missing",
        "FRONT: missing",
        "LABEL: missing",
    ]
