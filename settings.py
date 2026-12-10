from pathlib import Path

from langchain_ollama import ChatOllama, OllamaEmbeddings

ROOT = Path(__file__).parent
DOCS_REPO = ROOT / "discord-api-docs"
CHROMA_DIR = str(ROOT / "chroma_db")

MODEL = "qwen3:4b-instruct"   # or "qwen3:14b" (better at chaining tools, needs ~9 GB)

# same setup as the lab
llm = ChatOllama(model=MODEL, temperature=0, reasoning=False, num_ctx=16384)   # 16k so long chats keep the system prompt
embeddings = OllamaEmbeddings(model="nomic-embed-text")
