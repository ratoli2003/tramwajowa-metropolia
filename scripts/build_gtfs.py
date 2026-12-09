#!/usr/bin/env python3
"""Build a compact tram-only GTFS feed from the official ZTM CKAN dataset."""
from __future__ import annotations
import csv, gzip, io, json, re, sys, time, urllib.request, zipfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

PACKAGE_ID = "rozklady-jazdy-i-lokalizacja-przystankow-gtfs-wersja-rozszerzona"
API_URL = "https://otwartedane.metropoliagzm.pl/api/3/action/package_show?id=" + PACKAGE_ID
UA = "TramwajowaMetropolia/2.4 (+https://github.com/ratoli2003/tramwajowa-metropolia)"

def fetch(url, attempts=4):
    last = None
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=180) as response:
                return response.read()
        except Exception as exc:
            last = exc
            if attempt + 1 < attempts:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"Nie udało się pobrać {url}: {last}")

def tables_from_zip(raw):
    result = defaultdict(list)
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        for name in zf.namelist():
            base = name.rsplit("/", 1)[-1].lower()
            if not base.endswith(".txt"):
                continue
            raw_text = zf.read(name)
            try:
                content = raw_text.decode("utf-8-sig")
            except UnicodeDecodeError:
                content = raw_text.decode("cp1250", errors="replace")
            for row in csv.DictReader(io.StringIO(content)):
                result[base].append({str(k).strip(): (v or "").strip() for k, v in row.items() if k})
    return result

def unique(rows):
    seen, out = set(), []
    for row in rows:
        key = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        if key not in seen:
            seen.add(key)
            out.append(row)
    return out

def num(value):
    try:
        x = float(value)
        return x if x == x and abs(x) != float("inf") else None
    except (TypeError, ValueError):
        return None

