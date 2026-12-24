from pathlib import Path
import chromadb
from sentence_transformers import SentenceTransformer
import pandas as pd


class CourseVectorStore:
    def __init__(self, persist_dir: str = "./chroma_db", model_name: str = "all-MiniLM-L6-v2"):
        Path(persist_dir).mkdir(parents=True, exist_ok=True)
        self.model = SentenceTransformer(model_name)
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.collection = self.client.get_or_create_collection(name="course_catalog")

    def index_courses(self, df: pd.DataFrame) -> None:
        docs = [
            f"{row.title} ({row.level}). Covers: {row.skills_covered}. Needs: {row.skills_required}. Tags: {row.tags}"
            for row in df.itertuples()
        ]
        embeddings = self.model.encode(docs, normalize_embeddings=True).tolist()
        self.collection.upsert(
            ids=df["course_id"].astype(str).tolist(),
            documents=docs,
            embeddings=embeddings,
            metadatas=df.to_dict(orient="records"),
        )

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        query_vec = self.model.encode([query], normalize_embeddings=True).tolist()
        res = self.collection.query(query_embeddings=query_vec, n_results=top_k)
        out = []
        for meta, dist in zip(res["metadatas"][0], res["distances"][0]):
            item = dict(meta)
            item["semantic_score"] = round(max(0.0, 1.0 - float(dist)), 3)
            out.append(item)
        return out
    