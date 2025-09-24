import streamlit as st
import json

def export_chat_history():
    if st.button("Export Chat"):
        chat_data = {"messages": st.session_state.messages if st.session_state.private_mode else [{"role": msg.role, "content": msg.content} for msg in load_user_messages(st.session_state.user_id)]}
        st.download_button(
            label="Download JSON",
            data=json.dumps(chat_data),
            file_name="chat_history.json",
            mime="application/json"
        )