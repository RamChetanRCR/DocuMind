# ========================= IMPORTS =========================
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
import uuid
import requests
from bs4 import BeautifulSoup
import pdfplumber
import google.generativeai as genai
from dotenv import load_dotenv

from langchain_core.documents import Document
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter

# ========================= CONFIG =========================
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
CHROMA_DIR = "./chroma_store"
os.makedirs(CHROMA_DIR, exist_ok=True)

# ========================= APP =========================
app = FastAPI(title="DocuMind - RAG Q&A")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ========================= MODELS =========================


class URLRequest(BaseModel):
    url: str


class QuestionRequest(BaseModel):
    session_id: str
    question: str


# ========================= LOAD MODELS =========================
print("Loading embedding model...")
embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

print("Loading Gemini...")
gemini = genai.GenerativeModel("gemini-1.5-flash")

sessions = {}

# ========================= FUNCTIONS =========================


def scrape_url(url: str) -> str:
    headers = {"User-Agent": "Mozilla/5.0"}
    res = requests.get(url, headers=headers, timeout=10)
    res.raise_for_status()

    soup = BeautifulSoup(res.text, "html.parser")

    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()

    text = soup.get_text(separator="\n", strip=True)
    return "\n".join([line for line in text.splitlines() if line.strip()])


def extract_pdf(file_bytes: bytes) -> str:
    import io
    text = ""

    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for i, page in enumerate(pdf.pages):
            t = page.extract_text()
            if t:
                text += f"\n--- Page {i+1} ---\n{t}"

    return text


def chunk_text(text: str):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
    )
    chunks = splitter.split_text(text)
    return [Document(page_content=c) for c in chunks]


def store_in_chroma(docs, session_id):
    return Chroma.from_documents(
        documents=docs,
        embedding=embeddings,
        persist_directory=CHROMA_DIR,
        collection_name=session_id
    )


def retrieve_chunks(vectorstore, question, k=4):
    retriever = vectorstore.as_retriever(search_kwargs={"k": k})
    docs = retriever.invoke(question)
    return "\n\n".join([d.page_content for d in docs])


def ask_gemini(context, question):
    prompt = f"""
Answer ONLY using the context below.
If not found, say "Not found in document."

CONTEXT:
{context}

QUESTION:
{question}

ANSWER:
"""
    response = gemini.generate_content(prompt)
    return response.text

# ========================= ROUTES =========================

# ✅ FIXED (JSON)


@app.post("/ingest/url")
async def ingest_url(req: URLRequest):
    try:
        url = req.url

        if not url.startswith(("http://", "https://")):
            return {"error": "Invalid URL"}

        text = scrape_url(url)
        docs = chunk_text(text)

        session_id = str(uuid.uuid4())
        store_in_chroma(docs, session_id)
        sessions[session_id] = True

        return {
            "success": True,
            "session_id": session_id,
            "chunks": len(docs)
        }

    except Exception as e:
        return {"error": str(e)}


@app.post("/ingest/pdf")
async def ingest_pdf(file: UploadFile = File(...)):
    try:
        content = await file.read()
        text = extract_pdf(content)
        docs = chunk_text(text)

        session_id = str(uuid.uuid4())
        store_in_chroma(docs, session_id)
        sessions[session_id] = True

        return {
            "success": True,
            "session_id": session_id,
            "chunks": len(docs)
        }

    except Exception as e:
        return {"error": str(e)}


@app.post("/ask")
async def ask(req: QuestionRequest):
    try:
        if req.session_id not in sessions:
            return {"error": "Invalid session"}

        vectorstore = Chroma(
            persist_directory=CHROMA_DIR,
            embedding_function=embeddings,
            collection_name=req.session_id
        )

        context = retrieve_chunks(vectorstore, req.question)
        answer = ask_gemini(context, req.question)

        return {
            "answer": answer
        }

    except Exception as e:
        return {"error": str(e)}


@app.get("/")
def root():
    return {"msg": "DocuMind API running 🚀"}
