# Flask RAG Web Application

This is a Flask-based Retrieval-Augmented Generation (RAG) web application that uses Google's Generative AI for question answering.

## Environment Setup

This application uses environment variables for configuration. Follow these steps to set up your environment:

### 1. Environment Variables

Copy the `.env.example` file to `.env`:

```bash
cp .env.example .env
```

### 2. Configure Your Environment

Edit the `.env` file and update the following variables:

#### Required Variables:
- `GOOGLE_API_KEY`: Your Google API key for accessing the Gemini model (get it from https://makersuite.google.com/app/apikey)
- `SECRET_KEY`: A secure secret key for Flask sessions (generate a random string for production)

#### Optional Variables (with defaults):
- `FLASK_ENV`: Environment mode (`development` or `production`)
- `FLASK_DEBUG`: Enable/disable debug mode (`True` or `False`)
- `PORT`: Port number for the Flask application (default: 5000)
- `TOP_K`: Number of top results to retrieve for RAG (default: 10)

### 3. Install Dependencies

Install the required Python packages:

```bash
pip install -r requirements.txt
```

### 4. Run the Application

```bash
python app.py
```

The application will start on `http://localhost:5000` (or the port specified in your `.env` file).

## Environment Variables Reference

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `FLASK_ENV` | Flask environment mode | `development` | No |
| `FLASK_DEBUG` | Enable Flask debug mode | `True` | No |
| `PORT` | Application port | `5000` | No |
| `SECRET_KEY` | Flask secret key | `dev-secret-key` | Yes (for production) |
| `GOOGLE_API_KEY` | Google Generative AI API key | - | Yes |
| `GEMINI_MODEL` | Name of the Gemini model to use (e.g., `gemini-1.0-pro`) | `gemini-1.0-pro` | no |
| `FAISS_INDEX_PATH` | Path to FAISS index file | `data/faiss_index.index` | No |
| `IDS_PATH` | Path to IDs pickle file | `data/faiss_ids.pkl` | No |
| `CHUNKS_DB_PATH` | Path to chunks database | `data/chunks.db` | No |
| `TOP_K` | Number of top results to retrieve | `5` | No |
| `CORS_ORIGINS` | CORS allowed origins | `*` | No |
| `LOG_LEVEL` | Logging level | `INFO` | No |
| `MAX_CONTENT_LENGTH` | Max upload file size in bytes | `16777216` (16MB) | No |

## Security Notes

- Never commit your `.env` file to version control
- Use strong, unique values for `SECRET_KEY` in production
- Keep your API keys secure
- The `.env` file is already included in `.gitignore`

## Development vs Production

### Development:
- Set `FLASK_ENV=development`
- Set `FLASK_DEBUG=True`
- Use `dev-secret-key` for `SECRET_KEY`

### Production:
- Set `FLASK_ENV=production`
- Set `FLASK_DEBUG=False`
- Generate a secure random `SECRET_KEY`
- Use environment-specific API keys
