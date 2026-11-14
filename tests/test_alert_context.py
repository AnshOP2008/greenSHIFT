"""Synthetic geometry/lifecycle checks, not official warning validation."""
from datetime import datetime,timezone
import unittest
import alerts
import alert_context as context
from test_alerts import CAP, NOW


class AlertContextTests(unittest.TestCase):
    def test_polygon_inside_boundary_outside_and_latitude_order(self):
        polygon='28,76 28,78 30,78 30,76 28,76'
        self.assertTrue(context.polygon_contains(polygon,29,77))
        self.assertTrue(context.polygon_contains(polygon,28,77))
        self.assertFalse(context.polygon_contains(polygon,77,29))
        self.assertFalse(context.polygon_contains(polygon,31,77))

    def test_invalid_missing_dateline_and_non_simple_are_unknown(self):
        for value in ['', '0,0 1,1 0,1', '0,179 0,-179 1,-179 1,179 0,179',
                      '0,0 2,3 0,3 3,0 0,0', 'nan,0 1,1 2,0 nan,0']:
            self.assertEqual(context.location_match([{'polygons':[value]}],40,40),'cannot-determine')
        self.assertEqual(context.location_match([],40,40),'cannot-determine')

    def test_circles_use_kilometres_and_union_cannot_hide_invalid_area(self):
        self.assertTrue(context.circle_contains('28,77 1',28,77))
        self.assertFalse(context.circle_contains('28,77 1',29,77))
        area={'circles':['28,77 1'], 'polygons':['bad']}
        self.assertEqual(context.location_match([area],28,77),'inside-published-geometry')
        self.assertEqual(context.location_match([area],29,77),'cannot-determine')

    def test_cap_preserves_geometry_and_rechecks_expiry_without_mutating_cache(self):
        xml=CAP.replace(b'</areaDesc>',b'</areaDesc><circle>28,77 1</circle>')
        row=alerts.parse_cap(xml,'fixture',NOW)[0]
        source={'alerts':[row]}
        later=datetime(2026,11,15,tzinfo=timezone.utc)
        result=context.annotate(source,28,77,later)
        self.assertEqual(result['alerts'][0]['location_match'],'inside-published-geometry')
        self.assertEqual(result['alerts'][0]['validity'],'expired')
        self.assertEqual(source['alerts'][0]['validity'],'within-validity-period')

    def test_supersession_requires_exact_reference_and_non_earlier_update(self):
        old=alerts.parse_cap(CAP,'fixture',NOW)[0]
        update={**old,'id':'new','message_type':'Update','issued_at':'2026-11-13T02:00:00Z',
                'references':'Test agency,fixture,2026-11-13T01:00:00Z'}
        # CAP sender identifiers cannot contain whitespace; use a proper fixture.
        old['agency']='agency@example.invalid'
        update['references']='agency@example.invalid,fixture,2026-11-13T01:00:00Z'
        result=context.annotate({'alerts':[old,update]},now=NOW)
        self.assertEqual(result['alerts'][0]['superseded_by'],['new'])
        update['references']='other,fixture,2026-11-13T01:00:00Z'
        self.assertEqual(context.annotate({'alerts':[old,update]},now=NOW)['alerts'][0]['superseded_by'],[])
