import streamlit as st
import requests
import time

API_URL = "http://localhost:8000"

st.set_page_config(page_title="Chat with PDF", page_icon="📄")
st.title("📄 Chat with your PDF")
st.markdown("Upload a PDF and ask questions — including content from images, charts and figures.")

# --- Upload Section ---
uploaded_file = st.file_uploader("Upload a PDF", type=["pdf"])

if uploaded_file and "session_id" not in st.session_state:
    with st.spinner("📤 Uploading PDF..."):
        response = requests.post(
            f"{API_URL}/upload",
            files={"file": (uploaded_file.name, uploaded_file, "application/pdf")},
            timeout=30
        )
        if response.status_code == 200:
            data = response.json()
            st.session_state.session_id = data["session_id"]
            st.session_state.messages = []
            st.session_state.processing = True
        else:
            st.error(f"Upload failed: {response.text}")

# --- Poll for processing status ---
if st.session_state.get("processing"):
    session_id = st.session_state.session_id
    status_placeholder = st.empty()
    
    while True:
        status_res = requests.get(f"{API_URL}/status/{session_id}", timeout=10)
        if status_res.status_code == 200:
            status_data = status_res.json()

            if status_data["status"] == "processing":
                status_placeholder.info("🔍 Processing PDF pages with vision model... please wait.")
                time.sleep(3)  # poll every 3 seconds

            elif status_data["status"] == "done":
                st.session_state.processing = False
                status_placeholder.empty()
                st.success(f"✅ PDF processed! ({status_data['chunks']} chunks created)")
                break

            elif status_data["status"] == "error":
                st.session_state.processing = False
                status_placeholder.empty()
                st.error(f"❌ Processing failed: {status_data.get('message')}")
                break
        else:
            st.error("Could not check status.")
            break

# --- Reset button ---
if "session_id" in st.session_state and not st.session_state.get("processing"):
    if st.button("🔄 Upload a different PDF"):
        for key in ["session_id", "messages", "processing"]:
            st.session_state.pop(key, None)
        st.rerun()

# --- Chat Section ---
if "session_id" in st.session_state and not st.session_state.get("processing"):
    st.divider()
    st.subheader("💬 Ask anything about your PDF")
    st.caption("You can ask about text, tables, charts, figures and diagrams.")

    for msg in st.session_state.get("messages", []):
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    question = st.chat_input("e.g. What does the bar chart on page 3 show?")

    if question:
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.write(question)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                response = requests.post(
                    f"{API_URL}/chat",
                    json={
                        "session_id": st.session_state.session_id,
                        "question": question
                    },
                    timeout=60
                )
                if response.status_code == 200:
                    data = response.json()
                    answer = data["answer"]
                    sources = data.get("sources", [])
                    st.write(answer)
                    if sources:
                        st.caption(f"📖 Sources: {', '.join(sources)}")
                    st.session_state.messages.append(
                        {"role": "assistant", "content": answer}
                    )
                else:
                    st.error(f"Error: {response.text}")