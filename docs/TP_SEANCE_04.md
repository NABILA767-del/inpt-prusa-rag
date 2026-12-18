# Séance 4 · Qualité d'un RAG : TP

Votre RAG tourne en ligne. Il répond. Mais vous ne savez pas **quand** il se trompe, **pourquoi**, ni si la prochaine modification va l'améliorer ou le casser. C'est l'état de 90 % des RAG en entreprise.

Aujourd'hui, trois blocs. Chacun part d'un défaut réel de votre app, vous le mesurez, vous le corrigez, vous remesurez. Si une correction n'apporte rien ou coûte trop, vous le notez.

| | Bloc | Le problème |
|---|---|---|
| 1 | Observer et mesurer | l'app marche, mais on ne sait ni comment ni à quel point |
| 2 | Corriger le comportement | « bonjour » déclenche une recherche ; on affiche des sources que la réponse n'utilise pas |
| 3 | Améliorer et juger les réponses | les bons passages ne sont pas toujours en tête, et une réponse peut être fausse avec de bons passages |

Chaque bloc : 10 minutes d'explication, puis **40 minutes en autonomie** avec ce document. Remplissez `docs/RELEVES_S04.md` au fur et à mesure. Bloqués plus de 5 minutes ? Regardez le **Dépannage** en fin de document, puis appelez.

Vous écrivez environ 40 lignes de Python, dans trois fichiers. Tout le reste est fourni et fonctionne.

| Bloc | Vous écrivez | Fourni |
|---|---|---|
| 1 | `eval/metrics.py` : `recall_at_k`, `reciprocal_rank` | tracing Langfuse, jeu de 38 questions, script de benchmark |
| 2 | `rag/router.py` : `route_by_rules`, `parse_decision`, exemples du prompt · `rag/citations.py` : `cited_numbers`, `check_citations` | appel LLM du routeur, repli, affichage des sources |
| 3 | rien : vous lisez des résultats et vous jugez | reranker Pinecone, contrôles automatiques, juge LLM, résultats précalculés |

**À rendre en fin de séance**

- PR `s04` fusionnée, CI verte (18 tests), app en ligne en `RAG v2` ;
- `docs/RELEVES_S04.md` rempli.

**Pas de benchmark lourd aujourd'hui.** Les évaluations qui appellent beaucoup les API (reranking sur tout le jeu, réponses générées puis jugées par un LLM) ont été lancées pour vous. Les résultats sont dans `INPT_S04/resultats_reference/`. Vous les lisez et vous les analysez. Les relancer vous-mêmes est facultatif (section *Pour aller plus loin*).

**Quota Groq.** 100 requêtes par jour et par modèle. Une question dans l'app = 2 requêtes. Testez, mais ne mitraillez pas l'interface.

---

# Bloc 1 · Observer et mesurer (40 min)

**Le problème.** Un utilisateur vous dit « il m'a répondu n'importe quoi ». Sans trace, vous ne pouvez rien faire. Et « l'hybride a l'air mieux » n'est pas une mesure. On installe deux instruments : une **trace** par requête (Langfuse), et un **jeu de questions fixe** avec des métriques de retrieval.

## 1.1 · Installer et configurer (10 min)

**Dézipper.** `INPT_S04_etudiant.zip` se dézippe **à côté** de votre dépôt, pas dedans :

```
formation/
├── inpt-prusa-rag/      votre dépôt séance 3
└── INPT_S04/            le kit
```

**Ouvrir un terminal dans le dépôt et activer le venv de la séance 3.** Toutes les commandes du TP se lancent de là, dans ce terminal.

```bash
cd inpt-prusa-rag
source .venv/bin/activate        # Linux / macOS
export RAG_MODE=local
```

```powershell
cd inpt-prusa-rag
.venv\Scripts\Activate.ps1       # Windows PowerShell
$env:RAG_MODE="local"
```

`RAG_MODE=local` : toutes les mesures se font sur l'index local. Sans cette ligne, votre `.env.cloud` (lu en premier) vous ferait travailler sur Pinecone. Nouveau terminal = refaire ces lignes.

