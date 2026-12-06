import configparser
import json
from pathlib import Path

from ac_track_exporter.track.mizzole_lighting import night_config

POINTS = [(0.0, float(y), 100.0) for y in range(0, 8001, 10)]
WIDTHS = [6.0] * len(POINTS)
ROOT = Path(__file__).resolve().parents[2]


def _sections(text: str) -> configparser.ConfigParser:
    # INIpp template sections ("[A : B]") and includes parse as plain sections here.
    cp = configparser.ConfigParser(strict=True, interpolation=None)
    cp.read_string(text)
    return cp


def test_fallback_keeps_the_eight_village_lights():
    cp = _sections(night_config(POINTS, WIDTHS))
    lights = [s for s in cp.sections() if s.startswith("LIGHT_") and s[6:].isdigit()]
    assert len(lights) == 8
    assert all(cp[s]["CONDITION"] == "ACTX_MIZZOLE_TWILIGHT" for s in lights)


def test_night_sources_become_lights_glow_and_fires():
    night = [
        {"kind": "lamp", "variant": "", "station_m": 400.0, "side": -1,
         "position": (4.0, 400.0, 105.7), "outward": (1.0, 0.0)},
        {"kind": "led", "variant": "red", "station_m": 1290.0, "side": -1,
         "position": (5.5, 1290.0, 100.95), "outward": (1.0, 0.0)},
        {"kind": "led", "variant": "green", "station_m": 1290.0, "side": 1,
         "position": (-4.8, 1290.0, 100.95), "outward": (-1.0, 0.0)},
        {"kind": "fire_barrel", "variant": "", "station_m": 1302.0, "side": 1,
         "position": (-7.0, 1302.0, 101.0), "outward": (-1.0, 0.0)},
    ]
    cp = _sections(night_config(POINTS, WIDTHS, night))
    lights = {cp[s]["DESCRIPTION"]: cp[s] for s in cp.sections() if s.startswith("LIGHT_") and s[6:].isdigit()}
    # 2 gantries + 1 lamp + 2 marker lights; village lamps now come from their meshes
    assert len(lights) == 5
    lamp = lights["Lampione a 400 m"]
    assert lamp["POSITION"] == "4.000, 105.700, -400.000"  # Blender (x, y, z) -> KN5 (x, z, -y)
    assert lamp["DIRECTION"].startswith("-0.270")  # leans back over the road (west of the pole)
    assert lights["Lucetta red a 1290 m"]["CONDITION"] == "ACTX_MIZZOLE_LED_BLINK"
    assert lights["Lucetta green a 1290 m"]["CONDITION"] == "ACTX_MIZZOLE_TWILIGHT"
    glow = {cp[s]["MATERIALS"]: cp[s] for s in cp.sections() if s.startswith("MATERIAL_ADJUSTMENT_")}
    assert set(glow) == {"mat_led_red", "mat_led_green", "mat_fire_glow"}
    assert all(g["KEY_0"] == "ksEmissive" and g["VALUE_0_OFF"] == "ORIGINAL" for g in glow.values())
    assert "INCLUDE: common/particles_track.ini" in cp.sections()
    assert cp["LIGHT_POLLUTION"]["RADIUS_KM"] == "6"
    fire = cp["ACTX_FIRE_0 : Particles_Bonfire"]
    assert fire["Position"] == "-7.000, 101.000, -1302.000"
    assert cp["CONDITION_1"]["FLASHING_FREQUENCY"]


def test_mizzole_layout_night_rows_are_valid():
    rows = json.loads((ROOT / "assets/mizzole-furniture-streetview.json").read_text(encoding="utf-8"))
    leds = [r for r in rows if r["kind"] == "led"]
    assert leds and all(r["variant"] in ("red", "green") and r["source"] == "placed" for r in leds)
    assert len(leds) <= 12  # few, only where it is dangerous
    assert 1 <= sum(r["kind"] == "fire_barrel" for r in rows) <= 12
    lamps = sorted(r["station_m"] for r in rows if r["kind"] == "lamp")
    gaps = [b - a for a, b in zip(lamps, lamps[1:], strict=False)]
    assert max(gaps) <= 115  # lit all the way at night


def test_fans_flares_are_coloured_csp_flares_without_barrels():
    night = [{"kind": "flare", "variant": "pink", "station_m": 1527.0, "side": -1,
              "position": (8.0, 1527.0, 101.4), "outward": (1.0, 0.0)}]
    cp = _sections(night_config(POINTS, WIDTHS, night))
    assert "INCLUDE: common/particles_track.ini" in cp.sections()
    flare = cp["ACTX_FLARE_0 : Particles_Flare"]
    assert flare["Position"] == "8.000, 101.400, -1527.000"
    assert flare["Color"] == "0.95, 0.1, 0.55"
    assert "Condition" not in flare  # day and night


def test_mizzole_layout_sponsors_and_flares():
    rows = json.loads((ROOT / "assets/mizzole-furniture-streetview.json").read_text(encoding="utf-8"))
    sponsors = [r for r in rows if r["kind"] == "sponsor"]
    assert {r["variant"] for r in sponsors} == {"md_banner", "sempre_se", "md_logo"}
    for r in sponsors:
        texture = {"md_banner": "sponsor_md_banner.png", "sempre_se": "sponsor_sempre_se.png",
                   "md_logo": "sponsor_md_logo.png"}[r["variant"]]
        assert (ROOT / "assets/sponsors" / texture).is_file()
        assert r["gap_m"] >= 1.5  # banners are turned 25 deg: inner edge stays > 1 m from the road
    flares = [r for r in rows if r["kind"] == "flare"]
    assert 1 <= len(flares) <= 16
    assert all(r["variant"] in ("red", "pink", "yellow", "green", "blue") for r in flares)
