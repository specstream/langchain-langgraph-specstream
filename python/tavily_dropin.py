"""Keep the Tavily client and the LangChain code around it. Change the base URL and the key: every call runs on
SpecStream's fast search, $1 per 1,000 searches at a 937 ms median, in Tavily's own JSON.

    pip install tavily-python
    export SPECSTREAM_API_KEY=...
    python python/tavily_dropin.py "latest EU AI Act guidance for general purpose models"
"""
import os
import sys

from langchain_core.tools import tool
from tavily import TavilyClient

tavily = TavilyClient(api_key=os.environ["SPECSTREAM_API_KEY"], api_base_url="https://api.specstream.ai/compat/tavily")


@tool
def tavily_search(query: str) -> list[dict]:
    """Search the live web. Returns Tavily shaped results: title, url and content."""
    return tavily.search(query, max_results=10)["results"]


@tool
def tavily_extract(urls: list[str]) -> list[dict]:
    """Read up to 20 pages. Returns Tavily shaped results: url and raw_content."""
    return tavily.extract(urls[:20])["results"]


if __name__ == "__main__":
    query = " ".join(sys.argv[1:]) or "latest EU AI Act guidance for general purpose models"
    for hit in tavily_search.invoke({"query": query})[:5]:
        print(f"{hit['title']}\n  {hit['url']}")
