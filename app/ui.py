"""
Throwaway Streamlit UI for the Bhagavad Gita RAG.

    streamlit run app/ui.py

First load builds/loads the index (cached for the session).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import embeddings as rag  # noqa: E402
import retrieval  # noqa: E402
import streamlit as st  # noqa: E402

DEFAULT_QUESTION = "What does the Gita say about acting without attachment to results?"

st.set_page_config(page_title="Bhagavad Gita RAG", page_icon="🕉️")
st.title("🕉️ Bhagavad Gita — RAG")
st.caption(f"embeddings: {rag.EMBEDDING_MODEL} ({rag.EMBEDDING_PROVIDER}) · generation: {rag.CHAT_MODEL}")


@st.cache_resource(show_spinner="Building index (first run only)...")
def load_collection():
    documents = rag.load_documents()
    collection = rag.get_chroma_collection()
    rag.index_documents(collection, documents)
    return collection


collection = load_collection()

question = st.text_input("Ask about the Gita:", DEFAULT_QUESTION)

if st.button("Ask", type="primary") and question.strip():
    with st.spinner("Retrieving + generating..."):
        hits = retrieval.retrieve(collection, question)
        try:
            rag.require_generation_key()
            answer = rag.generate_answer(question, hits)
        except Exception as exc:
            answer = f"_Generation unavailable ({type(exc).__name__}). Showing retrieved sources only._"

    st.subheader("Answer")
    st.write(answer)

    st.subheader("Retrieved sources")
    for hit in hits:
        meta = hit["meta"]
        with st.expander(f"{meta.get('_id')} · {meta.get('commentator')}  (dist {hit['distance']:.3f})"):
            st.write(hit["text"])
