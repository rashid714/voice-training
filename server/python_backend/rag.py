"""
Retrieval-Augmented-Generation (RAG) helper.

Hybrid strategy:
- If OPENAI_API_KEY is present, use OpenAI embeddings via REST API (model: text-embedding-3-small).
- Otherwise, use a local TF-IDF vectorizer (scikit-learn). The code will raise an informative error if scikit-learn is missing.

Docs and vectors are stored in DATA_DIR/rag_docs.json as a simple list of records:
  { id, text, metadata, vector }

This module keeps operations simple for small datasets. It is NOT optimized for very large corpora.
"""
import os
import json
import math
import requests
from typing import List, Dict, Any, Optional

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
STORAGE_ROOT = os.path.join(BASE_DIR, '..', 'local_storage')
DATA_DIR = os.path.join(STORAGE_ROOT, 'data')
RAG_FILE = os.path.join(DATA_DIR, 'rag_docs.json')

os.makedirs(DATA_DIR, exist_ok=True)

if not os.path.exists(RAG_FILE):
    with open(RAG_FILE, 'w', encoding='utf-8') as f:
        json.dump([], f)


def read_all():
    with open(RAG_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def write_all(docs):
    with open(RAG_FILE, 'w', encoding='utf-8') as f:
        json.dump(docs, f, ensure_ascii=False, indent=2)


def openai_embedding(text: str, api_key: str, model: str = 'text-embedding-3-small') -> List[float]:
    url = 'https://api.openai.com/v1/embeddings'
    headers = {'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'}
    payload = {'input': text, 'model': model}
    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    if resp.status_code != 200:
        raise RuntimeError(f'OpenAI embeddings failed: {resp.status_code} {resp.text}')
    data = resp.json()
    return data['data'][0]['embedding']


def tfidf_vectorizer_fit(docs: List[str]):
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        import numpy as np
    except Exception as e:
        raise ImportError('scikit-learn is required for TF-IDF fallback. Install with: pip install scikit-learn numpy') from e
    vec = TfidfVectorizer(stop_words='english')
    X = vec.fit_transform(docs)
    return vec, X.toarray()


def tfidf_transform(vec, texts: List[str]):
    return vec.transform(texts).toarray()


def cosine(a: List[float], b: List[float]) -> float:
    # safe cosine similarity
    sa = sum(x * x for x in a)
    sb = sum(x * x for x in b)
    if sa == 0 or sb == 0:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sa) * math.sqrt(sb))


def add_doc(id: str, text: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    docs = read_all()
    metadata = metadata or {}
    api_key = os.environ.get('OPENAI_API_KEY')
    if api_key:
        vec = openai_embedding(text, api_key)
    else:
        # build TF-IDF on all texts including new one
        all_texts = [d.get('text','') for d in docs] + [text]
        vec_obj, arr = tfidf_vectorizer_fit(all_texts)
        vec = arr[-1].tolist()
        # update existing vectors in docs to TF-IDF array form
        for i, d in enumerate(docs):
            d['vector'] = arr[i].tolist()
    item = {'id': id, 'text': text, 'metadata': metadata, 'vector': vec}
    docs.append(item)
    write_all(docs)
    return item


def query(text: str, k: int = 3) -> List[Dict[str, Any]]:
    docs = read_all()
    if not docs:
        return []
    api_key = os.environ.get('OPENAI_API_KEY')
    if api_key:
        qvec = openai_embedding(text, api_key)
        # compute cosine against stored vectors
        scored = []
        for d in docs:
            v = d.get('vector')
            if not v:
                continue
            sim = cosine(qvec, v)
            scored.append((sim, d))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [d for _, d in scored[:k]]
    else:
        # TF-IDF fallback: fit on existing docs and transform query
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
            import numpy as np
        except Exception as e:
            raise ImportError('scikit-learn is required for TF-IDF fallback. Install with: pip install scikit-learn numpy') from e
        texts = [d.get('text','') for d in docs]
        vec = TfidfVectorizer(stop_words='english')
        X = vec.fit_transform(texts).toarray()
        qv = vec.transform([text]).toarray()[0]
        scored = []
        for i, d in enumerate(docs):
            sim = cosine(qv.tolist(), X[i].tolist())
            scored.append((sim, d))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [d for _, d in scored[:k]]
