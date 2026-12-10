from langchain_openai import AzureOpenAIEmbeddings

from src.config_loader import get_azure_openai_api_version, get_env


def get_embedding_model() -> AzureOpenAIEmbeddings:
    """Return an Azure OpenAI embedding model.

    Uses the embedding *deployment* you created in Azure AI Foundry
    (e.g. text-embedding-3-small or text-embedding-ada-002).
    """
    return AzureOpenAIEmbeddings(
        azure_endpoint=get_env("AZURE_OPENAI_ENDPOINT"),
        api_key=get_env("AZURE_OPENAI_API_KEY"),
        api_version=get_azure_openai_api_version(),
        azure_deployment=get_env("AZURE_OPENAI_EMBEDDING_DEPLOYMENT"),
    )
