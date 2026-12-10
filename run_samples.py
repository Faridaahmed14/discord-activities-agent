"""Deliverables 6 + 7: graph picture and agent traces for the sample questions.
Writes graph.png and outputs/traces.md"""
import json
from pathlib import Path

from agent import build_agent, chat, show

discord_agent = build_agent()
show(discord_agent)

samples = [   # (thread, question). Same thread = same conversation.
    ("csp", "My embedded web app inside Discord gets blocked by the browser's Content Security Policy "
            "whenever it tries to fetch data from my external backend API. Why is this happening and how do I fix it?"),
    ("shard", "What is the Gateway Close Event code for Invalid Shard, and can you reconnect?"),
    ("date", "What's today's date?"),
    ("roles", "What are Linked Roles in Discord?"),
    ("roles", "Give me the .env variables needed for that tutorial, with a comment header containing today's date."),
    ("hi", "Hi, what can you help me with?"),
    ("status", "Is Discord having any outages right now?"),
]

out = ["# Agent traces\n"]
for thread, question in samples:
    messages = chat(discord_agent, question, thread=thread, trace=True)
    turn = messages[max(i for i, m in enumerate(messages) if m.type == "human"):]
    calls = [c for m in turn if m.type == "ai" for c in m.tool_calls]

    out.append(f"## {question}\n")
    out.append(f"Thread: `{thread}`\n")
    out.append("**Tool calls:** " + (", ".join(f"`{c['name']}({json.dumps(c['args'])})`" for c in calls) or "none") + "\n")
    out.append("**Final answer:**\n\n" + messages[-1].content + "\n\n---\n")

Path("outputs").mkdir(exist_ok=True)
Path("outputs/traces.md").write_text("\n".join(out), encoding="utf-8")
print("saved outputs/traces.md")
