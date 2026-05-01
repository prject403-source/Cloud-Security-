"""Quick script to test the upload API with the sample CSV."""
import urllib.request
import json

csv_path = r'c:\All Programing\My personal\Cloud Security\cloud-security-project\ai\logs.csv'
with open(csv_path, 'rb') as f:
    csv_data = f.read()

boundary = 'boundary123456789'
body = b''
body += ('--' + boundary + '\r\n').encode()
body += b'Content-Disposition: form-data; name="file"; filename="logs.csv"\r\n'
body += b'Content-Type: text/csv\r\n\r\n'
body += csv_data
body += ('\r\n--' + boundary + '--\r\n').encode()

req = urllib.request.Request(
    'http://127.0.0.1:8000/api/upload/',
    data=body,
    headers={'Content-Type': 'multipart/form-data; boundary=' + boundary},
    method='POST',
)
r = urllib.request.urlopen(req)
print('Upload:', json.loads(r.read()))

# Test stats
r2 = urllib.request.urlopen('http://127.0.0.1:8000/api/stats/')
print('Stats:', json.loads(r2.read()))

# Test detect
r3 = urllib.request.urlopen('http://127.0.0.1:8000/api/detect/')
print('Detect:', json.loads(r3.read()))

# Test stats again
r4 = urllib.request.urlopen('http://127.0.0.1:8000/api/stats/')
print('Stats after detect:', json.loads(r4.read()))

# Test results (first 3)
r5 = urllib.request.urlopen('http://127.0.0.1:8000/api/results/?limit=3')
data = json.loads(r5.read())
print(f'Results: {data["count"]} total, first 3:')
for log in data['logs'][:3]:
    print(f'  {log["user_id"]} | {log["action"]} | anomaly={log["anomaly"]} | hash={log["hash_value"][:16] if log["hash_value"] else "N/A"}...')

# Test blockchain
r6 = urllib.request.urlopen('http://127.0.0.1:8000/api/blockchain/')
bc = json.loads(r6.read())
print(f'Blockchain: {bc["count"]} hashes, connected={bc["blockchain_connected"]}')
