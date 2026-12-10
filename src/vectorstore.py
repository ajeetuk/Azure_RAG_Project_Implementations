import hashlib
import os

from langchain_community.vectorstores.azuresearch import (
    AzureSearch,
    AzureSearchVectorStoreRetriever,
)
from langchain_core.documents import Document
from langchain_openai import AzureOpenAIEmbeddings

from src.config_loader import get_env, load_config


def get_index_name() -> str:
    """Index name from the env var if set, otherwise from config.yaml."""
    return os.getenv("AZURE_SEARCH_INDEX_NAME") or load_config()["vector_store"]["index_name"]


def load_vector_store(embeddings: AzureOpenAIEmbeddings) -> AzureSearch:
    """Connect to the Azure AI Search index.

    If the index does not exist yet, LangChain creates it automatically
    (fields: id, content, content_vector, metadata), sized to the
    embedding model's vector dimensions.
    """
    return AzureSearch(
        azure_search_endpoint=get_env("AZURE_SEARCH_ENDPOINT"),
        azure_search_key=get_env("AZURE_SEARCH_API_KEY"),
        index_name=get_index_name(),
        embedding_function=embeddings,
        search_type=load_config()["retriever"]["search_type"],
    )


def _chunk_id(chunk: Document) -> str:
    """Stable ID per chunk, so re-processing the same PDF overwrites
    existing entries instead of creating duplicates."""
    source = os.path.basename(chunk.metadata.get("source", ""))
    page = chunk.metadata.get("page", "")
    raw = f"{source}|{page}|{chunk.page_content}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def create_vector_store(
    chunks: list[Document],
    embeddings: AzureOpenAIEmbeddings,
) -> AzureSearch:
    """Embed chunks and upload them to the Azure AI Search index."""
    vector_store = load_vector_store(embeddings)
    for chunk in chunks:
        # Store just the file name, not the local/server path.
        chunk.metadata["source"] = os.path.basename(chunk.metadata.get("source", ""))
    vector_store.add_documents(chunks, ids=[_chunk_id(c) for c in chunks])
    return vector_store


def get_retriever(vector_store: AzureSearch) -> AzureSearchVectorStoreRetriever:
    """Return a retriever (similarity / hybrid / semantic_hybrid, top-k)."""
    cfg = load_config()["retriever"]
    return vector_store.as_retriever(search_type=cfg["search_type"], k=cfg["k"])
