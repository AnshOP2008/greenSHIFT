"""Regression checks for persistence, per-session actions, and honest data failures."""
import base64
from io import BytesIO
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server


class APITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.original_db = server.DB_PATH
        server.DB_PATH = Path(cls.temp.name) / "test.sqlite3"
        server.init_db()

    @classmethod
    def tearDownClass(cls):
        server.DB_PATH = cls.original_db
        cls.temp.cleanup()

    def setUp(self):
        self.client = {}
        self.other = {}
        server.RATE.clear()
        server.CACHE.clear()

    def call(self, path, data=None, client=None, headers=None):
        # Exercise the real HTTP parser/handler using byte streams. The managed
        # runtime blocks outbound socket connections, including localhost.
        # This still runs real routing, sessions, validation, SQLite and JSON.
        client = self.client if client is None else client
        body = json.dumps(data).encode() if data is not None else b""
        request_headers = {"Host": "127.0.0.1:8787", "Content-Type": "application/json", "Content-Length": str(len(body)), **(headers or {})}
        if client.get("cookie"):
            request_headers["Cookie"] = client["cookie"]
        request = (f'{"POST" if data is not None else "GET"} {path} HTTP/1.0\r\n' + "".join(f"{key}: {value}\r\n" for key, value in request_headers.items()) + "\r\n").encode() + body
        class Socket:
            def __init__(self):
                self.output = bytearray()
            def makefile(self, *args, **kwargs):
                return BytesIO(request)
            def sendall(self, value):
                self.output.extend(value)
        sock = Socket()
        server.Handler(sock, ("127.0.0.1", 12345), SimpleNamespace(server_name="localhost", server_port=8787))
        header_bytes, payload = bytes(sock.output).split(b"\r\n\r\n", 1)
        lines = header_bytes.decode().split("\r\n")
        for line in lines[1:]:
            if line.lower().startswith("set-cookie:"):
                client["cookie"] = line.split(":", 1)[1].strip().split(";", 1)[0]
        return int(lines[0].split()[1]), json.loads(payload)

    def test_model_status_route_exposes_only_public_status(self):
        with patch("waste_model.status", return_value={"enabled":False,"evaluations":[]}) as status:
            code, data = self.call("/api/model-status")
        self.assertEqual(code, 200)
        self.assertEqual(data, {"enabled":False,"evaluations":[]})
        status.assert_called_once_with()

    def test_alert_location_context_uses_validated_query_and_keeps_feed_sample(self):
        row={'area_geometry':[{'circles':['28,77 1']}], 'issued_at':'2026-11-13T01:00:00Z'}
        with patch('alerts.official_alerts',return_value={'available':True,'alerts':[row]}) as provider:
            code, data = self.call('/api/alerts?lat=28&lon=77')
            self.assertEqual(code,200)
            self.assertEqual(data['alerts'][0]['location_match'],'inside-published-geometry')
            code, other = self.call('/api/alerts?lat=29&lon=77')
            self.assertEqual(other['alerts'][0]['location_match'],'outside-published-geometry')
            self.assertEqual(provider.call_count,1)
            self.assertEqual(len(other['alerts']),1)
        self.assertEqual(self.call('/api/alerts?lat=nan&lon=77')[0],400)
        self.assertEqual(self.call('/api/alerts?lat=28')[0],400)

    def report(self):
        code, data = self.call("/api/reports", {"title": "Blocked campus drain", "description": "Leaves and waste are blocking this drain.", "category": "blocked-drain", "lat": 25.6, "lon": 85.1})
        self.assertEqual(code, 200)
        return data["report"]

    def test_session_is_stable_and_not_shared(self):
        _, first = self.call("/api/session")
        _, second = self.call("/api/session")
        _, other = self.call("/api/session", client=self.other)
        self.assertEqual(first["user_id"], second["user_id"])
        self.assertNotEqual(first["user_id"], other["user_id"])
        self.assertFalse(first["public_deployment_ready"])

    def test_report_persists_with_honest_status(self):
        item = self.report()
        self.assertEqual(item["status"], "reported")
        self.assertEqual(item["votes"], 0)
        self.assertTrue(item["following"])
        _, data = self.call("/api/reports", client=self.other)
        other = next(row for row in data["reports"] if row["id"] == item["id"])
        self.assertFalse(other["mine"])
        self.assertNotIn("user_id", other)

    def test_votes_toggle_per_session(self):
        item = self.report()
        path = f'/api/reports/{item["id"]}/vote'
        _, first = self.call(path, {})
        _, second = self.call(path, {}, self.other)
        self.assertEqual(second["report"]["votes"], 2)
        _, third = self.call(path, {})
        self.assertEqual(third["report"]["votes"], 1)
        self.assertFalse(third["report"]["voted"])

    def test_evidence_notifies_owner_and_read_is_private(self):
        item = self.report()
        code, data = self.call(f'/api/reports/{item["id"]}/evidence', {"description": "Another photograph confirms a blockage."}, self.other)
        self.assertEqual(code, 200)
        self.assertEqual(len(data["report"]["evidence"]), 1)
        _, notifications = self.call("/api/notifications")
        note = next(n for n in notifications["notifications"] if n["report_id"] == item["id"])
        self.call("/api/notifications", {"id": note["id"]}, self.other)
        _, unchanged = self.call("/api/notifications")
        self.assertFalse(next(n for n in unchanged["notifications"] if n["id"] == note["id"])["read"])
        self.call("/api/notifications", {"id": note["id"]})
        _, changed = self.call("/api/notifications")
        self.assertTrue(next(n for n in changed["notifications"] if n["id"] == note["id"])["read"])

    def test_owner_cannot_self_verify_report(self):
        item = self.report()
        path = f'/api/reports/{item["id"]}/status'
        with patch.dict(os.environ, {"GREENSHIFT_ADMIN_TOKEN": "test-secret"}):
            code, _ = self.call(path, {"status": "corroborated", "note": "Evidence checked carefully."})
            self.assertEqual(code, 403)
            code, data = self.call(path, {"status": "under-review", "note": "Evidence awaiting review."}, headers={"Authorization": "Bearer test-secret"})
            self.assertEqual(code, 200)
            self.assertEqual(data["report"]["status"], "under-review")

    def test_moderation_queue_and_decisions_require_credential(self):
        item = self.report()
        with patch.dict(os.environ, {"GREENSHIFT_ADMIN_TOKEN": "test-moderator-secret"}):
            self.assertEqual(self.call("/api/moderation")[0], 403)
            self.assertEqual(self.call("/api/moderation", headers={"Authorization": "Bearer incorrect"})[0], 403)
            auth = {"Authorization": "Bearer test-moderator-secret"}
            path = f'/api/reports/{item["id"]}/status'
            self.assertEqual(self.call(path, {"status": "under-review", "note": "Comparing the provided photographs."}, headers=auth)[0], 200)
            self.assertEqual(self.call(path, {"status": "resolved", "note": "Follow-up photograph shows a clear drain."}, headers=auth)[0], 200)
            code, data = self.call("/api/moderation", headers=auth)
            self.assertEqual(code, 200)
            decisions = [row for row in data["audit"] if row["report_id"] == item["id"]]
            self.assertEqual([row["status"] for row in decisions], ["resolved", "under-review"])
            self.assertEqual(decisions[0]["previous_status"], "under-review")
            self.assertNotIn("test-moderator-secret", json.dumps(data))
            self.assertNotIn("user_id", data["reports"][0])
            _, public = self.call("/api/reports", client=self.other)
            self.assertNotIn("audit", public)

    def test_invalid_coordinates_and_categories_rejected(self):
        for lat in [999, "NaN", True]:
            code, _ = self.call("/api/reports", {"title": "Invalid location", "description": "Enough description text.", "category": "dumping", "lat": lat, "lon": 85})
            self.assertEqual(code, 400)
        code, _ = self.call("/api/reports", {"title": "Invalid category", "description": "Enough description text.", "category": "food", "lat": 25, "lon": 85})
        self.assertEqual(code, 400)
        code, _ = self.call("/api/reports", {"title": "Invalid category", "description": "Enough description text.", "category": [], "lat": 25, "lon": 85})
        self.assertEqual(code, 400)
        code, _ = self.call("/api/activity", {"type": {}, "title": "Bad type"})
        self.assertEqual(code, 400)

    def test_image_mime_spoof_rejected(self):
        image = "data:image/png;base64," + base64.b64encode(b"<svg>not a png</svg>").decode()
        code, _ = self.call("/api/classify", {"image": image})
        self.assertEqual(code, 400)

    def test_classifier_contamination_preserves_caution(self):
        image = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xfffixture").decode()
        fake_model = SimpleNamespace(classify=lambda raw: {"available": True, "material": "plastic", "advice": ["Baseline"], "questions": []},
            guidance=lambda material, contaminated=False: {"advice": ["Contamination requires collector confirmation"]})
        with patch.dict(sys.modules, {"waste_model": fake_model}):
            code, result = self.call("/api/classify", {"image": image, "contaminated": True})
        self.assertEqual(code, 200)
        self.assertTrue(result["needsClarification"])
        self.assertIn("Contamination", result["advice"][0])

    def test_cross_origin_mutation_rejected(self):
        code, _ = self.call("/api/activity", {"type": "disposal", "title": "Bottle"}, headers={"Origin": "https://evil.example"})
        self.assertEqual(code, 403)

    def test_activity_is_private_and_does_not_invent_impact(self):
        code, _ = self.call("/api/activity", {"type": "disposal", "title": "Bottle sorted", "details": "Self reported"})
        self.assertEqual(code, 200)
        _, mine = self.call("/api/activity")
        _, other = self.call("/api/activity", client=self.other)
        self.assertEqual(mine["summary"]["disposals"], 1)
        self.assertEqual(other["summary"]["disposals"], 0)
        self.assertIn("No verified", mine["impact_basis"])
        self.assertNotIn("carbon_saved", mine)

    def test_rate_limit(self):
        for _ in range(30):
            code, _ = self.call("/api/notifications", {})
            self.assertEqual(code, 200)
        code, _ = self.call("/api/notifications", {})
        self.assertEqual(code, 429)

    def test_no_fabricated_environment_on_failure(self):
        with patch("server.fetch_json", side_effect=OSError("offline")):
            code, data = self.call("/api/environment?lat=25.6&lon=85.1")
        self.assertEqual(code, 200)
        self.assertFalse(data["air"]["available"])
        self.assertFalse(data["weather"]["available"])
        self.assertFalse(data["river"]["available"])
        self.assertFalse(data["warnings"]["official_alerts_available"])
        self.assertEqual(data["indicators"]["flood_status"], "not-assessed")

    def test_water_endpoint_offline_returns_explicit_unavailable(self):
        import hydro
        hydro._BASELINE_CACHE.clear()
        with patch("server.fetch_json", side_effect=OSError("offline")):
            code, data = self.call("/api/water?lat=25.6&lon=85.1")
        self.assertEqual(code, 200)
        self.assertFalse(data["forecast"]["available"])
        self.assertEqual(data["drought"]["status"], "unavailable")
        self.assertTrue(all(row["percentile"] is None for row in data["drought"]["windows"]))

    def test_no_fabricated_disposal_on_failure(self):
        with patch("server.fetch_json", side_effect=OSError("offline")):
            _, data = self.call("/api/disposal?lat=25.6&lon=85.1")
        self.assertFalse(data["available"])
        self.assertEqual(data["points"], [])

    def test_environment_totals_keep_forecast_and_past_separate(self):
        from datetime import datetime, timezone, timedelta
        today = datetime.now(timezone.utc).date()
        yesterday = (today-timedelta(days=1)).isoformat()
        forecast = [(today+timedelta(days=i)).isoformat() for i in range(7)]
        def upstream(url, **kwargs):
            if "forecast?" in url:
                return {"daily": {"time": [yesterday]+forecast, "precipitation_sum": [2]+[1]*7}}
            return {"daily": {}}
        with patch("server.fetch_json", side_effect=upstream):
            _, data = self.call("/api/environment?lat=25.6&lon=85.1")
        self.assertEqual(data["indicators"]["past_rainfall_mm"], 2)
        self.assertEqual(data["indicators"]["next_7_days_rainfall_mm"], 7)
        self.assertEqual(data["indicators"]["drought_status"], "not-assessed")

    def test_display_category_alias_is_normalized(self):
        code, data = self.call("/api/reports", {"title": "Observed tree clearing", "description": "Observed clearing; authorization status unknown.", "category": "Suspected unauthorized tree clearing", "lat": 25, "lon": 85})
        self.assertEqual(code, 200)
        self.assertEqual(data["report"]["category"], "tree-clearing")
        self.assertEqual(data["report"]["category_label"], "Suspected unauthorized tree clearing")

    def test_satellite_catalogue_preserves_scene_provenance(self):
        fixture = {"features": [{"id": "S2_scene", "properties": {"datetime": "2026-11-12T05:00:00Z", "eo:cloud_cover": 18, "platform": "sentinel-2a"},
            "assets": {"thumbnail": {"href": "https://example.test/preview.jpg"}, "visual": {"href": "https://example.test/visual.tif"}}, "links": [{"rel": "self", "href": "https://example.test/scene.json"}]}]}
        with patch("server.fetch_json", return_value=fixture):
            code, data = self.call("/api/satellite?lat=25&lon=85")
        self.assertEqual(code, 200)
        self.assertTrue(data["available"])
        self.assertEqual(data["scenes"][0]["cloud_cover"], 18)
        self.assertEqual(data["scenes"][0]["source"], "https://example.test/scene.json")
        self.assertIn("No deforestation", data["notice"])

    def test_satellite_and_sources_fail_without_fake_results(self):
        with patch("server.fetch_json", side_effect=OSError("offline")):
            _, satellite = self.call("/api/satellite?lat=25&lon=85")
            _, sources = self.call("/api/sources?lat=25&lon=85")
        self.assertFalse(satellite["available"])
        self.assertEqual(satellite["scenes"], [])
        self.assertFalse(sources["available"])
        self.assertEqual(sources["points"], [])

    def test_preferences_are_persisted_and_isolated(self):
        _, initial = self.call("/api/preferences")
        self.assertFalse(initial["nearby_enabled"])
        code, saved = self.call("/api/preferences", {"radius_km": 5, "digest": False, "lat": 25.6, "lon": 85.1, "categories": ["blocked-drain"]})
        self.assertEqual(code, 200)
        self.assertTrue(saved["nearby_enabled"])
        _, again = self.call("/api/preferences")
        self.assertEqual(saved, again)
        _, other = self.call("/api/preferences", client=self.other)
        self.assertFalse(other["nearby_enabled"])
        self.assertTrue(other["digest"])
        _, disabled = self.call("/api/preferences", {"lat": None, "lon": None})
        self.assertFalse(disabled["nearby_enabled"])

    def test_invalid_preferences_rejected(self):
        for data in [{"radius_km": 9}, {"radius_km": []}, {"digest": "yes"}, {"categories": ["unsupported"]}, {"categories": {}}, {"lat": 25.6}, {"lat": 999, "lon": 1}]:
            code, _ = self.call("/api/preferences", data)
            self.assertEqual(code, 400, data)

    def test_vote_milestone_nearby_optin_and_digest(self):
        item = self.report()
        nearby, far, no_location = {}, {}, {}
        self.call("/api/preferences", {"lat": 25.6, "lon": 85.1, "radius_km": 5}, nearby)
        self.call("/api/preferences", {"lat": 0, "lon": 0, "radius_km": 5}, far)
        self.call("/api/preferences", {"radius_km": 100}, no_location)
        voters = [{} for _ in range(10)]
        for voter in voters:
            code, _ = self.call(f'/api/reports/{item["id"]}/vote', {}, voter)
            self.assertEqual(code, 200)
        _, owner_notes = self.call("/api/notifications")
        notes = [n for n in owner_notes["notifications"] if n["report_id"] == item["id"]]
        self.assertEqual(len(notes), 1)
        self.assertIn("10 community", notes[0]["message"])
        _, local_notes = self.call("/api/notifications", client=nearby)
        self.assertEqual(len(local_notes["notifications"]), 1)
        _, far_notes = self.call("/api/notifications", client=far)
        self.assertEqual(far_notes["notifications"], [])
        _, unset_notes = self.call("/api/notifications", client=no_location)
        self.assertEqual(unset_notes["notifications"], [])
        # Re-crossing a milestone must not duplicate a read notification.
        self.call("/api/notifications", {})
        self.call(f'/api/reports/{item["id"]}/vote', {}, voters[-1])
        self.call(f'/api/reports/{item["id"]}/vote', {}, voters[-1])
        _, final = self.call("/api/notifications")
        self.assertEqual(len([n for n in final["notifications"] if n["report_id"] == item["id"]]), 1)

    def test_muted_category_blocks_followed_updates(self):
        item = self.report()
        self.call("/api/preferences", {"categories": []})
        self.call(f'/api/reports/{item["id"]}/evidence', {"description": "An additional community observation."}, self.other)
        _, notes = self.call("/api/notifications")
        self.assertFalse(any(n["report_id"] == item["id"] for n in notes["notifications"]))

    def test_ungrouped_attention_keeps_each_milestone(self):
        item = self.report()
        self.call("/api/preferences", {"digest": False})
        for _ in range(10):
            self.call(f'/api/reports/{item["id"]}/vote', {}, {})
        _, notes = self.call("/api/notifications")
        self.assertEqual(len([n for n in notes["notifications"] if n["report_id"] == item["id"]]), 2)

    def test_static_path_cannot_read_server(self):
        code, data = self.call("/../server.py")
        self.assertEqual(code, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