def main():
    metadata = json.loads(fetch(API_URL).decode("utf-8"))
    if not metadata.get("success"):
        raise RuntimeError("Oficjalne API CKAN nie zwróciło poprawnych metadanych ZTM.")
    groups = defaultdict(list)
    for resource in metadata["result"].get("resources", []):
        name = resource.get("name") or resource.get("url") or ""
        m = re.search(r"schedule_ZTM_(20\d{2}\.\d{2}\.\d{2})_.*\.zip$", name, re.I)
        if m and resource.get("url"):
            groups[m.group(1)].append(resource)
    if not groups:
        raise RuntimeError("Nie znaleziono plików schedule_ZTM_*.zip w aktualnym zestawie danych.")
    counts = {date: len(items) for date, items in groups.items()}
    print("Archiwa ZTM według dat: " + json.dumps(counts, ensure_ascii=False, sort_keys=True))
    # Nowy zestaw może być publikowany etapami. Nie łącz części z różnych dat.
    complete_dates = [date for date, items in groups.items() if len(items) == 7]
    if not complete_dates:
        raise RuntimeError("Nie znaleziono kompletnego siedmioczęściowego wydania GTFS ZTM.")
    latest = max(complete_dates)
    selected = sorted(groups[latest], key=lambda r: r.get("name", ""))
    newest_available = max(groups)
    if newest_available != latest:
        print(f"Nowsze wydanie {newest_available} ma {counts[newest_available]} z 7 części. Używam kompletnego wydania {latest}.")
    print(f"GTFS ZTM: kompletne wydanie {latest}, archiwa: {len(selected)}")
    merged = defaultdict(list)
    source_files = []
    for i, resource in enumerate(selected, 1):
        name = resource.get("name") or f"part-{i}.zip"
        print(f"Pobieranie {i}/7: {name}")
        for table, rows in tables_from_zip(fetch(resource["url"])).items():
            merged[table].extend(rows)
        source_files.append(name)
    merged = {name: unique(rows) for name, rows in merged.items()}
    routes = [r for r in merged.get("routes.txt", []) if r.get("route_type") == "0"]
    route_ids = {r.get("route_id", "") for r in routes}
    if not routes:
        raise RuntimeError("W najnowszym GTFS nie znaleziono tras tramwajowych route_type=0.")
    trips = [t for t in merged.get("trips.txt", []) if t.get("route_id") in route_ids]
    trip_ids = {t.get("trip_id", "") for t in trips}
    stop_times = [s for s in merged.get("stop_times.txt", []) if s.get("trip_id") in trip_ids]
    rows_by_trip = defaultdict(list)
    for row in stop_times:
        rows_by_trip[row.get("trip_id", "")].append(row)
    for rows in rows_by_trip.values():
        rows.sort(key=lambda x: int(x.get("stop_sequence") or 0))
    stops_by_id = {s.get("stop_id", ""): s for s in merged.get("stops.txt", [])}
    used_stops = {s.get("stop_id", "") for s in stop_times}
    stops = []
    for s in merged.get("stops.txt", []):
        if s.get("stop_id") not in used_stops:
            continue
        lat, lon = num(s.get("stop_lat")), num(s.get("stop_lon"))
        if lat is not None and lon is not None:
            stops.append({"id": s.get("stop_id", ""), "name": s.get("stop_name", ""), "lat": lat, "lon": lon, "parent": s.get("parent_station", "")})
    shape_ids = {t.get("shape_id", "") for t in trips if t.get("shape_id")}
    shapes = []
    for s in merged.get("shapes.txt", []):
        if s.get("shape_id") not in shape_ids:
            continue
        lat, lon = num(s.get("shape_pt_lat")), num(s.get("shape_pt_lon"))
        if lat is not None and lon is not None:
            shapes.append({"shapeId": s.get("shape_id", ""), "lat": lat, "lon": lon, "seq": num(s.get("shape_pt_sequence")) or 0})
    shapes.sort(key=lambda x: (x["shapeId"], x["seq"]))
    trips_by_route, route_stop_ids = defaultdict(list), defaultdict(set)
    for trip in trips:
        rid = trip.get("route_id", "")
        trips_by_route[rid].append(trip)
        route_stop_ids[rid].update(x.get("stop_id", "") for x in rows_by_trip.get(trip.get("trip_id", ""), []) if x.get("stop_id"))
    imported_routes = []
    for r in routes:
        rid = r.get("route_id", "")
        route_trips = trips_by_route.get(rid, [])
        sample = max(route_trips, key=lambda x: len(rows_by_trip.get(x.get("trip_id", ""), [])), default=None)
        sample_stops = rows_by_trip.get(sample.get("trip_id", ""), []) if sample else []
        first = stops_by_id.get(sample_stops[0].get("stop_id", "")) if sample_stops else {}
        last = stops_by_id.get(sample_stops[-1].get("stop_id", "")) if sample_stops else {}
        color = r.get("route_color") or "4778ef"
        text_color = r.get("route_text_color") or "ffffff"
        imported_routes.append({
            "routeId": rid, "shortName": r.get("route_short_name") or rid,
            "longName": r.get("route_long_name") or "", "routeType": r.get("route_type", "0"),
            "agencyId": r.get("agency_id", ""), "color": "#" + color.lstrip("#"),
            "textColor": "#" + text_color.lstrip("#"), "tripCount": len(route_trips),
            "stopCount": len(route_stop_ids.get(rid, set())),
            "from": (first or {}).get("stop_name") or "Początek nieznany",
            "to": (last or {}).get("stop_name") or "Koniec nieznany",
            "sampleTripId": (sample or {}).get("trip_id", ""),
            "shapeId": (sample or {}).get("shape_id", ""),
            "tripIds": [t.get("trip_id", "") for t in route_trips]
        })
    imported_routes.sort(key=lambda x: x["shortName"].casefold())
    service_ids = {t.get("service_id", "") for t in trips}
    payload = {
        "routes": imported_routes, "stops": stops,
        "trips": [{"tripId": t.get("trip_id", ""), "routeId": t.get("route_id", ""), "serviceId": t.get("service_id", ""), "headsign": t.get("trip_headsign", ""), "directionId": t.get("direction_id", ""), "shapeId": t.get("shape_id", ""), "blockId": t.get("block_id", "")} for t in trips],
        "stopTimes": [{"tripId": s.get("trip_id", ""), "stopId": s.get("stop_id", ""), "seq": int(s.get("stop_sequence") or 0), "arr": s.get("arrival_time", ""), "dep": s.get("departure_time", "")} for s in stop_times],
        "shapes": shapes,
        "calendar": [c for c in merged.get("calendar.txt", []) if c.get("service_id") in service_ids],
        "calendarDates": [c for c in merged.get("calendar_dates.txt", []) if c.get("service_id") in service_ids],
        "sourceFiles": source_files, "importedAt": datetime.now(timezone.utc).isoformat(),
        "sourceDate": latest,
        "latestAvailableDate": newest_available,
        "sourceAttribution": "Zarząd Transportu Metropolitalnego, Otwarta Platforma Danych GZM",
        "sourceLicense": "Creative Commons Attribution (CC BY)"
    }
    if not payload["routes"] or not payload["stops"] or not payload["trips"] or not payload["stopTimes"]:
        raise RuntimeError("Dane GTFS są niekompletne. Nie zapisuję pustego pakietu.")
    out_dir = Path("gtfs")
    out_dir.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    with (out_dir / "current.json.gz").open("wb") as target:
        with gzip.GzipFile(fileobj=target, mode="wb", compresslevel=9, mtime=0) as gz:
            gz.write(raw)
    report = {
        "source": payload["sourceAttribution"], "license": payload["sourceLicense"],
        "sourceDate": latest, "latestAvailableDate": newest_available, "files": source_files,
        "tramRoutes": len(imported_routes), "stops": len(stops), "trips": len(trips),
        "stopTimes": len(stop_times), "shapePoints": len(shapes),
        "payloadCompressedBytes": (out_dir / "current.json.gz").stat().st_size,
        "builtAt": datetime.now(timezone.utc).isoformat()
    }
    (out_dir / "metadata.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("GTFS BUILD SUMMARY " + json.dumps(report, ensure_ascii=False))

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"GTFS BUILD ERROR: {exc}", file=sys.stderr)
        raise