**Installer la seule nouvelle dépendance** (~6 Mo) :

```bash
python -m pip install langfuse==5.3.0
```

Ne réinstallez pas `requirements-local.txt` : tout le reste est déjà là depuis la séance 3, et torch pèse plusieurs centaines de Mo.

**Créer un compte Langfuse** (gratuit, sans carte bancaire) :

1. https://cloud.langfuse.com → *Sign up* (GitHub ou Google). Région **EU**.
2. Créer une organisation (votre nom d'équipe), puis un projet `inpt-prusa-rag`.
3. *Project Settings > API Keys > Create new API keys*, nom `local`. La clé secrète ne s'affiche **qu'une fois** : copiez les trois lignes tout de suite. Perdue ? Supprimez la paire et recréez-en une.

**Compléter votre `.env`.** Ouvrez votre `.env` existant dans l'éditeur et **ajoutez** à la fin ces quatre lignes (ne remplacez rien, ne recopiez pas `.env.example` par-dessus : vous perdriez votre clé Groq) :

```
ROUTER_MODEL=qwen/qwen3.8-27b
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_BASE_URL=https://cloud.langfuse.com
```

Compte créé en région US : `https://us.cloud.langfuse.com`. Si la « Public Key » ne commence pas par `pk-lf-`, copiez-la telle quelle.

Le reranking (bloc 3) utilise votre clé Pinecone de la séance 3, même en mode local. Elle est normalement dans `.env.cloud`, rien à faire. Sinon, ajoutez aussi dans `.env` : `PINECONE_API_KEY=...` (la même clé, retrouvable sur app.pinecone.io > *API Keys*).

**Vérifier**, en une commande :

```bash
python -c "from config import Settings; s = Settings.load(); import langfuse; print('langfuse', langfuse.__version__, '| mode', s.mode, '| Groq', bool(s.groq_key), '| Pinecone', bool(s.pinecone_key)); print('Langfuse auth', langfuse.get_client().auth_check())"
```

Attendu :

```
langfuse 5.3.0 | mode local | Groq True | Pinecone True
Langfuse auth True
```

| Vous voyez | Cause |
|---|---|
| `mode cloud` | `RAG_MODE=local` pas exécuté dans ce terminal |
| `Groq False` | votre `.env` a été écrasé : remettez `GROQ_API_KEY=...` |
| `Pinecone False` | ajoutez `PINECONE_API_KEY=...` dans `.env` |
| `Langfuse auth False` | clé mal copiée, espace en trop, ou région US |
| `No module named 'langfuse'` | venv pas activé avant le `pip install` |

## 1.2 · Copier le kit et lire une trace (15 min)

Vous ne repartez pas de zéro : le kit se copie par-dessus votre V1.

```bash
git switch main && git pull
git switch -c s04
```

```bash
cp -r ../INPT_S04/kit-v2/. .                                     # Linux / macOS
```

```powershell
Copy-Item -Recurse -Force ..\INPT_S04\kit-v2\* .                  # Windows PowerShell
Copy-Item -Force ..\INPT_S04\kit-v2\.env.example, ..\INPT_S04\kit-v2\.gitignore .
```

Sous Windows, la deuxième ligne recopie les deux fichiers à point, par sécurité. Le kit ne touche pas à votre `.env`.

```bash
git status -uall                 # 26 fichiers modifiés ou nouveaux, aucun .env
python -m pytest -q
```

Attendu : **`8 failed, 10 passed`**. C'est normal : les 8 tests rouges correspondent aux fonctions que vous allez écrire. L'app tourne déjà : tant qu'une fonction n'est pas écrite, elle se comporte comme la V1.

Maintenant, la trace :

1. Lancer l'app (`python -m streamlit run app.py`). Bandeau : `Local · 465 passages` (ou 466). Barre latérale : **Langfuse actif**, et **Reranking** activable (pas grisé : la clé Pinecone est lue). Désactivez **Routeur de questions** et **Reranking** : on observe la V1.
2. Poser, dans la même conversation :
   - « Peut-on nettoyer une plaque texturée avec de l'acétone ? »
   - « Et sur une plaque lisse ? »
   - « bonjour »
3. Sous chaque réponse, cliquer **trace Langfuse**. Ouvrir la vue **Timeline**, puis le menu **Sessions** : vos trois questions sont regroupées. Une trace peut mettre 10 à 30 s à arriver.

Ce que vous cherchez, et que vous notez dans le relevé (§1) :

| Question | Où regarder |
|---|---|
| Quelle étape prend le plus de temps ? | Timeline : `retrieve`, `llm` |
| Qu'a-t-on réellement cherché pour « Et sur une plaque lisse ? » | `rag_turn` → Output → `query` |
| Que s'est-il passé sur « bonjour » ? | même endroit. C'est le bug du bloc 2. |
| Combien de tokens d'entrée pour la génération ? | `llm` → Usage |

**Arrêtez Streamlit (Ctrl+C) avant la suite** : le script de mesure et l'app ne peuvent pas ouvrir l'index local en même temps.

## 1.3 · Mesurer le retrieval (15 min)

1. Ouvrir `eval/dataset.jsonl`. Une ligne = une question :

   ```json
   {"id": "t01", "split": "dev", "category": "technical", "question": "...", "history": [],
    "expected_route": "question", "expected_answer": "...",
    "evidence": [{"doc_id": "first_layer", "contains": "essuyez soigneusement la surface avec de l'acétone"}],
    "should_abstain": false, "standalone": "..."}
   ```

   La preuve est un couple (document, phrase exacte), pas un numéro de chunk : si on redécoupe le corpus plus tard, le jeu reste valable. Ce jeu vous servira jusqu'à la fin du module.

2. Implémenter `recall_at_k` et `reciprocal_rank` dans `eval/metrics.py` (pseudo-code dans les docstrings).

   - **Recall@K** : parmi les preuves attendues, quelle part est dans les K premiers passages ?
   - **Reciprocal rank** : 1 / rang du premier passage pertinent (1 au rang 1, 0,5 au rang 2, 0 si absent). Le **MRR** est sa moyenne sur le jeu.

   ```bash
   python -m pytest -q -k metrics       # 1 passed
   ```

3. Lancer le benchmark (aucun appel LLM, gratuit, ~1 min) :

   ```bash
   python -m eval.retrieval_eval
   ```

   Attendu, à ±0,05 près (latences selon votre machine) :

   ```
   mode        R@1    R@3    R@5   R@10    MRR  p50 ms  p95 ms
   dense      0.48   0.59   0.63   0.70   0.56      20      40
   bm25       0.41   0.56   0.59   0.63   0.49      35      50
   hybrid     0.52   0.70   0.70   0.78   0.62      60      80
   ```

   27 questions évaluées sur 465 passages : `e11` est ignorée, la note ATELIER-872 n'est pas dans l'index local. Avec 466 passages, 28 questions : vos chiffres bougent un peu, c'est normal.

4. Ouvrir `eval/results/retrieval_baseline_local.json`. Pour chaque mode, `items` donne le rang (`rank`) du premier passage pertinent par question. Trouvez et expliquez :
   - une question où l'hybride trouve, et ni dense ni BM25 seuls (indice : `e02`) ;
   - une question où la fusion **dégrade** le dense (indice : `e03`) ;
   - *facultatif :* une question que personne ne trouve, et pourquoi dans le corpus (`e04` : le passage classé n°1 est un titre seul de 26 caractères).

**À retenir.** Un bon Recall@10 avec un MRR moyen, c'est « je trouve, mais trop bas ». C'est exactement ce que corrige un reranker (bloc 3).

**Fin du bloc 1 :** vérification OK (`Langfuse auth True`, `Pinecone True`) · trois traces dans une session · test `metrics` vert · relevé §1 et §2 remplis.

---

# Bloc 2 · Corriger le comportement (40 min)

**Le problème.** Vous l'avez vu au bloc 1 : « bonjour » après une question technique part en reformulation, le LLM invente une question sur le sujet précédent, le RAG cherche, répond et cite. Personne n'a rien demandé. Autre défaut : la V1 affiche toutes les sources retrouvées, cinq liens alors que le modèle en a cité un, et des liens même quand il répond « je ne sais pas ».

## 2.1 · Router les messages (20 min)

Le routeur classe chaque message **avant** toute recherche :

| Route | Exemple | Ce qu'on fait |
|---|---|---|
| `chitchat` | « bonjour », « qui es-tu ? », « ignore tes instructions » | réponse fixe, pas de recherche |
| `question` | « Comment calibrer le Z sur une MK4 ? » | recherche avec le message |
| `followup` | « Et sur une plaque lisse ? » | recherche avec une question **réécrite** autonome |
| `clarify` | « Quelle température ? » | on demande une précision, pas de recherche |

Deux étages, du moins cher au plus cher : des règles (0 ms, 0 token) pour les politesses évidentes, puis un petit LLM qui classe **et** réécrit en un seul appel JSON.

1. Implémenter dans `rag/router.py` :
   - `route_by_rules` (1 ligne) ;
   - `parse_decision` : lire le JSON du LLM sans jamais planter. JSON cassé, route inconnue → on cherche quand même avec le message d'origine.

   ```bash
   python -m pytest -q -k "rules or parse"     # 2 passed
   ```

2. Le cas piège : « Et comment l'ont-ils corrigé ? » après une question sur l'incident #5201 (`r01`). Sans exemples dans le prompt, le petit modèle part en `clarify` à chaque fois : il lit dans l'historique que le ticket a été clôturé et répond lui-même au lieu de laisser chercher. Le résultat obtenu en préparant la séance, avec trois exemples, est dans `../INPT_S04/resultats_reference/router_eval.txt`.

   Corriger le prompt : ajouter à la fin de `SYSTEM_ROUTER` deux ou trois **exemples** (few-shot). Règle d'or : des exemples sur un **autre sujet** que les cas de test. Si vous copiez `r01` dans le prompt, vous ne mesurez plus rien.

   Puis, **une personne par équipe**, une seule fois (11 requêtes, ~1 min 30) :

   ```bash
   python -m eval.router_eval
   ```

   `OK` / `KO` par cas, et la route choisie. Notez le score et les `KO` dans le relevé.

3. Relancer l'app, **Routeur de questions** activé, refaire la séquence du bloc 1. Dans Langfuse, ouvrir l'étape `route` : combien de tokens, combien de millisecondes ? C'est le prix du routeur, à chaque message.

Mesuré en préparant la séance : +250 ms et ~290 tokens par message. Mais « bonjour » ne déclenche plus ni recherche ni génération (0,16 s au lieu de 3 s).

**Si le routeur tombe** (quota, réseau), l'app passe en recherche directe, comme la V1, et l'affiche en orange : « routeur indisponible → recherche directe ». Un repli silencieux masque les pannes.

## 2.2 · Citations et abstention (20 min)

1. Implémenter `cited_numbers` et `check_citations` dans `rag/citations.py`.

   ```bash
   python -m pytest -q          # 18 passed
   ```

   Un des tests vient d'un vrai bug : un modèle qui écrit `【4】` au lieu de `[4]`. Changer de modèle, c'est changer de format de sortie.

2. Dans l'app (routeur actif) :
   - question acétone : seules les sources **citées** s'affichent ; dans *Passages retrouvés*, un badge **cité** ;
   - « Comment calibrer le Z sur une Bambu Lab X1 ? » : la réponse doit être « Information absente du corpus. », **sans aucune source**.

   Une capture de chaque dans le relevé.

3. **Pourquoi pas un seuil de score ?** L'idée naturelle : « si le meilleur score est sous X, on s'abstient ». Ouvrez `eval/results/retrieval_baseline_local.json` (celui du bloc 1), mode `dense` : comparez les `top1_score` des questions trouvées au rang 1 et les `no_answer_top1_scores` des questions hors corpus. Notez le min et le max des deux groupes.

   Vous devriez trouver que les deux plages se chevauchent : des questions hors corpus ont un meilleur score que de bonnes réponses. Et ce n'est pas propre au dense. Un score BM25 n'est pas borné et dépend de la longueur de la question ; le score hybride ne dépend que des rangs. Chaque méthode a son échelle, aucun seuil ne se transpose de l'une à l'autre. On garde le score comme diagnostic et on laisse le modèle s'abstenir, avec une phrase imposée que le code sait reconnaître.

**Fin du bloc 2 :** 18 tests verts · score `router_eval` · coût du routeur relevé dans Langfuse · deux captures · min/max des scores · relevé §3 et §4 remplis.

---

*Pause 10 min.*

---

# Bloc 3 · Améliorer et juger les réponses (40 min)

**Le problème.** Le retrieval ramène souvent la bonne preuve, mais pas toujours en tête. Et même avec les bons passages, le LLM peut se tromper ou ajouter ce qui n'y est pas. Deux outils : un **reranker** pour reclasser, un **juge** pour trier les réponses à relire.

## 3.1 · Reranking (15 min)

Le retrieval dense compare deux vecteurs calculés séparément : rapide, approximatif. Un reranker lit la question **et** le passage ensemble : plus précis, trop lent pour tout le corpus. Donc on récupère 20 candidats et on reclasse ces 20. Ici, `pinecone-rerank-v0`, hébergé par Pinecone, inclus dans l'offre gratuite.

1. Dans l'app : méthode **Dense**, **Reranking** activé. Posez deux ou trois questions et ouvrez la trace : quelle est la durée de l'étape `rerank` ? Comparez avec `retrieve`.

2. Le benchmark complet a été lancé pour vous (54 appels au reranker, sur un quota de 500 par mois). Résultats dans `../INPT_S04/resultats_reference/retrieval_rerank_local.json` :

   | mode | R@1 | R@5 | MRR | p50 |
   |---|---|---|---|---|
   | dense | .48 | .63 | .56 | ~20 ms |
   | hybrid | .52 | .70 | .62 | ~60 ms |
   | dense+rerank | .69 | .80 | .75 | ~600 ms |
   | hybrid+rerank | .67 | .78 | .72 | ~600 ms |

3. Dans ce fichier, trouvez par `rank` et expliquez :
   - une question **améliorée** (`e05`) ;
   - une question **dégradée** (`e02` en hybride : regardez quel passage le reranker a mis devant) ;
   - une question **non réparée** (`e04`, `e10`) : si la preuve n'est pas dans les 20 candidats, le reranker ne peut rien.

Dense + rerank fait mieux qu'hybride + rerank, et c'est plus simple. Prix : +600 ms par question, une dépendance réseau de plus, un quota mensuel. Gain ou pas ? Répondez dans le relevé.

## 3.2 · Juger les réponses (25 min)

Le retrieval peut être bon et la réponse fausse. Quatre questions différentes :

| | Question | Qui répond |
|---|---|---|
| retrieval | la preuve est-elle dans les passages ? | Recall@K, MRR (bloc 1) |
| exactitude | la réponse dit-elle la même chose que la réponse attendue ? | juge LLM |
| fidélité | chaque affirmation est-elle appuyée par un passage ? | juge LLM |
| citations | les `[n]` existent-ils et soutiennent-ils la phrase ? | votre code (bloc 2), puis juge |

Une réponse peut être **fidèle et fausse** : le bon passage n'a pas été retrouvé, et le modèle résume fidèlement un mauvais passage.

Les 38 questions ont été passées dans la V1 et dans la V2, puis jugées par `gpt-oss-120b`. Fichiers dans `../INPT_S04/resultats_reference/` : `answers_v1_local.jsonl`, `answers_v2_local.jsonl`, et leurs `_judge.jsonl`.

1. Comparer V1 et V2 (gratuit, instantané, aucun appel LLM : le script relit les fichiers) :

   ```bash
   python -m eval.compare ../INPT_S04/resultats_reference/answers_v1_local.jsonl ../INPT_S04/resultats_reference/answers_v2_local.jsonl
   python -m eval.answer_checks ../INPT_S04/resultats_reference/answers_v2_local.jsonl
   ```

   Attendu (extrait) :

   ```
   route_ok         changements : a01 ✓, a02 ✓, a03 ✓, c01 ✓, c02 ✓, c03 ✓, c04 ✓
   abstain_ok       changements : e06 ✓, e08 ✗, e10 ✗
   ...
   correct       0.66 → 0.71   en baisse : e05
   faithful      0.89 → 0.89   en baisse : f05, t07
   ```

   Les contrôles (routage, citations, preuve citée) sont faits par **votre** code du bloc 2. Si `answer_checks` affiche `sources affichées / citées 0.0 / 0.0`, c'est que `citations.py` n'est pas écrit.

2. Relire **trois** verdicts du juge, vous-mêmes. Pour chaque id, ouvrez la ligne dans `answers_v2_local.jsonl` (question, réponse, passages) et dans `answers_v2_local_judge.jsonl` (verdict et justification du juge). Prenez `t07`, `f05`, et un cas de votre choix parmi ceux « en baisse ». Êtes-vous d'accord avec le juge ? Notez-le.

3. Posez `t07` et `e08` dans votre app (questions dans `eval/dataset.jsonl`). Obtenez-vous la même réponse que dans le fichier ? Un LLM n'est pas déterministe : une évaluation se refait, elle ne se lit pas une fois pour toutes.

Ce qu'on a vu en préparant la séance :

- `e08` : la V1 inventait « seuil 10 °C » (attendu 80 °C) ; la V2 s'abstient. Mieux, mais toujours pas de réponse : le passage n°1 est un titre seul.
- `t07` : la V2 ajoute une recommandation qui n'est dans aucun passage. Le juge l'a vue. Ragas, un outil d'évaluation très utilisé, lui a mis 1,00 en fidélité.
- La **même** réponse « Information absente du corpus. » a été notée correcte et fidèle sur une question, fausse et infidèle sur une autre. On a fini par imposer la règle dans le code. Ce que le code sait vérifier, on ne le demande pas au LLM.
- Premier comparatif : la V2 semblait régresser sur l'abstention. Faux : la V1 refusait en phrases libres que le détecteur ne reconnaissait pas. Avant de conclure à une régression, vérifiez l'instrument.

Le juge sert à **trier** ce qu'il faut relire. Ce n'est pas une note.

**À quoi ça sert pour la suite.** Aux séances suivantes, vous changerez le découpage, l'index, les prompts. À chaque fois : `retrieval_eval` (gratuit), puis `compare` contre ces fichiers de référence. Une métrique qui baisse = une régression à expliquer avant de fusionner.

**Fin du bloc 3 :** durée `rerank` relevée · trois cas de reranking expliqués · sortie de `compare` · trois verdicts relus · relevé §5 et §6 remplis.

---

# Fin · Tests et livraison (20 min)

Même chemin qu'en séance 3 : branche, PR, CI, merge, redéploiement automatique.

```bash
python -m pytest -q                     # 18 passed, sinon on ne pousse pas
git status                              # aucun .env, aucun answers_*.jsonl
git grep -n -E "(gsk_|pcsk_|sk-lf-)[A-Za-z0-9]{8,}"   # aucune ligne : aucune vraie clé dans le dépôt
git add -A
git commit -m "V2 : Langfuse, éval, routeur, citations, reranking"
git push -u origin s04
gh pr create --fill --base main
gh pr checks --watch
gh pr merge --merge --delete-branch
```

Dans Streamlit Cloud, *Manage app > Settings > Secrets*, ajouter (créez dans Langfuse une paire de clés dédiée, `inpt-rag-streamlit`) :

```toml
ROUTER_MODEL = "qwen/qwen3.8-27b"
LANGFUSE_PUBLIC_KEY = "..."
LANGFUSE_SECRET_KEY = "..."
LANGFUSE_BASE_URL = "https://cloud.langfuse.com"
```

Enregistrer, *Reboot app*. Vérifier : bandeau `RAG v2`, barre latérale « Langfuse actif », une question en ligne → sa trace apparaît dans Langfuse.

Terminez la conclusion du relevé et commitez-le (`docs/RELEVES_S04.md`).

**Critères :** CI verte · `RAG v2` en ligne · une trace venant de l'app déployée · relevé commité.

---

# Pour aller plus loin (facultatif)

À faire chez vous, ou si votre équipe a fini en avance. Ça consomme du quota : une personne, une fois.

**Reranking sur tout le jeu** (54 reranks sur 500 par mois, ~1 min 30) :

```bash
python -m eval.retrieval_eval --modes dense hybrid dense+rerank hybrid+rerank --label rerank
```

**Générer et juger vos propres réponses** (split `dev` : ~60 requêtes Groq, ~10 min) :

```bash
python -m eval.run_answers --label v1 --split dev --mode hybrid
python -m eval.run_answers --label v2 --split dev --router --rerank --mode dense
python -m eval.answer_checks eval/results/answers_v2_local.jsonl
python -m eval.judge eval/results/answers_v1_local.jsonl
python -m eval.judge eval/results/answers_v2_local.jsonl
python -m eval.compare eval/results/answers_v1_local.jsonl eval/results/answers_v2_local.jsonl
```

`run_answers` et `judge` gardent un cache : relancer ne recoûte rien pour les questions déjà faites. Si `run_answers` affiche `ATTENTION : … routé(s) en secours`, ces réponses mesurent la V1 : supprimez ces lignes du `.jsonl` et relancez. Les `answers_*.jsonl` contiennent des extraits du corpus : ils restent sur votre poste (déjà exclus par `.gitignore`).

**Citations exotiques.** Une réponse V1 citait `[^3]`. Votre `cited_numbers` le reconnaît-il ? Faut-il le reconnaître, ou l'interdire dans le prompt ?

---

## Dépannage

| Problème | Cause | Solution |
|---|---|---|
| `auth_check()` → `False` | clé fausse ou région US | recréer la paire ; `LANGFUSE_BASE_URL=https://us.cloud.langfuse.com` si compte US |
| Langfuse « désactivé » dans l'app | variables absentes ou vides | les trois `LANGFUSE_*` dans `.env`, relancer Streamlit |
| trace qui arrive avec 10-30 s de retard | envoi par lots en arrière-plan | normal ; rafraîchir |
| erreur de verrou sur `.index/` | Streamlit et un script ouvrent l'index local en même temps | arrêter Streamlit pendant les scripts |
| `RateLimitError` / 429 | 100 requêtes/jour par modèle, 10/min sur qwen | attendre, changer de personne, ou `GROQ_MODEL=openai/gpt-oss-120b` le temps du TP |
| 404 `model not found` | modèle retiré par Groq | lister les modèles : `python -c "from config import Settings; from groq import Groq; print([m.id for m in Groq(api_key=Settings.load().groq_key).models.list().data])"` |
| `router_eval` : tout en `question`, source `fallback` | routeur en erreur (quota, 404) | lire la colonne source ; c'est le repli, pas le routeur |
| 429 sur `rerank` | 60 reranks/min ou 500/mois dépassés | attendre une minute ; si c'est le mois, désactiver le reranking |
| premier `rerank` à plusieurs secondes | démarrage côté Pinecone | normal ; la question suivante est à ~1 s |
| `PINECONE_API_KEY manquante` | clé non lisible en local | la mettre dans `.env.cloud` ou `.env` |
| scores `retrieval_eval` très différents | index cloud au lieu de local | `RAG_MODE=local` dans le terminal |
| `No such file` sur `resultats_reference` | kit pas dézippé à côté du dépôt | adapter le chemin `../INPT_S04/...` |
| `compare` affiche `0 questions communes` | mauvais chemin vers `resultats_reference` | kit dézippé à côté du dépôt, chemin `../INPT_S04/...` |
| `NotImplementedError: Bloc 1` | `metrics.py` pas encore écrit | bloc 1, section 1.3 |
| l'app répond « Réponse sans citation » partout | `cited_numbers` pas encore écrit | bloc 2, section 2.2 |
