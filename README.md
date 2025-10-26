# NLP Query Engine for Employee Data

A natural language query system for employee databases that dynamically adapts to the actual schema and handles both structured and unstructured data.

## Features

- Dynamic database schema discovery
- Natural language query processing
- Document processing (PDF, DOCX, TXT, CSV)
- Hybrid search (structured + unstructured data)
- Web-based interface
- Performance optimized for production use

## Setup

1. Clone the repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create a `.env` file with your configuration (see `.env.example`)
4. Run the application:
   ```bash
   uvicorn backend.main:app --reload
   ```
5. Access the web interface at `http://localhost:8000`

## Project Structure

```
project/
├── backend/
│   ├── api/
│   │   ├── routes/
│   │   │   ├── ingestion.py
│   │   │   ├── query.py
│   │   │   └── schema.py
│   │   ├── services/
│   │   │   ├── schema_discovery.py
│   │   │   ├── document_processor.py
│   │   │   └── query_engine.py
│   │   └── models/
│   └── main.py
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── DatabaseConnector.js
│   │   │   ├── DocumentUploader.js
│   │   │   ├── QueryPanel.js
│   │   │   └── ResultsView.js
│   │   └── App.js
│   └── public/
├── .env.example
├── requirements.txt
└── README.md
```

## API Documentation

Once the server is running, visit `http://localhost:8000/docs` for interactive API documentation.

## Testing

Run tests using pytest:
```bash
pytest
```

## License

MIT
