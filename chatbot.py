import streamlit as st
from google import genai
from google.genai import types
from config import GEMINI_MODEL

def render_chatbot():
    st.header("💬 AI Career & Resume Assistant")
    st.caption("Ask questions about resume tips, interview prep, ATS keywords, or career advice.")

    # Initialize Gemini client using your existing Streamlit secrets
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

    # Initialize chat history in session state
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = [
            {
                "role": "assistant",
                "content": "Hi! I'm your AI Career Assistant. Paste a resume snippet, job description, or ask any career/interview question to get started."
            }
        ]

    # Clear chat button
    if st.button("Clear Conversation", key="clear_chat"):
        st.session_state.chat_messages = []
        st.rerun()

    # Display existing chat messages
    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Handle new user input
    if prompt := st.chat_input("Ask about resumes, ATS optimization, or interview prep..."):
        st.session_state.chat_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                history_text = "\n".join(
                    f"{m['role'].capitalize()}: {m['content']}"
                    for m in st.session_state.chat_messages
                )
                response = client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=history_text,
                    config=types.GenerateContentConfig(
                        system_instruction=(
                            "You are an expert AI Career Coach and ATS Resume Specialist. "
                            "Give concise, actionable advice on resumes, cover letters, job descriptions, and interviews."
                        )
                    ),
                )
                reply = response.text
                st.markdown(reply)

        st.session_state.chat_messages.append({"role": "assistant", "content": reply})