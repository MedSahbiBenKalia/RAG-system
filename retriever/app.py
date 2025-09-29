import faiss
import pickle
import sqlite3
import numpy as np
import os
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
import google.generativeai as genai

# Load environment variables
load_dotenv()

# Configuration
FAISS_INDEX_PATH = "faiss_index.index"
IDS_PATH = "faiss_ids.pkl"
CHUNKS_DB_PATH = "chunks.db"
GEMINI_API_KEY = os.getenv("GOOGLE_API_KEY")  
GEMINI_MODEL_NAME = "gemini-pro-latest"
TOP_K = 5

# Check if API key is loaded
if not GEMINI_API_KEY:
    raise ValueError("GOOGLE_API_KEY not found in environment variables. Please check your .env file.")

# Configure Gemini SDK
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel(GEMINI_MODEL_NAME)

user_question = "Quels sont les moyens de prévention des risques professionnels ?"
print(f"Question posée: {user_question}")

# Load FAISS index
index = faiss.read_index(FAISS_INDEX_PATH)

# Load ID mapping
with open(IDS_PATH, "rb") as f:
    ids = pickle.load(f)

# Load embedding model
embedder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# Encode user query
query_embedding = embedder.encode([user_question]).astype("float32")

# Retrieve similar chunks
distances, faiss_indices = index.search(query_embedding, TOP_K)
retrieved_ids = [ids[i] for i in faiss_indices[0]]
print("Retrieved IDs with distances:")
for idx, dist in zip(faiss_indices[0], distances[0]):
    print(f"ID: {ids[idx]}  |  Distance: {dist:.4f}")

# Load corresponding content from DB
conn = sqlite3.connect(CHUNKS_DB_PATH)
cursor = conn.cursor()
placeholders = ",".join(["?"] * len(retrieved_ids))
cursor.execute(f"SELECT id, source, titre, section , contenu FROM chunks WHERE id IN ({placeholders})", retrieved_ids)
results = cursor.fetchall()
conn.close()

# Build context from retrieved results
context_chunks = []
for row in results:
    _, source, titre, section, content = row
    context_chunks.append(f"{source} , {titre} , {section} , {content}")
context = "\n".join(context_chunks)

# Build prompt
prompt = f"""
Tu es un assistant intelligent strictement limité aux informations contenues dans le contexte ci-dessous.

- Tu dois répondre **seulement** avec les données fournies dans ce contexte.
- Pour chaque information utilisée dans ta réponse, cite explicitement sa source.
- Si la réponse n'est pas présente dans le contexte, réponds clairement : 
  "Je ne sais pas, l'information n'est pas présente dans les documents."
- Ne jamais utiliser de connaissances extérieures, ni faire d'hypothèses.
- Ta réponse doit être claire, concise, précise et factuelle.

Contexte :
-------------------------------- 
{context}
--------------------------------
Question : {user_question}
Réponse (avec citation des sources) :
"""


print("\nPrompt généré:\n")
print(prompt)

# Generate response with Gemini SDK
try:
    response = model.generate_content(
        prompt,
        generation_config={
            "temperature": 0.7,
            "top_p": 0.9,
            "max_output_tokens": 8192
        }
    )

    if response and response.text:
        print("=" * 50)
        print("\nRéponse générée:\n")
        print(response.text.strip())
    else:
        print("Aucune réponse générée par le modèle.")

except Exception as e:
    print(f"Erreur lors de l'appel à Gemini: {e}")
