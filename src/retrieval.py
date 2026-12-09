"""RAG retrieval over the combined corpus of the three restaurants.
Corpus -> chunks (one chunk per menu item, hours, delivery, promotions, FAQ entry) -> BM25 ranking."""
import json, math, os
from collections import Counter
from .language import canonical_tokens, clean

DATA = os.path.join(os.path.dirname(__file__), "..", "data")

def load_restaurants():
    idx = json.load(open(os.path.join(DATA, "restaurants.json"), encoding="utf-8"))
    return {r["id"]: json.load(open(os.path.join(DATA, r["file"]), encoding="utf-8")) for r in idx}

SIZE_FR = {"small": "petite", "medium": "moyenne", "large": "grande", "standard": "prix unique"}

def build_chunks(restaurants):
    """Each chunk = dict(text, restaurant, kind, item) ; text is French and contains the facts."""
    chunks = []
    for rid, r in restaurants.items():
        nm = r["name"]
        for m in r["menu"]:
            prices = ", ".join(f"{SIZE_FR[s]} {p} DA" for s, p in m["sizes"].items())
            txt = (f"{nm} - {m['name']} ({m['category']}). Prix: {prices}. "
                   f"Ingrédients: {', '.join(m['ingredients'])}. Allergènes: {', '.join(m['allergens']) or 'aucun'}.")
            chunks.append(dict(text=txt, restaurant=rid, kind="item", item=m["id"], data=m))
        h = "; ".join(f"{d}: {t}" for d, t in r["opening_hours"].items())
        chunks.append(dict(text=f"{nm} - Horaires d'ouverture. {h}.", restaurant=rid, kind="horaires", item=None, data=r["opening_hours"]))
        z = "; ".join(f"{d['zone']} {d['charge']} DA" for d in r["delivery_zones"])
        chunks.append(dict(text=f"{nm} - Livraison, zones et frais de livraison: {z}.", restaurant=rid, kind="livraison", item=None, data=dict(zones=r["delivery_zones"], promos=r["promotions"])))
        p = " ".join(x["description"] for x in r["promotions"])
        chunks.append(dict(text=f"{nm} - Promotions: {p}", restaurant=rid, kind="promotion", item=None, data=r["promotions"]))
        for q in r["faq"]:
            chunks.append(dict(text=f"{nm} - FAQ. {q['question']} {q['answer']}", restaurant=rid, kind="faq", item=None, data=q))
    return chunks

def index_tokens(chunk):
    """Tokens used to index a chunk: the French text plus a 'kind' keyword so that intent words match."""
    kind_words = {"item": "prix ingredients allergenes", "horaires": "horaires", "livraison": "livraison",
                  "promotion": "promotion", "faq": "paiement"}[chunk["kind"]]
    t = canonical_tokens(chunk["text"] + " " + kind_words)
    t += ["resto" + chunk["restaurant"]] * 2
    return t

class Retriever:
    """Plain BM25 (k1=1.5, b=0.75) written by hand, no library."""
    def __init__(self, chunks):
        self.chunks = chunks
        self.docs = [Counter(index_tokens(c)) for c in chunks]
        self.len = [sum(d.values()) for d in self.docs]
        self.avg = sum(self.len) / len(self.len)
        df = Counter(t for d in self.docs for t in d)
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, question, k=5):
        q = set(canonical_tokens(question))
        scores = []
        for i, d in enumerate(self.docs):
            s = 0.0
            for t in q:
                if t in d:
                    tf = d[t]
                    s += self.idf[t] * tf * 2.5 / (tf + 1.5 * (0.25 + 0.75 * self.len[i] / self.avg))
            scores.append((s, i))
        scores.sort(reverse=True)
        return [self.chunks[i] for s, i in scores[:k] if s > 0]
