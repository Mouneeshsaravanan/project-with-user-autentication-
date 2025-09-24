import streamlit as st
import os
from document_loader import load_and_split_documents
from faiss_vector_store import create_vectorstore, retrieve_relevant_docs
from llm_handler import get_llm, generate_rag_response, generate_pure_llm_response
from database import init_db, SessionLocal, hash_password, verify_password, engine  # Add engine
from models import User, ChatHistory, Base
from private_chat import toggle_private_chat
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize database and create tables
init_db()
Base.metadata.create_all(bind=engine)  # Use imported engine

# Initialize session states
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'user_id' not in st.session_state:
    st.session_state.user_id = None
if 'username' not in st.session_state:
    st.session_state.username = None
if 'private_mode' not in st.session_state:
    st.session_state.private_mode = False
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'faiss_vectorstore' not in st.session_state:
    st.session_state.faiss_vectorstore = None
if 'gemini_api_key' not in st.session_state:
    st.session_state.gemini_api_key = os.getenv("GEMINI_API_KEY")
if 'hf_api_key' not in st.session_state:
    st.session_state.hf_api_key = os.getenv("HF_API_KEY")

# Inject Tailwind CSS
st.markdown("""
    <link href="https://cdn.jsdelivr.net/npm/tailwindcss@2.2.19/dist/tailwind.min.css" rel="stylesheet">
    <style>
        .chat-container { max-width: 800px; margin: auto; }
        .chat-header { background: linear-gradient(to right, #4f46e5, #7c3aed); color: white; padding: 2rem; text-align: center; border-radius: 0.5rem; }
        .chat-message-user { background-color: #e0f2fe; color: #1f2937; padding: 1rem; margin: 0.5rem 0; border-radius: 0.5rem; border: 1px solid #bfdbfe; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .chat-message-assistant { background-color: #f3e8ff; color: #4c1d95; padding: 1rem; margin: 0.5rem 0; border-radius: 0.5rem; border: 1px solid #ddd6fe; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .sidebar { background-color: #f9fafb; padding: 1rem; border-radius: 0.5rem; }
        .btn { background-color: #4f46e5; color: white; padding: 0.5rem 1.5rem; border-radius: 0.25rem; margin: 0.5rem; }
        .btn:hover { background-color: #4338ca; }
        .chat-input { border: 2px solid #4f46e5; border-radius: 0.25rem; padding: 0.5rem; }
        .control-bar { display: flex; justify-content: center; gap: 1rem; padding: 1rem 0; }
        .chat-history { margin-bottom: 1rem; }
        .file-uploader { margin: 1rem 0; }
    </style>
""", unsafe_allow_html=True)

# Helper functions
def load_user_messages(user_id):
    db = SessionLocal()
    messages = db.query(ChatHistory).filter(ChatHistory.user_id == user_id).all()
    db.close()
    return [{"role": "user" if msg.messages.startswith("user:") else "assistant", "content": msg.messages.split(":", 1)[1].strip()} for msg in messages]

def save_message(user_id, role, content):
    if not st.session_state.private_mode:
        db = SessionLocal()
        new_msg = ChatHistory(user_id=user_id, messages=f"{role}: {content}")
        db.add(new_msg)
        db.commit()
        db.close()

# Authentication
if not st.session_state.logged_in:
    st.markdown('<div class="chat-container">', unsafe_allow_html=True)
    st.markdown('<div class="chat-header"><h1 class="text-3xl font-bold">Techjays - Login/Register</h1></div>', unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["Login", "Register"])
    
    with tab1:
        with st.form(key="login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Login")
            if submit:
                db = SessionLocal()
                user = db.query(User).filter(User.username == username).first()
                if user and verify_password(password, user.password_hash):
                    st.session_state.logged_in = True
                    st.session_state.user_id = user.id
                    st.session_state.username = username
                    st.success("Logged in successfully!")
                    st.rerun()
                else:
                    st.error("Invalid username or password")
                db.close()
    
    with tab2:
        with st.form(key="register_form"):
            new_username = st.text_input("New Username")
            new_password = st.text_input("New Password", type="password")
            submit_reg = st.form_submit_button("Register")
            if submit_reg:
                db = SessionLocal()
                existing_user = db.query(User).filter(User.username == new_username).first()
                if existing_user:
                    st.error("Username already exists")
                else:
                    hashed_pw = hash_password(new_password)
                    new_user = User(username=new_username, password_hash=hashed_pw)
                    db.add(new_user)
                    db.commit()
                    st.success("Registered successfully! Please login.")
                db.close()
    
    st.markdown('</div>', unsafe_allow_html=True)
