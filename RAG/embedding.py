from functools import lru_cache
from sentence_transformers import SentenceTransformer

model = "sentence-transformers/all-MiniLM-L6-v2"
embedding_dim  = 384

@lru_cache(maxsize=1)
def get_model():
    return SentenceTransformer(model)


def embed_text(text):
    text = list(text)
    if not text:
        return []
    
    return get_model().encode(text,normalize_embeddings=True).tolist()


def embed_query(ques):
    return embed_text([ques])[0]

