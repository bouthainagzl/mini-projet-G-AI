"""Assistant = question answering (RAG or direct prompt) + ordering sessions.
Two interchangeable "readers" turn context into an answer:
  - 'ollama': a local open LLM (used automatically when an Ollama server is running)
  - 'rules' : deterministic extractive fallback (used when no LLM is available - nothing is pretended)"""
import json, re, urllib.request
from .language import clean, has, contains_phrase, detect_language, MENU_SPELL, REST_SPELL, ZONE_SPELL
from .retrieval import load_restaurants, build_chunks, Retriever, SIZE_FR
from .order_manager import OrderSession

OLLAMA_URL = "http://localhost:11434"
SPELLC = {clean(k): v for k, v in MENU_SPELL.items()}
L = {  # labels for the rules reader
 "fr": dict(price="Prix", ing="Ingrédients", all="Allergènes", none="aucun", at="chez", unit="DA", hours="Horaires", deliv="Livraison", promo="Promotions", nf="Je n'ai pas trouvé cette information dans les menus des pizzerias.", size=dict(small="petite", medium="moyenne", large="grande", standard="prix unique")),
 "ar": dict(price="السعر", ing="المكونات", all="الحساسية", none="والو", at="عند", unit="دج", hours="الأوقات", deliv="التوصيل", promo="العروض", nf="ما لقيتش هاد المعلومة في منيو البيتزيريات.", size=dict(small="صغيرة", medium="متوسطة", large="كبيرة", standard="سعر واحد")),
 "arz": dict(price="Prix", ing="Makounat", all="Allergènes", none="walou", at="3and", unit="DA", hours="Horaires", deliv="Tawsil", promo="Promotions", nf="Ma lqitch had l'information f les menus.", size=dict(small="sghira", medium="mwasta", large="kbira", standard="prix unique")),
}

def ollama_models():
    try:
        with urllib.request.urlopen(OLLAMA_URL + "/api/tags", timeout=1) as r:
            return [m["name"] for m in json.load(r)["models"]]
    except Exception:
        return []

def ollama_generate(prompt, model):
    body = json.dumps({"model": model, "prompt": prompt, "stream": False, "options": {"temperature": 0}}).encode()
    req = urllib.request.Request(OLLAMA_URL + "/api/generate", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)["response"].strip()

PROMPT = """Tu es l'assistant de trois pizzerias de Batna. Réponds à la question du client uniquement avec le CONTEXTE ci-dessous.
Règles : n'invente jamais un produit, un prix, un ingrédient, une promotion ou des frais de livraison. Ne calcule aucun total.
Si l'information n'est pas dans le contexte, dis que tu ne la trouves pas. Réponds dans la langue du client (français, darja en arabe, ou arabizi).

CONTEXTE:
{context}

QUESTION: {question}
RÉPONSE:"""

