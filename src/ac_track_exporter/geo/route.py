"""Assemble a continuous route from user-selected OSM ways.

The user picks way ids (visible on openstreetmap.org) and optionally a start
and end node to cut a section out of them. Ways are given in any order and any
direction; they must connect END TO END. Branches, gaps and ambiguous
connections are errors, never guesses (docs/osm-import.md §Selezione).
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

from ..core.diagnostics import Report
from .osm import OsmData, OsmError, OsmWay

#: Fallback carriageway widths (metres) by ``highway=*`` when the way has no
#: ``width``/``lanes`` tags. Typical Italian values (D.M. 5/11/2001 classes are
#: wider for new roads; existing minor roads are often narrower). Certainty: H.
DEFAULT_WIDTH_BY_HIGHWAY: dict[str, float] = {
    "motorway": 7.5,
    "trunk": 7.5,
    "primary": 7.0,
    "secondary": 6.5,
    "tertiary": 6.0,
    "unclassified": 5.0,
    "residential": 5.5,
    "service": 4.0,
    "track": 3.0,
}
DEFAULT_LANE_WIDTH = 3.25
FALLBACK_WIDTH = 6.0

_WIDTH_RE = re.compile(r"^\s*([0-9]+(?:[.,][0-9]+)?)\s*(m)?\s*$")


@dataclass
class Route:
    node_ids: list[int]
    latlon: list[tuple[float, float]]
    way_ids: list[int]
    closed: bool
    width_m: float
    width_source: str
    tags_summary: dict[str, list[str]] = field(default_factory=dict)


def way_width(way: OsmWay) -> tuple[float | None, str]:
    """Width from ``width`` or ``lanes`` tags; ``(None, reason)`` if absent/unparseable."""
    w = way.tags.get("width")
    if w:
        m = _WIDTH_RE.match(w)
        if m:
            return float(m.group(1).replace(",", ".")), f"way {way.id}: width={w}"
        return None, f"way {way.id}: unparseable width={w!r}"
    lanes = way.tags.get("lanes")
    if lanes and lanes.isdigit() and int(lanes) > 0:
        return int(lanes) * DEFAULT_LANE_WIDTH, f"way {way.id}: lanes={lanes} x {DEFAULT_LANE_WIDTH} m"
    return None, f"way {way.id}: no width/lanes tag"


def _chain(ways: list[OsmWay]) -> tuple[list[int], bool]:
    """Order and orient ways into one node sequence. Raises OsmError on gaps/branches."""
    if len(ways) == 1 and ways[0].node_ids[0] == ways[0].node_ids[-1]:
        return list(ways[0].node_ids), True
    ends: Counter[int] = Counter()
    for w in ways:
        if w.node_ids[0] == w.node_ids[-1]:
            raise OsmError(f"way {w.id} is closed by itself; select it alone or split it")
        ends[w.node_ids[0]] += 1
        ends[w.node_ids[-1]] += 1
    branches = [n for n, c in ends.items() if c > 2]
    if branches:
        raise OsmError(f"selected ways branch at node(s) {sorted(branches)}")
    open_ends = sorted(n for n, c in ends.items() if c == 1)
    closed = not open_ends
    if not closed and len(open_ends) != 2:
        raise OsmError(
            f"selected ways do not form one continuous road (free ends at nodes {open_ends}); "
            "they must connect end to end"
        )
    start = open_ends[0] if open_ends else ways[0].node_ids[0]
    remaining = {w.id: w for w in ways}
    seq = [start]
    current = start
    while remaining:
        nxt = next(
            (w for w in sorted(remaining.values(), key=lambda w: w.id) if current in (w.node_ids[0], w.node_ids[-1])),
            None,
        )
        if nxt is None:
            raise OsmError(f"ways {sorted(remaining)} are disconnected from the rest")
        del remaining[nxt.id]
        nodes = nxt.node_ids if nxt.node_ids[0] == current else list(reversed(nxt.node_ids))
        seq.extend(nodes[1:])
        current = seq[-1]
    return seq, closed


def build_route(
    data: OsmData,
    way_ids: list[int],
    start_node: int | None = None,
    end_node: int | None = None,
    reverse: bool = False,
    width_override: float | None = None,
    report: Report | None = None,
) -> Route:
    report = report if report is not None else Report()
    if not way_ids:
        raise OsmError("no way ids given")
    missing = [w for w in way_ids if w not in data.ways]
    if missing:
        raise OsmError(f"way(s) {missing} not in the OSM file")
    ways = [data.ways[w] for w in dict.fromkeys(way_ids)]
    for w in ways:
        if len(w.node_ids) < 2:
            raise OsmError(f"way {w.id} has fewer than 2 nodes")
        absent = [n for n in w.node_ids if n not in data.nodes]
        if absent:
            raise OsmError(f"way {w.id}: {len(absent)} node(s) missing from the file (e.g. {absent[0]})")
        if "highway" not in w.tags:
            report.warning("OSM_NOT_HIGHWAY", "way has no highway=* tag", f"way {w.id}")
        for key in ("bridge", "tunnel"):
            if w.tags.get(key, "no") not in ("no", ""):
                report.warning("OSM_" + key.upper(), f"{key}={w.tags[key]}: model it by hand", f"way {w.id}")

    seq, closed = _chain(ways)
    if start_node is not None or end_node is not None:
        if closed:
            raise OsmError("start/end nodes on a closed loop are not supported yet")
        for label, node in (("start", start_node), ("end", end_node)):
            if node is not None and node not in seq:
                raise OsmError(f"{label} node {node} is not on the selected road")
        s = seq.index(start_node) if start_node is not None else 0
        e = seq.index(end_node) if end_node is not None else len(seq) - 1
        seq = seq[s:e + 1] if s <= e else list(reversed(seq[e:s + 1]))
        if len(seq) < 2:
            raise OsmError("start and end node coincide")
    if reverse:
        seq.reverse()
    if closed:
        seq = seq[:-1]  # drop the repeated first node; closure is implicit

    # width: explicit override > tags (length-agnostic median) > highway default
    if width_override is not None:
        width, source = width_override, "user override"
    else:
        tagged = [(way_width(w), w) for w in ways]
        values = sorted(v for (v, _), _ in tagged if v is not None)
        if values:
            width = values[len(values) // 2]
            source = "; ".join(src for (v, src), _ in tagged if v is not None)
            if values[0] != values[-1]:
                report.warning("OSM_WIDTH_VARIES", f"tagged widths {values}; using {width} m everywhere")
        else:
            kinds = [w.tags.get("highway", "") for w in ways]
            kind = Counter(kinds).most_common(1)[0][0]
            width = DEFAULT_WIDTH_BY_HIGHWAY.get(kind, FALLBACK_WIDTH)
            source = f"default for highway={kind or '?'}"
            report.warning("OSM_WIDTH_DEFAULT", f"no width tag: assumed {width} m ({source}); measure it")
    if not 2.0 <= width <= 30.0:
        raise OsmError(f"implausible road width {width} m")

    summary: dict[str, list[str]] = {}
    for key in ("highway", "name", "ref", "surface", "oneway", "maxspeed"):
        vals = sorted({w.tags[key] for w in ways if key in w.tags})
        if vals:
            summary[key] = vals
    return Route(
        node_ids=seq,
        latlon=[(data.nodes[n].lat, data.nodes[n].lon) for n in seq],
        way_ids=[w.id for w in ways],
        closed=closed,
        width_m=width,
        width_source=source,
        tags_summary=summary,
    )
