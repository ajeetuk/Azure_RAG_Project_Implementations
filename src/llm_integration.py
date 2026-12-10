from langchain_openai import AzureChatOpenAI

from src.config_loader import get_azure_openai_api_version, get_env, load_config


def get_llm_model() -> AzureChatOpenAI:
    """Return an Azure OpenAI chat model.

    Uses the chat *deployment* you created in Azure AI Foundry
    (e.g. gpt-4o-mini, gpt-4.1-mini, gpt-5-mini).
    """
    cfg = load_config()["llm"]
    kwargs = {
        "azure_endpoint": get_env("AZURE_OPENAI_ENDPOINT"),
        "api_key": get_env("AZURE_OPENAI_API_KEY"),
        "api_version": get_azure_openai_api_version(),
        "azure_deployment": get_env("AZURE_OPENAI_CHAT_DEPLOYMENT"),
    }
    # Reasoning models (gpt-5 family, o-series) reject a custom temperature,
    # so only send it when config.yaml sets one.
    if cfg.get("temperature") is not None:
        kwargs["temperature"] = cfg["temperature"]
    return AzureChatOpenAI(**kwargs)
