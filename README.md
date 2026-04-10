# WebMind - RAG Q&A Application
## Setup & Usage Guide

### 1️⃣ Get API Key
- Go to: https://aistudio.google.com/app/apikey
- Click "Create API Key"
- Copy your key

### 2️⃣ Setup Project
```bash
# Clone or create project folder
mkdir webmind
cd webmind

# Copy app.py and requirements.txt here

# Create .env file

# Edit .env and paste your API key
GEMINI_API_KEY = 'YOUR_KEY'
nano .env
```

### 3️⃣ Install Dependencies
```bash
pip install -r requirements.txt
```

### 4️⃣ Run Application
```bash
python app.py
```

You should see:
```
============================================================
WebMind RAG Application Starting...
============================================================
API will run at: http://0.0.0.0:8000
Docs at: http://localhost:8000/docs
============================================================
```

### 5️⃣ Test It
Open browser → http://localhost:8000/docs

---

## 📡 API Endpoints

### A) Ingest a Website URL
**POST** `/ingest/url`

**Request:**
```bash
curl -X POST "http://localhost:8000/ingest/url" \
  -F "url=https://en.wikipedia.org/wiki/Python_(programming_language)"
```

**Response:**
```json
{
  "success": true,
  "session_id": "abc-123-def-456",
  "chunks_created": 45,
  "message": "✓ Successfully processed URL. Created 45 chunks. Ready for questions!"
}
```

---

### B) Upload a PDF
**POST** `/ingest/pdf`

**Request:**
```bash
curl -X POST "http://localhost:8000/ingest/pdf" \
  -F "file=@your-document.pdf"
```

**Response:**
```json
{
  "success": true,
  "session_id": "xyz-789-uvw-012",
  "chunks_created": 120,
  "message": "✓ Successfully processed PDF. Created 120 chunks. Ready for questions!"
}
```

---

### C) Ask a Question
**POST** `/ask`

**Request:**
```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "abc-123-def-456",
    "question": "What is Python used for?"
  }'
```

**Response:**
```json
{
  "success": true,
  "question": "What is Python used for?",
  "answer": "According to the document, Python is used for web development, data analysis, artificial intelligence, and scientific computing.",
  "session_id": "abc-123-def-456"
}
```

---

## 🐍 Python Client Example

```python
import requests
import json

BASE_URL = "http://localhost:8000"

# Step 1: Ingest a URL
response = requests.post(
    f"{BASE_URL}/ingest/url",
    data={"url": "https://example.com"}
)
data = response.json()
session_id = data["session_id"]
print(f"Session ID: {session_id}")
print(f"Created {data['chunks_created']} chunks")

# Step 2: Ask questions
questions = [
    "What is the main topic?",
    "Who is the author?",
    "What are the key points?"
]

for question in questions:
    response = requests.post(
        f"{BASE_URL}/ask",
        json={"session_id": session_id, "question": question}
    )
    result = response.json()
    print(f"\nQ: {question}")
    print(f"A: {result['answer']}")
```

---

## 🔧 How It Works

### Pipeline Flow:
```
URL/PDF 
  ↓
[Scrape/Extract] → Extract raw text
  ↓
[Chunk Text] → Split into 500-char chunks (50-char overlap)
  ↓
[Embed Chunks] → Convert to vectors using sentence-transformers
  ↓
[Store in ChromaDB] → Index vectors for fast retrieval
  ↓
[User Question]
  ↓
[Embed Question] → Convert question to vector
  ↓
[Retrieve] → Find 4 most similar chunks
  ↓
[Send to Gemini] → Gemini answers using ONLY those chunks
  ↓
[Return Answer]
```

---

## 🎯 Key Features

✅ **No Hallucination** - Gemini only uses provided content
✅ **Fast Retrieval** - Vector search finds relevant chunks instantly
✅ **Multi-document** - Handle URLs and PDFs
✅ **Session-based** - Ask multiple questions about same document
✅ **Free API** - Uses free HuggingFace embeddings
✅ **REST API** - Easy to integrate with frontend

---

## ⚙️ Configuration

Edit these values in `app.py`:

```python
# Chunk size (increase for longer context, decrease for precision)
chunk_size=500

# Number of chunks to retrieve per question
k=4

# Embedding model (free, no API key needed)
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
```

---


