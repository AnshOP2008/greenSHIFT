"""greenSHIFT local prototype server. Python 3.10+, standard library only.

This is a local demonstration deployment: anonymous browser sessions are not
verified people, and municipal/official integrations are not implied.
"""
from __future__ import annotations

import base64
import engagement
import hashlib
import hmac
import http.cookies
import json
import math
import mimetypes
import os
from pathlib import Path
import re
import secrets
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import URLError
from urllib.parse import parse_qs, quote, urlencode, urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("GREENSHIFT_DB", ROOT / "data" / "greenshift.sqlite3"))
PUBLIC = ROOT / "public"
MAX_BODY = 7 * 1024 * 1024
MAX_IMAGE = 5 * 1024 * 1024
CATEGORIES = {"dumping", "overflowing-bin", "blocked-drain", "pollution", "flooding", "tree-clearing"}
CATEGORY_LABELS = {"dumping": "Dumping", "overflowing-bin": "Overflowing bins", "blocked-drain": "Blocked drains", "pollution": "Pollution", "flooding": "Flooding", "tree-clearing": "Suspected unauthorized tree clearing"}
STATUSES = {"reported", "under-review", "corroborated", "resolved", "disputed", "duplicate"}
CACHE: dict = {}
CACHE_LOCK = threading.Lock()
RATE: dict = {}
RATE_LOCK = threading.Lock()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def connect():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS reports (
            id TEXT PRIMARY KEY, user_id TEXT NOT NULL, title TEXT NOT NULL,
            description TEXT NOT NULL, category TEXT NOT NULL, lat REAL NOT NULL,
            lon REAL NOT NULL, image TEXT, created_at TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'reported', status_note TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS votes (
            report_id TEXT NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
            user_id TEXT NOT NULL, PRIMARY KEY(report_id,user_id));
        CREATE TABLE IF NOT EXISTS follows (
            report_id TEXT NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
            user_id TEXT NOT NULL, PRIMARY KEY(report_id,user_id));
        CREATE TABLE IF NOT EXISTS evidence (
            id TEXT PRIMARY KEY, report_id TEXT NOT NULL REFERENCES reports(id),
            user_id TEXT NOT NULL, description TEXT NOT NULL, image TEXT,
            created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS notifications (
            id TEXT PRIMARY KEY, user_id TEXT NOT NULL, report_id TEXT NOT NULL,
            message TEXT NOT NULL, created_at TEXT NOT NULL, is_read INTEGER DEFAULT 0,
            kind TEXT NOT NULL DEFAULT 'update');
        CREATE TABLE IF NOT EXISTS notification_milestones (
            report_id TEXT NOT NULL REFERENCES reports(id), votes INTEGER NOT NULL,
            PRIMARY KEY(report_id,votes));
        CREATE TABLE IF NOT EXISTS preferences (
            user_id TEXT PRIMARY KEY, radius_km INTEGER NOT NULL DEFAULT 25,
            digest INTEGER NOT NULL DEFAULT 1, lat REAL, lon REAL,
            categories TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS activity (
            id TEXT PRIMARY KEY, user_id TEXT NOT NULL, type TEXT NOT NULL,
            title TEXT NOT NULL, details TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS moderation_audit (
            id TEXT PRIMARY KEY, report_id TEXT NOT NULL REFERENCES reports(id),
            previous_status TEXT NOT NULL, status TEXT NOT NULL,
            note TEXT NOT NULL, created_at TEXT NOT NULL);
        """)
        if "withdrawn_at" not in {row[1] for row in db.execute("PRAGMA table_info(reports)")}:
            db.execute("ALTER TABLE reports ADD COLUMN withdrawn_at TEXT")
        engagement.init_db(db)
        if "kind" not in {row[1] for row in db.execute("PRAGMA table_info(notifications)")}:
            db.execute("ALTER TABLE notifications ADD COLUMN kind TEXT NOT NULL DEFAULT 'update'")


class APIError(Exception):
    def __init__(self, message, status=400):
        self.message, self.status = message, status


def clean_text(value, name, minimum=1, maximum=2000):
    if not isinstance(value, str):
        raise APIError(f"{name} must be text.")
    value = value.strip()
    if not minimum <= len(value) <= maximum:
        raise APIError(f"{name} must contain {minimum}–{maximum} characters.")
    return value


def coordinates(data):
    try:
        if isinstance(data.get("lat"), bool) or isinstance(data.get("lon"), bool):
            raise ValueError()
        lat, lon = float(data["lat"]), float(data["lon"])
        if not math.isfinite(lat) or not math.isfinite(lon) or not -90 <= lat <= 90 or not -180 <= lon <= 180:
            raise ValueError()
        return lat, lon
    except (ValueError, TypeError, KeyError):
        raise APIError("Provide valid latitude (-90 to 90) and longitude (-180 to 180).")


def decode_image(value, optional=False):
    if optional and not value:
        return None
    if not isinstance(value, str):
        raise APIError("An image data URL is required.")
    match = re.fullmatch(r"data:image/(jpeg|png|webp);base64,([A-Za-z0-9+/=\r\n]+)", value)
    if not match:
        raise APIError("Use a JPEG, PNG, or WebP image.")
    try:
        raw = base64.b64decode(match.group(2), validate=True)
    except ValueError:
        raise APIError("Invalid image encoding.")
    if not raw or len(raw) > MAX_IMAGE:
        raise APIError("Images must be smaller than 5 MiB.")
    valid = {
        "jpeg": raw.startswith(b"\xff\xd8\xff"),
        "png": raw.startswith(b"\x89PNG\r\n\x1a\n"),
        "webp": raw.startswith(b"RIFF") and raw[8:12] == b"WEBP",
    }
    if not valid[match.group(1)]:
        raise APIError("Image contents do not match the selected format.")
    return raw


def report_json(db, report_id, user_id, *, protected=False):
    row = db.execute("SELECT * FROM reports WHERE id=?", (report_id,)).fetchone()
    if row is None or (row["withdrawn_at"] and row["user_id"] != user_id and not protected):
        raise APIError("Report not found.", 404)
    item = dict(row)
    item["withdrawn"] = item["withdrawn_at"] is not None
    item["mine"] = item.pop("user_id") == user_id
    item["category_label"] = CATEGORY_LABELS.get(item["category"], item["category"])
    item["votes"] = db.execute("SELECT COUNT(*) FROM votes WHERE report_id=?", (report_id,)).fetchone()[0]
    item["voted"] = bool(db.execute("SELECT 1 FROM votes WHERE report_id=? AND user_id=?", (report_id, user_id)).fetchone())
    item["following"] = bool(db.execute("SELECT 1 FROM follows WHERE report_id=? AND user_id=?", (report_id, user_id)).fetchone())
    item["evidence"] = [dict(x) for x in db.execute("SELECT id,description,image,created_at FROM evidence WHERE report_id=? ORDER BY created_at", (report_id,))]
    item["updates"] = [dict(x) for x in db.execute("SELECT previous_status,status,note,created_at FROM moderation_audit WHERE report_id=? ORDER BY created_at,rowid", (report_id,))]
    item["verification"] = "Community report; votes are attention, not verification."
    return item


def preferences_json(db, uid):
    row = db.execute("SELECT radius_km,digest,lat,lon,categories FROM preferences WHERE user_id=?", (uid,)).fetchone()
    if row is None:
        return {"radius_km": 25, "digest": True, "lat": None, "lon": None, "categories": sorted(CATEGORIES), "nearby_enabled": False}
    result = dict(row)
    result["digest"] = bool(result["digest"])
    result["categories"] = json.loads(result["categories"])
    result["nearby_enabled"] = result["lat"] is not None and result["lon"] is not None
    return result


def distance_km(lat, lon, other_lat, other_lon):
    return 6371 * 2 * math.asin(min(1, math.sqrt(math.sin(math.radians(other_lat-lat)/2)**2 + math.cos(math.radians(lat))*math.cos(math.radians(other_lat))*math.sin(math.radians(other_lon-lon)/2)**2)))


def notify(db, report_id, message, actor=None, nearby=False, kind="update"):
    report = db.execute("SELECT category,lat,lon FROM reports WHERE id=?", (report_id,)).fetchone()
    users = {r[0] for r in db.execute("SELECT user_id FROM follows WHERE report_id=? UNION SELECT user_id FROM reports WHERE id=?", (report_id, report_id))}
    if nearby:
        for row in db.execute("SELECT user_id,radius_km,lat,lon FROM preferences WHERE lat IS NOT NULL AND lon IS NOT NULL"):
            if distance_km(report["lat"], report["lon"], row["lat"], row["lon"]) <= row["radius_km"]:
                users.add(row["user_id"])
    for uid in users:
        pref = preferences_json(db, uid)
        if uid == actor or report["category"] not in pref["categories"]:
            continue
        if kind == "attention" and pref["digest"]:
            existing = db.execute("SELECT id FROM notifications WHERE user_id=? AND report_id=? AND kind='attention' AND is_read=0 ORDER BY created_at DESC LIMIT 1", (uid, report_id)).fetchone()
            if existing:
                db.execute("UPDATE notifications SET message=?,created_at=? WHERE id=?", (message, now(), existing["id"]))
                continue
        db.execute("INSERT INTO notifications(id,user_id,report_id,message,created_at,kind) VALUES(?,?,?,?,?,?)", (secrets.token_hex(12), uid, report_id, message, now(), kind))


def fetch_json(url, *, data=None, timeout=10):
    req = Request(url, data=data, headers={"User-Agent": "greenSHIFT/0.1 (student sustainability prototype)", "Accept": "application/json"})
    with urlopen(req, timeout=timeout) as response:
        if response.headers.get("Content-Length", "0").isdigit() and int(response.headers.get("Content-Length", "0")) > 10_000_000:
            raise ValueError("Upstream response too large")
        raw = response.read(10_000_001)
        if len(raw) > 10_000_000:
            raise ValueError("Upstream response too large")
        result = json.loads(raw)
        if not isinstance(result, dict):
            raise ValueError("Expected a JSON object from provider")
        return result


def cached(key, ttl, loader):
    with CACHE_LOCK:
        old = CACHE.get(key)
        if old and time.time() - old[0] < ttl:
            return old[1]
    value = loader()
    with CACHE_LOCK:
        if len(CACHE) > 256:
            CACHE.clear()
        CACHE[key] = (time.time(), value)
    return value


def rainfall_context(daily, today):
    """UTC calendar windows; missing/duplicate/invalid days never become zero."""
    daily = daily if isinstance(daily, dict) else {}
    times, values = daily.get("time", []), daily.get("precipitation_sum", [])
    if not isinstance(times, list) or not isinstance(values, list):
        times, values = [], []
    groups = {}
    for day, value in zip(times, values):
        try:
            parsed = datetime.strptime(day, "%Y-%m-%d").date()
            if parsed.isoformat() != day:
                continue
        except (ValueError, TypeError):
            continue
        groups.setdefault(parsed, []).append(value)
    valid = {day: values[0] for day, values in groups.items() if len(values) == 1
             and type(values[0]) in (int, float) and math.isfinite(values[0]) and values[0] >= 0}
    past = [value for day, value in valid.items() if today-timedelta(days=30) <= day < today]
    forecast = [valid.get(today+timedelta(days=i)) for i in range(7)]
    complete = all(value is not None for value in forecast)
    return {"past_rainfall_days": len(past), "past_rainfall_mm": round(sum(past), 1) if past else None,
            "next_7_days_rainfall_mm": round(sum(forecast), 1) if complete else None,
            "forecast_rainfall_days": sum(value is not None for value in forecast),
            "forecast_rainfall_complete": complete,
            "recent_dry_days": sum(value < 1 for value in past),
            "dry_day_definition": "Count among available valid UTC days in the past30 calendar days; missing days are excluded, not zero. Not a drought classification."}


def environment(lat, lon):
    def load():
        common = {"latitude": lat, "longitude": lon, "timezone": "UTC"}
        weather_url = "https://api.open-meteo.com/v1/forecast?" + urlencode({**common,
            "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,wind_direction_10m",
            "daily": "precipitation_sum,precipitation_probability_max", "past_days": 30, "forecast_days": 7})
        air_url = "https://air-quality-api.open-meteo.com/v1/air-quality?" + urlencode({**common,
            "current": "us_aqi,pm2_5,pm10,nitrogen_dioxide,ozone", "forecast_days": 1})
        river_url = "https://flood-api.open-meteo.com/v1/flood?" + urlencode({"latitude": lat, "longitude": lon,
            "daily": "river_discharge,river_discharge_mean,river_discharge_max,river_discharge_min", "past_days": 7, "forecast_days": 7})
        def one(url, source):
            try:
                raw = fetch_json(url, timeout=9)
                if raw.get("error"):
                    raise ValueError()
                return {"available": True, "data": raw, "source": source, "retrieved_at": now()}
            except (OSError, ValueError, URLError, TimeoutError):
                return {"available": False, "error": "Live data is temporarily unavailable. Retry later.", "source": source, "retrieved_at": now()}
        with ThreadPoolExecutor(max_workers=3) as pool:
            w = pool.submit(one, weather_url, "https://open-meteo.com/en/docs")
            a = pool.submit(one, air_url, "https://open-meteo.com/en/docs/air-quality-api")
            r = pool.submit(one, river_url, "https://open-meteo.com/en/docs/flood-api")
            weather, air, river = w.result(), a.result(), r.result()
        indicators = {"status": "context-only", "drought_status": "not-assessed", "flood_status": "not-assessed",
            "message": "Rainfall totals are descriptive model context. No local climatology, flood threshold, or validated drought predictor is available."}
        if weather["available"]:
            daily = weather["data"].get("daily", {})
            indicators.update(rainfall_context(daily, datetime.now(timezone.utc).date()))
        return {"lat": lat, "lon": lon, "weather": weather, "air": air, "river": river, "indicators": indicators,
            "air_quality_basis": "CAMS model estimates via Open-Meteo; US AQI scale, not an Indian CPCB ground-station reading.",
            "attribution": {"status": "exploratory", "message": "Wind and pollutant patterns are context, not proof of an emission source. No causal attribution model is validated."},
            "warnings": {"official_alerts_available": None, "message": "Open Water intelligence → Official alerts for the independently retrieved NDMA national feed preview. It is not location matched; this prototype does not issue emergency warnings.", "official_source": "https://sachet.ndma.gov.in/"},
            "river_basis": "GloFAS simulated river discharge via Open-Meteo, approximately 5 km grid. The grid may select a different river; discharge is not inundation depth or a validated local warning.",
            "satellite": {"available": False, "message": "No satellite raster has been ingested for this location. External satellite tools are provided for investigation."}}
    return cached(("environment", round(lat, 3), round(lon, 3)), 600, load)


def overpass_elements(data):
    """A partial/failed Overpass query is never a successful empty search."""
    if not isinstance(data, dict) or data.get("remark") or not isinstance(data.get("elements"), list):
        raise ValueError("Incomplete Overpass response")
    return data["elements"]


def disposal(lat, lon):
    def load():
        query = f'[out:json][timeout:8];nwr(around:5000,{lat},{lon})[amenity=recycling];out tags center 60;'
        try:
            data = fetch_json("https://overpass-api.de/api/interpreter", data=urlencode({"data": query}).encode(), timeout=11)
            points = []
            for item in overpass_elements(data)[:60]:
                tags = item.get("tags", {})
                point = item.get("center", item)
                plat, plon = point.get("lat"), point.get("lon")
                if plat is None or plon is None:
                    continue
                distance = distance_km(lat, lon, plat, plon)
                points.append({"id": f'{item["type"]}/{item["id"]}', "name": tags.get("name", "Mapped recycling point"), "lat": plat, "lon": plon,
                    "distance_km": round(distance, 2), "accepted_materials": [key.split(":", 1)[1].replace("_", " ") for key, value in tags.items() if key.startswith("recycling:") and value == "yes"],
                    "opening_hours": tags.get("opening_hours"), "contact": tags.get("contact:phone", tags.get("phone")), "operator": tags.get("operator"),
                    "source": f'https://www.openstreetmap.org/{item["type"]}/{item["id"]}', "verified_by_greenshift": False})
            points.sort(key=lambda x: x["distance_km"])
            return {"available": True, "points": points, "radius_km": 5, "source": "https://www.openstreetmap.org/copyright", "retrieved_at": now(),
                "notice": "Community-mapped OpenStreetMap data, not verified collection partnerships. Confirm acceptance and hours before travelling; missing tags mean unknown."}
        except (OSError, ValueError, URLError, TimeoutError, KeyError, TypeError):
            return {"available": False, "points": [], "source": "https://www.openstreetmap.org/copyright", "retrieved_at": now(), "error": "Collection-point lookup is unavailable. No locations have been fabricated."}
    return cached(("disposal", round(lat, 3), round(lon, 3)), 1800, load)


def source_exploration(lat, lon):
    """Mapped activities are possible investigation leads, never emissions proof."""
    def load():
        query = f'[out:json][timeout:8];(nwr(around:5000,{lat},{lon})[landuse=industrial];nwr(around:5000,{lat},{lon})[landuse=landfill];nwr(around:5000,{lat},{lon})[man_made=works];nwr(around:5000,{lat},{lon})[power=plant];);out tags center 40;'
        try:
            data = fetch_json("https://overpass-api.de/api/interpreter", data=urlencode({"data": query}).encode(), timeout=11)
            points = []
            for item in overpass_elements(data)[:40]:
                tags = item.get("tags", {})
                point = item.get("center", item)
                if point.get("lat") is None or point.get("lon") is None:
                    continue
                kind = tags.get("landuse") or tags.get("man_made") or tags.get("power") or "mapped activity"
                points.append({"name": tags.get("name", f"Mapped {kind}"), "kind": kind,
                    "lat": point["lat"], "lon": point["lon"], "source": f'https://www.openstreetmap.org/{item["type"]}/{item["id"]}'})
            return {"available": True, "points": points, "radius_km": 5, "retrieved_at": now(), "source": "https://www.openstreetmap.org/copyright",
                "notice": "Community-mapped industrial/landfill/power activities are investigation leads, not confirmed emitters. No causal source attribution or emission inventory is available."}
        except (OSError, ValueError, URLError, TimeoutError, KeyError, TypeError):
            return {"available": False, "points": [], "retrieved_at": now(), "error": "Mapped activity lookup is unavailable. No sources have been attributed."}
    return cached(("sources", round(lat, 3), round(lon, 3)), 1800, load)


def satellite_scenes(lat, lon):
    """Discover real catalogue scenes; no local image analysis is implied."""
    def load():
        bbox = [max(-180, lon-.01), max(-90, lat-.01), min(180, lon+.01), min(90, lat+.01)]
        url = "https://earth-search.aws.element84.com/v1/search?" + urlencode({"collections": "sentinel-2-l2a", "bbox": ",".join(str(n) for n in bbox), "limit": 3, "sortby": "-properties.datetime"})
        try:
            data = fetch_json(url, timeout=10)
            scenes = []
            for item in data.get("features", [])[:3]:
                props, assets = item.get("properties", {}), item.get("assets", {})
                links = {link.get("rel"): link.get("href") for link in item.get("links", [])}
                scenes.append({"id": item.get("id"), "datetime": props.get("datetime"), "cloud_cover": props.get("eo:cloud_cover"),
                    "platform": props.get("platform"), "thumbnail": assets.get("thumbnail", {}).get("href"),
                    "visual": assets.get("visual", {}).get("href"), "source": links.get("self", "https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a"),
                    "bbox": item.get("bbox"), "scope": "Full Sentinel-2 tile preview, not a cropped view of the report location."})
            return {"available": True, "scenes": scenes, "retrieved_at": now(), "source": "https://element84.com/earth-search/",
                "attribution": "Copernicus Sentinel data via Element 84 Earth Search/AWS. Check individual scene and Sentinel data terms before redistribution.",
                "notice": "Catalogue metadata and scene previews only. Tile cloud cover may differ at the selected point. No deforestation, inundation, or pollution analysis has been computed."}
        except (OSError, ValueError, URLError, TimeoutError, KeyError, TypeError):
            return {"available": False, "scenes": [], "retrieved_at": now(), "source": "https://element84.com/earth-search/", "error": "Satellite catalogue is unavailable. No scene metadata or imagery has been invented."}
    return cached(("satellite", round(lat, 3), round(lon, 3)), 1800, load)


class Handler(BaseHTTPRequestHandler):
    server_version = "greenSHIFT/0.1"

    def log_message(self, fmt, *args):
        # Never log bodies, cookies, model images, or query coordinates.
        if os.environ.get("GREENSHIFT_VERBOSE"):
            print(f"{self.command} {urlparse(self.path).path} {args[1] if len(args)>1 else ''}")

    def session(self):
        cookie = http.cookies.SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
            candidate = cookie.get("greenshift_session")
            uid = candidate.value if candidate else ""
        except http.cookies.CookieError:
            uid = ""
        with connect() as db:
            valid = re.fullmatch(r"[0-9a-f]{64}", uid) and db.execute("SELECT 1 FROM sessions WHERE id=?", (uid,)).fetchone()
            if not valid:
                uid = secrets.token_hex(32)
                db.execute("INSERT INTO sessions VALUES(?,?)", (uid, now()))
                self.new_cookie = uid
        return uid

    def json_response(self, data, status=200):
        payload = json.dumps(data, ensure_ascii=False, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        if getattr(self, "new_cookie", None):
            secure = "; Secure" if os.environ.get("GREENSHIFT_SECURE_COOKIE") == "1" else ""
            self.send_header("Set-Cookie", f"greenshift_session={self.new_cookie}; Path=/; HttpOnly; SameSite=Strict; Max-Age=2592000{secure}")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def body(self):
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            raise APIError("Send application/json.", 415)
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            raise APIError("Invalid request length.")
        if not 0 < length <= MAX_BODY:
            raise APIError("Request exceeds the 7 MiB limit or is empty.", 413)
        try:
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError()
            return data
        except (ValueError, UnicodeError):
            raise APIError("Request body must be a JSON object.")

    def do_GET(self):
        self.dispatch(False)

    def do_POST(self):
        self.dispatch(True)

    def dispatch(self, post):
        self.new_cookie = None
        try:
            path = urlparse(self.path).path
            if not path.startswith("/api/"):
                if post:
                    raise APIError("Not found.", 404)
                return self.static(path)
            # Same-origin cookie API, no cross-origin access or mutation.
            origin = self.headers.get("Origin")
            if origin and urlparse(origin).netloc != self.headers.get("Host"):
                raise APIError("Cross-origin requests are not allowed.", 403)
            uid = self.session()
            if post:
                with RATE_LOCK:
                    key = (uid, int(time.time() // 60))
                    RATE[key] = RATE.get(key, 0) + 1
                    if len(RATE) > 1000:
                        cutoff = int(time.time() // 60) - 2
                        for stale in list(RATE):
                            if stale[1] < cutoff:
                                RATE.pop(stale, None)
                    if RATE[key] > 30:
                        raise APIError("Too many actions. Please wait a minute.", 429)
                data = self.body()
                return self.json_response(self.post_api(path, uid, data))
            return self.json_response(self.get_api(path, uid))
        except APIError as exc:
            self.json_response({"error": exc.message}, exc.status)
        except Exception:
            self.json_response({"error": "An internal error occurred. Please retry."}, 500)

    def get_api(self, path, uid):
        if path == "/api/model-status":
            import waste_model
            return waste_model.status()
        if path == "/api/health":
            return {"ok": True, "mode": "local-prototype", "time": now()}
        if path == "/api/session":
            return {"user_id": hashlib.sha256(uid.encode()).hexdigest()[:12], "identity": "anonymous browser session", "public_deployment_ready": False}
        if path == "/api/alerts":
            import alerts
            import alert_context
            query = {key: values[0] for key, values in parse_qs(urlparse(self.path).query).items()}
            lat, lon = coordinates(query) if 'lat' in query or 'lon' in query else (None,None)
            return alert_context.annotate(cached(("official-alerts",), 300, alerts.official_alerts),lat,lon)
        params = {key: values[0] for key, values in parse_qs(urlparse(self.path).query).items()}
        if path in {"/api/environment", "/api/disposal", "/api/sources", "/api/satellite", "/api/water"}:
            lat, lon = coordinates(params)
            if path == "/api/water":
                import hydro
                return cached(("water", round(lat, 3), round(lon, 3)), 900,
                    lambda: hydro.water_report(environment(lat, lon), fetch_json))
            return {"/api/environment": environment, "/api/disposal": disposal, "/api/sources": source_exploration, "/api/satellite": satellite_scenes}[path](lat, lon)
        with connect() as db:
            if path == "/api/progress":
                return engagement.progress(db, uid, now())
            if path == "/api/progress/rules":
                return engagement.rules()
            if path == "/api/privacy/export":
                # Explicit columns and ownership filters: report_json also includes
                # other contributors' evidence, so must not be used for this export.
                own = lambda table, columns: [dict(row) for row in db.execute(
                    f"SELECT {columns} FROM {table} WHERE user_id=? ORDER BY rowid", (uid,))]
                return {"exported_at": now(), "scope": "This anonymous browser session only; not a verified person or account.",
                        "privacy_notice": "Includes submitted images, coordinates and private history. Store and share carefully.",
                        "activity": own("activity", "id,type,title,details,created_at"),
                        "recognition": own("reward_events", "kind,points,created_at"),
                        "notifications": own("notifications", "id,report_id,message,created_at,is_read,kind"),
                        "preferences": preferences_json(db, uid),
                        "reports": own("reports", "id,title,description,category,lat,lon,image,created_at,status,status_note,withdrawn_at"),
                        "evidence": own("evidence", "id,report_id,description,image,created_at"),
                        "votes": own("votes", "report_id"), "follows": own("follows", "report_id")}
            if path == "/api/moderation":
                self.require_moderator()
                ids = db.execute("SELECT id FROM reports ORDER BY CASE WHEN status IN ('reported','under-review') THEN 0 ELSE 1 END, created_at DESC LIMIT 100").fetchall()
                return {"reports": [report_json(db, row[0], uid, protected=True) for row in ids],
                        "audit": [dict(row) for row in db.execute("SELECT * FROM moderation_audit ORDER BY created_at DESC, rowid DESC LIMIT 100")],
                        "scope": "Latest 100 reports and review decisions on this server. Reviews are not agency certification."}
            if path == "/api/preferences":
                return preferences_json(db, uid)
            if path == "/api/my-reports":
                rows = db.execute("SELECT id,title,category,created_at,status,withdrawn_at FROM reports WHERE user_id=? ORDER BY created_at DESC", (uid,)).fetchall()
                return {"reports": [{**dict(row), "mine": True, "withdrawn": row["withdrawn_at"] is not None,
                                     "category_label": CATEGORY_LABELS.get(row["category"], row["category"])} for row in rows]}
            if path == "/api/reports":
                ids = db.execute("SELECT id FROM reports WHERE withdrawn_at IS NULL ORDER BY created_at DESC LIMIT 100").fetchall()
                return {"reports": [report_json(db, row[0], uid) for row in ids], "scope": "Reports on this prototype server only; anonymous sessions are not verified residents."}
            if path == "/api/notifications":
                items = [dict(x) for x in db.execute("SELECT id,report_id,message,created_at,is_read AS read,kind FROM notifications WHERE user_id=? ORDER BY created_at DESC LIMIT 100", (uid,))]
                for item in items:
                    item["read"] = bool(item["read"])
                return {"notifications": items}
            if path == "/api/activity":
                items = [dict(x) for x in db.execute("SELECT id,type,title,details,created_at FROM activity WHERE user_id=? ORDER BY created_at DESC LIMIT 100", (uid,))]
                counts = dict(db.execute("SELECT type,COUNT(*) FROM activity WHERE user_id=? GROUP BY type", (uid,)).fetchall())
                report_count = db.execute("SELECT COUNT(*) FROM reports WHERE user_id=?", (uid,)).fetchone()[0]
                return {"activities": items, "summary": {"scans": counts.get("scan", 0), "disposals": counts.get("disposal", 0), "reports": report_count}, "impact_basis": "Self-reported activity only. No verified landfill diversion or carbon savings are claimed."}
        raise APIError("Not found.", 404)

    def post_api(self, path, uid, data):
        if path == "/api/guidance":
            try:
                import waste_model
                material = clean_text(data.get("material"), "Material", 1, 40)
                contaminated = data.get("contaminated", False)
                if not isinstance(contaminated, bool):
                    raise APIError("Contaminated must be true or false.")
                return waste_model.guidance(material, contaminated=contaminated)
            except ImportError:
                raise APIError("Material guidance is unavailable.", 503)
            except ValueError as exc:
                raise APIError(str(exc))
        if path == "/api/classify":
            image = decode_image(data.get("image"))
            contaminated = data.get("contaminated", False)
            if not isinstance(contaminated, bool):
                raise APIError("Contaminated must be true or false.")
            try:
                import waste_model
            except ImportError:
                return {"available": False, "status": "unavailable", "error": "Image model is not installed. Use material guidance; no classification has been invented."}
            try:
                result = waste_model.classify(image)
                if contaminated and result.get("available") and result.get("material"):
                    result["advice"] = waste_model.guidance(result["material"], contaminated=True)["advice"]
                    result["needsClarification"] = True
                    result["questions"] = ["Does your collector accept this item with its present contamination?"] + result.get("questions", [])
            except Exception:
                return {"available": False, "status": "unavailable", "error": "Image inference is unavailable. No classification has been invented."}
            if result.get("available") is True:
                timestamp = now()
                key = "classify:"+hashlib.sha256(image).hexdigest()+":"+timestamp[:10]
                with connect() as db:
                    result["reward"] = engagement.award(db, uid, "scan", key, timestamp)
            return result
        with connect() as db:
            if path == "/api/privacy/clear-private":
                if data.get("confirmation") != "CLEAR MY PRIVATE HISTORY":
                    raise APIError("Confirm with CLEAR MY PRIVATE HISTORY to clear private history and preferences.")
                cleared = {}
                for table in ("activity", "notifications", "preferences"):
                    cleared[table] = db.execute(f"DELETE FROM {table} WHERE user_id=?", (uid,)).rowcount
                return {"ok": True, "cleared": cleared,
                        "retained": "Reports, evidence, support votes, followed issues and the minimal reward ledger remain. Browser ownership cookie is unchanged."}
            if path == "/api/preferences":
                current = preferences_json(db, uid)
                radius = data.get("radius_km", current["radius_km"])
                digest = data.get("digest", current["digest"])
                categories = data.get("categories", current["categories"])
                if isinstance(radius, bool) or not isinstance(radius, int) or radius not in {5, 25, 100}:
                    raise APIError("Notification radius must be 5, 25, or 100 km.")
                if not isinstance(digest, bool):
                    raise APIError("Digest preference must be true or false.")
                if not isinstance(categories, list) or len(categories) > len(CATEGORIES) or any(not isinstance(c, str) or c not in CATEGORIES for c in categories):
                    raise APIError("Notification categories must contain supported category identifiers.")
                lat, lon = current["lat"], current["lon"]
                if "lat" in data or "lon" in data:
                    if data.get("lat") is None and data.get("lon") is None:
                        lat, lon = None, None
                    else:
                        lat, lon = coordinates(data)
                db.execute("INSERT INTO preferences(user_id,radius_km,digest,lat,lon,categories) VALUES(?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET radius_km=excluded.radius_km,digest=excluded.digest,lat=excluded.lat,lon=excluded.lon,categories=excluded.categories", (uid, radius, int(digest), lat, lon, json.dumps(sorted(set(categories)))))
                return preferences_json(db, uid)
            if path == "/api/reports":
                title = clean_text(data.get("title"), "Title", 5, 120)
                desc = clean_text(data.get("description"), "Description", 10, 2000)
                category = data.get("category")
                if isinstance(category, str):
                    category = {label.lower(): slug for slug, label in CATEGORY_LABELS.items()}.get(category.strip().lower(), category)
                if not isinstance(category, str) or category not in CATEGORIES:
                    raise APIError("Select a supported report category.")
                lat, lon = coordinates(data)
                image = data.get("image") or None
                decode_image(image, optional=True)
                recent = db.execute("SELECT COUNT(*) FROM reports WHERE user_id=? AND created_at>?", (uid, datetime.fromtimestamp(time.time()-3600, timezone.utc).isoformat(timespec="seconds"))).fetchone()[0]
                if recent >= 10:
                    raise APIError("You can submit up to 10 reports per hour.", 429)
                rid = secrets.token_hex(12)
                db.execute("INSERT INTO reports(id,user_id,title,description,category,lat,lon,image,created_at) VALUES(?,?,?,?,?,?,?,?,?)", (rid, uid, title, desc, category, lat, lon, image, now()))
                db.execute("INSERT INTO follows VALUES(?,?)", (rid, uid))
                timestamp = now()
                key = "report:"+timestamp[:10]+":"+engagement.fingerprint(title, desc, category, lat, lon, image)
                reward = engagement.award(db, uid, "report", key, timestamp)
                return {"report": report_json(db, rid, uid), "reward": reward}
            match = re.fullmatch(r"/api/reports/([a-f0-9]{24})/(vote|follow|evidence|status|withdraw)", path)
            if match:
                rid, action = match.groups()
                db.execute("BEGIN IMMEDIATE")
                if action == "status":
                    self.require_moderator()
                if action == "withdraw":
                    owner = db.execute("SELECT user_id,withdrawn_at FROM reports WHERE id=?", (rid,)).fetchone()
                    if owner is None or owner["user_id"] != uid:
                        raise APIError("Report not found.", 404)
                    if data.get("confirmation") != "WITHDRAW THIS REPORT":
                        raise APIError("Confirm with WITHDRAW THIS REPORT to withdraw this report.")
                    if owner["withdrawn_at"] is None:
                        timestamp = now()
                        db.execute("UPDATE reports SET withdrawn_at=? WHERE id=?", (timestamp, rid))
                        message = "A report was withdrawn by its owner and is no longer publicly available."
                        db.execute("UPDATE notifications SET message=? WHERE report_id=?", (message, rid))
                        for follower in db.execute("SELECT user_id FROM follows WHERE report_id=? AND user_id!=?", (rid, uid)).fetchall():
                            db.execute("INSERT INTO notifications(id,user_id,report_id,message,created_at,kind) VALUES(?,?,?,?,?,?)", (secrets.token_hex(12), follower[0], rid, message, timestamp, "withdrawal"))
                    return {"report": report_json(db, rid, uid), "ok": True}
                reward = {"points": 0, "reason": "not-rewarded"}
                old = report_json(db, rid, uid, protected=action == "status")
                if old["withdrawn"]:
                    raise APIError("Withdrawn reports cannot be changed.", 409)
                if action in {"vote", "follow"}:
                    table = "votes" if action == "vote" else "follows"
                    exists = db.execute(f"SELECT 1 FROM {table} WHERE report_id=? AND user_id=?", (rid, uid)).fetchone()
                    if exists:
                        db.execute(f"DELETE FROM {table} WHERE report_id=? AND user_id=?", (rid, uid))
                    else:
                        db.execute(f"INSERT INTO {table} VALUES(?,?)", (rid, uid))
                    if action == "vote" and not exists and old["votes"] + 1 in {5, 10, 25, 50, 100}:
                        count = old["votes"] + 1
                        msg = f'{old["title"]}: {count} community supporters. Attention is not verification.'
                        # Milestones stay recorded even when a grouped digest is
                        # updated, preventing toggle-driven duplicate updates.
                        cursor = db.execute("INSERT OR IGNORE INTO notification_milestones VALUES(?,?)", (rid, count))
                        if cursor.rowcount:
                            notify(db, rid, msg, uid, nearby=True, kind="attention")
                elif action == "evidence":
                    desc = clean_text(data.get("description"), "Evidence description", 10, 1500)
                    image = data.get("image") or None
                    decode_image(image, optional=True)
                    if len(old["evidence"]) >= 30:
                        raise APIError("This report has reached the prototype evidence limit.", 409)
                    db.execute("INSERT INTO evidence VALUES(?,?,?,?,?,?)", (secrets.token_hex(12), rid, uid, desc, image, now()))
                    reward = engagement.award(db, uid, "evidence", "evidence:"+engagement.fingerprint(rid, desc, image), now(), eligible=not old["mine"])
                    notify(db, rid, f'New community evidence on “{old["title"]}”.', uid)
                else:
                    self.require_moderator()
                    status = data.get("status")
                    if not isinstance(status, str) or status not in STATUSES:
                        raise APIError("Select a supported status.")
                    note = clean_text(data.get("note", ""), "Review note", 10, 1000)
                    db.execute("UPDATE reports SET status=?,status_note=? WHERE id=?", (status, note, rid))
                    db.execute("INSERT INTO moderation_audit VALUES(?,?,?,?,?,?)", (secrets.token_hex(12), rid, old["status"], status, note, now()))
                    if status == "resolved":
                        owner = db.execute("SELECT user_id FROM reports WHERE id=?", (rid,)).fetchone()[0]
                        engagement.award(db, owner, "resolution", "resolution:"+rid, now())
                    notify(db, rid, f'“{old["title"]}” changed to {status}: {note}')
                return {"report": report_json(db, rid, uid), "reward": reward}
            if path == "/api/notifications":
                if data.get("id"):
                    db.execute("UPDATE notifications SET is_read=1 WHERE id=? AND user_id=?", (str(data["id"]), uid))
                else:
                    db.execute("UPDATE notifications SET is_read=1 WHERE user_id=?", (uid,))
                return {"ok": True}
            if path == "/api/activity":
                kind = data.get("type")
                if not isinstance(kind, str) or kind not in {"scan", "disposal"}:
                    raise APIError("Activity type must be scan or disposal.")
                title = clean_text(data.get("title"), "Activity title", 1, 150)
                details = clean_text(data.get("details", ""), "Activity details", 0, 1000)
                event_key = data.get("event_key")
                if event_key is not None and (not isinstance(event_key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{8,100}", event_key)):
                    raise APIError("Event key must contain 8–100 letters, digits, underscores or hyphens.")
                timestamp = now()
                key = "activity:"+engagement.fingerprint(kind, title, details, timestamp[:10])
                reward = engagement.award_activity(db, uid, kind, key, event_key, timestamp) if kind == "disposal" else {"points": 0, "reason": "scan-requires-classification"}
                aid = secrets.token_hex(12)
                db.execute("INSERT INTO activity VALUES(?,?,?,?,?,?)", (aid, uid, kind, title, details, now()))
                return {"ok": True, "id": aid, "basis": "self-reported", "reward": reward}
        raise APIError("Not found.", 404)

    def require_moderator(self):
        expected = os.environ.get("GREENSHIFT_ADMIN_TOKEN", "")
        supplied = self.headers.get("Authorization", "")
        if not expected or not hmac.compare_digest(supplied, f"Bearer {expected}"):
            raise APIError("Status changes require a configured moderator credential.", 403)

    def static(self, path):
        if path == "/":
            path = "/index.html"
        target = (PUBLIC / path.lstrip("/")).resolve()
        if not target.is_relative_to(PUBLIC.resolve()) or not target.is_file():
            raise APIError("File not found.", 404)
        content = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(str(target))[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Permissions-Policy", "camera=(self), geolocation=(self), microphone=()")
        self.end_headers()
        self.wfile.write(content)


def make_server(host="127.0.0.1", port=8787):
    init_db()
    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    server = make_server(os.environ.get("GREENSHIFT_HOST", "127.0.0.1"), int(os.environ.get("PORT", "8787")))
    print(f"greenSHIFT local prototype: http://{server.server_address[0]}:{server.server_address[1]}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