class Assistant:
    def __init__(self, backend="auto", model="qwen2.5:7b"):
        self.restaurants = load_restaurants()
        self.chunks = build_chunks(self.restaurants)
        self.retriever = Retriever(self.chunks)
        self.model = model
        if backend == "auto":
            models = ollama_models()
            if models:
                self.model = model if model in models else models[0]
                backend = "ollama"
            else:
                backend = "rules"
        self.backend = backend            # 'rules' or 'ollama' : always reported in the UI and in the results

    # ---------- question answering ----------
    def get_context(self, question, mode="rag", k=5):
        """RAG: top-k chunks of the combined corpus.  Direct: every chunk of the three menus, no retrieval."""
        return self.retriever.search(question, k) if mode == "rag" else list(self.chunks)

    def answer_question(self, question, mode="rag", restaurant_id=None):
        context = self.get_context(question, mode)
        if self.backend == "ollama":
            ctx_text = "\n".join(c["text"] for c in context)
            if restaurant_id: ctx_text = f"(Le client est en train de commander chez {self.restaurants[restaurant_id]['name']})\n" + ctx_text
            answer = ollama_generate(PROMPT.format(context=ctx_text, question=question), self.model)
        else:
            answer = self.rules_reader(question, context, restaurant_id)
        return dict(answer=answer, context=context, backend=self.backend, mode=mode)

    def rules_reader(self, question, chunks, preferred=None):
        """Extractive fallback: reads only the facts of the chunks it is given and formats them. No generation."""
        n = clean(question); lang = detect_language(question); lang = "fr" if lang == "mixed" else lang; T = L[lang]
        want = {k for k in ("prix", "ingredients", "allergenes", "horaires", "livraison", "promotion", "paiement") if has(n, k)}
        sizes = [s for s in ("small", "medium", "large") if has(n, s)]
        rests = [rid for rid, sp in REST_SPELL.items() if any(contains_phrase(n, clean(x)) for x in sp)] or ([preferred] if preferred else [])
        cs = [c for c in chunks if not rests or c["restaurant"] in rests]
        names = set()
        for c in cs:
            if c["kind"] != "item": continue
            nm = clean(c["data"]["name"])
            if any(contains_phrase(n, clean(p)) for p in [nm] + c["data"]["aliases"] + SPELLC.get(nm, [])): names.add(nm)
        for nm in list(names):          # a longer matched name hides a shorter one ("poulet" vs "poulet bbq")
            if any(nm != o and nm in o for o in names): names.discard(nm)
        rname = lambda c: self.restaurants[c["restaurant"]]["name"]
        lines = []
        item_chunks = [c for c in cs if c["kind"] == "item" and clean(c["data"]["name"]) in names]
        if item_chunks:
            for c in item_chunks:
                m = c["data"]; parts = []
                show_ing = "ingredients" in want; show_all = "allergenes" in want
                if "prix" in want or not (show_ing or show_all):
                    prices = {s: p for s, p in m["sizes"].items() if not sizes or s in sizes} or m["sizes"]
                    parts.append(f"{T['price']}: " + ", ".join(f"{T['size'][s]} {p} {T['unit']}" for s, p in prices.items()))
                if show_ing: parts.append(f"{T['ing']}: " + ", ".join(m["ingredients"]))
                if show_all: parts.append(f"{T['all']}: " + (", ".join(m["allergens"]) or T["none"]))
                lines.append(f"{m['name']} {T['at']} {rname(c)} — " + " | ".join(parts))
        elif "promotion" in want:
            for c in [c for c in cs if c["kind"] == "promotion"]:
                lines.append(f"{T['promo']} — {rname(c)}: " + " ".join(p["description"] for p in c["data"]))
        elif "horaires" in want:
            day = "vendredi" if any(contains_phrase(n, clean(x)) for x in ("vendredi", "jem3a", "الجمعة")) else None
            for c in [c for c in cs if c["kind"] == "horaires"]:
                hrs = {d: t for d, t in c["data"].items() if not day or day in d}
                lines.append(f"{T['hours']} — {rname(c)}: " + "; ".join(f"{d} {t}" for d, t in hrs.items()))
        elif "livraison" in want:
            zone = next((z for z, sp in ZONE_SPELL.items() if any(contains_phrase(n, clean(x)) for x in sp)), None)
            for c in [c for c in cs if c["kind"] == "livraison"]:
                zs = [z for z in c["data"]["zones"] if not zone or z["zone"] == zone]
                if zone and not zs: lines.append(f"{rname(c)}: {zone} ✗"); continue
                free = " ".join(p["description"] for p in c["data"]["promos"] if p["type"] == "free_delivery_above")
                lines.append(f"{T['deliv']} — {rname(c)}: " + ", ".join(f"{z['zone']} {z['charge']} {T['unit']}" for z in zs) + (f". {free}" if free else ""))
        else:
            faq = [c for c in cs if c["kind"] == "faq"][:2]
            for c in faq: lines.append(f"{rname(c)}: {c['data']['question']} {c['data']['answer']}")
        return "\n".join(lines) if lines else T["nf"]

    # ---------- ordering ----------
    def new_session(self, restaurant_id):
        sess = OrderSession(self.restaurants[restaurant_id])
        sess.qa = lambda q: self.answer_question(q, "rag", restaurant_id)["answer"]
        return sess

    def chat(self, session, message):
        return session.handle(message)
