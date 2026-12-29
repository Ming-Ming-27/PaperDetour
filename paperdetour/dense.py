"""Optional E5 ranking on public text. No reader identity or remote inference."""
from pathlib import Path
import hashlib
import urllib.request

REVISION = "ffb93f3bd4047442299a41ebb6fa998a38507c52"
ARTIFACTS = {
    "model.onnx": (133093468, "4b8205be2a3c5fc53c6534d76a2012064f7309c162b806f2889c6ec8ec4fdcba"),
    "tokenizer.json": (711396, "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66"),
}


def load(directory=Path(".detour/e5"), *, download=False):
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer
    for name, (size, digest) in ARTIFACTS.items():
        f = directory / name
        if f.exists():
            data = f.read_bytes()
        elif download:
            url = f"https://huggingface.co/intfloat/e5-small-v2/resolve/{REVISION}/{name}"
            with urllib.request.urlopen(url, timeout=60) as r:
                data = r.read(size+1)
        else:
            raise FileNotFoundError(name)
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("E5 model integrity check failed")
        if not f.exists():
            directory.mkdir(parents=True, exist_ok=True)
            f.write_bytes(data)
        del data
    tok = Tokenizer.from_file(str(directory / "tokenizer.json"))
    tok.enable_truncation(max_length=256)
    tok.enable_padding()
    cfg = ort.SessionOptions()
    cfg.intra_op_num_threads = 3
    model = ort.InferenceSession(str(directory / "model.onnx"), cfg, providers=["CPUExecutionProvider"])

    def embed(texts, prefix):
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        result = np.zeros((len(texts), 384), dtype=np.float32)
        for off in range(0, len(order), 16):
            ix = order[off:off+16]
            batch = tok.encode_batch([prefix + ": " + texts[i][:5000] for i in ix])
            inputs = {k: np.array([getattr(t, attr) for t in batch], dtype=np.int64)
                      for k, attr in (("input_ids", "ids"), ("token_type_ids", "type_ids"),
                                      ("attention_mask", "attention_mask"))}
            hidden = model.run(["last_hidden_state"], inputs)[0]
            mask = inputs["attention_mask"].astype(np.float32)[:, :, None]
            vectors = (hidden * mask).sum(axis=1) / mask.sum(axis=1)
            result[ix] = vectors / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-9)
        return result
    return embed


def similarities(encode, documents, topics):
    """Separate topic-to-document and public seed-title-to-document retrieval."""
    queries = [t["query"] + " " + t["terms"] for t in topics] + [t["source"] for t in topics]
    vectors = encode(documents, "passage")
    return encode(queries, "query") @ vectors.T, vectors