else:
    st.markdown('<div class="chat-container">', unsafe_allow_html=True)
    st.markdown('<div class="chat-header"><h1 class="text-3xl font-bold">Techjays</h1></div>', unsafe_allow_html=True)

    # Sidebar for chat history
    with st.sidebar.container():
        st.markdown('<div class="sidebar">', unsafe_allow_html=True)
        st.markdown('<h2 class="text-lg font-bold text-gray-800">Chat History</h2>', unsafe_allow_html=True)
        messages = load_user_messages(st.session_state.user_id)
        for msg in messages:
            if msg["role"] == "user":
                st.markdown(f'<div><strong>User:</strong> {msg["content"]}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div><strong>Assistant:</strong> {msg["content"]}</div>', unsafe_allow_html=True)
            st.markdown('<hr>', unsafe_allow_html=True)
        if st.button("Logout"):
            st.session_state.logged_in = False
            st.session_state.user_id = None
            st.session_state.username = None
            st.session_state.messages = []
            st.session_state.faiss_vectorstore = None
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    # PDF uploader
    st.markdown('<div class="file-uploader">', unsafe_allow_html=True)
    st.markdown('<h2 class="text-lg font-bold text-gray-800">Upload PDFs</h2>', unsafe_allow_html=True)
    uploaded_files = st.file_uploader("Upload PDFs", type="pdf", accept_multiple_files=True)
    if uploaded_files:
        docs = load_and_split_documents(uploaded_files)
        st.session_state.faiss_vectorstore = create_vectorstore(docs)
        st.success("PDFs processed and FAISS vector store created!")
    st.markdown('</div>', unsafe_allow_html=True)

    # Private chat toggle
    toggle_private_chat()

    # Control bar
    st.markdown('<div class="control-bar">', unsafe_allow_html=True)
    if st.button("Clear Chat History"):
        db = SessionLocal()
        db.query(ChatHistory).filter(ChatHistory.user_id == st.session_state.user_id).delete()
        db.commit()
        db.close()
        st.session_state.faiss_vectorstore = None
        st.success("Chat history and vector store cleared!")
    st.markdown('</div>', unsafe_allow_html=True)

    # Display conversation history
    st.markdown('<div class="chat-history">', unsafe_allow_html=True)
    messages_to_display = st.session_state.messages if st.session_state.private_mode else load_user_messages(st.session_state.user_id)
    for msg in messages_to_display:
        if msg["role"] == "user":
            st.markdown(f'<div class="chat-message-user"><strong>You:</strong> {msg["content"]}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="chat-message-assistant"><strong>AI:</strong> {msg["content"]}</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # Chat input
    user_input = st.chat_input("Type your message here...", key="chat_input")
    if user_input:
        if st.session_state.private_mode:
            st.session_state.messages.append({"role": "user", "content": user_input})
        else:
            save_message(st.session_state.user_id, "user", user_input)
        with st.container():
            st.markdown(f'<div class="chat-message-user"><strong>You:</strong> {user_input}</div>', unsafe_allow_html=True)
        
        # Get LLM and its type
        llm, llm_type = get_llm(st.session_state.gemini_api_key, st.session_state.hf_api_key)
        
        # Retrieve relevant docs if FAISS vectorstore exists
        relevant_docs = []
        if st.session_state.faiss_vectorstore:
            relevant_docs = retrieve_relevant_docs(st.session_state.faiss_vectorstore, user_input)
        
        # Decide RAG or pure LLM
        history = st.session_state.messages if st.session_state.private_mode else load_user_messages(st.session_state.user_id)
        if relevant_docs:
            response = generate_rag_response(llm, llm_type, user_input, relevant_docs, history)
        else:
            response = generate_pure_llm_response(llm, llm_type, user_input, history)
        
        # Display and save assistant message
        with st.container():
            st.markdown(f'<div class="chat-message-assistant"><strong>AI:</strong> {response}</div>', unsafe_allow_html=True)
        if st.session_state.private_mode:
            st.session_state.messages.append({"role": "assistant", "content": response})
        else:
            save_message(st.session_state.user_id, "assistant", response)

    st.markdown('</div>', unsafe_allow_html=True)