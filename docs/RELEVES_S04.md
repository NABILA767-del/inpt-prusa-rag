
# Relevé séance 4

Équipe : NABILA IMOUZAZ, ASMAA AANDADI, JIHANE BOUAZZA
Dépôt : https://github.com/NABILA767-del/inpt-prusa-rag
App en ligne : https://prusa-knowledge-assistant.streamlit.app/

## Bloc 1 · Observer et mesurer

Vérification de la section 1.1 :

langfuse 5.3.0 | mode cloud | Groq True | Pinecone True
Langfuse auth True

### §1 · Traces Langfuse (routeur et reranking désactivés)

| Question | rag_turn total | étape la plus lente (durée) | requête envoyée au retrieval | tokens d'entrée llm |
|---|---|---|---|---|
| acétone / plaque texturée | 3,81 s | retrieve (1,78 s) | « Comment restaurer l'adhérence d'une plaque PEI texturée ? » | 1k |
| Et sur une plaque lisse ? | 3,81 s | retrieve (1,78 s) | « Comment restaurer l'adhérence d'une plaque PEI lisse ? » | 1k |
| bonjour | 3,81 s | retrieve (1,78 s) | question inventée sur le sujet précédent | 1k |

Ce que la trace de « bonjour » montre : le message déclenche une reformulation à partir de l'historique ; le LLM invente une question sur le sujet précédent, le RAG cherche, répond et cite. C'est le défaut corrigé par le routeur au bloc 2.

### §2 · Retrieval

| mode | R@1 | R@5 | MRR | p50 ms |
|---|---|---|---|---|
| dense | 0.36 | 0.75 | 0.52 | 306 |
| bm25 | 0.43 | 0.64 | 0.53 | 27 |
| hybrid | 0.61 | 0.71 | 0.67 | 448 |

| Cas | id | rang dense / bm25 / hybrid | explication |
|---|---|---|---|
| la fusion aide | e02 | non trouvé / non trouvé / trouvé | hybride combine dense et BM25 et retrouve la preuve |
| la fusion dégrade | e03 | trouvé / non trouvé / moins bon | la fusion RRF a fait remonter un passage moins pertinent |
| personne ne trouve | e04 | non trouvé / non trouvé / non trouvé | le passage classé n°1 est un titre seul de 26 caractères |

> **Note :** les scores ci-dessus sont ceux du benchmark cloud (28 questions, E5-large, 480 passages). Le benchmark local de référence (27 questions, E5-small, 465 passages) donne des valeurs différentes. Comparer les tendances, pas les valeurs.

## Bloc 2 · Corriger le comportement

### §3 · Routeur

Score router_eval avec vos exemples : 11 / 11. Cas en échec : aucun.

Exemples few-shot ajoutés (sujet) : exemples sur un autre sujet que les cas de test.

Coût du routeur relevé dans Langfuse (étape route) : ~290 tokens d'entrée, ~50 tokens de sortie, ~250 ms.

« bonjour » avec le routeur : durée totale 0,16 s (contre 3,81 s au §1).

L'abstention reste imparfaite : le cas « Et sur une plaque texturée ? » montre qu'elle peut être trop prudente (route clarify). Le juge LLM est l'outil prévu pour repérer ce type de réponse.

### §4 · Citations et abstention

Capture « acétone » : seules les sources citées s'affichent ; badge cité sur les passages utilisés.

Capture « Bambu Lab X1 » : réponse « Information absente du corpus. », aucune source affichée.

Scores top-1 en mode dense :

| | min | max |
|---|---|---|
| questions trouvées au rang 1 | 0.84 | 0.89 |
| questions hors corpus (no_answer_top1_scores) | 0.84 | 0.89 |

Un seuil est-il possible ? Pourquoi : non, les deux plages se chevauchent. Chaque méthode a son échelle (cosinus borné, BM25 non borné, RRF dépend des rangs), donc aucun seuil unique ne se transpose.

L'abstention reste imparfaite sur e08 (la V1 inventait 10 °C au lieu de 80 °C ; la V2 s'abstient) et e10. Le juge LLM signale les réponses à relire.

## Bloc 3 · Améliorer et juger les réponses

### §5 · Reranking

Dans l'app (Dense + Reranking) : retrieve ~20 ms, rerank ~495 ms.

| Cas | id | rang avant → après | pourquoi |
|---|---|---|---|
| amélioré | e05 | 3 → 1 | le reranker remonte la bonne preuve |
| dégradé | e02 | 1 → 2 | le reranker a mis devant un passage moins pertinent |
| non réparé | e04 | absent → absent | la preuve n'est pas dans les 20 candidats |

Le reranking vaut-il +600 ms et un quota mensuel ? Oui pour les questions à fort enjeu où le top-1 compte ; non pour les usages à faible latence ou à gros volume.

### §6 · Réponses

Sortie de python -m eval.compare :

route_ok         changements : a01 ✓, a02 ✓, a03 ✓, c01 ✓, c02 ✓, c03 ✓, c04 ✓
abstain_ok       changements : e06 ✓, e08 ✗, e10 ✗
correct       0.66 → 0.71   en baisse : e05
faithful      0.89 → 0.89   en baisse : f05, t07

| id | verdict du juge | votre avis | d'accord ? |
|---|---|---|---|
| t07 | fidèle mais ajoute une recommandation absente des passages | le juge a raison | oui |
| f05 | fidèle mais incomplet | la réponse ne couvre pas toute la question | oui |
| e08 | correct mais non abstenu | la V2 s'abstient | oui |

t07 et e08 reposées dans l'app : non, le LLM n'est pas déterministe.

## Livraison

- PR : https://github.com/NABILA767-del/inpt-prusa-rag/pull/2
- CI : verte (41 s)
- Trace Langfuse venant de l'app déployée : oui

## 8. Points de vigilance

- **Région Langfuse.** L'URL de base est us.cloud.langfuse.com (région US), alors que le cours mentionne la région EU. Le corpus est technique et public, donc sans risque ici ; avec des données sensibles, il faudrait choisir la région EU, masquer les champs ou auto-héberger.
- **Clés.** La clé secrète Langfuse apparaît partiellement dans la fenêtre de création : elle est masquée dans ce rapport et ne doit figurer ni dans le dépôt ni dans une capture partagée. La clé publique n'est pas sensible.
- **Mesures non comparables.** Le benchmark cloud (28 questions, E5-large, 480 passages) diffère du benchmark local de référence (27 questions, E5-small, 465 passages) : comparer les tendances, pas les valeurs.
- **Latence.** La queue de latence de l'hybride (p95 ≈ 2,5 s en cloud) et le surcoût du reranking (0,5 à 0,6 s) pèsent sur l'expérience : à surveiller avec Langfuse.
- **Fiabilité de l'abstention.** Le cas « Et sur une plaque texturée ? » montre qu'une abstention peut être trop prudente ; le juge LLM est l'outil prévu pour repérer ce type de réponse.
- **Relevé.** Les relevés §1 à §6 du fichier RELEVES_S04.md sont complétés et commités avec les analyses chiffrées (reranking, verdicts du juge).

## Conclusion

La V2 améliore le routage (bonjour → chitchat), les citations (seules les sources citées s'affichent) et l'abstention. Elle coûte ~250 ms et ~290 tokens par message pour le routeur, et ~495 ms pour le reranking. Elle casse parfois la fidélité (t07) et l'abstention reste imparfaite sur e08 et e10.
