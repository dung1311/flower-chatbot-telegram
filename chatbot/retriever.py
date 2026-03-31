import os
import json
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

INDEX_FILE = "faiss_hoa.index"
METADATA_FILE = "faiss_metadata.json"
MODEL_NAME = "AITeamVN/Vietnamese_Embedding"

class FlowerRetriever:
    def __init__(self, index_file=INDEX_FILE, metadata_file=METADATA_FILE, model_name=MODEL_NAME):
        self.index_file = index_file
        self.metadata_file = metadata_file
        self.model_name = model_name
        
        self.index = None
        self.metadata = None
        self.model = None
        
        self._load_data()

    def _load_data(self):
        print(f"Dang load embedding model: {self.model_name}...")
        self.model = SentenceTransformer(self.model_name)
        self.model.max_seq_length = 2048
        print("Embeding model loaded!")

        if not os.path.exists(self.index_file) or not os.path.exists(self.metadata_file):
            raise FileNotFoundError(f"Không tìm thấy index hoặc metadata. Kiểm tra lại {self.index_file} và {self.metadata_file}")

        print(f"Dang load FAISS index tu {self.index_file}...")
        self.index = faiss.read_index(self.index_file)
        
        with open(self.metadata_file, "r", encoding="utf-8") as f:
            self.metadata = json.load(f)
            
        print(f"Da load {self.index.ntotal} vectors va {len(self.metadata)} ban ghi metadata.")

    def search(self, query: str, top_k: int = 5):
        if not query.strip():
            return []

        query_vec = self.model.encode(
            [query],
            normalize_embeddings=True,
            convert_to_numpy=True,
        ).astype(np.float32)

        scores, ids = self.index.search(query_vec, top_k)

        results = []
        for score, idx in zip(scores[0], ids[0]):
            if idx == -1:
                continue
            item = self.metadata[idx].copy()
            item["score"] = round(float(score), 4)
            results.append(item)

        return results

retriever_instance = None

def get_retriever():
    global retriever_instance
    if retriever_instance is None:
        retriever_instance = FlowerRetriever()
    return retriever_instance
