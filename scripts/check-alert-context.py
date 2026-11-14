"""Fetch actual official messages and record bounded geometry-context evidence."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import alerts
import alert_context

report=alert_context.annotate(alerts.official_alerts(),28.6139,77.209)
rows=report.get('alerts',[])
summary={'available':report['available'],'messages':len(rows),
         'withGeometry':sum(any(a.get('polygons') or a.get('circles') for a in row.get('area_geometry',[])) for row in rows),
         'selectedPoint':'Delhi city-centre demonstration coordinates, not user GPS',
         'locationStates':{state:sum(row['location_match']==state for row in rows) for state in {row['location_match'] for row in rows}},
         'limitations':'Connectivity/parser/context evidence only; not a local warning coverage/accuracy or emergency-service validation.'}
output=Path('artifacts/alert-context-live.json');output.parent.mkdir(exist_ok=True)
output.write_text(json.dumps({'summary':summary,'report':report},indent=2),encoding='utf-8')
print(json.dumps(summary))
