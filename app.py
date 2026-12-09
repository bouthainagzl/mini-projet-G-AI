"""Streamlit demo:  streamlit run app.py"""
import json
import pandas as pd
import streamlit as st
from src.assistant import Assistant

st.set_page_config(page_title="Pizzeria Assistant - Batna", page_icon="🍕", layout="wide")
# Arabic text is shown right-to-left automatically, French left-to-right
st.markdown("<style>[data-testid='stChatMessage'] p, [data-testid='stChatMessage'] li{unicode-bidi:plaintext;text-align:start;}</style>", unsafe_allow_html=True)

@st.cache_resource
def get_assistant():
    return Assistant()          # uses Ollama if a server is running, otherwise the documented rules fallback

A = get_assistant()
names = {rid: r["name"] for rid, r in A.restaurants.items()}

with st.sidebar:
    st.title("🍕 Pizzeria Assistant")
    rid = st.selectbox("Pizzeria", list(names), format_func=lambda k: names[k])
    if st.button("Nouvelle commande"):
        st.session_state.pop("session", None)
    mode = f"LLM local ({A.model})" if A.backend == "ollama" else "mode règles (aucun LLM détecté)"
    st.caption(f"Moteur de réponse : {mode}")

# one order session per restaurant choice
if st.session_state.get("rid") != rid or "session" not in st.session_state:
    st.session_state.rid = rid
    st.session_state.session = A.new_session(rid)
    st.session_state.history = [("assistant", f"Bonjour ! Bienvenue chez {names[rid]}. Posez une question sur le menu ou commandez (français, darja, arabizi).")]
    st.session_state.last = None
S, R = st.session_state.session, A.restaurants[rid]

left, right = st.columns([3, 2])
with left:
    st.subheader("Conversation")
    for role, text in st.session_state.history:
        with st.chat_message(role): st.markdown(text)
    msg = st.chat_input("Votre message / رسالتك")
    if msg:
        st.session_state.history.append(("user", msg))
        res = A.chat(S, msg)
        st.session_state.history.append(("assistant", res["reply"]))
        st.session_state.last = res
        st.rerun()

with right:
    tab_basket, tab_menu = st.tabs(["🧺 Panier", "📋 Menu"])
    with tab_basket:
        tot = S.totals()
        if not tot["lines"]: st.info("Le panier est vide.")
        else:
            st.table(pd.DataFrame([dict(Article=l["name"], Taille=l["size"], Quantité=l["quantity"], **{"Prix (DA)": l["price"]}) for l in tot["lines"]]))
            st.write(f"Sous-total : **{tot['subtotal']} DA**")
            if tot["discount"]: st.write(f"Réduction : **-{tot['discount']} DA**")
            st.write("Livraison : " + ("**—** (adresse manquante)" if tot["delivery_charge"] is None else ("**gratuite**" if tot["delivery_charge"] == 0 else f"**{tot['delivery_charge']} DA**")))
            st.metric("Total", f"{tot['total']} DA")
        ready = S.awaiting() == "confirm"
        if st.button("✅ Confirmer la commande", disabled=not ready, type="primary"):
            res = S.confirm(); st.session_state.history.append(("assistant", res["reply"])); st.session_state.last = res; st.rerun()
        if S.status == "confirmed": st.success("Commande confirmée.")
        if S.status == "cancelled": st.warning("Commande annulée.")
        with st.expander("Ticket JSON (validé par Pydantic)"):
            st.json(S.ticket_dict())
    with tab_menu:
        st.caption(f"{R['address']} · " + " · ".join(f"{d}: {t}" for d, t in R["opening_hours"].items()))
        rows = [dict(ID=m["id"], Article=m["name"], Ingrédients=", ".join(m["ingredients"]), Prix=" / ".join(f"{k[0].upper() if k!='standard' else ''}{p}" for k, p in m["sizes"].items()), Allergènes=", ".join(m["allergens"])) for m in R["menu"]]
        st.dataframe(pd.DataFrame(rows), hide_index=True)
        st.caption("Prix en DA — P = petite, M = moyenne, G = grande (L)")
        st.write("**Livraison :** " + ", ".join(f"{z['zone']} {z['charge']} DA" for z in R["delivery_zones"]))
        st.write("**Promotions :** " + " ".join(p["description"] for p in R["promotions"]))
