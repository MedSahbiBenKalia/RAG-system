import faiss
import pickle
import sqlite3
import numpy as np
from sentence_transformers import SentenceTransformer


class Retriever:
    def __init__(self, 
                 faiss_index_path: str,
                 ids_path: str,
                 chunks_db_path: str,
                 embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        #load FAISS index
        self.index = faiss.read_index(faiss_index_path)

        #load ID mapping
        with open(ids_path, "rb") as f:
            self.ids = pickle.load(f)

        #set DB path
        self.db_path = chunks_db_path

        #load embedding model
        self.embedder = SentenceTransformer(embedding_model_name)

    def encode_query(self, question: str):
        return self.embedder.encode([question]).astype("float32")

    def retrieve_ids(self, query_embedding: np.ndarray, top_k: int = 5):
        distances, faiss_indices = self.index.search(query_embedding, top_k)
        chunk_ids = [self.ids[i] for i in faiss_indices[0]]
        chunk_distances = distances[0].tolist()  # Convert to list for JSON serialization
        return chunk_ids, chunk_distances

    def fetch_chunks_by_ids(self, chunk_ids, distances=None):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        placeholders = ",".join("?" for _ in chunk_ids)
        cursor.execute(
            f"SELECT id, source, titre, section, contenu FROM chunks WHERE id IN ({placeholders})", 
            chunk_ids
        )
        rows = cursor.fetchall()
        conn.close()

        #create a mapping of id to distance
        distance_map = {}
        if distances:
            distance_map = {chunk_ids[i]: distances[i] for i in range(len(chunk_ids))}

        chunks = []
        for row in rows:
            id_val, source, titre, section, content = row
            chunk_data = {
                "id": id_val,
                "source": source,
                "titre": titre,
                "section": section,
                "contenu": content
            }
            #add distances
            if id_val in distance_map:
                chunk_data["distance"] = distance_map[id_val]
            chunks.append(chunk_data)
        return chunks

    def build_context(self, chunks):
        return "\n".join(f"{c['source']}, {c['titre']}, section : {c['section']}, contenu : {c['contenu']}" for c in chunks)

    def retrieve_context(self, question: str, top_k: int = 5):
        query_embedding = self.encode_query(question)
        chunk_ids, distances = self.retrieve_ids(query_embedding, top_k)
        chunks = self.fetch_chunks_by_ids(chunk_ids, distances)
        context = self.build_context(chunks)
        return context, chunks
