"""SpecStream live web search, page reading and research reports as LangChain tools.

    pip install -r requirements.txt
    export SPECSTREAM_API_KEY=...
    python python/specstream_tools.py "who leads the WideSearch benchmark"

Bind them to any chat model with `llm.bind_tools(TOOLS)`, or pass `tools=TOOLS` to an agent.
Prices: a fast search is $1 per 1,000 calls, a page read $0.80 per 1,000 pages, a quick report $0.10.
"""
import json
import os
import sys
import time

import requests
from langchain_core.tools import tool

API = "https://api.specstream.ai"


def _headers() -> dict:
    return {"Authorization": "Bearer " + os.environ["SPECSTREAM_API_KEY"]}


@tool
def web_search(query: str, num: int = 10) -> str:
    """Search the live web. Returns JSON: the direct answer with its source page when the pages give one, then up to
    `num` results with title, url, snippet and the publish date when the page states it."""
    r = requests.get(
        API + "/v1/web-search",
        params={"q": query, "num": num, "speed": "fast", "compact": "true"},
        headers=_headers(),
        timeout=30,
    )
    r.raise_for_status()
    data = r.json()["data"]
    sources = [
        {"title": s.get("title"), "url": s.get("url"), "snippet": s.get("snippet"), "published": s.get("published")}
        for s in data.get("sources", [])
    ]
    return json.dumps({"answer": data.get("answer"), "sources": sources})


@tool
def read_pages(urls: list[str]) -> str:
    """Read the main text of 1 to 20 web pages or documents (PDF, Word, Excel) as Markdown. Use it on the URLs a
    search returned before you state a fact from them."""
    r = requests.post(
        API + "/v1/extract",
        json={"urls": urls[:20], "format": "markdown"},
        headers=_headers(),
        timeout=90,
    )
    r.raise_for_status()
    pages = r.json()["data"]["results"]
    return json.dumps(
        [{"url": p.get("url"), "status": p.get("status"), "title": p.get("title"), "text": (p.get("text") or "")[:20000]}
         for p in pages]
    )


@tool
def research_report(question: str, depth: str = "quick") -> str:
    """Answer a question with a written report from the live web, each cited sentence linked to the page it came
    from. depth is quick ($0.10, about a minute), standard ($0.30) or deep ($1.00)."""
    r = requests.post(API + "/v1/research", json={"input": question, "depth": depth}, headers=_headers(), timeout=30)
    r.raise_for_status()
    report_id = r.json()["id"]
    for _ in range(120):
        time.sleep(5)
        got = requests.get(f"{API}/v1/research/{report_id}", headers=_headers(), timeout=30).json()
        if got.get("status") == "completed":
            report = got["report"]
            return json.dumps({"content": report["content"], "sources": [s.get("url") for s in report.get("sources", [])]})
        if got.get("status") in ("failed", "cancelled"):
            return json.dumps({"error": got.get("status")})
    return json.dumps({"error": "still running after 10 minutes", "id": report_id})


TOOLS = [web_search, read_pages, research_report]

if __name__ == "__main__":
    query = " ".join(sys.argv[1:]) or "who leads the WideSearch benchmark"
    print(web_search.invoke({"query": query, "num": 5}))
