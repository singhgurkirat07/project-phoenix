"""
Phoenix AI — Web Search Tool
DuckDuckGo-based web search. No API key required.
"""
from __future__ import annotations

from app.tools.registry import BaseTool, ToolResult, register_tool


class WebSearchTool(BaseTool):
    name = "web_search"
    description = "Search the web using DuckDuckGo and return top results"
    requires_confirmation = False
    destructive = False
    agent_whitelist = ["jarvis", "researcher", "writer"]

    async def execute(self, query: str, max_results: int = 5) -> ToolResult:
        try:
            from duckduckgo_search import DDGS
            results = []
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=max_results):
                    results.append({
                        "title": r.get("title", ""),
                        "url": r.get("href", ""),
                        "snippet": r.get("body", ""),
                    })

            if not results:
                return ToolResult(
                    success=True,
                    output="No results found.",
                    data={"results": [], "query": query},
                )

            # Format as readable text for the agent
            lines = [f"Search results for: {query}\n"]
            for i, r in enumerate(results, 1):
                lines.append(f"{i}. **{r['title']}**")
                lines.append(f"   {r['url']}")
                lines.append(f"   {r['snippet']}\n")

            return ToolResult(
                success=True,
                output="\n".join(lines),
                data={"results": results, "query": query, "count": len(results)},
            )
        except Exception as e:
            return ToolResult(
                success=False,
                output=f"Web search failed: {e}",
                error=str(e),
            )


class WebFetchTool(BaseTool):
    name = "web_fetch"
    description = "Fetch and extract readable text content from a URL"
    requires_confirmation = False
    destructive = False
    agent_whitelist = ["researcher"]

    async def execute(self, url: str) -> ToolResult:
        try:
            import httpx
            from html.parser import HTMLParser

            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                resp = await client.get(url, headers={"User-Agent": "Phoenix-AI/1.0"})
                resp.raise_for_status()
                html = resp.text

            # Simple HTML → text extraction
            text = _html_to_text(html)
            text = text[:8000]  # Cap at 8k chars

            return ToolResult(
                success=True,
                output=text,
                data={"url": url, "chars": len(text)},
            )
        except Exception as e:
            return ToolResult(success=False, output=str(e), error=str(e))


class _TextExtractor:
    """Minimal HTML→text parser."""
    def __init__(self):
        self.text_parts: list[str] = []
        self._skip = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "nav", "footer", "head"):
            self._skip = True

    def handle_endtag(self, tag):
        if tag in ("script", "style", "nav", "footer", "head"):
            self._skip = False
        if tag in ("p", "div", "h1", "h2", "h3", "h4", "li", "br"):
            self.text_parts.append("\n")

    def handle_data(self, data):
        if not self._skip:
            stripped = data.strip()
            if stripped:
                self.text_parts.append(stripped)


def _html_to_text(html: str) -> str:
    from html.parser import HTMLParser

    class Parser(HTMLParser, _TextExtractor):
        def __init__(self):
            HTMLParser.__init__(self)
            _TextExtractor.__init__(self)

    p = Parser()
    p.feed(html)
    return " ".join(p.text_parts)


# ── Auto-register ─────────────────────────────────────────────────────
register_tool(WebSearchTool())
register_tool(WebFetchTool())
