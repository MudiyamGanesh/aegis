import urllib.request
import json

req = urllib.request.Request('http://127.0.0.1:8000/workspaces/240d556b-b7bd-4e6a-8760-6de14dd4f057/execute', method='POST')
try:
    with urllib.request.urlopen(req) as response:
        res = json.loads(response.read().decode('utf-8'))
        for r_id, r in res['resource_results'].items():
            print(f"{r['resource_name']}: {r.get('status')} - {r.get('message')} - {r.get('elapsed_seconds', 'N/A')}s")
except Exception as e:
    print('Error:', e)
