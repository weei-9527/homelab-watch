import threading, unittest, urllib.request, urllib.error, json
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from gateway.server import make_handler
class GatewayTest(unittest.TestCase):
    def setUp(self):
        self.token='x'*32
        self.server=ThreadingHTTPServer(('127.0.0.1',0),make_handler({'services':{'NAS':'http://test.invalid'},'ha_url':'http://ha.invalid','scenes':{'home':'scene.home'}},self.token,'ha-secret'))
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True); self.thread.start()
    def tearDown(self): self.server.shutdown(); self.server.server_close(); self.thread.join()
    def call(self,path,method='GET',auth=True):
        req=urllib.request.Request('http://127.0.0.1:'+str(self.server.server_port)+path,method=method,headers={'Authorization':'Bearer '+self.token} if auth else {})
        try:
            with urllib.request.urlopen(req) as r:return r.status,json.load(r)
        except urllib.error.HTTPError as e:return e.code,json.load(e)
    def test_auth(self):self.assertEqual(self.call('/v1/status',auth=False)[0],401)
    @patch('gateway.server.request',return_value=200)
    def test_status(self,req):self.assertEqual(self.call('/v1/status')[1]['services'],[{'name':'NAS','state':'online'}]);req.assert_called_once()
    @patch('gateway.server.request',side_effect=TimeoutError)
    def test_failure(self,req):self.assertEqual(self.call('/v1/status')[1]['services'][0]['state'],'unknown')
    @patch('gateway.server.request',return_value=200)
    def test_scene(self,req):self.assertEqual(self.call('/v1/scene/home','POST')[0],200);req.assert_called_once_with('http://ha.invalid/api/services/scene/turn_on','ha-secret',{'entity_id':'scene.home'})
    def test_allowlist(self):self.assertEqual(self.call('/v1/scene/unlisted','POST')[0],404)
    def test_short_token(self):
        with self.assertRaises(ValueError):make_handler({},'short','')
if __name__=='__main__': unittest.main()
