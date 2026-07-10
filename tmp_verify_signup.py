import json
import urllib.request
import urllib.error

req = urllib.request.Request(
    'http://127.0.0.1:8001/auth/signup',
    data=json.dumps({'name':'Test User','email':'test@example.com','password':'secret123'}).encode(),
    headers={'Content-Type':'application/json'},
)
try:
    with urllib.request.urlopen(req) as r:
        print(r.status)
        print(r.read().decode())
except urllib.error.HTTPError as e:
    print(e.code)
    print(e.read().decode())
