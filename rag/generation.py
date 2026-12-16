"""Appels Groq et construction du prompt ; aucune dépendance à Streamlit."""
SYSTEM_RAG = """Tu es un assistant documentaire sur Prusa et OctoPrint.
Réponds en français à partir des extraits fournis uniquement.
Cite les numéros des passages utilisés sous la forme [1], [2], etc.
Distingue les instructions constructeur des observations communautaires.
Si les extraits ne suffisent pas, dis que l'information est absente du corpus.
N'invente ni valeur, ni procédure, ni référence."""


def format_context(hits):
    blocks = []
    for i, hit in enumerate(hits, 1):
        blocks.append(f"[{i}] {hit['doc_id']} | {hit['location']} | {hit['authority']}\n{hit['text']}")
    return "\n\n".join(blocks)


class LLM:
    def __init__(self, key, model):
        from groq import Groq
        if not key:
            raise ValueError("Configurer GROQ_API_KEY")
        self.client = Groq(api_key=key, timeout=30, max_retries=0)
        self.model = model

    def ask_llm(self, messages, max_tokens=1024, temperature=0.2):
        response = self.client.chat.completions.create(model=self.model, messages=messages,
            max_tokens=max_tokens, temperature=temperature)
        usage = response.usage
        return ((response.choices[0].message.content or "").strip(),
                {"input_tokens": usage.prompt_tokens if usage else 0,
                 "output_tokens": usage.completion_tokens if usage else 0,
                 "finish_reason": response.choices[0].finish_reason})

def rag_answer(question, hits, llm):
    if not hits:
        return "Je ne dispose pas de cette information dans les passages retrouvés.", {}
    messages = [{"role": "system", "content": SYSTEM_RAG},
                {"role": "user", "content": f"EXTRAITS :\n{format_context(hits)}\n\nQUESTION :\n{question}"}]
    return llm.ask_llm(messages)
