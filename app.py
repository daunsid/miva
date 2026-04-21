# app.py
import streamlit as st
from client import init_agent, run_agent


st.set_page_config(
    page_title="Research Agent",
    page_icon="🔍",
    layout="centered",
)

st.title("🔍 Research Agent")
st.caption("Powered by LangGraph + MCP")


@st.cache_resource
def _init():
    init_agent()

_init()

if "messages" not in st.session_state:
    st.session_state.messages = []

def render_research_details(meta: dict):
    with st.expander("🔎 Research details"):
        st.markdown("**Planned queries**")
        for i, q in enumerate(meta.get("queries", []), 1):
            st.markdown(f"{i}. {q}")

        st.markdown("**Raw results**")
        for r in meta.get("raw_results", []):
            st.markdown(f"**Query:** {r['query']}")
            snippet = r["result"][:300]
            suffix  = "..." if len(r["result"]) > 300 else ""
            st.markdown(f"_{snippet}{suffix}_")
            st.divider()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("meta"):
            render_research_details(msg["meta"])

if prompt := st.chat_input("Ask me anything to research..."):

    st.session_state.messages.append({
        "role":    "user",
        "content": prompt,
        "meta":    None,
    })
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.status("Researching...", expanded=True) as status:
            st.write("🗂️ Planning queries...")
            try:
                result = run_agent(prompt)

                st.write(f"📋 Generated {len(result['queries'])} queries")
                for q in result["queries"]:
                    st.write(f"  • {q}")

                st.write("🔍 Searching...")
                st.write(f"✅ Processed {len(result['raw_results'])} results")
                st.write("✍️ Synthesizing answer...")
                status.update(label="Done!", state="complete", expanded=False)

            except Exception as e:
                status.update(label="Error", state="error")
                st.error(f"Something went wrong: {e}")
                st.stop()

        st.markdown(result["final_answer"])

        meta = {
            "queries":     result["queries"],
            "raw_results": result["raw_results"],
        }
        render_research_details(meta)

    st.session_state.messages.append({
        "role":    "assistant",
        "content": result["final_answer"],
        "meta":    meta,
    })