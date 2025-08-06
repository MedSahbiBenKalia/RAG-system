import sqlite3
import pickle
import numpy as np
import faiss

# Chemins de fichiers
EMBEDDINGS_DB = "embeddings.db"
FAISS_INDEX_PATH = "faiss_index.index"
IDS_PATH = "faiss_ids.pkl"


conn = sqlite3.connect(EMBEDDINGS_DB)
cursor = conn.cursor()
cursor.execute("SELECT id, embedding FROM embeddings")
rows = cursor.fetchall()
conn.close()

print(f" {len(rows)} embeddings chargés depuis la base.")

ids = []
vectors = []

for id_val, blob in rows:
    try:
        vector = pickle.loads(blob)
        vectors.append(vector)
        ids.append(id_val)
    except Exception as e:
        print(f" Erreur pour id={id_val} : {e}")

vectors = np.array(vectors).astype("float32")
print(f" {len(vectors)} vecteurs prêts pour l'indexation FAISS.")

#Création de l’index FAISS (Flat L2 index)
dimension = vectors.shape[1]
index = faiss.IndexFlatL2(dimension)
index.add(vectors)

#Sauvegarde de l’index
faiss.write_index(index, FAISS_INDEX_PATH)
print(f"Index FAISS sauvegardé dans : {FAISS_INDEX_PATH}")

#Sauvegarde des IDs correspondants
with open(IDS_PATH, "wb") as f:
    pickle.dump(ids, f)
print(f"Liste des IDs sauvegardée dans : {IDS_PATH}")
