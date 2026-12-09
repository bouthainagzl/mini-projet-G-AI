# Pizzeria Ordering Assistant (Batna) - University mini-project 1

Text assistant that answers menu questions (RAG over three fictional pizzerias of Batna) and takes complete orders
in French, Algerian Darja (Arabic script), Arabizi and mixed messages. It produces a **validated JSON ticket** and an **exact total computed by Python code** (never by a language model).

## Main features
- Menu question answering (ingredients, allergens, sizes, prices, opening hours, delivery zones/charges, promotions, FAQ) with **RAG across the 3 restaurants**.
- Multi-turn ordering: asks for the missing size, quantity, address and telephone number.
- Modifications: "en fait deux", "sans oignon", "enlève la boisson" and Darja equivalents.
- Basket validated with **Pydantic**; products, sizes or ingredients that are not on the menu are **refused**.
- Totals, promotions and delivery charges computed in `src/pricing.py`.
- Recap + **explicit confirmation** required before the order is validated.
- RAG vs Direct-prompt experiment on the same 15 questions; automatic evaluation; Streamlit demo.

## Architecture
```
message -> language.py (normalise FR / Darja / Arabizi into canonical keywords)
   |-- question -> retrieval.py (BM25 over the combined corpus) -> reader -> answer
   |                                  reader = Ollama LLM if a server is running, otherwise the rules fallback
   `-- order    -> order_manager.py (state machine) -> pricing.py (totals) -> validation.py (Pydantic) -> JSON ticket
```
| Folder | Content |
|---|---|
| `data/` | 3 restaurants (JSON): menu, sizes, prices in DA, allergens, hours, delivery zones, promotions, FAQ |
| `tests/` | `test_set.json` / `test_set.csv` (30 cases, written BEFORE the system) and `test_system.py` |
| `src/` | `assistant.py`, `retrieval.py`, `order_manager.py`, `pricing.py`, `validation.py`, `language.py`, `evaluation.py` |
| `results/` | `metrics.json`, `evaluation_results.csv`, `failure_analysis.md`, `results_sheet.pdf`, `presentation.pptx` |

## Technical choices
- **Python + Pydantic + Streamlit only** (3 small dependencies). No paid API, no external database, no model download.
- **BM25 written by hand** (about 30 lines): simple to explain and enough for a 54-item corpus. A canonical keyword layer makes Darja/Arabizi/Arabic-script questions match the French chunks.
- **Ordering is deterministic Python** (lexicon + state machine) so that every price and every refusal is predictable.
- **LLM: optional.** If an Ollama server is running, `Assistant()` uses it automatically (`ollama pull qwen2.5:7b` for example) for question answering; otherwise it runs the documented **rules-based fallback**. The app and `metrics.json` always state which one was used. **No LLM was available when the figures below were produced, so no LLM was used for them.**

## Installation and launch (3 commands)
```
pip install -r requirements.txt
python -m src.evaluation          # runs the whole test set, writes results/
streamlit run app.py              # demo interface
```
Tests: `python -m unittest tests.test_system -v`.
With a local LLM: `ollama pull qwen2.5:7b` then `python -m src.evaluation --backend ollama` repeats the RAG vs Direct experiment with a real model.

## Results (real run, backend = `rules`, see `results/metrics.json`)
| Measurement | Result |
|---|---|
| Answer accuracy - RAG | 15/15 = 100.0% |
| Answer accuracy - Direct prompt | 15/15 = 100.0% (same rules reader on the full corpus) |
| Exact orders | 14/15 = 93.3% |
| Invented prices (target 0) | 0 |
| Assistant turns with the right next question / refusal | 68/70 |
| Average context per question | RAG 720 chars (~180 tokens) vs Direct 11374 chars (~2844 tokens), x15.8 |

**RAG vs Direct, honestly:** with the rules reader both reach 100.0%, so this run does **not** show that either is more accurate. The measured difference is the context size (Direct sends about 15.8 times more text). The three menus (~2844 tokens) still fit in an LLM prompt, so RAG is not *required* at this size; it becomes necessary when the corpus grows. The accuracy comparison with a real LLM must be run with `--backend ollama`.

Failed test of the main set: OR13. Three failure analyses (one from the main set, two scenarios run separately) are in `results/failure_analysis.md`.

## Limitations
- The test set and the lexicon were written by the same author, so the figures are optimistic compared with real customers' messages.
- Rules-based language understanding: unknown spellings, plurals (`grandes`), typos and unseen formulations fail (see OR13).
- No *replace* action, no ranking questions ("cheapest pizza"), delivery only (no pick-up), one restaurant per order.
- Fictional data only; no real customer data.

## AI assistance declaration
This project's code, data, tests and documents were written with the help of an AI assistant (Claude, Anthropic). The student must be able to explain every part of it.
