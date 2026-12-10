"""Bonus 1: put the screenshots used by the docs in the vector DB with CLIP.

CLIP puts images and text in the same vector space, so a text question can find a screenshot.
"""
from functools import cache

import chromadb
import open_clip
import torch
from PIL import Image

from settings import CHROMA_DIR, DOCS_REPO


@cache
def clip():
    model, _, preprocess = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
    return model.eval(), preprocess, open_clip.get_tokenizer("ViT-B-32")


def collection():
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    return client.get_or_create_collection("discord_images", metadata={"hnsw:space": "cosine"})


def build_image_index(images):
    model, preprocess, _ = clip()
    col, seen = collection(), set()
    for alt, img, source in images:
        path = DOCS_REPO / img.lstrip("/")
        if img in seen or not path.exists() or path.suffix == ".svg":   # PIL can't open svg
            continue
        seen.add(img)
        with torch.no_grad():
            v = model.encode_image(preprocess(Image.open(path).convert("RGB")).unsqueeze(0))
        v = (v / v.norm(dim=-1, keepdim=True))[0].tolist()
        url = "https://raw.githubusercontent.com/discord/discord-api-docs/main" + img
        col.upsert(ids=[img], embeddings=[v], metadatas=[{"alt": alt, "source": source, "url": url}])
    print(col.count(), "images embedded with CLIP")


def search_images(query, k=2):
    col = collection()
    if col.count() == 0:
        return []
    model, _, tokenizer = clip()
    with torch.no_grad():
        v = model.encode_text(tokenizer([query]))
    v = (v / v.norm(dim=-1, keepdim=True))[0].tolist()
    res = col.query(query_embeddings=[v], n_results=k)
    return [{**m, "similarity": 1 - d} for m, d in zip(res["metadatas"][0], res["distances"][0])]
