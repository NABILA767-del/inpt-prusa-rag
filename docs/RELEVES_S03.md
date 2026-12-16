# Relevés · Séance 3

Équipe :
URL de l'application :

Passages notés `doc_id · location`. Pas de copie du texte des passages dans ce fichier.

## 1. Baseline locale

| Question | Méthode | k | Passages (doc_id · location) | Citations justifiées ? |
|---|---|---|---|---|
| Acétone · plaque texturée | dense | 5 | | |
| | bm25 | 5 | | |
| | hybride | 5 | | |
| Première couche MK3S+ | dense | 5 | | |
| | bm25 | 5 | | |
| | hybride | 5 | | |
| Incident #5201 | dense | 5 | | |
| | bm25 | 5 | | |
| | hybride | 5 | | |
| (une des trois) | hybride | 1 | | |
| | hybride | 10 | | |

Reformulation :

- Question 1 :
- Question de suivi :
- Requête recherchée :

## 2. Cloud contre local

| Question | Méthode | Mêmes passages qu'en local ? | Même premier passage ? |
|---|---|---|---|
| | dense | | |
| | bm25 | | |
| | hybride | | |

Pourquoi le dense diffère, en une phrase :

## 3. Smoke test du déploiement

| Vérification | OK ? | Remarque |
|---|---|---|
| Streamlit local arrêté, URL accessible | | |
| Dense, BM25, hybride | | |
| Deux onglets, deux historiques | | |
| Sources et passages | | |
| Aucun secret visible | | |
| Navigation privée refusée | | |
| Démarrage à froid (durée) | | |

Latence perçue sur une question, à chaud :

## 4. Anomalies

| Scénario | Observation | Diagnostic |
|---|---|---|
| « Bonjour, comment vas-tu ? » | | |
| « Qui es-tu ? » | | |
| SuperPINDA | | |
| Incident #5201 : firmware et port série | | |
| Bambu Lab X1 Carbon | | |
| Suivi ambigu | | |
| top-k = 1, 5, 10 | | |
| Requêtes rapides | | |

Détail des trois anomalies retenues. Localisation : routage conversationnel, reformulation, retrieval, génération, latence ou quotas d'API.

### Anomalie 1

- Requête :
- Configuration (méthode, top-k, filtre) :
- Passages récupérés :
- Réponse (résumé) :
- Élément qui localise la défaillance :
- Localisation :

### Anomalie 2

- Requête :
- Configuration (méthode, top-k, filtre) :
- Passages récupérés :
- Réponse (résumé) :
- Élément qui localise la défaillance :
- Localisation :

### Anomalie 3

- Requête :
- Configuration (méthode, top-k, filtre) :
- Passages récupérés :
- Réponse (résumé) :
- Élément qui localise la défaillance :
- Localisation :
