import google.generativeai as genai
from services.retriever import Retriever

class Generator:
    def __init__(self,
                 google_api_key: str,
                 model_name: str = "gemini-pro-latest",
                 faiss_index_path: str = "/data/faiss_index.index",
                 ids_path: str = "/data/faiss_ids.pkl",
                 chunks_db_path: str = "/data/chunks.db",
                 top_k: int = 5):
        
        self.api_key = google_api_key
        genai.configure(api_key=self.api_key)
        
        self.model = genai.GenerativeModel(model_name)
        self.top_k = top_k

        #initialize retriever
        self.retriever = Retriever(
            faiss_index_path=faiss_index_path,
            ids_path=ids_path,
            chunks_db_path=chunks_db_path
        )

    def build_prompt(self, context: str, question: str) -> str:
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
        Question : {question}
        Réponse (avec citation des sources) :
        """
        return prompt.strip()

    def generate_response(self, user_query: str) -> str:
        print(f"[Info] Question posée: {user_query}")

        #retrieve relevant context
        context, chunks = self.retriever.retrieve_context(user_query, top_k=self.top_k)
        print(f"[Info] {len(chunks)} chunks retrieved.")

        #prompt
        prompt = self.build_prompt(context, user_query)

        try:
            print(f"[Debug] Prompt: {prompt}")
            response = self.model.generate_content(
                prompt,
                generation_config={
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "max_output_tokens": 8192
                })
            return response.text
        except Exception as e:
            print(f"[Error] API Error: {e}")
            return "Erreur lors de la génération de la réponse via Google GenAI."
