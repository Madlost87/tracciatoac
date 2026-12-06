import pytest

from ac_track_exporter.core.model import DummyNode, TrackMetadata
from ac_track_exporter.demo import demo_document, demo_metadata
from ac_track_exporter.validation import validate_document


@pytest.fixture
def demo():
    return demo_document(), demo_metadata()


def remove_node(doc, name):
    doc.root.children = [c for c in doc.root.children if c.name != name]


def test_demo_has_no_errors(demo):
    report = validate_document(*demo)
    assert not report.has_errors, report.format()
    assert "HELPER_ORIENTATION" in report.codes()


@pytest.mark.parametrize(
    "removed,code",
    [
        ("AC_START_0", "HELPER_START_MISSING"),
        ("AC_PIT_0", "META_PITBOXES"),
        ("AC_TIME_0_R", "HELPER_TIME_UNPAIRED"),
        ("1ROAD_main", "SURF_NO_ROAD"),
    ],
)
def test_missing_required_items(demo, removed, code):
    doc, meta = demo
    remove_node(doc, removed)
    report = validate_document(doc, meta)
    assert report.has_errors and code in report.codes()


def test_no_timing_gate(demo):
    doc, meta = demo
    remove_node(doc, "AC_TIME_0_L")
    remove_node(doc, "AC_TIME_0_R")
    assert "HELPER_TIME_MISSING" in validate_document(doc, meta).codes()


def test_unknown_surface_key(demo):
    doc, meta = demo
    doc.mesh_nodes()[0].name = "1PINKTARMAC"
    assert "SURF_UNKNOWN_KEY" in validate_document(doc, meta).codes()


def test_bad_slug(demo):
    doc, _ = demo
    report = validate_document(doc, TrackMetadata(slug="Bad Slug!", name="x"))
    assert "META_SLUG" in report.codes()


def test_unknown_helper_and_duplicate(demo):
    doc, meta = demo
    doc.root.children.append(DummyNode("AC_SOMETHING"))
    doc.root.children.append(DummyNode("AC_START_0"))
    codes = validate_document(doc, meta).codes()
    assert {"HELPER_UNKNOWN", "HELPER_DUPLICATE"} <= codes


def test_scale_sanity(demo):
    doc, meta = demo
    for m in doc.mesh_nodes():
        m.vertices = [type(v)(tuple(c / 100 for c in v.position), v.normal, v.uv, v.tangent) for v in m.vertices]
    assert "SCALE_TOO_SMALL" in validate_document(doc, meta).codes()


def test_texture_format(demo):
    doc, meta = demo
    doc.textures[0] = type(doc.textures[0])(doc.textures[0].name, b"GIF89a....")
    assert "TEX_FORMAT" in validate_document(doc, meta).codes()


def test_ab_timing_replaces_lap_gate(demo):
    doc, meta = demo
    gate = next(d for d in doc.dummy_nodes() if d.name == "AC_TIME_0_L")
    for name in ("AC_TIME_0_L", "AC_TIME_0_R"):
        remove_node(doc, name)
    import copy

    for name in ("AC_AB_START_L", "AC_AB_START_R", "AC_AB_FINISH_L"):
        clone = copy.deepcopy(gate)
        clone.name = name
        doc.root.children.append(clone)
    codes = validate_document(doc, meta).codes()
    assert "HELPER_TIME_MISSING" not in codes
    assert "HELPER_AB_UNPAIRED" in codes  # AC_AB_FINISH_R is missing
