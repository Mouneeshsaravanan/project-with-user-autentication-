from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
import tempfile
import os

def load_and_split_documents(uploaded_files):
    docs = []
    for uploaded_file in uploaded_files:
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
                temp_file.write(uploaded_file.read())
                temp_path = temp_file.name
            
            loader = PyPDFLoader(temp_path)
            loaded_docs = loader.load()
            docs.extend(loaded_docs)
        except Exception as e:
            print(f"Error loading {uploaded_file.name}: {str(e)}")
            continue
        finally:
            os.unlink(temp_path)
    
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    split_docs = text_splitter.split_documents(docs)
    
    return split_docs