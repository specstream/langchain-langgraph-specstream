// A ReAct research agent on SpecStream's live web search and page reading, built as a LangGraph.js graph by
// LangChain's createAgent. Node 18+.
//   npm install
//   SPECSTREAM_API_KEY=... ANTHROPIC_API_KEY=... AGENT_MODEL=anthropic:claude-opus-5-5 npx tsx typescript/reactAgent.ts "your question"
import { createAgent, tool } from "langchain";
import { z } from "zod";

const API = "https://api.specstream.ai";
const headers = { Authorization: `Bearer ${process.env.SPECSTREAM_API_KEY}`, "Content-Type": "application/json" };

interface Source {
  title?: string;
  url?: string;
  snippet?: string;
  published?: string;
}

interface Page {
  url?: string;
  status?: string;
  title?: string;
  text?: string;
}

export const webSearch = tool(
  async ({ query }) => {
    const params = new URLSearchParams({ q: query, num: "10", speed: "fast", compact: "true" });
    const response = await fetch(`${API}/v1/web-search?${params}`, { headers });
    if (!response.ok) throw new Error(`SpecStream search ${response.status}: ${await response.text()}`);
    const { data } = (await response.json()) as { data: { answer?: unknown; sources?: Source[] } };
    const sources = (data.sources ?? []).map(({ title, url, snippet, published }) => ({ title, url, snippet, published }));
    return JSON.stringify({ answer: data.answer ?? null, sources });
  },
  {
    name: "web_search",
    description: "Search the live web. Returns the direct answer with its source page when the pages give one, then up to 10 results.",
    schema: z.object({ query: z.string().describe("The question, in everyday words") }),
  },
);

export const readPages = tool(
  async ({ urls }) => {
    const response = await fetch(`${API}/v1/extract`, {
      method: "POST",
      headers,
      body: JSON.stringify({ urls: urls.slice(0, 20), format: "markdown" }),
    });
    if (!response.ok) throw new Error(`SpecStream extract ${response.status}: ${await response.text()}`);
    const { data } = (await response.json()) as { data: { results: Page[] } };
    return JSON.stringify(data.results.map((p) => ({ url: p.url, status: p.status, title: p.title, text: (p.text ?? "").slice(0, 20000) })));
  },
  {
    name: "read_pages",
    description: "Read the main text of 1 to 20 web pages or documents as Markdown.",
    schema: z.object({ urls: z.array(z.string()).describe("http or https URLs") }),
  },
);

const agent = createAgent({
  model: process.env.AGENT_MODEL ?? "anthropic:claude-opus-5-5",
  tools: [webSearch, readPages],
  systemPrompt: "Search first, read the pages you quote, and put the source URL after each fact.",
});

const question = process.argv.slice(2).join(" ") || "Which open source vector databases shipped a major release this month?";
const result = await agent.invoke({ messages: [{ role: "user", content: question }] });
console.log(result.messages.at(-1)?.content);
