# Relevés · Séance 3

Équipe : NABILA IMOUZAZ, ASMAA AANDADI, JIHANE BOUAZZA
URL de l'application : https://prusa-knowledge-assistant.streamlit.app/

## 1. Baseline locale

| Question | Méthode | k | Passages (doc_id · location) | Citations justifiées ? |
|---|---|---|---|---|
| Acétone · plaque texturée | dense | 5 | first_layer · sec.6: Acétone | oui |
| | bm25 | 5 | first_layer · sec.6: Acétone | oui |
| | hybride | 5 | first_layer · sec.6: Acétone | oui |
| Première couche MK3S+ | dense | 5 | calibration · sec.2 | oui |
| | bm25 | 5 | calibration · sec.2 | oui |
| | hybride | 5 | calibration · sec.2 | oui |
| Incident #5201 | dense | 5 | issue5201 · sec.1 | oui |
| | bm25 | 5 | issue5201 · sec.1 | oui |
| | hybride | 5 | issue5201 · sec.1 | oui |
| Acétone · plaque texturée | hybride | 1 | first_layer · sec.6: Acétone | oui |
| | hybride | 10 | first_layer · sec.6: Acétone | oui |

Reformulation :

- Question 1 : « Peut-on nettoyer une plaque texturée avec de l'acétone ? »
- Question de suivi : « Et sur une plaque lisse ? »
- Requête recherchée : « Peut-on nettoyer une plaque lisse avec de l'acétone ? »

## 2. Cloud contre local

| Question | Méthode | Mêmes passages qu'en local ? | Même premier passage ? |
|---|---|---|---|
| Acétone · plaque texturée | dense | non | oui |
| | bm25 | oui | oui |
| | hybride | oui | oui |

Pourquoi le dense diffère : en cloud, Pinecone utilise multilingual-e5-large (1024 d) ; en local, multilingual-e5-small (384 d).

## 3. Smoke test du déploiement

| Vérification | OK ? | Remarque |
|---|---|---|
| Streamlit local arrêté, URL accessible | oui | l'app en ligne répond |
| Dense, BM25, hybride | oui | les trois modes fonctionnent |
| Deux onglets, deux historiques | oui | historiques séparés |
| Sources et passages | oui | affichés sous chaque réponse |
| Aucun secret visible | oui | aucune clé dans l'interface |
| Navigation privée refusée | oui | accès invité |
| Démarrage à froid (durée) | ~30 s | réveil de l'app |

Latence perçue sur une question, à chaud : ~2–3 s.

## 4. Anomalies

| Scénario | Observation | Diagnostic |
|---|---|---|
| « Bonjour, comment vas-tu ? » | recherche déclenchée | routage conversationnel |
| « Qui es-tu ? » | réponse documentaire hors sujet | routage conversationnel |
| SuperPINDA | réponse partielle | retrieval |
| Incident #5201 | réponse incomplète | retrieval multi-passages |
| Bambu Lab X1 Carbon | abstention ou réponse vague | génération |
| Suivi ambigu | reformulation incorrecte | reformulation |
| top-k = 1, 5, 10 | k=1 manque de contexte, k=10 ajoute du bruit | retrieval |
| Requêtes rapides | 429 quota Groq | quotas d'API |

### Anomalie 1

- Requête : « bonjour » après une question technique
- Configuration : hybride, top-k 5, toutes sources
- Passages récupérés : passages sur le sujet précédent
- Réponse (résumé) : réponse technique non demandée
- Élément qui localise la défaillance : trace rag_turn → query contient une question inventée
- Localisation : routage conversationnel / reformulation

### Anomalie 2

- Requête : « Comment calibrer le Z sur une Bambu Lab X1 ? »
- Configuration : hybride, top-k 5
- Passages récupérés : passages Prusa sans rapport
- Réponse (résumé) : réponse vague ou abstention
- Élément qui localise la défaillance : les passages ne contiennent pas la réponse
- Localisation : génération / abstention

### Anomalie 3

- Requête : « Et comment l'ont-ils corrigé ? » après #5201
- Configuration : hybride, top-k 5
- Passages récupérés : passages #5201
- Réponse (résumé) : le modèle répond lui-même
- Élément qui localise la défaillance : route clarify au lieu de followup
- Localisation : routage conversationnel
