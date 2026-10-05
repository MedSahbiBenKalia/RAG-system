<h1 align="center">QHSE Document RAG</h1>
<p align="center"><b>A French-language question-answering system over QHSE documents: FAISS retrieval + Google Gemini generation, with an answer grounded in, and cited from, the source documents.</b></p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Flask-000000?logo=flask&logoColor=white" />
  <img src="https://img.shields.io/badge/FAISS-vector%20search-0467DF" />
  <img src="https://img.shields.io/badge/Sentence--Transformers-all--MiniLM--L6--v2-orange" />
  <img src="https://img.shields.io/badge/Google%20Gemini-8E75B2?logo=googlegemini&logoColor=white" />
  <img src="https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white" />
</p>

<p align="center">
  <img src="docs/images/hero-answer-example.png" alt="Answer with cited sources, 5 documents found in 14.669 s" width="800"/>
</p>
<p align="center"><i>A real answer from the app: 5 retrieved chunks, 14.669 s, and every statement tagged with its source document and section.</i></p>

> Summer internship project at **Saphir Consult** (July 2025), INSAT, University of Carthage.
> 📄 **Full project report:** [`docs/report.pdf`](docs/report.pdf)

---

## TL;DR

| | |
|---|---|
| **Problem** | QHSE teams manage many regulatory and technical documents, and keyword search cannot answer natural-language questions |
| **Solution** | A **Retrieval-Augmented Generation (RAG)** system: ask in French, get an answer built only from the documents, with sources |
| **Retrieval** | `all-MiniLM-L6-v2` embeddings + **FAISS** exact search, top-5 chunks per query |
| **Generation** | **Google Gemini** with a strict prompt: context only, mandatory citations, explicit "I don't know" |
| **Interface** | Flask backend (REST `/query`) + HTML/CSS/JS chat page showing the answer and the retrieved sources |
| **Performance** | ≈ 15 s average per query; stable across multiple test queries |
| **Evaluation** | Qualitative: source verification, relevance checks, out-of-scope and no-answer tests (no quantitative benchmark) |

---

## Why this project

Manual searches through QHSE documentation are slow, and conventional search engines match keywords but do not understand the question. Professionals need quick, precise, *verifiable* answers to ensure compliance and reduce risk.

The goal was a working prototype where a user can ask, for example, *"Quels sont les moyens de prévention des risques professionnels ?"* and receive an answer derived from the QHSE documentation, with transparent references to the original documents.

---

## How it works

<p align="center">
  <img src="docs/images/rag-architecture.png" alt="RAG architecture: indexing and retrieval and generation" width="560"/>
</p>

The system has two phases: **offline indexing** (right side of the diagram) and **online question answering** (left side).

### Offline indexing pipeline

| Step | What happens | Tool | Output |
|---|---|---|---|
| 1. Collect | QHSE documents in French from institutional, specialised and academic sources | n/a | PDFs |
| 2. Extract | Page-by-page text extraction from PDFs | PyMuPDF | `.txt` files |
| 3. Structure & store | Text reorganised into titles, subtitles, paragraphs and sub-paragraphs, loaded into a relational table | SQLite | `documents.db` |
| 4. Chunk | Adaptive chunking: soft limit 350 words, split at 250 words, 50-word overlap; headers detected by regex to keep the document hierarchy | Python | `chunks.db` (source, title, section, content) |
| 5. Embed | One dense vector per chunk | `sentence-transformers/all-MiniLM-L6-v2` | `embeddings.db` |
| 6. Index | Exact nearest-neighbour index plus an ID mapping | FAISS `IndexFlatL2` | `faiss_index.index`, `faiss_ids.pkl` |

**Corpus sources** span three perspectives so answers are authoritative and diverse: regulatory and institutional (INRS, INERIS, EU-OSHA, AFNOR), practical guidance (PréventionBTP, corporate QHSE manuals, PQB) and academic (HAL, ResearchGate, university HSE courses), plus Wikipedia for complementary context.

### Online query flow

1. **Encode** the French question with the same embedding model as the documents, so both live in one vector space.
2. **Search** the FAISS index for the top-k nearest chunks (default k = 5).
3. **Fetch** those chunks (with source, title, section, content) from `chunks.db`.
4. **Build the context** by concatenating the chunks with their metadata.
5. **Generate** the answer with Gemini using a constrained prompt.
6. **Return** the answer, the sources and the processing time as JSON.

<p align="center">
  <img src="docs/images/sequence-diagram.png" alt="Sequence diagram of the RAG workflow" width="850"/>
</p>
<p align="center"><i>Sequence diagram: Flask → Generator → Retriever → embedding model → FAISS → SQLite → Gemini → JSON response.</i></p>

### Grounding and anti-hallucination

The generation prompt (written in French) enforces that the model:

- answers **only** from the retrieved context,
- **cites the source** of every piece of information it uses,
- replies *"Je ne sais pas, l'information n'est pas présente dans les documents."* when the answer is not in the context,
- never uses outside knowledge or makes assumptions,
- stays clear, concise and factual.

Sampling settings: `temperature=0.7`, `top_p=0.9`, `max_output_tokens=8192`.

---

## Web application

<p align="center">
  <img src="docs/images/web-ui.png" alt="Web interface of the QHSE Q&A system" width="650"/>
</p>

The interface has a query form, a loading indicator, a results section (generated answer + list of retrieved sources with title, section, origin, score and content) and clear error messages for invalid queries or backend failures. The frontend calls the backend with an asynchronous `fetch` to `/query`.

### REST API

