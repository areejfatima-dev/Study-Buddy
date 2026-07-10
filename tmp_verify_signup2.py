import json
import urllib.request

req = urllib.request.Request(
    'http://127.0.0.1:8002/auth/signup',
    data=json.dumps({'name':'Test User','email':'test2@example.com','password':'secret123'}).encode(),
    headers={'Content-Type':'application/json'},
)
with urllib.request.urlopen(req) as r:
    print(r.status)
    print(r.read().decode())
