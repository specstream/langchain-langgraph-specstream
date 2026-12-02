"""One search call tells you when a question is a list, and how big. A request for many results comes back with
kind "list", its first rows, and a handoff to Deep Search, which returns every match as rows with a source URL
on each value.

    export SPECSTREAM_API_KEY=...
    python python/list_handoff.py "seed stage fintech startups in Paris that raised in 2026"
"""
import json
import os
import sys

import requests

API = "https://api.specstream.ai"

if __name__ == "__main__":
    query = " ".join(sys.argv[1:]) or "seed stage fintech startups in Paris that raised in 2026"
    r = requests.get(API + "/v1/web-search", params={"q": query},
                     headers={"Authorization": "Bearer " + os.environ["SPECSTREAM_API_KEY"]}, timeout=60)
    r.raise_for_status()
    data = r.json()["data"]
    print("kind:", data.get("kind"), "| columns:", data.get("columns"))
    for row in data.get("rows", [])[:5]:
        print(f"  {row.get('name')}  {row.get('page')}")
    if handoff := data.get("handoff"):
        print("\nDeep Search handoff:", json.dumps(handoff, indent=2))
        print("Price the full list, then run it once it is approved: https://specstream.ai/deep-search")
