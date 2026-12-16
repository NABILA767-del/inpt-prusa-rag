"""Interface pédagogique. Les algorithmes restent dans rag/ ; ce fichier ne fait que l'affichage."""
import sys
from pathlib import Path

# Ajouter la racine du projet au sys.path (nécessaire sur Streamlit Cloud)
sys.path.append(str(Path(__file__).resolve().parent))

import streamlit as st
from config import Settings, ROOT
from rag.store import connect
from rag.retrieval import Retriever
from rag.generation import LLM
from rag.conversation import rag_turn

VERSION = "RAG v1"   # étiquette affichée dans le bandeau
EXAMPLES = ["Peut-on nettoyer une plaque texturée avec de l'acétone ?",
            "Comment calibrer la première couche de ma MK3S+ ?",
            "Que s'est-il passé dans l'incident OctoPrint #5201 ?"]
AUTHORITIES = {"Toutes": None, "Constructeur": "manufacturer", "Communauté": "community"}


@st.cache_resource(show_spinner="Chargement du modèle et de l'index…")
def resources(settings):
    """Créé une seule fois par processus, partagé par toutes les sessions."""
    store = connect(settings)
    if not store.exists():
        store.close()
        raise ValueError("Index absent : exécuter python -m rag.ingestion")
    return Retriever(store), LLM(settings.groq_key, settings.model)


# --- Page et style --------------------------------------------------------
st.set_page_config(page_title="INPT | Assistant Prusa", page_icon=str(ROOT / "assets" / "inpt_logo.png"),
                   layout="centered")
st.markdown(f"<style>{(ROOT / 'assets' / 'style.css').read_text(encoding='utf-8')}</style>",
            unsafe_allow_html=True)
st.logo(str(ROOT / "assets" / "inpt_logo.png"), size="large")

# Force la lecture des Secrets Streamlit s'ils existent (en local, .env suffit).
try:
    st.secrets.to_dict()
except FileNotFoundError:
    pass
settings = Settings.load()
import os
st.write("DEBUG RAG_MODE env:", os.getenv("RAG_MODE"))
st.write("DEBUG settings.mode:", settings.mode)
st.write("DEBUG PINECONE_INDEX:", os.getenv("PINECONE_INDEX"))
st.write("DEBUG GROQ_KEY présent:", bool(os.getenv("GROQ_API_KEY")))

try:
    retriever, llm = resources(settings)
    n_passages = retriever.store.count()
except Exception as exc:
    import traceback
    st.error(f"ERREUR COMPLÈTE : {type(exc).__name__}: {exc}")
    st.code(traceback.format_exc())
    st.stop()

# Historique propre à chaque onglet du navigateur (session), jamais partagé.
if "turns" not in st.session_state:
    st.session_state.history = []   # ce que voit le LLM (6 derniers messages)
    st.session_state.turns = []     # ce qu'affiche l'interface (tout)

# --- Barre latérale : réglages de recherche --------------------------------
with st.sidebar:
    st.subheader("Recherche")
    mode = st.segmented_control("Méthode", ["hybrid", "dense", "bm25"], default="hybrid",
                                format_func={"hybrid": "Hybride", "dense": "Dense", "bm25": "BM25"}.get)
    top_k = st.slider("Nombre de passages (top-k)", 1, 10, 5)
    source = st.selectbox("Sources", list(AUTHORITIES))
    rewrite = st.toggle("Reformuler les questions de suivi", value=True)
    st.caption("Les réglages s'appliquent au prochain message.")

    if st.button("Nouvelle conversation", icon=":material/add_comment:", use_container_width=True):
        st.session_state.history, st.session_state.turns = [], []
        st.rerun()

    st.divider()
    st.caption(f":material/dns: Mode {settings.mode} · {settings.collection}  \n"
               f":material/database: {n_passages} passages indexés  \n"
               f":material/smart_toy: {settings.model}")

# --- Bandeau ----------------------------------------------------------------
st.markdown(f"""<div class="hero">
  <div class="hero-title">Prusa Knowledge Assistant</div>
  <div class="hero-sub">Master Data &amp; IA · Industrialisation des RAGs</div>
  <div class="hero-tags"><span>{VERSION}</span><span>● {settings.mode.capitalize()}</span>
  <span>{n_passages} passages</span></div>
</div>""", unsafe_allow_html=True)


def show_turn(turn, question, result):
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        st.markdown(result["answer"] or "_Réponse vide du modèle. Consulter les diagnostics._")
        # Une source par document, dans l'ordre de la recherche ; lien seulement si l'URL est publique.
        sources = {}
        for hit in result["hits"]:
            sources.setdefault(hit["title"], hit.get("source_url") or "")
        if sources:
            st.caption("**Sources :** " + " · ".join(
                f"[{t}]({u})" if u.startswith("https://") else t for t, u in sources.items()))
        with st.expander("Passages et diagnostics", icon=":material/search:"):
            st.caption(f"Requête recherchée : *{result['standalone']}*")
            st.json(result["diagnostics"], expanded=False)
            for i, hit in enumerate(result["hits"], 1):
                with st.container(border=True):
                    st.markdown(f"**[{i}] {hit['title']}**")
                    st.caption(f"{hit['doc_id']} · {hit['location']} · {hit['authority']} · score {hit['score']:.4f}")
                    st.text_area("Passage", hit["text"], height=130, disabled=True,
                                 key=f"passage_{turn}_{i}", label_visibility="collapsed")


# --- Conversation -------------------------------------------------------------
for turn, (question, result) in enumerate(st.session_state.turns):
    show_turn(turn, question, result)

question = st.chat_input("Posez votre question sur Prusa ou OctoPrint…", max_chars=1500)

if not st.session_state.turns and not question:
    st.markdown("##### Exemples de questions")
    for example in EXAMPLES:
        if st.button(example, icon=":material/arrow_forward:", use_container_width=True):
            question = example

if question:
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Recherche et génération…"):
                result = rag_turn(question, st.session_state.history, retriever, llm, top_k,
                                  mode or "hybrid", AUTHORITIES[source], rewrite)
        except Exception as exc:
            st.error(f"Requête échouée ({type(exc).__name__}). Vérifier les quotas, la connexion et les secrets.")
            st.stop()
    st.session_state.history = result["history"]
    st.session_state.turns.append((question, result))
    st.rerun()
