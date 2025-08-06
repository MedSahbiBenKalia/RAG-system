from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import json
import logging
from datetime import datetime
import os
import subprocess
import sys
from dotenv import load_dotenv
from services.generator import Generator

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
CORS(app, origins=os.getenv('CORS_ORIGINS', '*'))

# Configure Flask app
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
app.config['MAX_CONTENT_LENGTH'] = int(os.getenv('MAX_CONTENT_LENGTH', 16777216))

# Configure logging
log_level = getattr(logging, os.getenv('LOG_LEVEL', 'INFO').upper())
logging.basicConfig(level=log_level)
logger = logging.getLogger(__name__)


 # Initialize the Generator
generator = Generator(
    together_model_name=os.getenv('TOGETHER_MODEL_NAME', "mistralai/Mixtral-8x7B-Instruct-v0.1"),
    together_api_key=os.getenv('TOGETHER_API_KEY', "*************************"),
    faiss_index_path=os.getenv('FAISS_INDEX_PATH', "data/faiss_index.index"),
    ids_path=os.getenv('IDS_PATH', "data/faiss_ids.pkl"),
    chunks_db_path=os.getenv('CHUNKS_DB_PATH', "data/chunks.db"),
    top_k=int(os.getenv('TOP_K', 10))
)
   


@app.route('/')
def home():
    """Render the main interface"""
    return render_template('index.html')

@app.route('/query', methods=['POST'])
def query_rag():
    """Handle RAG queries"""
    try:
        data = request.get_json()
        
        if not data or 'query' not in data:
            return jsonify({'error': 'No query provided'}), 400
        
        query_text = data['query'].strip()
        
        if not query_text:
            return jsonify({'error': 'Query cannot be empty'}), 400
        
        logger.info(f"Processing query: {query_text}...")
        
        # Query the RAG system directly using Generator
        start_time = datetime.now()
        
        # Get context and chunks for source information
        context, chunks = generator.retriever.retrieve_context(query_text, top_k=generator.top_k)
        
        # Generate answer
        answer = generator.generate_response(query_text)
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # Format sources from chunks
        sources = []
        for chunk in sorted(chunks, key=lambda x: x.get('distance', 0)):
            similarity_score = chunk.get('distance', 'N/A')
            sources.append({
                "content": chunk['contenu'],
                "source": chunk['source'][9:],
                "title": chunk['titre'][8:],
                "section": chunk['section'],
                "score": round(similarity_score, 3),
               
            })
        
        result = {
            "answer": answer,
            "sources": sources,
            "metadata": {
                "total_results": len(chunks),
                "processing_time": round(processing_time, 3),
                "response_type": "generated"
            }
        }
        
        logger.info(f"Query processed in {processing_time:.3f}s")
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error processing query: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal server error: {str(error)}")
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug_mode = os.getenv('FLASK_DEBUG', 'False').lower() == 'true' or os.getenv('FLASK_ENV') == 'development'
    
    logger.info(f"Starting RAG Flask app on port {port}")
    logger.info(f"Debug mode: {debug_mode}")
    
    app.run(host='0.0.0.0', port=port, debug=debug_mode)