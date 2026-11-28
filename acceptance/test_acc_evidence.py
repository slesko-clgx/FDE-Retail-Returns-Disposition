"""Acceptance tests: R1 evidence check (check_evidence).

Gap strings are asserted only where the spec shows the exact format
(R1: `LABEL: missing`, `FRONT: 800 px`, `FRONT: not a JPEG`). For a missing
required field (tag_status, inspection_result, unit_price_paid) the spec does
not define the string, so only the gap count is asserted (candidate spec gap).
JPEG fixtures always have the same pixel size as the photo metadata, so the
tests do not depend on whether the build measures the long edge from metadata
or from the decoded image (also a candidate spec gap).
"""
from __future__ import annotations

from _support import (
    Config,
    Photo,
    default_photos,
    jpeg_bytes_for,
    make_item,
    png,
)
from triage.evidence import check_evidence


def _photos(**views):
    """Default photos with some views replaced (None removes the view)."""
    by_view = {p.view: [p] for p in default_photos()}
    for view, photos in views.items():
        by_view[view] = photos or []
    return [p for ps in by_view.values() for p in ps]


def _gaps(item, photo_bytes=None):
    if photo_bytes is None:
        photo_bytes = jpeg_bytes_for(item.photos)
    return check_evidence(item, photo_bytes, Config())


def test_complete_evidence_has_no_gaps():
    """R1 passes for the default (H1) unit: three usable photos and all fields set."""
    assert _gaps(make_item()) == []


def test_r1_missing_label_photo():
    """R1 acceptance, E8: no LABEL photo gives a gap listing `LABEL: missing`."""
    item = make_item(photos=_photos(LABEL=None))
    assert _gaps(item) == ["LABEL: missing"]


def test_f4_front_photo_too_small():
    """F4, R1 example: an 800 px FRONT photo gives `FRONT: 800 px`."""
    item = make_item(photos=_photos(FRONT=[Photo("p-front", "FRONT", 800, 600)]))
    assert _gaps(item) == ["FRONT: 800 px"]


def test_f4_front_photo_fails_to_decode():
    """F4, R1 example: FRONT bytes that do not decode give `FRONT: not a JPEG`."""
    item = make_item()
    photo_bytes = jpeg_bytes_for(item.photos)
    photo_bytes["p-front"] = b"this is not an image"
    assert _gaps(item, photo_bytes) == ["FRONT: not a JPEG"]


def test_r1_png_is_not_a_jpeg():
    """§3 usable photo: bytes must 'decode as JPEG'; a valid PNG of good size does not."""
    item = make_item()
    photo_bytes = jpeg_bytes_for(item.photos)
    photo_bytes["p-front"] = png(1600, 1200)
    assert _gaps(item, photo_bytes) == ["FRONT: not a JPEG"]


def test_r1_long_edge_boundary_and_orientation():
    """§3 usable photo: long edge at least MIN_PHOTO_LONG_EDGE_PX (1024), either orientation."""
    landscape = make_item(photos=_photos(FRONT=[Photo("p-front", "FRONT", 1024, 768)]))
    portrait = make_item(photos=_photos(BACK=[Photo("p-back", "BACK", 768, 1024)]))
    too_small = make_item(photos=_photos(LABEL=[Photo("p-label", "LABEL", 1023, 700)]))
    assert _gaps(landscape) == []
    assert _gaps(portrait) == []
    assert _gaps(too_small) == ["LABEL: 1023 px"]


def test_r1_one_usable_photo_per_view_is_enough():
    """R1: 'at least one usable photo of each of FRONT, BACK, LABEL'."""
    item = make_item(
        photos=_photos(
            FRONT=[
                Photo("p-front-small", "FRONT", 800, 600),
                Photo("p-front", "FRONT", 1600, 1200),
            ]
        )
    )
    assert _gaps(item) == []


def test_r1_lists_each_gap():
    """R1: the task lists each gap with its reason (order not specified)."""
    item = make_item(
        photos=_photos(LABEL=None, BACK=[Photo("p-back", "BACK", 800, 600)])
    )
    assert sorted(_gaps(item)) == sorted(["LABEL: missing", "BACK: 800 px"])


def test_e1_null_price_is_an_evidence_gap():
    """E1 (null price stays AWAITING_EVIDENCE), R1: unit_price_paid must not be null."""
    assert len(_gaps(make_item(unit_price_paid=None))) == 1


def test_r1_null_tag_status_is_an_evidence_gap():
    """R1: tag_status must not be null (gap string not defined by the spec)."""
    assert len(_gaps(make_item(tag_status=None))) == 1


def test_r1_null_inspection_result_is_an_evidence_gap():
    """R1 acceptance ('no inspection result'): inspection_result must not be null."""
    assert len(_gaps(make_item(inspection_result=None, inspection_flags=[]))) == 1


def test_r1_everything_missing_gives_one_gap_each():
    """R1 + brief §3 ('one string per gap'): 3 null fields and 3 missing views give 6 gaps."""
    item = make_item(
        unit_price_paid=None,
        tag_status=None,
        inspection_result=None,
        inspection_flags=[],
        photos=[],
    )
    gaps = _gaps(item, {})
    assert len(gaps) == 6
    assert {"FRONT: missing", "BACK: missing", "LABEL: missing"} <= set(gaps)


def test_r1_detail_photo_is_not_required():
    """R1 requires FRONT, BACK and LABEL only; a usable DETAIL photo changes nothing."""
    item = make_item(photos=default_photos() + [Photo("p-detail", "DETAIL", 1600, 1200)])
    assert _gaps(item) == []
