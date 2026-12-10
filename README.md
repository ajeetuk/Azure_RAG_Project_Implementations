# Financial Policy RAG Chatbot on Azure

A GenAI chatbot that answers financial policy questions **only from your PDF**, with page numbers.
It runs fully on Azure: **Azure OpenAI** for embeddings and answers, **Azure AI Search** for the vector index,
and **Azure Web App** to host the Streamlit app.

![Deployment architecture](docs/azure_deployment_architecture.png)

---

## How it works

![Notebook flow](docs/azure_rag_notebook_flow.png)

| Step | What happens | Code |
|---|---|---|
| 1. Load | Read the PDF page by page (PyMuPDF) | `src/document_loaders.py` |
| 2. Chunk | Split pages into 1000-character chunks, 200 overlap | `src/chunking.py` |
| 3. Embed | Turn each chunk into numbers with Azure OpenAI | `src/embeddings.py` |
| 4. Store | Save chunks + vectors in Azure AI Search (index created automatically) | `src/vectorstore.py` |
| 5. Retrieve | Find the top 5 chunks for the question (hybrid search) | `src/vectorstore.py` |
| 6. Answer | Azure OpenAI chat model answers from those chunks only | `src/llm_integration.py`, `prompts/` |

---

## Tech stack

Python · Streamlit · LangChain · Azure OpenAI · Azure AI Search · Azure Web App · GitHub Actions · Docker · Azure Container Registry

---

## Project structure

```
Azure_RAG_Project_Implementations/
├── app.py                      # Streamlit UI (upload PDF, ask questions)
├── src/
│   ├── config_loader.py        # reads config.yaml and environment variables
│   ├── document_loaders.py     # PDF -> pages
│   ├── chunking.py             # pages -> chunks
│   ├── embeddings.py           # Azure OpenAI embedding model
│   ├── vectorstore.py          # Azure AI Search index + retriever
│   ├── llm_integration.py      # Azure OpenAI chat model
│   └── rag_pipeline.py         # indexing_pipeline() and get_answer()
├── prompts/prompt_template.py  # system prompt (answer only from context)
├── config/config.yaml          # chunk size, search type, top-k
├── exploration/notebook.ipynb  # step-by-step Colab notebook
├── data/sample_pdfs/           # sample financial policy PDF
├── docs/                       # architecture images
├── requirements.txt
├── Dockerfile
└── .env.example                # copy to .env and fill in
```

---

## Part 1: Create the Azure resources

Put everything in **one resource group** (for example `rg-finpolicy-bot`), so cleanup is one delete.

1. **Azure OpenAI** (portal → Create a resource → Azure OpenAI, tier Standard S0).
   Open **Microsoft Foundry → Deployments → Deploy model** and deploy:
   - an embedding model, e.g. `text-embedding-ada-002` or `text-embedding-3-small`
   - a chat model (any chat model your Foundry catalogue offers)

   Copy **Keys and Endpoint → Endpoint** and **Key 1**.
2. **Azure AI Search** (portal → Create a resource → Azure AI Search, Free tier is enough).
   Copy **Overview → Url** and **Settings → Keys → Primary admin key**.

You do not create the index yourself. The app creates it the first time you process a PDF.

> The code uses the **deployment name** you chose in Foundry, not the model name.

---

## Part 2: Try it in Colab (exploration notebook)

1. Open `exploration/notebook.ipynb` in Google Colab.
2. Add 2 Colab Secrets: `AZURE_OPENAI_API_KEY` and `AZURE_SEARCH_API_KEY`.
3. In the settings cell, fill in your endpoints and deployment names.
4. Upload the PDF from `data/sample_pdfs/` to `/content/` and run all cells.

---

## Part 3: Run the app locally

```bash
git clone <your-repo-url>
cd Azure_RAG_Project_Implementations

python -m venv venv
venv\Scripts\activate            # Windows
# source venv/bin/activate       # macOS / Linux

pip install -r requirements.txt
copy .env.example .env           # Windows (cp on macOS / Linux), then fill in your values

python -m streamlit run app.py

python -m streamlit run app.py --server.port 8000 --server.address 0.0.0.0 --server.headless true
```

Open http://localhost:8501 → upload the sample PDF → **Ingest/Process Document** → ask a question.

---

## Part 4 (Option A): Deploy to Azure Web App with GitHub Actions

1. **Create a Web App:** Publish **Code**, Runtime **Python 3.12/3.13**, OS **Linux**, plan **Basic B1** (Free F1 is too slow for Streamlit).
2. **Deployment tab:** enable continuous deployment and connect this GitHub repo and the `main` branch.
   Azure adds the workflow file to `.github/workflows/`. Run `git pull` afterwards.
3. **Settings → Environment variables:** add every value from `.env.example`, plus `SCM_DO_BUILD_DURING_DEPLOYMENT=true`.
4. **Settings → Configuration:**
   - Startup command:
     ```bash
     python -m streamlit run app.py --server.port 8000 --server.address 0.0.0.0 --server.headless true
     ```
   - Web sockets: **On**
5. Push to `main`, wait for the GitHub Action to go green, then open `https://<app-name>.azurewebsites.net`.

---

## Part 5 (Option B): Docker → Azure Container Registry → Web App

```bash
# Build and test locally
docker build -t finpolicy-chatbot:v1 .
docker run --rm -p 8000:8000 --env-file .env finpolicy-chatbot:v1

# Create a registry and push the image
az login --use-device-code
az acr create -n <acrname> -g rg-finpolicy-bot --sku Basic --admin-enabled true
az acr login -n <acrname>
docker tag finpolicy-chatbot:v1 <acrname>.azurecr.io/finpolicy-chatbot:v1
docker push <acrname>.azurecr.io/finpolicy-chatbot:v1
```

Then create a Web App with Publish **Container**, image from your registry, port **8000**.
Add the `.env` values plus `WEBSITES_PORT=8000` as environment variables, and turn **Web sockets On**.
No startup command is needed: the Dockerfile starts Streamlit.

---

## Configuration (`config/config.yaml`)

| Setting | Value | Meaning |
|---|---|---|
| `chunk_size` / `chunk_overlap` | 1000 / 200 | Chunk length and overlap |
| `search_type` | `hybrid` | Vector + keyword search |
| `k` | 5 | Chunks sent to the chat model |
| `temperature` | `null` | Model default (needed for reasoning models) |

If you change the embedding model or the chunk settings, use a new `AZURE_SEARCH_INDEX_NAME` and process the PDF again.

---

## Troubleshooting

| Error | Fix |
|---|---|
| `Missing environment variable` | Add it to `.env` (local) or Web App environment variables (Azure) |
| `No module named 'azure.identity'` | `pip install azure-identity` (already in `requirements.txt`) |
| `DeploymentNotFound` | Use the deployment name from Foundry |
| `api-version not supported` | Use a newer `AZURE_OPENAI_API_VERSION` |
| `key must be a string` | An endpoint or key variable is empty |
| Vector dimensions mismatch | Index built with another embedding model: use a new index name |
| Web App "Application Error" | Option A: check startup command. Option B: set `WEBSITES_PORT=8000` |
| Blank page | Turn Web sockets On |

---

## Clean up

```bash
az group delete -n rg-finpolicy-bot --yes --no-wait
```
