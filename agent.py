"""The agent: an LLM + tools loop in LangGraph (like sections 9, 10 and 15 of the lab).

    python agent.py      # saves graph.png and starts a chat in the terminal
"""
from datetime import datetime
from zoneinfo import ZoneInfo

import requests
from langchain_chroma import Chroma
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from settings import CHROMA_DIR, embeddings, llm

vectorstore = Chroma(collection_name="discord_docs", embedding_function=embeddings,
                     persist_directory=CHROMA_DIR)


def retrieve(query, k=4):
    docs = vectorstore.similarity_search(query, k=k)
    text = "\n\n---\n\n".join(f"Source: {d.metadata['url']}\n{d.page_content}" for d in docs)
    try:
        from images import search_images   # bonus 1, only if the image index was built
        imgs = [i for i in search_images(query) if i["similarity"] > 0.3]
        if imgs:
            text += "\n\nRelated screenshots:\n" + "\n".join(f"- {i['alt']}: {i['url']}" for i in imgs)
    except Exception:
        pass
    return text


@tool
def search_discord_docs(query: str) -> str:
    """Search the Discord developer docs: the Activities guides (Embedded App SDK, URL mappings,
    networking, CSP, local development, multiplayer, mobile...) and the Tutorials (linked roles,
    user-installable apps, Cloudflare Workers, community invites). Use it for ANY question about
    building Discord apps or Activities."""
    return ("Search results from the Discord docs. Use ONLY these to answer. "
            "If they don't contain the answer, say the docs don't cover it.\n\n" + retrieve(query))


@tool
def get_time(timezone: str = "UTC") -> str:
    """Get the current date and time. Use it whenever the answer depends on today's date or the time.
    `timezone` is an IANA name like 'UTC', 'Africa/Cairo' or 'Europe/London'."""
    return datetime.now(ZoneInfo(timezone)).strftime("%A %d %B %Y, %H:%M:%S")


@tool
def get_discord_status() -> str:
    """Check if Discord is up or having an outage right now (live data from discordstatus.com)."""
    data = requests.get("https://discordstatus.com/api/v2/summary.json", timeout=10).json()
    down = [f"{c['name']} ({c['status']})" for c in data["components"] if c["status"] != "operational"]
    incidents = [i["name"] for i in data["incidents"]]
    return f"Status: {data['status']['description']}. Not operational: {down or 'none'}. Incidents: {incidents or 'none'}"


TOOLS = [search_discord_docs, get_time, get_discord_status]

SYSTEM = """You answer questions about Discord development using tools.

ALWAYS call search_discord_docs before answering anything about Discord, even if you think you know the answer, even for follow-up questions: earlier search results only cover what was asked then, so search again with a query that names the topic. Then answer only from the search results and give the Source URL. If the results don't answer the question, say the docs don't cover it, don't guess.
ALWAYS call get_time when the user asks about today's date or the time, or wants the date in an answer.
If a question needs the docs AND the date, call both tools.
Call get_discord_status only if the user asks whether Discord is down.
For a greeting like "hi", answer without tools."""

REMINDER = ("\n\n(Reminder: if this is about Discord, call search_discord_docs, even if it was discussed before. "
            "If the message mentions today, the date or the time, call get_time too, in the same step. "
            "You don't know today's date.)")


def build_agent():
    llm_with_tools = llm.bind_tools(TOOLS)

    def agent(state: MessagesState):
        messages = list(state["messages"])
        # A small model forgets the system prompt after a few turns and starts answering from memory,
        # so we repeat the rule next to the new question (only in what the model sees, not in the memory).
        if messages[-1].type == "human":
            messages[-1] = HumanMessage(messages[-1].content + REMINDER)
        return {"messages": [llm_with_tools.invoke([SystemMessage(SYSTEM)] + messages)]}

    builder = StateGraph(MessagesState)
    builder.add_node("agent", agent)
    builder.add_node("tools", ToolNode(TOOLS, handle_tool_errors=True))
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition)
    builder.add_edge("tools", "agent")
    return builder.compile(checkpointer=InMemorySaver())


def show(graph, path="graph.png"):
    """Save a picture of the graph (uses mermaid.ink, falls back to text when offline)."""
    try:
        with open(path, "wb") as f:
            f.write(graph.get_graph().draw_mermaid_png())
    except Exception:
        print(graph.get_graph().draw_mermaid())


def chat(graph, text, thread="1", trace=False):
    """Send one message. Same thread = same conversation (short-term memory)."""
    config = {"configurable": {"thread_id": thread}}
    messages = graph.invoke({"messages": [HumanMessage(text)]}, config)["messages"]
    if trace:
        start = max(i for i, m in enumerate(messages) if m.type == "human")
        for m in messages[start:]:
            m.pretty_print()
    else:
        print(f"You: {text}\nAI:  {messages[-1].content}\n")
    return messages


if __name__ == "__main__":
    discord_agent = build_agent()
    show(discord_agent)
    while (q := input("You: ")) not in ("exit", "quit"):
        chat(discord_agent, q, thread="cli")
