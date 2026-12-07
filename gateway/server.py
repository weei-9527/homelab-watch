import json, os, hmac, urllib.request, urllib.error, concurrent.futures
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs): return None

opener = urllib.request.build_opener(NoRedirect())

def request(url, token='', payload=None):
    headers = {'Accept': 'application/json'}
    if token: headers['Authorization'] = 'Bearer ' + token
    if payload is not None: headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, headers=headers, data=None if payload is None else json.dumps(payload).encode())
    with opener.open(req, timeout=3) as r:
        return r.status

def probe(item):
    name, url = item
    try: state = 'online' if 200 <= request(url) < 300 else 'offline'
    except Exception: state = 'unknown'
    return {'name': name, 'state': state}

def snapshot(config):
    services = list(config.get('services', {}).items())[:4]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        return {'services': list(pool.map(probe, services)), 'demo': False}

def make_handler(config, token, ha_token):
    if len(token) < 32: raise ValueError('WATCH_TOKEN must contain at least 32 characters')
    scenes = config.get('scenes', {})
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args): pass
        def reply(self, code, body):
            data = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(code); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(data)
        def authorized(self):
            if not hmac.compare_digest(self.headers.get('Authorization','').encode(), ('Bearer '+token).encode()):
                self.reply(401, {'error':'unauthorized'}); return False
            return True
        def do_GET(self):
            if not self.authorized(): return
            if self.path == '/v1/status': self.reply(200, snapshot(config))
            else: self.reply(404, {'error':'not found'})
        def do_POST(self):
            if not self.authorized(): return
            if self.headers.get('Content-Length','0') != '0': self.reply(400, {'error':'body not accepted'}); return
            prefix = '/v1/scene/'
            key = self.path[len(prefix):] if self.path.startswith(prefix) else ''
            if not key or key not in scenes: self.reply(404, {'error':'not found'}); return
            if not ha_token or not config.get('ha_url'): self.reply(503, {'error':'scene disabled'}); return
            entity = scenes[key]
            if not entity.startswith('scene.'): self.reply(503, {'error':'invalid scene configuration'}); return
            try: request(config['ha_url'].rstrip('/')+'/api/services/scene/turn_on', ha_token, {'entity_id':entity})
            except Exception: self.reply(502, {'error':'HA request failed'}); return
            self.reply(200, {'ok':True})
    return Handler

if __name__ == '__main__':
    with open(os.environ.get('WATCH_CONFIG','config.json'), encoding='utf-8') as f: config=json.load(f)
    server = ThreadingHTTPServer((os.environ.get('BIND','127.0.0.1'), 8765), make_handler(config, os.environ.get('WATCH_TOKEN',''), os.environ.get('HA_TOKEN','')))
    server.serve_forever()