| Route | Method | Description |
|---|---|---|
| `/` | GET | Serves the web interface |
| `/query` | POST | Takes `{"query": "..."}`, returns the answer, sources and metadata |

**Response shape**

```json
{
  "answer": "...",
  "sources": [
    { "content": "...", "source": "...", "title": "...", "section": "...", "score": 0.0 }
  ],
  "metadata": { "total_results": 5, "processing_time": 14.669, "response_type": "generated" }
}
```

`score` is the FAISS L2 distance (lower means closer). Empty or missing queries return `400`, internal errors return `500`.

---

## Example

**Question:** *"Quels sont les moyens de prévention des risques professionnels ?"*

<p align="center">
  <img src="docs/images/query-example.png" alt="Query form with the example question" width="650"/>
</p>

The answer (14.669 s, 5 chunks retrieved) lists general prevention measures adapted to the organisation, staff information and training, continuous training and monitoring, and training emergency teams for fire and environmental risks. Each item cites its document, title and section: an INRS guide on occupational-risk assessment for SMEs and a university HSE course (USTO Oran).

The first screenshot at the top of this page shows the full answer.

---

## Evaluation

Evaluation was **qualitative**, on real queries:

- **Source verification:** each answer cross-checked against the retrieved chunks to confirm the dataset supports it.
- **Relevance:** retrieved chunks assessed against the query so only pertinent content reaches the model.
- **Missing information:** for queries with no relevant content, the system answered with the explicit "I don't know" message.
- **Out-of-scope question** (*"Qui est le président des États-Unis ?"*): no hallucination, and the system correctly stated the information is not in the documents.

Observations: answers were generally clear, concise and factual, retrieved documents were relevant to the queries, and the system stayed stable across multiple test queries.

## Challenges and solutions

| Challenge | Solution |
|---|---|
| New to RAG | Online tutorials plus supervisor guidance, applied step by step |
| Keeping hierarchy when chunking | Adaptive chunker with soft/hard word limits, overlap, and regex header detection |
| Diverse QHSE terminology for embeddings | Compact pre-trained `all-MiniLM-L6-v2`, batch encoding (32) for consistent vectors |
| Generative API errors | Error handling in the generator service |
| Multi-column PDFs | Reading-order reconstruction with PyMuPDF |
| Documents with missing sections | The model only uses the context it is given |

---

## Tech stack

| Layer | Technology |
|---|---|
| Language | Python |
| PDF extraction | PyMuPDF (`fitz`) |
| Storage | SQLite (`documents.db`, `chunks.db`, `embeddings.db`) |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` |
| Vector search | FAISS (`IndexFlatL2`) |
| Generation | Google Gemini (`google-generativeai`) |
| Backend | Flask (REST API) |
| Frontend | HTML, CSS, JavaScript |

## Project structure

```
qhse-document-rag/
├── app.py                  # Flask application (routes / and /query)
├── requirements.txt
├── .env                    # environment configuration
├── data/
│   ├── chunks.db           # chunks with source, title, section, content
│   ├── faiss_index.index   # FAISS vector index
│   └── faiss_ids.pkl       # FAISS position → chunk ID mapping
├── services/
│   ├── retriever.py        # query encoding, FAISS search, chunk fetching, context building
│   └── generator.py        # prompt building and Gemini generation
├── static/
│   ├── css/style.css
│   └── js/main.js          # frontend interactivity and result display
└── templates/
    └── index.html          # web interface
```

## Getting started

```bash
git clone https://github.com/MedSahbiBenKalia/qhse-document-rag.git
cd qhse-document-rag

python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # Linux / macOS

pip install -r requirements.txt
```

Create a `.env` file:

```env
GOOGLE_API_KEY=your_google_api_key
FAISS_INDEX_PATH=data/faiss_index.index
IDS_PATH=data/faiss_ids.pkl
CHUNKS_DB_PATH=data/chunks.db
TOP_K=5
```

The app expects `data/chunks.db`, `data/faiss_index.index` and `data/faiss_ids.pkl`, produced by the indexing pipeline above. Then run:

```bash
python app.py
```

Open the URL Flask prints in the terminal, or call the API directly (default Flask port shown; adjust if yours differs):

```bash
curl -X POST http://localhost:5000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Quels sont les moyens de prévention des risques professionnels ?"}'
```

If you rebuild the corpus, the documents come from public sources: respect each source's licence.

---

## Limitations

- **Prototype scope:** qualitative evaluation only, with no quantitative retrieval or answer-quality benchmark yet.
- **Corpus coverage:** limited document set, and some documents lack complete sections.
- **Latency:** ≈ 15 s per query on average.
- **Retrieval:** exact flat search with a compact general-purpose embedding model; larger or more specialised models may capture QHSE terminology better.
- **No authentication and no caching** in the web app.

## Future work

- Enrich the dataset with more QHSE documents for better coverage and robustness
- Try larger or more specialised embedding models for better semantic understanding
- Optimise FAISS indexing and retrieval for faster responses on larger datasets
- Add memory caching to reduce repeated retrieval latency
- Add user authentication to secure access

## Project timeline

Built in five weeks in July 2025: data collection → extraction and indexing → retrieval and generation → Flask backend and frontend → testing and evaluation.

<p align="center">
  <img src="docs/images/project-timeline.png" alt="Project Gantt chart, July 2025" width="800"/>
</p>

## Author

**Mohamed Sahbi Ben Kalaia** · [LinkedIn](https://www.linkedin.com/in/mohamed-sahbi-ben-kalia-52870a360/) · [GitHub](https://github.com/MedSahbiBenKalia)