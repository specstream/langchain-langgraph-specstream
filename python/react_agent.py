"""A ReAct research agent on SpecStream, built as a LangGraph graph by LangChain's create_agent: it searches the live web, reads the best pages, and answers with
the URL behind each fact.

    pip install -r requirements.txt
    export SPECSTREAM_API_KEY=...
    export AGENT_MODEL=anthropic:claude-opus-5-5   # any "provider:model" string init_chat_model accepts
    python python/react_agent.py "Which open source vector databases shipped a major release this month?"
"""
import os
import sys

from langchain.agents import create_agent
from langchain.chat_models import init_chat_model

from specstream_tools import read_pages, research_report, web_search

PROMPT = (
    "You answer from the live web. Search first, then read the pages you will quote with read_pages. "
    "State a fact only after reading its source, and put the URL after each fact. "
    "Use research_report only when the person asks for a full report."
)


def build_agent():
    model = init_chat_model(os.environ["AGENT_MODEL"])
    return create_agent(model, tools=[web_search, read_pages, research_report], system_prompt=PROMPT)


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "Which open source vector databases shipped a major release this month?"
    result = build_agent().invoke({"messages": [{"role": "user", "content": question}]})
    print(result["messages"][-1].content)
