# Lead generation platform with AI agents
[![Tests](https://github.com/albarodriguez7/AgentesIA_Marketing/actions/workflows/tests.yml/badge.svg)](https://github.com/albarodriguez7/AgentesIA_Marketing/actions/workflows/tests.yml)

![Lead generation platform with AI agents](docs/cabecera-plataforma-en.png)

## Demo

Sped-up videos: the real analysis takes about 20 seconds. Website addresses are blurred.

**A website with many issues** (3/11 checks passed):

![Demo with a website with issues](docs/demo-web-con-fallos.gif)

**An almost perfect website** (10/11 checks passed):

![Demo with an almost perfect website](docs/demo-web-casi-perfecta.gif)

🇪🇸 [Español](README.md) · 🇬🇧 **English**

AI agents for a marketing agency that works with local businesses in Madrid, built with LangGraph and evaluated with LangSmith:

| Module | What it does | Status |
|---|---|---|
| **1 · Lead qualification** | Researches a company's website, extracts verifiable data and decides whether it is a good potential client | ✅ Done · 99 % accuracy on 35 real leads |
| **2 · Website audit** | Reviews a business's website and writes a report for its owner: what already works and what to fix first to get more clients | ✅ Working |
| **Legal RAG** (inside the audit) | When a website is missing its legal notice, it retrieves the relevant articles of Spanish law (LSSI and GDPR) from a vector database and the report **cites** them | ✅ Evaluated: retriever and writer |
| **In the cloud (Azure)** | The same RAG running on **Azure OpenAI** + **Azure AI Search**, switching between local and cloud with a flag | ✅ Same score as local |

**Contents:** [Lead qualification](#1--lead-qualification) · [Website audit](#2--website-audit) · [Legal RAG](#legal-rag-citing-the-law-instead-of-relying-on-memory) · [Azure](#from-laptop-to-cloud-azure) · [Quality](#quality) · [Tech stack](#tech-stack) · [Installation and usage](#installation-and-usage)

*The agents work in Spanish (prompts, outputs and data), since the target clients are Spanish businesses. Examples are translated below.*

---

## 1 · Lead qualification

### The problem

A marketing agency receives leads every day: someone downloads a guide, requests an audit or subscribes to the newsletter. Qualifying them by hand means visiting each company's website, finding out what it does, where it is and how many locations it has, and deciding whether it is worth contacting. It is repetitive work that can take several minutes per lead.

This agent does it automatically, in a few seconds and for less than one cent per lead.

### Example

**Input:**
```
Web: https://clinicaceodent.es/. Ha descargado nuestra guía de SEO local.
```
*(The lead downloaded our local SEO guide.)*

**What the agent does:** it visits the home page, decides on its own which other pages are likely to contain the missing information (contact, about the clinic), and summarises what it found by copying the evidence literally from the website:

```
SECTOR: Clínica dental, odontología integral, ortodoncia, implantes...
CIUDADES CON SEDES: Madrid
NÚMERO DE SEDES SEGÚN LA WEB: no aparece
DIRECCIONES ENCONTRADAS: Av. de San Luis, 54 (Esq. Luis Buitrago) 28033 Madrid
DATOS NO CONFIRMADOS: número exacto de sedes
```
*(Sector: dental clinic · Cities with locations: Madrid · Number of locations stated on the website: not found · Addresses found: one in Madrid · Unconfirmed: exact number of locations.)*

**Result:**
```
Datos: sector='salud' numero_sedes=1 en_madrid=True intencion='media'
Puntuación: 7 → nutrir
```
*(Health sector, 1 location, in Madrid, medium intent → score 7 → nurture.)*

### How it works

```mermaid
flowchart TD
    START([Start]) --> investigar
    investigar -->|requests a page| herramientas
    herramientas --> investigar
    investigar -->|summary with evidence| extraer
    extraer --> puntuar
    puntuar --> END([End])
```

| Node | What it does | Uses AI? |
|---|---|---|
| `investigar` (research) | Decides which page to read next, or writes the final summary with evidence | Yes |
| `herramientas` (tools) | Downloads the page and returns its text and links | No |
| `extraer` (extract) | Turns the summary into structured data (Pydantic) | Yes |
| `puntuar` (score) | Applies the business rules and decides the action | No |

### Design decisions

**AI extracts, code decides.** AI is only used for what it does better than code: understanding messy text. Scoring and the final decision are Python rules: always consistent, explainable point by point, free and testable. Changing a business criterion means changing a number, not touching the agent.

**Evidence instead of conclusions.** Instead of asking the AI "how many locations does it have?", it is asked to copy the addresses or the sentence on the website that states it. If it finds nothing, it must say "not found" instead of guessing.

**Ask only for what the decision needs.** An early rule that counted addresses failed on a gym chain with dozens of clubs (it said "1 location"). Since the decision only needs the range of locations, the definition of evidence was widened: a sentence from the company itself is worth more than counting addresses.

**Important limits live in the code.** The maximum number of pages per lead does not depend on the AI "obeying": when the limit is reached, the code removes its ability to call tools (`tool_choice="none"`).

**One job per node.** `extraer` only reads the final summary, not the full pages, which greatly reduces the number of tokens.

### Business rules (ideal customer profile)

| Criterion | Points |
|---|---|
| **Requirement:** a location in Madrid | Otherwise → 0 points and discard |
| Sector: health, beauty, hospitality or education | +3 |
| Location in Madrid | +2 |
| Between 2 and 10 locations | +2 |
| High / medium / low intent | +3 / +2 / +0 |

**8 or more → contact · 5 to 7 → nurture · below 5 → discard**

The 10-location cap exists because a very large chain usually has its own marketing department and is not the ideal client for a local agency.

### Evaluation

LangSmith dataset with **35 real leads** from Spanish companies. The correct answer for each one was checked by reading the company's website, and each lead stores the **literal quote and URL** that justify it. Five evaluators check each field separately.

The dataset covers every case, not just the easy ones: the 5 sectors, companies inside and outside Madrid, from one location to more than 10, the three intent levels, balanced actions (13 contact · 10 nurture · 12 discard), boundary cases (4/5 and 7/8 points) and **deliberate traps**, such as a Barcelona gym called "DiR Av. Madrid".

| Version | Correct action |
|---|---|
| Before the improvements (`grafo-v3`) | 90 % |
| Final version (`grafo-v5`), 3 runs | 34, 35 and 35 out of 35 → **99 %** |

Each lead takes 5 to 20 seconds and costs about **$0.003** ($0.11 to evaluate all 35 leads with GPT-4.1 mini).

**From 90 % to 99 %.** I went through the failures one by one in the LangSmith traces and separated agent errors from labelling errors:

| Observed failure | Cause | Fix |
|---|---|---|
| Missed addresses on long pages | The tool cut the text at 4,000 characters | Read the beginning and the end of the page, where the footer with the address usually is |
| Placed in Madrid a business whose website names no city | The model was guessing the city | If the website does not name it, write "not found" |
| Counted 1 location for a chain of 21 restaurants | It only counted full addresses | Also count the venues the website lists by name |
| Gyms classified as health | The `sector` field had no criteria | Define what belongs in each sector |
| Unreadable accents ("Ã¡") | Websites that do not declare their encoding | Detect the encoding |

The evaluation also helped **clean the dataset**: I corrected some labels and removed two leads whose number of locations was ambiguous even for a person.

---

## 2 · Website audit

### The problem

Many local businesses have a website that brings them no clients, and they don't know why. A manual audit takes time: checking whether it is easy to get in touch, whether the website looks trustworthy and whether it is clear what they offer, and then explaining it to the owner without jargon.

This agent reviews the website and writes a **short report for the business owner**: what already works and the **3 most important improvements**, in order.

### Example (a home physiotherapy website)

```
CONVERSIÓN (¿le es fácil contactar?):
- Teléfono clicable: SÍ · Enlace a WhatsApp: NO · Email clicable: SÍ · Formulario: NO

CONFIANZA (¿se fía?):
- Conexión segura (HTTPS): SÍ · Aviso legal y política de privacidad: NO · Opiniones: NO

PRIMERA IMPRESIÓN (¿lo entiende?):
- ¿Qué ofrece? PARCIALMENTE (la web dice: "Desde 2017 como fisioterapeuta a domicilio...")
- ¿Para quién es? NO · ¿Dónde está? NO · ¿Por qué elegirlo? PARCIALMENTE
```
*(Conversion: clickable phone YES, WhatsApp NO, clickable email YES, contact form NO · Trust: HTTPS YES, legal notice and privacy policy NO, reviews NO · First impression: what they offer PARTLY, who it is for NO, where they are NO, why choose them PARTLY.)*

**Report (excerpt, translated):**
> **What I would improve first:**
> 1. Clearly explain what services you offer…
> 2. Say where you are…
> 3. Make clear who your service is for…
>
> **Legal notice:** We have not found a legal notice or a privacy policy on the website. The law requires you to state who you are, where you are and how to contact you in a clear and accessible way **(LSSI, art. 10)**. Also, when you collect personal data, you must explain how you process it and how long you keep it **(GDPR, art. 13)**. The law sets fines depending on how serious the infringement is **(LSSI, art. 39)**.

### How it works

Three **specialists in parallel**, a legal search and a writer:

```mermaid
flowchart LR
    START([Start]) --> descargar
    descargar -->|download failed| END([End])
    descargar --> conversion[especialista_conversion]
    descargar --> confianza[especialista_confianza]
    descargar --> impresion[especialista_primera_impresion]
    conversion --> buscar_ley
    confianza --> buscar_ley
    impresion --> buscar_ley
    buscar_ley --> redactar
    redactar --> END
```

| Node | What it does | Uses AI? |
|---|---|---|
| `descargar` (download) | Downloads the HTML (respecting the website's real encoding) | No |
| `especialista_conversion` | Clickable phone and email, WhatsApp, contact form | No |
| `especialista_confianza` (trust) | HTTPS, links to legal pages and to reviews | No |
| `especialista_primera_impresion` (first impression) | Is it clear what they offer, for whom, where and why choose them? Each answer comes with a **literal quote** from the website | Yes |
| `buscar_ley` (search the law) | If the legal pages are missing, retrieves the articles from the vector database (see [Legal RAG](#legal-rag-citing-the-law-instead-of-relying-on-memory)) | Embeddings |
| `redactar` (write) | Writes the report for the owner | Yes |

### Design decisions

**Code for what can be checked, AI for what needs understanding.** Whether a phone number is clickable can be seen in the HTML: code does it, for free and with tests. Whether it is clear what the business offers requires reading: AI does it, always with **evidence copied from the website**. An evaluator checks in code that every piece of evidence really exists on the page.

**Parallel specialists** (LangGraph *fan-out / fan-in*): the three work at the same time on the same page, and the writer waits for all of them.

**The order of improvements is decided by code, not by the AI.** A priority table in Python (secure connection first, then making clear what you offer, where you are, the phone…) sorts the improvements. The writer only explains them. This keeps the report stable and testable.

**A cautious report.** The agent only sees the home page, so the report says "we have not found" instead of "you don't have", and mentions nothing that does not come from the audit.

### Evaluation of the first-impression specialist

LangSmith dataset of **35 real websites**, with two evaluators:
- `pruebas_en_la_web` (code): does each piece of evidence really appear on the page? → **1.00**
- `pruebas_pertinentes` (**LLM as a judge**): does the evidence prove what it claims? → **0.97**

The judge was tested first with known cases, and improved by giving it the page text so it could see the context of each piece of evidence.

---

## Legal RAG: citing the law instead of relying on memory

### The problem

At first, when a website had no legal notice, the report said from memory *"the law requires one and you could be fined"*. That cannot be checked, and an AI talking about the law from memory can invent articles or fines.

### The solution: RAG (Retrieval-Augmented Generation)

1. **Indexing (once):** the official articles (LSSI arts. 10, 22 and 39 and GDPR art. 13, copied from the official journals BOE and DOUE) are split into chunks, turned into **embeddings** (`text-embedding-3-small`) and stored in **Chroma**, each chunk with its metadata (law, article, topic, official URL).
2. **Retrieval:** if the website is missing its legal pages, the `buscar_ley` node runs 3 queries **written in legal language** with a **topic filter** (legal notice, privacy, penalties), and retrieves 2 chunks per query.
3. **Generation:** the writer receives those chunks with their label (`[LSSI, artículo 10]`) and is not allowed to cite anything else. That is why the report says "fines depending on how serious it is" instead of inventing a figure: the article that sets each fine is not in the database.

If the website **does** have legal pages, `buscar_ley` searches nothing and costs nothing.

### RAG evaluation

The two halves are evaluated **separately**, so that if the report fails I know which part is to blame.

**The retriever:** 14 questions phrased as a client would ask them ("do I have to show my tax ID on the website?", "can I add the Facebook pixel?"), with the correct article labelled by hand. Metric: **hit@k** (is the correct article among the first `k` results?). The LangSmith experiments were used to **decide with data** two parameters that had been chosen by eye:

| Chunk size | Chunks | hit@1 | hit@3 |
|---|---|---|---|
| 1000 characters (chosen by eye) | 16 | 0.79 | 0.93 |
| **500 characters** | 36 | **0.86** | **1.00** |

- With smaller chunks, each chunk covers fewer topics and its embedding represents each idea better. No question got worse.
- So the writer still gets enough text, **2 chunks per query** are retrieved instead of 1.
- Chroma was switched to **cosine** distance: same ranking, but the score now goes from 0 to 1 and can be read.
- **Lesson learned:** scores of correct results (0.29–0.60) and wrong ones (0.31–0.48) overlap. The score measures **similarity**, not **correctness**, so a fixed threshold is not enough to tell them apart.

**The writer (generation):** the full agent on 35 real websites, with three evaluators:

| Evaluator | How | Result |
|---|---|---|
| `sin_citas_inventadas` (no invented citations) | **Code**: extracts the citations with a regular expression and checks they are all among the sources received | **1.00** (34 websites) |
| `cita_cuando_hay_fuentes` (cites when it has sources) | **Code**: if it received the law, does it cite it? | **1.00** |
| `fiel_a_la_ley` (faithful to the law) | **LLM as a judge**: is what the report says supported by the articles? | **1.00** |

- **The judge was tested before being trusted**, with 4 known cases: one correct report and three traps (an invented obligation, an invented deadline and an exaggerated fine). The first version was **too strict**: it failed the correct report for using different words from the law (3/4). It was fixed by explaining the general rule (*"the same information in other words is supported"*) with an example different from the test cases, to avoid overfitting → **4/4**.
- The judge was added **to the existing experiment**, without running the agent again on the 35 websites.
- **Limitation:** only 2 of the 35 websites lack legal pages, so the part that cites the law has few real cases. It is a good sign, not solid proof.

---

## From laptop to cloud (Azure)

### The problem

The RAG ran locally: models were called directly on the OpenAI API and the legal database was a Chroma folder on the laptop. In a company (banking, insurance, consulting) everything usually lives in **their own cloud**, with data kept in Europe and a single place for permissions and billing.

### The solution

| Piece | Local | Azure |
|---|---|---|
| Models (GPT-4.1 mini and `text-embedding-3-small`) | OpenAI API | **Azure OpenAI** (Microsoft Foundry), Sweden Central region |
| Vector database | Chroma (local folder) | **Azure AI Search** (free tier): `textos-legales` index with 36 chunks |
| The agent | LangGraph | **The same**, unchanged |

- **Two flags in `.env`** pick each piece without touching the code: `PROVEEDOR_IA=openai|azure` (model provider) and `BIBLIOTECA=chroma|azure` (vector store).
- **A small factory** (`compartido/modelos.py`) creates the models according to the flag. Azure OpenAI exposes an OpenAI-compatible endpoint (`/openai/v1/`), so only `base_url` and `api_key` change.
- **The index is defined by hand** with `azure-search-documents`: filterable fields (law, article, topic), a 1536-dimension vector field and HNSW search with cosine, the same as in Chroma.
- **An adapter** (`buscar_en_azure`) returns results in the same shape as Chroma (`[(Document, score)]`), so the `buscar_ley` node, the writer and the evaluation stay the same.

### Evaluation: does anything get worse in the cloud?

The same 14-question test, in LangSmith, against both stores:

| Vector store | hit@1 | hit@3 | Latency per search (p50) |
|---|---|---|---|
| Chroma (local) | 0.86 | 1.00 | 0.43 s |
| Azure AI Search | 0.86 | 1.00 | 0.93 s |

**Same score, question by question** (none better, none worse). The only cost is **+0.5 s** per search for the round trip to the cloud.

**An example of why RAG uses embeddings:** in Azure's keyword search, "NIF" (Spanish tax ID) returns **0 results**, because the law says "número de identificación fiscal". Vector search finds LSSI article 10 first.

---

## Quality

**137 tests** with `pytest`, running in under a second and at no cost:
- **Lead business rules**, including edge cases, and **dataset consistency** (they recompute each lead's action with the rules).
- **Audit checks** with hand-written HTML (WhatsApp, legal pages, reviews…), validation of the first-impression evidence and the **priority order** of improvements.
- **Writer citations:** regex extraction and detection of invented citations.

Rules and checks were developed with **TDD**: first a failing test, then the code.

**LangSmith evaluation:** 3 datasets (leads, websites and legal questions) with versioned experiments compared against each other: lead qualification, first impression, legal retriever and writer. LLM judges are tested with known cases before their scores are trusted.

---

## Tech stack

Python 3.13 · LangChain · LangGraph · OpenAI (GPT-4.1 mini and `text-embedding-3-small`) · **Azure OpenAI** · **Azure AI Search** · Chroma (vector database) · Pydantic · LangSmith (tracing and evaluation) · pytest · Requests · BeautifulSoup · Poetry

---

## Project structure

```
├── leads/                      ← module 1: lead qualification
│   ├── agente_grafo.py         ← the agent (LangGraph graph)
│   ├── evaluar_lead.py         ← data form and business rules
│   └── evaluaciones/           ← dataset and LangSmith evaluation
├── auditoria/                  ← module 2: website audit
│   ├── agente_auditoria.py     ← the agent (parallel specialists, buscar_ley, writer)
│   ├── comprobaciones.py       ← conversion and trust checks (code)
│   ├── primera_impresion.py    ← AI specialist and evidence validation
│   ├── informe.py              ← improvement priority and writer
│   └── evaluaciones/           ← 35-website dataset, evaluation and judge
├── rag/                        ← legal RAG
│   ├── documentos/             ← official LSSI and GDPR articles
│   ├── cargar_documentos.py    ← loading with metadata and chunking
│   ├── base_vectorial.py       ← Chroma database (indexing)
│   ├── buscar_legal.py         ← searches Chroma or Azure depending on BIBLIOTECA
│   ├── biblioteca_azure.py     ← Azure AI Search index: create, fill and search
│   ├── experimento_bibliotecas.py ← Chroma vs Azure test in LangSmith
│   ├── fuentes_legales.py      ← legal-language queries (used by the agent)
│   ├── evaluar_buscador.py     ← retriever test (hit@k)
│   ├── experimento_trozos.py   ← 500 vs 1000 experiment in LangSmith
│   ├── evaluar_redactor.py     ← report citations (regex)
│   ├── juez_fidelidad.py       ← faithfulness judge
│   └── experimento_redactor.py ← writer evaluation in LangSmith
├── compartido/
│   ├── herramientas.py         ← web-reading tool
│   └── modelos.py              ← creates models on OpenAI or Azure depending on PROVEEDOR_IA
├── tests/                      ← 137 tests
└── ejemplos/                   ← learning scripts
```

---

## Installation and usage

**Requirements:** Python 3.13, Poetry, an OpenAI API key and, optionally, a LangSmith key.

```bash
git clone https://github.com/albarodriguez7/AgentesIA_Marketing.git
cd AgentesIA_Marketing
poetry install
```

Copy `.env.example` to `.env` and fill in your keys. By default everything runs locally (`PROVEEDOR_IA=openai`, `BIBLIOTECA=chroma`).

**To use Azure** (optional): create an Azure OpenAI resource with two deployments (`gpt-4.1-mini` and `text-embedding-3-small`) and an Azure AI Search service, fill in `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_SEARCH_ENDPOINT` and `AZURE_SEARCH_KEY`, set both flags to `azure` and build the index:

```bash
poetry run python -m rag.biblioteca_azure
```

**Before the first audit**, build the legal database (it is not stored on GitHub):

```bash
poetry run python -m rag.base_vectorial
```

| I want to... | Command |
|---|---|
| Qualify a sample lead | `poetry run python -m leads.agente_grafo` |
| Audit a sample website | `poetry run python -m auditoria.agente_auditoria` |
| Run the tests | `poetry run pytest` |
| Test the legal retriever (hit@1 and hit@3) | `poetry run python -m rag.evaluar_buscador` |
| Test the faithfulness judge with known cases | `poetry run python -m rag.probar_juez_fidelidad` |
| Evaluate the lead agent (requires LangSmith) | `poetry run python -m leads.evaluaciones.evaluar_agente experiment-name` |
| Evaluate the audit writer (requires LangSmith) | `poetry run python -m rag.experimento_redactor` |
| Compare Chroma and Azure AI Search with the same test | `poetry run python -m rag.experimento_bibliotecas` |

---

## Next steps

- **Incomplete legal notice:** most websites do have a legal notice, sometimes from a template. The next step is to open that page, extract which details appear and tell the owner what is missing according to LSSI art. 10 ("your tax ID is not shown"). It would also provide many more cases to evaluate the writer.
- **The same RAG on AWS** (Amazon Bedrock + an AWS vector store), comparing all three options with the test.
- **Improve hit@1** with hybrid search or *reranking*.
- **Extend the legal base** (LSSI art. 38, with the types of infringement, and GDPR art. 17) and the retriever test (from 14 to 30–50 questions).
- Read websites that load their content with JavaScript (Playwright).
- Leads: reduce cost by removing repeated text resent on every turn, and tell streets named after cities ("DiR Av. Madrid") apart from real cities, the only remaining failure.

---

## Author

Project developed as part of my training as an AI Engineer.

- LinkedIn: [my profile](https://www.linkedin.com/in/albarodriguezperales/)
- GitHub: [my projects](https://github.com/albarodriguez7)
