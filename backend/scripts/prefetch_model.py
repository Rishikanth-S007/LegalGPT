"""Download the embedding model into backend/models at build time (used by render.yaml)."""
import os

from fastembed import TextEmbedding

MODEL_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models"))
model = TextEmbedding(model_name="sentence-transformers/all-MiniLM-L6-v2", cache_dir=MODEL_DIR)
list(model.embed(["warm up"]))
print("Model cached at", MODEL_DIR)
