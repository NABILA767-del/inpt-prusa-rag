# Déploiement cloud : référence

Le déroulé pas à pas est dans `docs/TP_SEANCE_03.md`. Ici : qui fait quoi, ce que ça coûte, et quoi faire quand ça casse.

## Qui fait quoi

```text
Poste de développement                      Services distants
──────────────────────                      ─────────────────
corpus privé (data/corpus/)                 GitHub         versionne le code
python -m rag.ingestion ──── clé ingest ──► Pinecone       stocke textes + métadonnées,
                                                           calcule les embeddings (E5-large)
git push ─────────────────────────────────► GitHub ──────► Actions : pytest sur chaque PR
                                                   └─────► Streamlit : redéploie main
                                            Streamlit ─── clé streamlit ──► Pinecone
                                                      └── clé Groq ───────► Groq (LLM)
```

- L'ingestion reste sur le poste : elle a besoin du corpus et du tokenizer (`requirements-local.txt`).
- L'app en ligne n'installe que `requirements.txt`. Elle ne voit jamais les fichiers originaux, seulement l'index.
- Pinecone ajoute lui-même les préfixes E5 `passage:` et `query:`. Le code lui envoie du texte brut.
- Local et cloud utilisent deux encodeurs différents (E5-small, E5-large). On ne mélange jamais leurs vecteurs : changer d'encodeur, c'est réindexer.

## Coûts et limites

| Service | Offre | Limite à connaître |
|---|---|---|
| Pinecone | Starter, sans carte | 2 Go, 5 index, AWS us-east-1 uniquement ; bloqué au quota, jamais facturé ; pas de clé en lecture seule |
| Groq | gratuite | tokens par minute limités : une erreur 429 veut dire « attendez » |
| Streamlit Community Cloud | gratuite | une app privée par compte ; mise en veille après inactivité |
| GitHub | gratuite | dépôt privé : quota mensuel de minutes Actions (un run ≈ 35 s) ; pas de check obligatoire avant merge |

Données Pinecone hébergées aux États-Unis : corpus technique uniquement, jamais de données personnelles.

## Clés

| Clé | Où elle vit | Sert à |
|---|---|---|
| Groq | `.env` sur le poste, Secrets Streamlit | reformulation et génération |
| Pinecone `inpt-prusa-ingest` | `.env.cloud` sur le poste | ingestion |
| Pinecone `inpt-prusa-streamlit` | Secrets Streamlit | recherche depuis l'app en ligne |

Une clé ne se colle ni dans le terminal, ni dans le code, ni dans une capture, ni dans les logs. Si ça arrive : révoquer dans la console, en recréer une, la remettre là où elle vit.

## Lire les logs d'un déploiement

Un déploiement passe par cinq étapes : source, build, configuration, runtime, exposition. Classez la première erreur réelle :

| Catégorie | Symptôme | Exemple |
|---|---|---|
| Dépendances | le build échoue | paquet ou version introuvable dans `requirements.txt` |
| Point d'entrée | le processus ne démarre pas | chemin laissé à `streamlit_app.py` |
| Configuration | « Initialisation impossible » | secret absent ou TOML mal formé |
| Authentification | build vert, appels refusés | clé Pinecone ou Groq tronquée |
| Service distant | erreurs intermittentes | 429 Groq au-delà du quota par minute |

Pour modifier un secret : *Manage app > Settings > Secrets*, enregistrer, puis *Reboot app*. Avant de chercher plus loin, testez la même configuration en local avec `.env.cloud`.

## Problèmes déjà rencontrés

| Problème | Cause | Solution |
|---|---|---|
| Qdrant Cloud demande une carte bancaire | condition ajoutée à l'offre gratuite | c'est pour ça qu'on utilise Pinecone Starter |
| l'ingestion affiche moins de 465 points | compteur Pinecone en léger retard | attendre quelques secondes, revérifier dans la console |
| `Index non vide. --replace ...` | l'index contient déjà des records | `--replace`, seulement sur votre index |
| l'app locale passe en cloud sans raison | un `.streamlit/secrets.toml` traîne sur le poste | le supprimer ; les secrets vont dans l'interface Streamlit |
| « Please tell me who you are » au commit | identité Git absente | `git config --global user.name` et `user.email` |
| `gh` introuvable | GitHub CLI non installé | https://cli.github.com/ puis `gh auth login` |
| Streamlit : « This repository does not exist » | accès aux dépôts privés non autorisé | *Settings > Linked accounts > Private access*, puis autoriser côté GitHub |
| Streamlit : fichier principal introuvable | champ pré-rempli `streamlit_app.py` | saisir `app.py` |
| `no checks reported` juste après un push | job pas encore créé | attendre quelques secondes, relancer `gh pr checks --watch` |
| la recherche des préfixes de clés sort une ligne dans `docs/TP_SEANCE_03.md` | c'est la commande de vérification elle-même | normal ; toute autre ligne est une fuite |

## Ce que la V1 ne fait pas

Volontairement, pour les séances suivantes :

- le BM25 relit tout l'index à chaque requête ;
- aucune mesure de qualité ni garde-fou contre les hallucinations (séance 4) ;
- réindexation complète, non atomique (séance 5) ;
- un seul processus Streamlit, sans API séparée (séance 6) ;
- pas de monitoring ni de rollback (séance 7).
