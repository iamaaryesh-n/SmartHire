from app.services.embeddings import get_embedder

e = get_embedder()
v = e.embed(["python backend developer", "fastapi and sql engineer", "pastry chef"])
print("dim", e.dim, "related", float(v[0] @ v[1]), "unrelated", float(v[0] @ v[2]))
