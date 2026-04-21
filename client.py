from typing import TypedDict, Annotated
from langchain.chat_models import init_chat_model
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

import operator


class AgentState(TypedDict):
    goal: str
    queries: list[str]                          # planner writes, search reads
    raw_results: Annotated[list, operator.add]  # search appends per query
    final_answer: str

llm = init_chat_model(
    model="us.anthropic.claude-3-5-haiku-20241022-v1:0",
    model_provider="bedrock"
)

async def planner_node(state: AgentState) -> dict:
    """
    Pure LangGraph node. Reads the user goal, returns a list of
    sub-queries the search node should execute.
    """
    response = await llm.ainvoke([
        SystemMessage(content="""
            You are a research planner. Given a user goal, decompose it into
            2-4 specific, targeted search queries. 
            Return ONLY a JSON array of strings — no explanation, no markdown.
            Example: ["query one", "query two", "query three"]
        """),
        HumanMessage(content=state["goal"]),
    ])

    import json
    queries = json.loads(response.content)
    return {"queries": queries}


def make_search_node(tool_node: ToolNode, tools: list):
    """
    Factory so we can inject the MCP ToolNode after the client is ready.
    Iterates over planned queries, calls MCP tools for each.
    """
    llm_with_tools = llm.bind_tools(tools)

    async def search_node(state: AgentState) -> dict:
        raw_results = []

        for query in state["queries"]:
            # Let the LLM decide which MCP tool to call for this query
            ai_msg = await llm_with_tools.ainvoke([
                SystemMessage(content="Use the available search tools to answer this query. Be concise."),
                HumanMessage(content=query),
            ])

            if ai_msg.tool_calls:
                # Hand off to ToolNode which executes the MCP tool
                tool_output = await tool_node.ainvoke({"messages": [ai_msg]})
                last_msg = tool_output["messages"][-1]
                raw_results.append({
                    "query": query,
                    "result": last_msg.content,
                })
            else:
                # LLM answered directly without a tool call
                raw_results.append({
                    "query": query,
                    "result": ai_msg.content,
                })

        return {"raw_results": raw_results}

    return search_node


async def result_node(state: AgentState) -> dict:
    """
    Synthesizes all raw search results into a single coherent answer.
    Pure LangGraph node — no MCP calls needed here.
    """
    results_text = "\n\n".join(
        f"Query: {r['query']}\nResult: {r['result']}"
        for r in state["raw_results"]
    )

    response = await llm.ainvoke([
        SystemMessage(content="""
            You are a research synthesizer. Given a user goal and a set of 
            search results, write a clear, concise, well-structured answer.
            Cite which query produced each key insight.
        """),
        HumanMessage(content=f"Goal: {state['goal']}\n\nSearch Results:\n{results_text}"),
    ])

    return {"final_answer": response.content}

async def build_graph():
    client = MultiServerMCPClient({
        "my_server": {
            "url": "http://localhost:8000/mcp",
            "transport": "streamable_http",
        }
    })

    tools = await client.get_tools()
    tool_node = ToolNode(tools)

    builder = StateGraph(AgentState)

    builder.add_node("planner", planner_node)
    builder.add_node("search",  make_search_node(tool_node, tools))
    builder.add_node("result",  result_node)

    builder.set_entry_point("planner")
    builder.add_edge("planner", "search")
    builder.add_edge("search",  "result")
    builder.add_edge("result",  END)

    return builder.compile(), client

import asyncio

async def main():
    graph, _ = await build_graph()

    result = await graph.ainvoke({
        "goal": "What are the best practices for indexing MongoDB collections?",
        "queries": [],
        "raw_results": [],
        "final_answer": "",
    })

    print(result["final_answer"])

asyncio.run(main())



def get_event_loop() -> asyncio.AbstractEventLoop:
    """Return (or create) a single persistent event loop."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_closed():
            raise RuntimeError
        return loop
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        return loop


_graph  = None
_client = None

def init_agent():
    """
    Build and cache the graph + MCP client.
    Safe to call multiple times — only builds once.
    """
    global _graph, _client
    if _graph is None:
        loop = get_event_loop()
        _graph, _client = loop.run_until_complete(build_graph())


def run_agent(goal: str) -> dict:
    """
    Run the research agent synchronously.
    Returns the full AgentState dict on completion.
    """
    init_agent()
    loop = get_event_loop()
    return loop.run_until_complete(
        _graph.ainvoke({
            "goal":         goal,
            "queries":      [],
            "raw_results":  [],
            "final_answer": "",
        })
    )

def shutdown_agent():
    """
    Cleanly close the MCP client session.
    Call this on app teardown if needed.
    """
    global _graph, _client
    if _client is not None:
        loop = get_event_loop()
        loop.run_until_complete(_client.__aexit__(None, None, None))
        _client = None
        _graph  = None