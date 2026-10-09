# PH Tax Compliance Orchestrator

A full-stack, multi-agent reference project that helps Philippine
businesses, freelancers, and professionals navigate BIR tax compliance —
VAT, Percentage Tax, Income Tax, Withholding Tax, penalty estimation, and
the filing deadline calendar — built with **Microsoft Agent Framework**
(Python), a **FastAPI** backend, a dependency-free **HTML/JS** frontend,
and **Terraform** infrastructure-as-code for **Azure**, **AWS**, and
**DigitalOcean**, plus a **Docker Compose** stack for running everything
locally.

> ⚠️ **Compliance disclaimer:** This project is an educational /
> workflow-automation reference implementation. It is **not** a
> substitute for advice from a Philippine CPA, tax lawyer, or the
> Bureau of Internal Revenue (BIR). Tax rates, thresholds, and deadlines
> change with new Revenue Regulations and Revenue Memorandum Circulars —
> always confirm against the latest official BIR issuance before filing
> or paying. See `backend/app/core/tax_rules.py` for exactly which rules
> are encoded and their legal references.

---

## Table of contents

1. [What this project is](#what-this-project-is)
2. [Architecture at a glance](#architecture-at-a-glance)
3. [Repository layout](#repository-layout)
4. [Quick start — run it locally](#quick-start--run-it-locally)
5. [Configuration reference](#configuration-reference)
6. [Using the app](#using-the-app)
7. [Testing](#testing)
8. [Deploying to the cloud](#deploying-to-the-cloud)
9. [Terraform (infrastructure as code)](#terraform-infrastructure-as-code)
10. [Extending the project](#extending-the-project)
11. [Troubleshooting](#troubleshooting)
12. [License](#license)

---

## What this project is

A top-level **orchestrator agent** (Microsoft Agent Framework `ChatAgent`)
receives a user's question and routes it — via the "agent-as-tool"
pattern — to one of four **domain specialist agents**:

- **VAT & Percentage Tax** specialist
- **Income Tax** specialist (individual graduated/8% + corporate RCIT/MCIT)
- **Withholding Tax** specialist (Expanded & Final withholding tax)
- **Penalties & Deadlines** specialist (late-filing penalty estimator + BIR compliance calendar)

Every specialist is bound only to the **deterministic Python tools** it
needs — plain, type-annotated, unit-tested functions that do the actual
tax arithmetic. **The language model never computes a number itself**;
it decides which tool to call, with which arguments, and how to explain
the result. This is the core design principle of the project and the
reason it's safe to demo as a "compliance orchestrator" rather than just
a tax chatbot: the math is independently verifiable and testable outside
of any LLM call.

Read [`docs/architecture.md`](docs/architecture.md) for the full diagram
and design rationale.

## Architecture at a glance

```
Frontend (SPA)  ──REST──▶  FastAPI backend  ──▶  Orchestrator agent
                                  │                     │
                                  │            delegates to 4 specialist
                                  │            agents (agent-as-tool)
                                  │                     │
                                  └────────▶  Deterministic tax tools
                                              (pure Python, unit-tested)
```

The chat client is provider-agnostic: the exact same agent code runs
against **Azure OpenAI**, **OpenAI**, or **any local OpenAI-compatible
endpoint** (Ollama, LM Studio, vLLM) — selected purely by environment
variable. That's what makes this one codebase deployable locally, to
Azure, to AWS, or to DigitalOcean without a fork.

## Repository layout

```
ph-tax-compliance-orchestrator/
├── backend/                        # Python backend (FastAPI + Microsoft Agent Framework)
│   ├── app/
│   │   ├── agents/                 # chat_client.py, specialists.py, orchestrator.py, session_manager.py
│   │   ├── api/                    # FastAPI routes + pydantic schemas
│   │   ├── core/                   # config.py (settings), tax_rules.py (BIR reference data)
│   │   ├── tools/                  # tax_tools.py — deterministic compliance calculations
│   │   └── main.py                 # FastAPI app entrypoint
│   ├── tests/test_tax_tools.py     # unit tests for the tax math (no LLM required)
│   ├── requirements.txt / requirements-dev.txt
│   └── .env.example
├── frontend/
│   └── public/                     # dependency-free SPA: index.html, styles.css, app.js
├── deploy/                         # standby deployment descriptors per platform
│   ├── docker/                     # Dockerfiles + docker-compose.yml (LOCAL)
│   ├── azure/                      # azd config, Bicep alt., GitHub Actions workflow
│   ├── aws/                        # ECS task definition, buildspec, GitHub Actions workflow
│   └── digitalocean/               # App Platform app.yaml, GitHub Actions workflow
├── infra/terraform/                # Infrastructure as Code
│   ├── modules/{azure,aws,digitalocean}/
│   └── envs/{azure,aws,digitalocean}/
├── docs/architecture.md
├── scripts/                        # run_local.sh, run_tests.sh, serve_frontend.sh
└── README.md                       # you are here
```

## Quick start — run it locally

You have three ways to run the stack locally, from least to most setup.

### Option A — Docker Compose (recommended, closest to production)

```bash
cd ph-tax-compliance-orchestrator
cp backend/.env.example backend/.env    # edit if you want a real model provider
docker compose -f deploy/docker/docker-compose.yml up --build
```

- Backend: http://localhost:8000 (docs at http://localhost:8000/docs)
- Frontend: http://localhost:8080

By default `MODEL_PROVIDER=local` and the backend expects an
OpenAI-compatible server at `http://host.docker.internal:11434/v1` —
i.e. [Ollama](https://ollama.com) running on your **host** machine:

```bash
ollama pull llama3.1
ollama serve   # usually already running as a background service
```

No GPU/Ollama available? Switch `MODEL_PROVIDER` to `openai` in
`backend/.env` and set `OPENAI_API_KEY` — the app talks to the real
OpenAI API instead, no code changes needed.

### Option B — plain scripts (no Docker)

```bash
./scripts/run_local.sh      # backend on :8000 (creates a venv, installs deps)
./scripts/serve_frontend.sh # frontend on :8080 (separate terminal)
```

### Option C — manual

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # edit as needed
uvicorn app.main:app --reload --port 8000
```

```bash
cd frontend/public
python3 -m http.server 8080
```

Open http://localhost:8080, and in the sidebar confirm the **API base
URL** points at `http://localhost:8000/api` (it does by default).

## Configuration reference

All configuration is environment variables, read by
`backend/app/core/config.py` (see `backend/.env.example` for the full,
commented list). The most important ones:

| Variable | Purpose | Values |
|---|---|---|
| `MODEL_PROVIDER` | Which chat client to build | `local` \| `openai` \| `azure_openai` |
| `OPENAI_API_KEY` | API key for `openai`, or omit for `local` | string |
| `OPENAI_BASE_URL` | Endpoint for `local`/`openai`-compatible servers | e.g. `http://localhost:11434/v1` |
| `OPENAI_MODEL` | Model name/id to request | e.g. `llama3.1`, `gpt-4o-mini` |
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI resource endpoint | `https://<resource>.openai.azure.com/` |
| `AZURE_OPENAI_DEPLOYMENT` | Azure OpenAI model deployment name | e.g. `gpt-4o-mini` |
| `AZURE_OPENAI_API_KEY` | Optional; omit to use Managed Identity (`DefaultAzureCredential`) instead | string |
| `API_AUTH_KEY` | Optional shared secret; when set, `/api/chat` requires header `X-API-Key` | string |
| `CORS_ORIGINS` | Allowed frontend origins | JSON list, e.g. `["*"]` |
| `ENVIRONMENT` | Informational label surfaced at `GET /` | `local` \| `azure` \| `aws` \| `digitalocean` |

## Using the app

### Chat

Ask natural-language questions, e.g.:

- *"I'm VAT-registered with ₱850,000 gross sales this quarter and
  ₱45,000 input VAT. What do I owe and which form do I file?"*
- *"I paid a supplier ₱120,000 for services rendered. How much EWT
  should I withhold?"*
- *"My net taxable income this year is ₱650,000 as a self-employed
  professional. What's my income tax due?"*
- *"I filed and paid my 2550Q 20 days late with ₱30,000 basic tax due.
  What's the penalty?"*
- *"What BIR deadlines are coming up in the next 45 days?"*

A single question can span multiple domains (e.g. VAT + withholding +
penalty in one message) — the orchestrator calls each relevant
specialist and synthesizes one answer.

### Calculators

The "Tax Calculators" tab exposes every deterministic tool as an instant
form (no LLM round-trip) — useful for quick, guaranteed-reproducible
numbers, or simply to see exactly what the agents are calling under the
hood.

### Compliance calendar

The "Compliance Calendar" tab lists upcoming BIR deadlines within a
configurable horizon, generated from `backend/app/core/tax_rules.py`'s
`BIR_FORMS` table.

### REST API

Full interactive API docs (Swagger UI) are always available at
`GET /docs` on the backend. Key endpoints:

| Method & path | Description |
|---|---|
| `POST /api/chat` | `{session_id, message}` → orchestrator reply |
| `DELETE /api/chat/{session_id}` | Drop a conversation thread |
| `POST /api/tools/vat` | Deterministic VAT computation |
| `POST /api/tools/percentage-tax` | Deterministic 3% Percentage Tax |
| `POST /api/tools/individual-income-tax` | Graduated income tax (TRAIN law) |
| `POST /api/tools/eight-percent-tax` | Optional 8% flat tax |
| `POST /api/tools/corporate-income-tax` | RCIT vs MCIT (CREATE law) |
| `POST /api/tools/expanded-withholding-tax` | EWT by category |
| `POST /api/tools/final-withholding-tax` | FWT by category |
| `POST /api/tools/late-filing-penalty` | Surcharge + interest + compromise estimate |
| `GET /api/tools/deadlines?horizon_days=60` | Upcoming BIR filing deadlines |
| `GET /api/tools/forms/{form_code}` | Look up a BIR form's deadline rule |
| `GET /api/health` | Health check + active session count |

## Testing

The compliance math is the part that matters most, so it's the part
that's tested — independent of any LLM, network access, or API key:

```bash
./scripts/run_tests.sh
# or manually:
cd backend && pip install -r requirements-dev.txt && pytest -v
```

`backend/tests/test_tax_tools.py` covers VAT (inclusive/exclusive),
percentage tax, every individual income tax bracket boundary, the
optional 8% tax, corporate RCIT vs. MCIT selection, EWT/FWT lookups
(including the unknown-category error path), penalty computation
(ordinary vs. willful neglect), and the compliance calendar generator.

## Deploying to the cloud

This project ships **standby deployment files** for three targets under
`deploy/`. "Standby" means: the Dockerfiles, task/app specs, and CI
workflows are complete and ready, but nothing is deployed until you
choose a target and run the corresponding steps — you are not locked
into one cloud.

| Target | Compute | Where | Guide |
|---|---|---|---|
| Local | Docker Compose | your machine | [`deploy/docker/`](deploy/docker/) |
| Azure | Container Apps + Azure OpenAI (managed identity) | `deploy/azure/` | [`deploy/azure/README.md`](deploy/azure/README.md) |
| AWS | ECS Fargate + ALB | `deploy/aws/` | [`deploy/aws/README.md`](deploy/aws/README.md) |
| DigitalOcean | App Platform (PaaS) | `deploy/digitalocean/` | [`deploy/digitalocean/README.md`](deploy/digitalocean/README.md) |

General flow for any cloud target:

1. Provision infrastructure with Terraform (`infra/terraform/envs/<cloud>`) —
   see the next section.
2. Use the outputs (registry URL, backend hostname, etc.) with the
   platform-specific steps in `deploy/<cloud>/README.md` to build, push,
   and point the compute resource at your image.
3. Point the frontend's API base URL at the new backend hostname (edit
   the sidebar field in the running app, or hardcode a default in
   `frontend/public/app.js`).

Each cloud README also includes a ready-to-copy GitHub Actions workflow
for continuous deployment once you're past the manual/learning stage.

## Terraform (infrastructure as code)

Since this project doubles as Terraform learning material, the modules
are deliberately explicit and commented rather than deeply abstracted.
Full details, the suggested reading order, and cost/teardown notes are
in [`infra/terraform/README.md`](infra/terraform/README.md). Short version:

```bash
cd infra/terraform/envs/azure          # or aws / digitalocean
cp terraform.tfvars.example terraform.tfvars   # edit values
terraform init
terraform plan  -var-file=terraform.tfvars
terraform apply -var-file=terraform.tfvars
```

Run `terraform destroy -var-file=terraform.tfvars` when you're done to
avoid ongoing cloud charges.

| Module | Provisions |
|---|---|
| `modules/azure` | Resource Group, Log Analytics, ACR, Container Apps Environment + Container App (managed identity), optional Azure OpenAI account + deployment with a role assignment (no API key needed), Static Web App |
| `modules/aws` | VPC + 2 public subnets, security groups, ALB + target group, ECS cluster + Fargate task/service, ECR repo, Secrets Manager secret, CloudWatch logs, IAM roles |
| `modules/digitalocean` | App Platform app spec: backend "service" component (build from Dockerfile) + frontend "static site" component |

All three `.tf` trees were syntax-validated during development with
`terraform-config-inspect` (a full `terraform validate`/`plan` also
requires cloud provider credentials, which is expected — that's the
point of `terraform plan`).

## Extending the project

- **Add a new tax rule/tool**: add a function to
  `backend/app/tools/tax_tools.py` (pure Python, type-annotated,
  docstring explains the args — this docstring is what the LLM sees),
  add a unit test in `backend/tests/test_tax_tools.py`, bind it to the
  right specialist in `backend/app/agents/specialists.py`, and (optionally)
  add a REST endpoint in `backend/app/api/routes.py` + a calculator card
  in `frontend/public/app.js`.
- **Add a new specialist domain** (e.g. Estate Tax, Documentary Stamp
  Tax): follow the same pattern as `build_penalty_deadline_agent` in
  `specialists.py`, then register it as a tool on the orchestrator in
  `orchestrator.py`.
- **Swap in a real database**: `DATABASE_URL` is already read into
  `Settings` as a placeholder; sessions currently live in-memory
  (`session_manager.py`) — swap that module's dict for Redis/Postgres
  for a multi-instance production deployment.
- **Swap the frontend for a framework**: `frontend/public` is
  intentionally dependency-free (no build step) so the zip "just runs."
  If you want React/Vite/etc., the REST API contract in
  `backend/app/api/schemas.py` is all you need to target.

## Troubleshooting

- **"Agent execution failed" / 502 from `/api/chat`** — check the
  backend logs; almost always a model provider misconfiguration
  (`MODEL_PROVIDER` mismatched with the env vars you set, wrong
  `OPENAI_BASE_URL`, or Ollama not running).
- **Frontend shows "backend unreachable"** — confirm the backend is
  running and the sidebar's "API base URL" matches it; also check CORS
  (`CORS_ORIGINS` in `backend/.env`).
- **`agent-framework` import errors** — Microsoft Agent Framework is
  under active development; pin the exact working version you've tested
  against in `backend/requirements.txt` and consult
  https://github.com/microsoft/agent-framework for the current Python
  API surface if a class/method name has moved.
- **Azure OpenAI 401s with no API key set** — `chat_client.py` falls
  back to `DefaultAzureCredential`, which requires either `az login`
  locally or a managed identity in the cloud with the
  `Cognitive Services OpenAI User` role (the Terraform Azure module
  grants this automatically to the Container App).

## License

Provided as-is for educational and demonstration purposes. See the
compliance disclaimer at the top of this document — verify all tax
figures against official BIR issuances before relying on them.
