# Relevé séance 4

Équipe :
Dépôt :
App en ligne :

Remplissez au fur et à mesure. Des chiffres et des observations, pas de paraphrase du TP.

# Bloc 1 · Observer et mesurer

Vérification de la section 1.1 (copier les deux lignes affichées) :

```
```

## §1 · Traces Langfuse (routeur et reranking désactivés)

| Question | `rag_turn` total | étape la plus lente (durée) | requête envoyée au retrieval | tokens d'entrée `llm` |
|---|---|---|---|---|
| acétone / plaque texturée | | | | |
| Et sur une plaque lisse ? | | | | |
| bonjour | | | | |

Ce que la trace de « bonjour » montre :

## §2 · Retrieval

`python -m eval.retrieval_eval`

| mode | R@1 | R@5 | MRR | p50 ms |
|---|---|---|---|---|
| dense | | | | |
| bm25 | | | | |
| hybrid | | | | |

| Cas | id | rang dense / bm25 / hybrid | explication |
|---|---|---|---|
| la fusion aide | | | |
| la fusion dégrade | | | |
| personne ne trouve | | | |

# Bloc 2 · Corriger le comportement

## §3 · Routeur

Score `router_eval` avec vos exemples : ____ / 11. Cas en échec :

Exemples few-shot ajoutés (sujet) :

Coût du routeur relevé dans Langfuse (étape `route`) : ____ tokens d'entrée, ____ tokens de sortie, ____ ms.

« bonjour » avec le routeur : durée totale ____ s (contre ____ s au §1).

## §4 · Citations et abstention

Capture « acétone » (sources affichées vs passages retrouvés) :

Capture « Bambu Lab X1 » (abstention, aucune source) :

Scores top-1 en mode dense (`eval/results/retrieval_baseline_local.json`) :

| | min | max |
|---|---|---|
| questions trouvées au rang 1 | | |
| questions hors corpus (`no_answer_top1_scores`) | | |

Un seuil est-il possible ? Pourquoi :

# Bloc 3 · Améliorer et juger les réponses

## §5 · Reranking

Dans l'app (Dense + Reranking) : `retrieve` ____ ms, `rerank` ____ ms.

À partir de `resultats_reference/retrieval_rerank_local.json` :

| Cas | id | rang avant → après | pourquoi |
|---|---|---|---|
| amélioré | | | |
| dégradé | | | |
| non réparé | | | |

Le reranking vaut-il +600 ms et un quota mensuel ? Pour quel usage oui, pour lequel non :

## §6 · Réponses

Sortie de `python -m eval.compare ...` (copier telle quelle) :

```
```

Trois verdicts du juge relus :

| id | verdict du juge (correct / fidèle / citations) | votre avis | d'accord ? |
|---|---|---|---|
| t07 | | | |
| f05 | | | |
| | | | |

`t07` et `e08` reposées dans l'app : même réponse que dans le fichier ? 

# Livraison

- PR : lien
- CI : verte / rouge (durée)
- Trace Langfuse venant de l'app déployée : oui / non

## Conclusion

Trois lignes maximum : ce que la V2 améliore, ce qu'elle coûte, ce qu'elle casse.
