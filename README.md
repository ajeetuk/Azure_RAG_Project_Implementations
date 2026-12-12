# Financial Policy RAG Chatbot on Azure

A GenAI chatbot that answers financial policy questions **only from your PDF**, and shows the page numbers it used.

It runs fully on Azure:

- **Azure OpenAI** – embeddings and answers
- **Azure AI Search** – vector index (hybrid search)
- **Azure Web App** – hosts the Streamlit app

![Deployment architecture](docs/azure_deployment_architecture.png)

---

## Table of contents

1. [How it works](#how-it-works)
2. [Tech stack](#tech-stack)
3. [Project structure](#project-structure)
4. [Prerequisites](#prerequisites)
5. [Part 1 – Create the Azure resources](#part-1--create-the-azure-resources)
6. [Part 2 – Try it in Colab](#part-2--try-it-in-colab-exploration-notebook)
7. [Part 3 – Run the app locally](#part-3--run-the-app-locally)
8. [Part 4 – Deploy with GitHub Actions (Option A)](#part-4--deploy-to-azure-web-app-with-github-actions-option-a)
9. [Part 5 – Deploy with Docker + ACR (Option B)](#part-5--deploy-with-docker--azure-container-registry-option-b)
10. [Configuration](#configuration-configconfigyaml)
11. [Troubleshooting](#troubleshooting)
12. [Clean up](#clean-up)

---

## How it works

![Notebook flow](docs/azure_rag_notebook_flow.png)

| Step | What happens | Code |
|---|---|---|
| 1. Load | Read the PDF page by page (PyMuPDF) | `src/document_loaders.py` |
| 2. Chunk | Split pages into 1000-character chunks with 200 overlap | `src/chunking.py` |
| 3. Embed | Turn each chunk into a vector with Azure OpenAI | `src/embeddings.py` |
| 4. Store | Save chunks + vectors in Azure AI Search (index created automatically) | `src/vectorstore.py` |
| 5. Retrieve | Find the top 5 chunks for the question (hybrid search) | `src/vectorstore.py` |
| 6. Answer | Azure OpenAI chat model answers **only** from those chunks | `src/llm_integration.py`, `prompts/` |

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

## Prerequisites

| Tool | Needed for | Install |
|---|---|---|
| Azure subscription | Everything | portal.azure.com |
| Python 3.12 or 3.13 | Part 3 (run locally) | python.org |
| Git | Parts 3–4 | git-scm.com |
| GitHub account | Part 4 | github.com |
| Docker Desktop | Part 5 | docker.com |
| Azure CLI | Part 5 | see [Part 5, step 1](#step-1--install-the-azure-cli-one-time) |

---

## Part 1 – Create the Azure resources

Put everything in **one resource group** (for example `rg-finpolicy-bot`), so cleanup is a single delete.

### 1. Azure OpenAI

1. Portal → **Create a resource** → **Azure OpenAI** → pricing tier **Standard S0**.
2. Open **Microsoft Foundry → Deployments → Deploy model** and deploy two models:
   - an **embedding** model, e.g. `text-embedding-3-small` or `text-embedding-ada-002`
   - a **chat** model (any chat model your Foundry catalog offers)
3. Copy from **Keys and Endpoint**: the **Endpoint** and **Key 1**.

> The code uses the **deployment name** you chose in Foundry, not the model name.

### 2. Azure AI Search

1. Portal → **Create a resource** → **Azure AI Search** → **Free** tier is enough.
2. Copy **Overview → Url** and **Settings → Keys → Primary admin key**.

You do **not** create the index yourself – the app creates it the first time you process a PDF.

---

## Part 2 – Try it in Colab (exploration notebook)

1. Open `exploration/notebook.ipynb` in Google Colab.
2. Add 2 **Colab Secrets** (🔑 icon in the left bar): `AZURE_OPENAI_API_KEY` and `AZURE_SEARCH_API_KEY`.
3. In the settings cell, fill in your endpoints and deployment names.
4. Upload the PDF from `data/sample_pdfs/` to `/content/` and **run all cells**.

---

## Part 3 – Run the app locally

```bash
git clone https://github.com/ajeetuk/Azure_RAG_Project_Implementations.git
cd Azure_RAG_Project_Implementations

python -m venv venv
venv\Scripts\activate              # Windows
# source venv/bin/activate         # macOS / Linux

pip install -r requirements.txt

copy .env.example .env             # Windows  (macOS / Linux: cp .env.example .env)
# now open .env and fill in your endpoints, keys and deployment names
```

Start the app:

```bash
python -m streamlit run app.py
```

Open **http://localhost:8501** → upload the sample PDF → **Ingest/Process Document** → ask a question.

> **Optional:** to test with the same settings Azure uses (port 8000), run
> `python -m streamlit run app.py --server.port 8000 --server.address 0.0.0.0 --server.headless true`
> and open http://localhost:8000.

---

## Part 4 – Deploy to Azure Web App with GitHub Actions (Option A)

1. **Create a Web App** (portal → Create a resource → Web App):

   | Field | Value |
   |---|---|
   | Resource group | `rg-finpolicy-bot` |
   | Publish | **Code** |
   | Runtime stack | **Python 3.12** or **3.13** |
   | Operating system | **Linux** |
   | Pricing plan | **Basic B1** (Free F1 is too slow for Streamlit) |

2. **Deployment tab:** enable **Continuous deployment** → connect your GitHub repo and the `main` branch.
   Azure adds a workflow file to `.github/workflows/`. Run `git pull` afterwards so you have it locally.
3. **Settings → Environment variables:** add every value from `.env.example`, plus:

   | Name | Value |
   |---|---|
   | `SCM_DO_BUILD_DURING_DEPLOYMENT` | `true` |

4. **Settings → Configuration:**
   - **Startup command:**
     ```bash
     python -m streamlit run app.py --server.port 8000 --server.address 0.0.0.0 --server.headless true
     ```
   - **Web sockets:** **On**
5. Push to `main` → wait for the GitHub Action to turn green → open `https://<app-name>.azurewebsites.net`.

---

## Part 5 – Deploy with Docker + Azure Container Registry (Option B)

Replace `<acrname>` everywhere with your registry name (lowercase letters and numbers only, globally unique – e.g. `finpolicyacr123`).

### Step 1 – Install the Azure CLI (one time)

On Windows, use **either**:

- PowerShell: `winget install -e --id Microsoft.AzureCLI`
- or the MSI installer from Microsoft's *Install Azure CLI on Windows* page

Close and reopen the terminal, then check:

```bash
az version
```

### Step 2 – Build and test the image locally

```bash
docker build -t finpolicy-chatbot:v1 .
docker run --rm -p 8000:8000 --env-file .env finpolicy-chatbot:v1
```

Open http://localhost:8000 and check the app works. Press **Ctrl+C** to stop.

### Step 3 – Sign in to Azure

```bash
az login --use-device-code  # use this instead if no browser opens (Colab, servers)

or

az login                      # opens the browser to sign in

az account show               # check you are on the right subscription
```

### Step 4 – Create the registry and push the image

```bash
# 1. Create the Azure Container Registry
az acr create -n <acrname> -g rg-finpolicy-bot --sku Basic --admin-enabled true

# 2. Log Docker in to the registry
az acr login -n <acrname>

# 3. Tag the local image with the registry address
docker tag finpolicy-chatbot:v1 <acrname>.azurecr.io/finpolicy-chatbot:v1

# 4. Push the image to Azure
docker push <acrname>.azurecr.io/finpolicy-chatbot:v1
```

Check it arrived: portal → your registry → **Services → Repositories** → `finpolicy-chatbot` → tag `v1`.

### Step 5 – Create the Web App from the image

1. Portal → **Create a resource** → **Web App**:

   | Field | Value |
   |---|---|
   | Resource group | `rg-finpolicy-bot` |
   | Publish | **Container** |
   | Operating system | **Linux** |
   | Pricing plan | **Basic B1** |

2. **Container tab:** Image source **Azure Container Registry** → registry `<acrname>` → image `finpolicy-chatbot` → tag `v1` → port **8000**.
3. After creation → **Settings → Environment variables:** add every value from your `.env`, plus:

   | Name | Value |
   |---|---|
   | `WEBSITES_PORT` | `8000` |

4. **Settings → Configuration:** **Web sockets → On**.
5. Open `https://<app-name>.azurewebsites.net`.

No startup command is needed – the `Dockerfile` starts Streamlit.

> **Updating the app:** build a new tag (`v2`), `docker tag` + `docker push` it, then select the new tag in the Web App's **Deployment Center**.

---

## Configuration (`config/config.yaml`)

| Setting | Value | Meaning |
|---|---|---|
| `chunk_size` / `chunk_overlap` | 1000 / 200 | Chunk length and overlap (characters) |
| `search_type` | `hybrid` | Vector + keyword search |
| `k` | 5 | Number of chunks sent to the chat model |
| `temperature` | `null` | Model default (needed for reasoning models) |

> If you change the **embedding model** or the **chunk settings**, set a new `AZURE_SEARCH_INDEX_NAME` and process the PDF again.

---

## Troubleshooting

| Error | Fix |
|---|---|
| `Missing environment variable` | Add it to `.env` (local) or the Web App's environment variables (Azure) |
| `No module named 'azure.identity'` | `pip install azure-identity` (already in `requirements.txt`) |
| `DeploymentNotFound` | Use the **deployment name** from Foundry, not the model name |
| `api-version not supported` | Use a newer `AZURE_OPENAI_API_VERSION` |
| `key must be a string` | An endpoint or key variable is empty |
| Vector dimensions mismatch | Index was built with another embedding model – use a new index name |
| `az` is not recognized | Install the Azure CLI (Part 5, step 1) and reopen the terminal |
| `docker push` unauthorized | Run `az acr login -n <acrname>` again |
| Web App "Application Error" | Option A: check the startup command. Option B: set `WEBSITES_PORT=8000` |
| Blank page | Turn **Web sockets On** |

---

## Clean up

Delete everything (Azure OpenAI, AI Search, Web App, registry) in one command:

```bash
az group delete -n rg-finpolicy-bot --yes --no-wait
```

Or in the portal: **Resource groups** → `rg-finpolicy-bot` → **Delete resource group**.