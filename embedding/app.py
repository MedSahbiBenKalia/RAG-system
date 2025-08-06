import sqlite3
import numpy as np
from sentence_transformers import SentenceTransformer
import pickle


CHUNKS_DB = "chunks.db"       
EMBEDDINGS_DB = "embeddings.db"
TABLE_NAME = "chunks"


conn = sqlite3.connect(CHUNKS_DB)
cursor = conn.cursor()
cursor.execute(f"SELECT id, contenu FROM {TABLE_NAME}")
rows = cursor.fetchall()
conn.close()

ids = [row[0] for row in rows]
contents = [row[1] for row in rows]

# Créer les embeddings
print(f"Embedding {len(contents)} chunks...")
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
embeddings = model.encode(contents, batch_size=32, show_progress_bar=True)
embeddings = np.array(embeddings).astype("float32")

# Sauvegarder dans une nouvelle base SQLite
conn = sqlite3.connect(EMBEDDINGS_DB)
cursor = conn.cursor()

# Créer la table si elle n'existe pas
cursor.execute("""
    CREATE TABLE IF NOT EXISTS embeddings (
        id INTEGER PRIMARY KEY,
        embedding BLOB
    )
""")

# Insérer les embeddings (en BLOB via pickle)
for id_val, emb in zip(ids, embeddings):
    blob = pickle.dumps(emb)  # serialize vector as binary
    cursor.execute("INSERT OR REPLACE INTO embeddings (id, embedding) VALUES (?, ?)", (id_val, blob))

conn.commit()
conn.close()

print(f"✅ Embeddings saved to {EMBEDDINGS_DB}")
