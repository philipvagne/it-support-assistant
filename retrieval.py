from pathlib import Path

EMBED_MODEL = "gemini-embedding-2"
LIMIT = 0.70


def embed(client, text):
    result = client.models.embed_content(model=EMBED_MODEL, contents=text)
    return result.embeddings[0].values


def similarity(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    length_a = sum(x * x for x in a) ** 0.5
    length_b = sum(y * y for y in b) ** 0.5
    return dot / (length_a * length_b)


def load_guides(client):
    """Read and embed every guide."""
    guides = []
    for path in (Path(__file__).parent / "guides").glob("*.md"):
        text = path.read_text(encoding="utf-8")
        title = text.splitlines()[0].lstrip("# ")
        guides.append({"title": title, "text": text,
                       "vector": embed(client, "title: none | text: " + text)})
    return guides


def rank_guides(client, guides, question):
    """Return the guides sorted by similarity, and True if the best one reaches LIMIT."""
    vector = embed(client, "task: search result | query: " + question)
    ranked = sorted(guides, key=lambda g: similarity(vector, g["vector"]), reverse=True)
    return ranked, similarity(vector, ranked[0]["vector"]) >= LIMIT
