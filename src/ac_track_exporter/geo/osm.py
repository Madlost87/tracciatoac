"""OpenStreetMap data loading (offline) and optional Overpass download.

Supported inputs (docs/osm-import.md):

* OSM XML (``.osm``): "Export" on openstreetmap.org, JOSM "Save as", Overpass
  ``out body;`` or ``out geom;`` (inline ``<nd lat lon>`` is accepted);
* Overpass JSON (``[out:json]``) with ``nodes`` id lists and/or inline ``geometry``.

Data is © OpenStreetMap contributors, ODbL 1.0: see docs/licensing.md §OSM.

XML safety: parsed with the stdlib expat parser, which does not resolve
external entities; files above :data:`MAX_FILE_BYTES` are refused.

Network access happens ONLY in :func:`fetch_overpass`, called explicitly by
the ``osm-fetch`` CLI command; tests never use the network.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from .. import __version__

OSM_ATTRIBUTION = "© OpenStreetMap contributors, ODbL 1.0 (https://www.openstreetmap.org/copyright)"
MAX_FILE_BYTES = 200 * 1024 * 1024
DEFAULT_OVERPASS_URL = "https://overpass-api.de/api/interpreter"
#: Generic client identification, as required by the Overpass usage policy.
#: Deliberately contains no user-specific information.
USER_AGENT = f"ac_track_exporter/{__version__}"


class OsmError(ValueError):
    pass


@dataclass(frozen=True)
class OsmNode:
    id: int
    lat: float
    lon: float


@dataclass
class OsmWay:
    id: int
    node_ids: list[int]
    tags: dict[str, str] = field(default_factory=dict)


@dataclass
class OsmData:
    nodes: dict[int, OsmNode] = field(default_factory=dict)
    ways: dict[int, OsmWay] = field(default_factory=dict)
    #: data timestamp if the source provides one (Overpass ``osm3s.timestamp_osm_base``)
    timestamp: str = ""

    def merge(self, other: OsmData) -> None:
        self.nodes.update(other.nodes)
        self.ways.update(other.ways)
        self.timestamp = self.timestamp or other.timestamp


def _coord(value: object, what: str) -> float:
    try:
        v = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError) as exc:
        raise OsmError(f"invalid {what}: {value!r}") from exc
    return v


def _add_node(data: OsmData, nid: int, lat: object, lon: object) -> None:
    la, lo = _coord(lat, "lat"), _coord(lon, "lon")
    if not (-90 <= la <= 90 and -180 <= lo <= 180):
        raise OsmError(f"node {nid}: coordinates out of range ({la}, {lo})")
    data.nodes[nid] = OsmNode(nid, la, lo)


def parse_osm_xml(text: str | bytes) -> OsmData:
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise OsmError(f"invalid OSM XML: {exc}") from exc
    if root.tag != "osm":
        raise OsmError(f"root element is <{root.tag}>, expected <osm>")
    data = OsmData()
    meta = root.find("meta")
    if meta is not None:
        data.timestamp = meta.get("osm_base", "")
    for el in root:
        if el.tag == "node":
            _add_node(data, int(el.get("id", "0")), el.get("lat"), el.get("lon"))
        elif el.tag == "way":
            wid = int(el.get("id", "0"))
            refs = []
            for nd in el.findall("nd"):
                ref = int(nd.get("ref", "0"))
                refs.append(ref)
                if nd.get("lat") is not None:
                    _add_node(data, ref, nd.get("lat"), nd.get("lon"))
            tags = {t.get("k", ""): t.get("v", "") for t in el.findall("tag")}
            data.ways[wid] = OsmWay(wid, refs, tags)
    return data


def parse_overpass_json(text: str | bytes) -> OsmData:
    try:
        doc = json.loads(text)
    except json.JSONDecodeError as exc:
        raise OsmError(f"invalid Overpass JSON: {exc}") from exc
    if not isinstance(doc, dict) or not isinstance(doc.get("elements"), list):
        raise OsmError("Overpass JSON must contain an 'elements' list")
    data = OsmData(timestamp=str(doc.get("osm3s", {}).get("timestamp_osm_base", "")))
    for el in doc["elements"]:
        kind = el.get("type")
        if kind == "node":
            _add_node(data, int(el["id"]), el.get("lat"), el.get("lon"))
        elif kind == "way":
            wid = int(el["id"])
            refs = [int(r) for r in el.get("nodes", [])]
            geom = el.get("geometry")
            if geom is not None:
                if len(geom) != len(refs):
                    raise OsmError(f"way {wid}: geometry and nodes lengths differ")
                for ref, g in zip(refs, geom, strict=True):
                    _add_node(data, ref, g.get("lat"), g.get("lon"))
            data.ways[wid] = OsmWay(wid, refs, {str(k): str(v) for k, v in el.get("tags", {}).items()})
    return data


def load_osm(path: str | Path) -> OsmData:
    """Load ``.osm`` (XML) or ``.json`` (Overpass) by content sniffing."""
    p = Path(path)
    size = p.stat().st_size
    if size > MAX_FILE_BYTES:
        raise OsmError(f"{p}: {size} bytes exceeds limit {MAX_FILE_BYTES}; extract a smaller area")
    raw = p.read_bytes()
    head = raw.lstrip()[:1]
    if head == b"{":
        return parse_overpass_json(raw)
    if head == b"<":
        return parse_osm_xml(raw)
    raise OsmError(f"{p}: neither OSM XML nor Overpass JSON")


def overpass_query_for_ways(way_ids: list[int]) -> str:
    """Overpass QL returning the ways with tags and all their nodes."""
    if not way_ids or any(w <= 0 for w in way_ids):
        raise OsmError("way ids must be positive integers")
    ids = ",".join(str(w) for w in sorted(set(way_ids)))
    return f"[out:json][timeout:60];way(id:{ids});(._;>;);out body;"


Opener = Callable[[urllib.request.Request, float], bytes]


def _default_opener(req: urllib.request.Request, timeout: float) -> bytes:
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - https URL checked by caller
        data: bytes = resp.read(MAX_FILE_BYTES + 1)
    return data


def fetch_overpass(
    way_ids: list[int],
    endpoint: str = DEFAULT_OVERPASS_URL,
    timeout: float = 90.0,
    opener: Opener = _default_opener,
) -> bytes:
    """Download ways from an Overpass API endpoint; returns the raw JSON bytes.

    Only the way ids are sent (they identify a location: the caller must have
    the user's consent, which the CLI obtains by requiring the command itself).
    """
    if not endpoint.startswith("https://"):
        raise OsmError("only https:// Overpass endpoints are allowed")
    body = urllib.parse.urlencode({"data": overpass_query_for_ways(way_ids)}).encode("ascii")
    req = urllib.request.Request(endpoint, data=body, headers={"User-Agent": USER_AGENT})
    raw = opener(req, timeout)
    if len(raw) > MAX_FILE_BYTES:
        raise OsmError("Overpass response too large")
    parse_overpass_json(raw)  # validate before the caller saves it
    return raw
