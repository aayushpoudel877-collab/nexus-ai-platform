"""The hosted entry (apps/web/api/index.py) without a database."""
import os
import subprocess
import sys
from pathlib import Path

CHECK = """
import runpy
from fastapi.testclient import TestClient

site = {"Origin": "https://nexus.example"}
client = TestClient(runpy.run_path("apps/web/api/index.py")["app"], base_url="https://nexus.example")
quote = {"answer": 'It says "the bridge will open in spring".', "sources": [{"name": "A", "text": "The bridge will open in spring."}]}
checked = client.post("/api/v1/quote-check", json=quote, headers=site)
assert checked.status_code == 200 and checked.json()["counts"]["verified"] == 1, checked.text
login = client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "x" * 12}, headers=site)
assert login.status_code == 503 and "not available" in login.json()["detail"], login.text
other = client.post("/api/v1/quote-check", json=quote, headers={"Origin": "https://other.example"})
assert other.status_code == 403, other.text
"""


def test_quote_checker_works_and_accounts_say_they_are_off():
    env = {k: v for k, v in os.environ.items() if not k.startswith(("DATABASE_URL", "NEXUS_", "CORS_"))}
    env["VERCEL_PROJECT_PRODUCTION_URL"] = "nexus.example"
    # A process of its own: the entry changes the shared app object.
    subprocess.run([sys.executable, "-c", CHECK], cwd=Path(__file__).parents[1], env=env, check=True)
