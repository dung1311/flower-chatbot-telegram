import argparse
import json
import os
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

INPUT_FILE      = "hoa_data.json"
INDEX_FILE      = "faiss_hoa.index"
METADATA_FILE   = "faiss_metadata.json"
MODEL_NAME = "AITeamVN/Vietnamese_Embedding"

BATCH_SIZE = 32

def build_search_text(product: dict) -> str:
    parts = []

    if product.get("flower_name"):
        parts.append(product["flower_name"])
        parts.append(product["flower_name"])

    if product.get("flower_slogan"):
        parts.append(product["flower_slogan"])

    if product.get("categories"):
        parts.append(" ".join(product["categories"]))
    if product.get("tags"):
        parts.append(" ".join(product["tags"]))

    if product.get("flower_description"):
        parts.append(product["flower_description"])

    if product.get("promotions"):
        parts.append(" ".join(product["promotions"]))

    return " | ".join(parts)

def build_index(data: list[dict], model: SentenceTransformer) -> tuple:
    print(f"\nChuan bi {len(data)} san pham...")

    texts    = [build_search_text(p) for p in data]
    metadata = []

    for i, p in enumerate(data):
        metadata.append({
            "id":                  i,
            "url":                 p.get("url", ""),
            "flower_name":         p.get("flower_name", ""),
            "original_price":      p.get("original_price"),
            "discounted_price":    p.get("discounted_price"),
            "discount_percentage": p.get("discount_percentage"),
            "img_url":             p.get("img_url"),
            "categories":          p.get("categories", []),
            "tags":                p.get("tags", []),
            "promotions":          p.get("promotions", []),
            "flower_slogan":       p.get("flower_slogan", ""),
        })

    print(f"Dang encode van ban (model: {MODEL_NAME})...")
    embeddings = model.encode(
        texts,
        batch_size=BATCH_SIZE,
        show_progress_bar=True,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )

    dim = embeddings.shape[1]
    print(f"Embedding shape: {embeddings.shape}  (dim={dim})")

    index = faiss.IndexFlatIP(dim)
    index_with_id = faiss.IndexIDMap(index)
    ids = np.array(range(len(data)), dtype=np.int64)
    index_with_id.add_with_ids(embeddings.astype(np.float32), ids)

    return index_with_id, metadata


def save(index, metadata: list):
    faiss.write_index(index, INDEX_FILE)
    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)
    print("\nDa luu:")
    print(f"   - {INDEX_FILE}     ({index.ntotal} vectors)")
    print(f"   - {METADATA_FILE}  ({len(metadata)} records)")


def load(model: SentenceTransformer):
    index    = faiss.read_index(INDEX_FILE)
    with open(METADATA_FILE, encoding="utf-8") as f:
        metadata = json.load(f)
    return index, metadata

def search(query: str, index, metadata: list, model: SentenceTransformer, top_k: int = 5):
    query_vec = model.encode(
        [query],
        normalize_embeddings=True,
        convert_to_numpy=True,
    ).astype(np.float32)

    scores, ids = index.search(query_vec, top_k)

    results = []
    for score, idx in zip(scores[0], ids[0]):
        if idx == -1:
            continue
        item = metadata[idx].copy()
        item["score"] = round(float(score), 4)
        results.append(item)

    return results


def print_results(results: list):
    print(f"\n{'-'*60}")
    for i, r in enumerate(results, 1):
        print(f"\n#{i}  [{r['score']:.4f}]  {r['flower_name']}")
        print(f"     Price: {r['discounted_price'] or r['original_price']}  {r['discount_percentage'] or ''}")
        print(f"     Categories: {', '.join(r['categories'])}")
        print(f"     URL: {r['url']}")
        if r.get("flower_slogan"):
            print(f"     Slogan: {r['flower_slogan'][:100]}...")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--search",  action="store_true", help="Chạy interactive search")
    parser.add_argument("--rebuild", action="store_true", help="Rebuild index dù đã tồn tại")
    parser.add_argument("--query",   type=str,            help="Search 1 câu rồi thoát")
    parser.add_argument("--top_k",   type=int, default=5, help="Số kết quả trả về (default: 5)")
    args = parser.parse_args()

    print(f"Dang load model: {MODEL_NAME} ...")
    model = SentenceTransformer(MODEL_NAME)
    model.max_seq_length = 2048
    print("Model loaded!")

    need_build = args.rebuild or not os.path.exists(INDEX_FILE)

    if need_build:
        if not os.path.exists(INPUT_FILE):
            raise FileNotFoundError(
                f"Không tìm thấy '{INPUT_FILE}'. "
                "Hãy chạy crawler_hoa.py trước để tạo file dữ liệu."
            )
        with open(INPUT_FILE, encoding="utf-8") as f:
            data = json.load(f)
        print(f"Doc {len(data)} san pham tu {INPUT_FILE}")

        index, metadata = build_index(data, model)
        save(index, metadata)
    else:
        print(f"Load index co san tu {INDEX_FILE} ...")
        index, metadata = load(model)
        print(f"Da load {index.ntotal} vectors")

    if args.query:
        results = search(args.query, index, metadata, model, args.top_k)
        print_results(results)
        return

    if args.search:
        print("\nInteractive Search (nhap 'q' de thoat)")
        while True:
            query = input("\nNhap tu khoa tim kiem: ").strip()
            if query.lower() in ("q", "quit", "exit"):
                break
            if not query:
                continue
            results = search(query, index, metadata, model, args.top_k)
            print_results(results)


if __name__ == "__main__":
    main()