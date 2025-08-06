import torch
import requests
from transformers import AutoTokenizer
from services.retriever import Retriever

class Generator:
    def __init__(self,
                 together_model_name: str = "default-model",
                 together_api_key: str = "api-key",
                 faiss_index_path: str = "/data/faiss_index.index",
                 ids_path: str = "/data/faiss_ids.pkl",
                 chunks_db_path: str = "/data/chunks.db",
                 top_k: int = 5):
        self.model_name = together_model_name
        self.api_key = together_api_key
        self.top_k = top_k

        #initialize retriever
        self.retriever = Retriever(
            faiss_index_path=faiss_index_path,
            ids_path=ids_path,
            chunks_db_path=chunks_db_path
        )

        #load tokenizer for token counting
        self.tokenizer = AutoTokenizer.from_pretrained("mistralai/Mixtral-8x7B-Instruct-v0.1")

        #together.ai constraints
        self.max_total_tokens = 32000

    def build_prompt(self, context: str, question: str) -> str:
        promt = f"""<s>[INST] Tu es un assistant IA expert qui répond aux questions en te basant uniquement sur le contexte fourni. 
        **INSTRUCTIONS CRITIQUES :**
        - Réponds UNIQUEMENT en utilisant les informations du contexte fourni
        - Si l'information n'est pas dans le contexte, réponds clairement "Je ne peux pas répondre à cette question car l'information n'est pas présente dans le contexte fourni"
        - Cite tes sources en référençant les passages pertinents
        - Sois précis, factuel et concis
        - Évite toute spéculation ou ajout d'informations externes
        **COMPORTEMENTS INTERDITS :**
        - Mélanger "je ne sais pas" avec des informations générales
        - Utiliser des phrases comme "généralement", "souvent", "habituellement"
        - Donner des conseils basés sur tes connaissances
        - Faire des suppositions

        **CONTEXTE :**
        {context}

        **QUESTION :**
        {question}

        Fournis une réponse claire et précise basée exclusivement sur le contexte ci-dessus. [/INST]"""

        print(f"[prompt] {promt}...") 
        return promt.strip() 


    def generate_response(self, user_query: str) -> str:
        print(f"[Info] Question posée: {user_query}")

        #retrieve relevant context
        context, chunks = self.retriever.retrieve_context(user_query, top_k=self.top_k)
        print(f"[Info] {len(chunks)} chunks retrieved.")

        #prompt
        prompt = self.build_prompt(context, user_query)

        #token count
        tokenized = self.tokenizer(prompt, return_tensors="pt")
        prompt_length = tokenized["input_ids"].shape[1]
        max_new_tokens = max(0, self.max_total_tokens - prompt_length)

        print(f"[Debug] Prompt length: {prompt_length} tokens, Max new tokens: {max_new_tokens}")

        # Prepare API call
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "max_tokens": max_new_tokens,
            "temperature": 0.7,
            "top_p": 0.9,
            "repetition_penalty": 1.1,
        }

        # Call Together.ai
        response = requests.post("https://api.together.xyz/v1/completions", headers=headers, json=payload)

        if response.status_code == 200:
            output_text = response.json()["choices"][0]["text"].strip()
            return output_text
        else:
            print(f"[Error] API Error: {response.status_code}, {response.text}")
            return "Erreur lors de la génération de la réponse via Together.ai."
