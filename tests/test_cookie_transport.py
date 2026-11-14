"""Check actual response headers for opt-in HTTPS cookie transport."""
from io import BytesIO
import http.cookies
import os
import unittest
from unittest.mock import patch
import server


class CookieTransport(unittest.TestCase):
    def test_secure_transport_preserves_existing_cookie_protections(self):
        for setting,expected in [('0',False),('1',True)]:
            with self.subTest(setting=setting),patch.dict(os.environ,{'GREENSHIFT_SECURE_COOKIE':setting}):
                handler=object.__new__(server.Handler)
                headers={}
                handler.new_cookie='a'*64
                handler.wfile=BytesIO()
                handler.send_response=lambda status:None
                handler.send_header=lambda name,value:headers.__setitem__(name,value)
                handler.end_headers=lambda:None
                handler.json_response({'ok':True})
                cookie=http.cookies.SimpleCookie(headers['Set-Cookie'])['greenshift_session']
                self.assertEqual(bool(cookie['secure']),expected)
                self.assertTrue(cookie['httponly'])
                self.assertEqual(cookie['samesite'],'Strict')
                self.assertEqual(cookie['path'],'/')
                self.assertEqual(headers['Cache-Control'],'no-store')
