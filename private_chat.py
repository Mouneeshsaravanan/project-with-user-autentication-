import streamlit as st

def toggle_private_chat():
    if 'private_mode' not in st.session_state:
        st.session_state.private_mode = False
    st.session_state.private_mode = st.checkbox("Private Chat (not stored in memory)", value=st.session_state.private_mode)