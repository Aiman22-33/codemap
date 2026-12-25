import numpy as np

MODEL_NAME = "BAAI/bge-small-en-v1.5"
_model = None


def get_model():
    global _model
    if _model is None:
        from fastembed import TextEmbedding
        _model = TextEmbedding(model_name=MODEL_NAME)
    return _model


def embed_texts(texts):
    if not texts:
        return []
    model = get_model()
    return [np.asarray(v, dtype=np.float32) for v in model.embed(list(texts))]


def to_blob(vec):
    return np.asarray(vec, dtype=np.float32).tobytes()


def from_blob(blob):
    return np.frombuffer(blob, dtype=np.float32)
