import os

from langchain_community.vectorstores.azuresearch import AzureSearch

from prompts.prompt_template import build_prompt
from src.chunking import chunk_documents
from src.document_loaders import load_documents
from src.embeddings import get_embedding_model
from src.llm_integration import get_llm_model
from src.vectorstore import create_vector_store, get_retriever, load_vector_store


def indexing_pipeline(file_path: str) -> AzureSearch:
    """Load a PDF, chunk it, embed it with Azure OpenAI and store it in Azure AI Search."""
    # step 1. Load documents from the PDF
    documents = load_documents(file_path)

    # step 2. Chunk the documents
    chunks = chunk_documents(documents)

    # step 3. Get the Azure OpenAI embedding model
    embeddings = get_embedding_model()

    # step 4. Embed + upload chunks to the Azure AI Search index
    return create_vector_store(chunks, embeddings)


def get_answer(question: str) -> str:
    """Retrieve relevant context from Azure AI Search and return an Azure OpenAI answer."""
    embedding_model = get_embedding_model()
    vector_store = load_vector_store(embedding_model)
    retriever = get_retriever(vector_store)

    relevant_docs = retriever.invoke(question)
    if not relevant_docs:
        raise FileNotFoundError(
            "No documents found in the Azure AI Search index. "
            "Please upload and process a document first."
        )

    # PyMuPDF pages are 0-based, so add 1 to show the real page number.
    context = "\n\n".join(
        f"(Source: {os.path.basename(str(doc.metadata.get('source', 'N/A')))}, "
        f"Page {int(doc.metadata.get('page', -1)) + 1}) {doc.page_content}"
        for doc in relevant_docs
    )

    prompt = build_prompt(context, question)
    llm = get_llm_model()
    response = llm.invoke(prompt)
    return response.content
