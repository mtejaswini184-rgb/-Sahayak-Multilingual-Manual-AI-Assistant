"""HTTP smoke test for a running SAHAYAK instance.

Run: python scripts/smoke_test.py [http://localhost:8000]
"""
import sys
import requests

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8000"
checks = [
    ("main application", "/", "text/html"),
    ("frontend JavaScript", "/app.js", "javascript"),
    ("frontend stylesheet", "/style.css", "text/css"),
    ("health endpoint", "/api/health", "application/json"),
    ("manual library API", "/api/manuals", "application/json"),
]
failed = False
for label, path, expected_type in checks:
    try:
        response = requests.get(BASE + path, timeout=10)
        content_type = response.headers.get("content-type", "")
        okay = response.status_code == 200 and expected_type in content_type
        if path == "/" and "Talk to SAHAYAK" not in response.text:
            okay = False
        if path == "/api/health" and response.status_code == 200:
            okay = okay and response.json().get("status") == "online"
        if path == "/api/manuals" and response.status_code == 200:
            okay = okay and isinstance(response.json(), list)
        print(f"{'PASS' if okay else 'FAIL'}  {label}: HTTP {response.status_code}")
        failed = failed or not okay
    except requests.RequestException as exc:
        print(f"FAIL  {label}: {exc}")
        failed = True
if failed:
    raise SystemExit(1)
print("All HTTP smoke checks passed. Manually test document upload and browser voice features.")
