---
name: maps-timelines-diagrams
description: Plan accurate maps, chronological timelines, relationship diagrams and basketball play diagrams.
---
# Maps, Timelines and Diagrams

Select `map`, `timeline`, `diagram` or `game` only when the supplied facts support the graphic.

- Timeline: `events` is an array of objects with `date` or `time`, `title` or `label`, and optional `detail`. Preserve chronology; do not invent dates.
- Map / route: `route_points` is an array of objects with `x`, `y` (0–100) and `label`. Use as a conceptual route or relationship layout unless real coordinates/map data are supplied. Never make a conceptual diagram look like a geographically accurate map.
- Relationship / process diagram: `nodes` contains objects with `label` or `title`; `edges` contains integer `from` and `to` node indexes. Use only supported relationships.
- Basketball play: `court_points` is an array of `x`, `y` values from 0–100. Use only when a play sequence is actually described or supplied. Do not fabricate player movement or tactical details.
