"""
Chat-client factory for Microsoft Agent Framework.

Microsoft Agent Framework (``agent-framework`` on PyPI) is provider
agnostic: any of its ``SupportsChatGetResponse`` implementations can back a
``Agent``. This factory picks the right client from configuration so
the exact same agent/tool code runs against:

  * Azure OpenAI            (model_provider="azure_openai")
  * OpenAI                  (model_provider="openai")
  * Any OpenAI-compatible local endpoint, e.g. Ollama / LM Studio / vLLM
    (model_provider="local")

This is what makes the project deployable "as-is" to Azure, AWS,
DigitalOcean, or a laptop: only environment variables change.
"""

from __future__ import annotations

from app.core.config import Settings


def build_chat_client(settings: Settings):
    """Return a Microsoft Agent Framework chat client based on settings.

    Import of the concrete client classes is deferred to inside this
    function so that the rest of the app can be imported/tested even in
    environments where optional extras (e.g. the Azure identity stack)
    are not installed.
    """
    provider = settings.model_provider

    if provider == "azure_openai":
        from agent_framework.openai import OpenAIChatClient

        if not (settings.azure_openai_endpoint and settings.azure_openai_deployment):
            raise RuntimeError(
                "model_provider=azure_openai requires AZURE_OPENAI_ENDPOINT and "
                "AZURE_OPENAI_DEPLOYMENT to be set."
            )

        if settings.azure_openai_api_key:
            return OpenAIChatClient(
                model=settings.azure_openai_deployment,
                azure_endpoint=settings.azure_openai_endpoint,
                api_key=settings.azure_openai_api_key,
                api_version=settings.azure_openai_api_version,
            )

        # No static key configured -> use Azure AD / Managed Identity, which is
        # the recommended path for Azure-hosted deployments (Container Apps /
        # App Service with a system-assigned managed identity).
        from azure.identity import DefaultAzureCredential

        return OpenAIChatClient(
            model=settings.azure_openai_deployment,
            azure_endpoint=settings.azure_openai_endpoint,
            credential=DefaultAzureCredential(),
            api_version=settings.azure_openai_api_version,
        )

    if provider == "openai":
        from agent_framework.openai import OpenAIChatClient

        if not settings.openai_api_key:
            raise RuntimeError("model_provider=openai requires OPENAI_API_KEY to be set.")
        return OpenAIChatClient(api_key=settings.openai_api_key, model=settings.openai_model)

    if provider == "local":
        # Any OpenAI-compatible server (Ollama's `/v1`, LM Studio, vLLM's
        # OpenAI server, llama.cpp server, etc.). Ollama does not require a
        # real API key, so we pass a placeholder if none was configured.
        # These servers implement Chat Completions, not the Responses API, so
        # use the chat-completions client.
        from agent_framework.openai import OpenAIChatCompletionClient

        return OpenAIChatCompletionClient(
            api_key=settings.openai_api_key or "not-needed-for-local",
            base_url=settings.openai_base_url,
            model=settings.openai_model,
        )

    if provider == "anthropic":
        from agent_framework.anthropic import AnthropicClient

        if not settings.anthropic_api_key:
            raise RuntimeError("model_provider=anthropic requires ANTHROPIC_API_KEY to be set.")
        return AnthropicClient(api_key=settings.anthropic_api_key, model=settings.anthropic_model)

    raise RuntimeError(f"Unsupported model_provider: {provider}")
