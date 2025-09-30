import time
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import PromptTemplate
from langchain.schema.runnable import RunnableSequence
import os

def get_llm(gemini_api_key, hf_api_key=None):
    try:
        if gemini_api_key:
            llm = ChatGoogleGenerativeAI(
                model="gemini-2.5-flash",
                google_api_key=gemini_api_key
            )
            llm.invoke("Test")  # Test call to verify connectivity
            return llm, "gemini"
        elif hf_api_key:
            from huggingface_hub import InferenceClient
            return InferenceClient(model="mistralai/Mistral-7B-Instruct-v0.1", token=hf_api_key), "huggingface"
        else:
            raise ValueError("No valid API key provided")
    except Exception as e:
        st.error(f"Error initializing LLM: {str(e)}")
        return None, None

def generate_rag_response(llm, llm_type, query, relevant_docs, history):
    if not llm:
        return "Error: LLM not initialized."
    max_retries = 3
    for attempt in range(max_retries):
        try:
            context = "\n".join([doc.page_content for doc in relevant_docs])
            history_text = "\n".join([f"{msg['role']}: {msg['content']}" for msg in history])
            prompt_template = PromptTemplate(
                input_variables=["context", "history", "query"],
                template="Context: {context}\n\nHistory: {history}\n\nQuery: {query}\nAnswer:"
            )
            chain = RunnableSequence(prompt_template | llm)
            response = chain.invoke({
                "context": context,
                "history": history_text,
                "query": query
            })
            return response.content if llm_type == "gemini" else response
        except Exception as e:
            if "429" in str(e) and attempt < max_retries - 1:
                retry_delay = 60
                time.sleep(retry_delay)
                continue
            return f"Error generating RAG response: {str(e)}"
    return "Max retries exceeded due to rate limit."

def generate_pure_llm_response(llm, llm_type, query, history):
    if not llm:
        return "Error: LLM not initialized."
    max_retries = 3
    for attempt in range(max_retries):
        try:
            history_text = "\n".join([f"{msg['role']}: {msg['content']}" for msg in history])
            prompt_template = PromptTemplate(
                input_variables=["history", "query"],
                template="History: {history}\n\nQuery: {query}\nAnswer:"
            )
            chain = RunnableSequence(prompt_template | llm)
            response = chain.invoke({
                "history": history_text,
                "query": query
            })
            return response.content if llm_type == "gemini" else response
        except Exception as e:
            if "429" in str(e) and attempt < max_retries - 1:
                retry_delay = 60
                time.sleep(retry_delay)
                continue
            return f"Error generating LLM response: {str(e)}"
    return "Max retries exceeded due to rate limit."
