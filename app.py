"""Bonus 2: chat UI.   streamlit run app.py"""
import uuid

import streamlit as st
from langchain_core.messages import HumanMessage

from agent import build_agent

st.title("Discord Activities & Tutorials helper")


@st.cache_resource
def get_agent():
    return build_agent()


discord_agent = get_agent()
if "thread" not in st.session_state:
    st.session_state.thread = str(uuid.uuid4())
    st.session_state.history = []

for role, text, calls in st.session_state.history:
    with st.chat_message(role):
        for c in calls:
            st.caption(f"tool: {c['name']}({c['args']})")
        st.markdown(text)

if question := st.chat_input("Ask about Discord Activities or the tutorials"):
    st.chat_message("user").markdown(question)
    config = {"configurable": {"thread_id": st.session_state.thread}}
    with st.spinner("Thinking..."):
        messages = discord_agent.invoke({"messages": [HumanMessage(question)]}, config)["messages"]
    turn = messages[max(i for i, m in enumerate(messages) if m.type == "human"):]
    calls = [c for m in turn if m.type == "ai" for c in m.tool_calls]

    with st.chat_message("assistant"):
        for c in calls:
            st.caption(f"tool: {c['name']}({c['args']})")
        st.markdown(messages[-1].content)
    st.session_state.history += [("user", question, []), ("assistant", messages[-1].content, calls)]
