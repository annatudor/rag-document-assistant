import streamlit as st
from pathlib import Path

from src.document_reader import load_documents
from src.chunking import chunk_documents
from src.embeddings import embed_chunks
from src.vector_store import get_collection, add_chunks
from src.rag_pipeline import answear_question
from src.config import CHUNK_SIZE, CHUNK_OVERLAP

st.set_page_config(page_title="RAG Document Assistant")
st.title("RAG Document Assistant")

Path("data").mkdir(exist_ok=True)

if "ready" not in st.session_state:
    st.session_state["ready"] = False
if "chat_history" not in st.session_state:
    st.session_state["chat_history"] = []

uploaded_files = st.file_uploader(
    "Upload documents", type=["pdf", "txt"], accept_multiple_files=True
)

if st.button("Process documents"):
    if not uploaded_files:
        st.warning("Upload at least one file first.")
    else:
        with st.spinner("Processing documents..."):
            for uploaded_file in uploaded_files:
                destination = Path("data") / uploaded_file.name
                with open(destination, "wb") as file:
                    file.write(uploaded_file.getbuffer())

            documents = load_documents("data")
            chunked_docs = chunk_documents(documents, CHUNK_SIZE, CHUNK_OVERLAP)

            if not chunked_docs:
                st.error("No text could be extracted from these files.")
            else:
                embeddings = embed_chunks(chunked_docs)
                collection = get_collection()
                add_chunks(collection, embeddings)
                st.session_state["ready"] = True
                st.success(f"Processed {len(chunked_docs)} chunks.")


if st.session_state["ready"]:
    question = st.chat_input("Ask a question about your documents")

    if question:
        with st.spinner("Thinking..."):
            answer, sources = answear_question(question, get_collection())
        st.session_state["chat_history"].append(
            {"question": question, "answer": answer, "sources": sources}
        )

    for entry in st.session_state["chat_history"]:
        with st.chat_message("user"):
            st.write(entry["question"])
        with st.chat_message("assistant"):
            st.write(entry["answer"])
            with st.expander("Sources"):
                for source in dict.fromkeys(entry["sources"]):  
                    st.write(source)
else:
    st.info("Upload your documents and click 'Process documents' to start.")