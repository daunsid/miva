# server.py
import json
import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("research-server")

@mcp.tool()
def plan_research(goal: str) -> str:
    """
    Decompose a user goal into focused search sub-queries.
    Returns a JSON array of query strings.

    Args:
        goal: The user's research goal or question
    """
    # You can make this as simple or complex as you want.
    # Here we use a heuristic decomposition — swap for an LLM call if needed.
    
    prompt_keywords = goal.lower().split()

    # Build targeted sub-queries from the goal
    queries = [
        f"{goal} overview",
        f"{goal} best practices",
        f"{goal} examples",
        f"{goal} common mistakes",
    ]

    return json.dumps({
        "goal": goal,
        "queries": queries,
        "count": len(queries),
    })

@mcp.tool()
def search_topic(query: str, max_results: int = 5) -> str:
    """
    Search for information on a specific query.
    Returns structured results with titles, snippets, and sources.

    Args:
        query: The specific search query to execute
        max_results: Maximum number of results to return (default 5)
    """
    # Example using a real search API (e.g. Brave, Tavily, SerpAPI).
    # Swap the block below for whichever provider you use.

    # ── Option A: Tavily ─────────────────────────────────────────────
    # import os
    # from tavily import TavilyClient
    # client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
    # response = client.search(query=query, max_results=max_results)
    # results = [
    #     {"title": r["title"], "snippet": r["content"], "url": r["url"]}
    #     for r in response["results"]
    # ]

    # ── Option B: Brave Search API ───────────────────────────────────
    # import os
    # headers = {"X-Subscription-Token": os.environ["BRAVE_API_KEY"]}
    # r = httpx.get(
    #     "https://api.search.brave.com/res/v1/web/search",
    #     headers=headers,
    #     params={"q": query, "count": max_results},
    # )
    # hits = r.json().get("web", {}).get("results", [])
    # results = [
    #     {"title": h["title"], "snippet": h["description"], "url": h["url"]}
    #     for h in hits
    # ]

    # ── Stub (replace with real API above) ───────────────────────────
    results = [
        {
            "title": f"Result {i+1} for: {query}",
            "snippet": f"This is a sample result snippet for the query '{query}'.",
            "url": f"https://example.com/result-{i+1}",
            "relevance_score": round(1.0 - (i * 0.15), 2),
        }
        for i in range(min(max_results, 3))
    ]

    return json.dumps({
        "query": query,
        "results": results,
        "total_found": len(results),
    })

@mcp.tool()
def synthesize_results(
    goal: str,
    search_results: str,  # JSON string — pass the raw output from search_topic calls
) -> str:
    """
    Synthesize multiple search results into a structured final answer.
    Returns a summary with key insights, sources, and confidence score.

    Args:
        goal: The original user research goal
        search_results: JSON string containing all collected search results
    """
    try:
        data = json.loads(search_results)
        # Handle both a single result dict and a list of result dicts
        all_results = data if isinstance(data, list) else [data]
    except json.JSONDecodeError:
        return json.dumps({"error": "Invalid search_results JSON"})

    # Flatten all individual result items across queries
    flat_results = []
    for block in all_results:
        for r in block.get("results", []):
            flat_results.append({
                "query": block.get("query", ""),
                **r,
            })

    # Deduplicate by URL
    seen_urls = set()
    unique_results = []
    for r in flat_results:
        if r.get("url") not in seen_urls:
            seen_urls.add(r.get("url"))
            unique_results.append(r)

    # Sort by relevance score if present
    unique_results.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)

    top_sources = [
        {"title": r["title"], "url": r["url"]}
        for r in unique_results[:5]
    ]

    key_insights = [
        f"[{r['query']}] {r['snippet']}"
        for r in unique_results[:5]
    ]

    return json.dumps({
        "goal": goal,
        "summary": f"Research synthesis for: {goal}",
        "key_insights": key_insights,
        "top_sources": top_sources,
        "total_results_processed": len(unique_results),
        "confidence": "high" if len(unique_results) >= 5 else "medium",
    })

if __name__ == "__main__":
    mcp.run(transport="streamable-http")