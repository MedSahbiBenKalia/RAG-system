import faiss
import pickle
import sqlite3
import numpy as np
import sys
import requests
from sentence_transformers import SentenceTransformer
from transformers import AutoTokenizer

# Configuration
FAISS_INDEX_PATH = "faiss_index.index"
IDS_PATH = "faiss_ids.pkl"
CHUNKS_DB_PATH = "chunks.db"
TOGETHER_API_KEY = "670e4dbdee0bddd7ff1ce422421840274ee5403ad1be6b6952ce5cb73b82d643"
TOGETHER_MODEL_NAME = "mistralai/Mixtral-8x7B-Instruct-v0.1"
TOP_K = 10


user_question = "Quelles sont les règles de sécurité incendie ?"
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
#Réponds à la question suivante en te basant sur le contexte fourni, sans inventer d'informations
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

# prompt = f"""
# Tu es un assistant intelligent strictement limité aux informations contenues dans le contexte ci-dessous.

# - Tu dois répondre **seulement** avec les données fournies dans ce contexte.
# - Pour chaque information utilisée dans ta réponse, cite explicitement sa source.
# - Si la réponse n'est pas présente dans le contexte, réponds clairement : 
#   "Je ne sais pas, l'information n'est pas présente dans les documents."
# - Ne jamais utiliser de connaissances extérieures, ni faire d'hypothèses.
# - Ta réponse doit être claire, concise, précise et factuelle.
# - Ne donne aucune explication
# - la reponse doit être courte et directe
# Contexte :
# -------------------------------- 
# {context}
# --------------------------------
# Question : {user_question}
# Réponse (avec citation des sources) :
# """


# Tokenize prompt to count length
tokenizer = AutoTokenizer.from_pretrained(TOGETHER_MODEL_NAME)
prompt_token_count = tokenizer(prompt, return_tensors="pt")["input_ids"].shape[1]


# Calculate max output tokens (model limit is 32768)
MAX_TOTAL_TOKENS = 32768
print(f"Max tokens for mistralai/Mixtral-8x7B-Instruct-v0.1 model: {MAX_TOTAL_TOKENS}")
max_new_tokens = max(0,  MAX_TOTAL_TOKENS - prompt_token_count)
print(f"Prompt uses {prompt_token_count} tokens. Max new tokens: {max_new_tokens}")

# Call Together.ai API
print("\nGénération de la réponse via Together.ai...\n")

headers = {
    "Authorization": f"Bearer {TOGETHER_API_KEY}",
    "Content-Type": "application/json"
}
payload = {
    "model": TOGETHER_MODEL_NAME,
    "prompt": prompt,
    "max_tokens": max_new_tokens,
    "temperature": 0.7,
    "top_p": 0.9,
    "repetition_penalty": 1.1,
}

response = requests.post("https://api.together.xyz/v1/completions", headers=headers, json=payload)

# Print response
if response.status_code == 200:
    print("*************************************")
    print(response.json())
    print("*************************************")
    output_text = response.json()["choices"][0]["text"].strip()
    print("=" * 50)
    print("\nRéponse générée:\n")
    print(output_text)
else:
    print("Erreur:", response.status_code, response.text)
