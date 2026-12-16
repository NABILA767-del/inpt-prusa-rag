"""Orchestration d'un tour ; l'historique appartient à l'appelant, pas au modèle."""
from time import perf_counter
from rag.generation import rag_answer

SYSTEM_REWRITE = """Reformule la dernière question en une question autonome pour une recherche documentaire.
Résous les références implicites à partir de l'historique, sans inventer de faits.
Si c'est un nouveau sujet ou une question déjà autonome, conserve-la.
Retourne seulement la question, sans y répondre."""


def rewrite_question(question, history, llm):
    if not history:
        return question, {}
    messages = [{"role": "system", "content": SYSTEM_REWRITE}] + history[-6:] + [
        {"role": "user", "content": question}]
    text, usage = llm.ask_llm(messages, max_tokens=512, temperature=0)
    return text.strip('"').strip() or question, usage

def rag_turn(question, history, retriever, llm, top_k=5, mode="hybrid", authority=None, rewrite=True):
    start = perf_counter()
    standalone, rewrite_usage = rewrite_question(question, history, llm) if rewrite else (question, {})
    after_rewrite = perf_counter()
    hits = retriever.retrieve(standalone, top_k, mode, authority)
    after_search = perf_counter()
    answer, answer_usage = rag_answer(standalone, hits, llm)
    after_answer = perf_counter()
    new_history = history + [{"role": "user", "content": question},
                             {"role": "assistant", "content": answer}]
    return {"answer": answer, "hits": hits, "standalone": standalone, "history": new_history[-6:],
            "diagnostics": {"rewrite_ms": round(1000*(after_rewrite-start)),
                            "retrieval_ms": round(1000*(after_search-after_rewrite)),
                            "generation_ms": round(1000*(after_answer-after_search)),
                            "rewrite_usage": rewrite_usage, "answer_usage": answer_usage}}
