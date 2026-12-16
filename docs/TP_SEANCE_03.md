# Séance 3 · Industrialisation d'un RAG : TP

En séance 2, l'algorithme marchait dans un notebook. Aujourd'hui on en fait un service : il tourne sans votre PC, il se configure sans toucher au code, chaque modification passe par des tests, et la base de connaissances évolue sans redéploiement. C'est le minimum pour qu'un RAG survive à sa première semaine en entreprise.

Équipes de deux ou trois. Le dépôt et l'application que vous créez aujourd'hui sont ceux que vous ferez évoluer jusqu'à la séance 7 : soignez-les.

**À rendre en fin de séance**

- l'URL de votre application, accès limité aux invités ;
- le dépôt GitHub et une pull request fusionnée avec CI verte ;
- la base mise à jour (466 passages) sans redéploiement ;
- trois anomalies documentées dans `docs/RELEVES_S03.md`.

**Avant la séance**, créez les comptes : GitHub, [Groq](https://console.groq.com/) (clé API), [Pinecone](https://app.pinecone.io/) (offre Starter). Streamlit Community Cloud se connecte avec GitHub. Tout est gratuit, aucune carte bancaire n'est demandée. Si un service vous demande une carte, arrêtez-vous et prévenez-moi.

**Conventions.** Toutes les commandes se lancent depuis le dossier `inpt-prusa-rag/`, venv activé. Elles sont identiques sous Windows, sauf mention contraire.

---

## 01 · Baseline locale (35 min)

### TP1 · Initialisation de l'environnement local (18 min)

Objectif : la même baseline pour toutes les équipes. Si elle diffère chez vous, tout ce qui suit sera impossible à comparer.

1. Créer le venv et installer les dépendances. La ligne `torch` installe la version CPU : sans elle, vous téléchargez 3 Go pour rien.

   Linux / macOS :

   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   python -m pip install --upgrade pip
   python -m pip install torch --index-url https://download.pytorch.org/whl/cpu   # à sauter sur macOS
   python -m pip install -r requirements-local.txt
   cp .env.example .env
   ```

   Windows (PowerShell) :

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
   python -m pip install -r requirements-local.txt
   Copy-Item .env.example .env
   ```

2. Ouvrir `.env` dans votre éditeur et coller la clé Groq après `GROQ_API_KEY=`. Pas dans le terminal : l'historique du shell garde tout, et un terminal partagé à l'écran aussi.
3. Lancer les tests :

   ```bash
   python -m pytest -q
   ```

   Attendu : `9 passed`. Ils tournent hors ligne, sans clé. C'est voulu.

4. Construire l'index :

   ```bash
   python -m rag.ingestion
   ```

   Attendu : `240 unités, 465 passages`, puis `Points indexés : 465`. Le premier lancement télécharge E5-small (~470 Mo).

5. Démarrer l'application :

   ```bash
   python -m streamlit run app.py
   ```

   Ouvrir http://localhost:8501. Le bandeau doit afficher `RAG v1 · ● Local · 465 passages`.

**Critères :** 9 tests verts · 465 passages · bandeau correct. En cas de blocage, le tableau *Dépannage* du README couvre les cas vus en répétition. Si l'installation traîne au-delà de 15 minutes, travaillez sur la machine d'un coéquipier : ne passez pas la séance à installer PyTorch.

### Caractérisation du comportement de référence (7 min)

Sans relevé avant migration, impossible de dire ce que la migration a changé. Ce relevé vous sert de référence pour tout le reste de la séance.

Ouvrez `docs/RELEVES_S03.md` et remplissez la section 1 :

1. Pour chacune des trois questions d'exemple (acétone, première couche MK3S+, incident #5201), comparer Dense, BM25 et Hybride à top-k = 5.
2. Sur une des trois, comparer top-k = 1, 5 et 10.
3. Poser une question de suivi, par exemple après la première couche : « Et si elle est trop écrasée ? ». Dans *Passages et diagnostics*, lire la *Requête recherchée* : c'est la question reformulée, celle qui part réellement au retrieval.
4. Pour chaque citation `[n]` de la réponse, ouvrir le passage `[n]` et vérifier qu'il dit bien ce que la réponse lui fait dire.

Notez les passages par `doc_id · location` (affichés sous chaque passage), pas par leur titre. Ne copiez pas le texte des passages dans le relevé : il va dans Git, et le corpus ne doit pas y aller.

### Runtime local : processus, mémoire et persistance (3 min)

Trois questions, réponses à chercher dans le code, pas dans la doc :

- Quelles ressources sont mutualisées entre utilisateurs ? Regardez `@st.cache_resource` dans `app.py`.
- Lesquelles sont recréées, et à quelle fréquence ? Regardez `search_bm25` dans `rag/retrieval.py`.
- Que perd-on au redémarrage du processus ? Faites le test : Ctrl+C sur Streamlit, relancez, rechargez la page. Ouvrez aussi un deuxième onglet et comparez les historiques.

---

## 02 · Données et embeddings externalisés : Pinecone (30 min)

### TP2 · Provisionnement et indexation distante (15 min)

Objectif : remplacer `.index/` par un index Pinecone, rempli par votre propre pipeline d'ingestion. Le code ne change pas ; seule la configuration change.

1. Sur https://app.pinecone.io/, créer le compte (Google ou GitHub). Rester sur l'offre **Starter**.
2. *API Keys > Create API key*, nom `inpt-prusa-ingest`. Pinecone ne l'affiche qu'une fois : copiez-la directement dans le fichier de l'étape suivante.
3. Créer `.env.cloud` à la racine du projet, dans votre éditeur :

   ```dotenv
   RAG_MODE=cloud
   PINECONE_API_KEY=votre_cle_ingest
   PINECONE_INDEX=prusa-v1
   ```

   La clé Groq reste dans `.env`. `config.py` lit `.env.cloud` en premier : dès que ce fichier existe, l'application et l'ingestion passent en mode cloud. `.gitignore` l'exclut déjà.

4. Arrêter Streamlit, puis lancer l'ingestion :

   ```bash
   python -m rag.ingestion
   ```

   Inutile de créer l'index dans la console : l'ingestion le crée par l'API (modèle `multilingual-e5-large`, AWS us-east-1). On envoie du texte, Pinecone calcule les vecteurs. Si le compte final affiché est inférieur à 465, attendez quelques secondes : le compteur Pinecone a un léger retard, et le script attend déjà jusqu'à 60 s.

5. Dans la console : *Indexes > prusa-v1*. Vérifier la dimension, le modèle, la région, puis *Browser*, namespace `prusa`.
6. Relancer `python -m streamlit run app.py` : bandeau `● Cloud · 465 passages`.

**Critères :** index `prusa-v1` · 1024 d. · us-east-1 · 465 records dans `prusa` · app en `● Cloud`.

Données hébergées aux États-Unis : ça passe pour un corpus technique, jamais pour des données personnelles. Au-delà du quota Starter, le service se bloque, il ne facture pas.

### Structure de la base de connaissances distante (10 min)

Dans *Browser*, ouvrir un record. Retrouver chaque champ et son rôle : `id`, `values`, `text`, `doc_id`, `title`, `location`, `authority`. Puis :

- Posez une question de votre relevé dans l'app et retrouvez un des passages affichés dans la console.
- Rejouez la section 1 du relevé en cloud et remplissez la section 2. BM25 doit redonner exactement les mêmes passages qu'en local ; le dense, non. Expliquez pourquoi en une phrase.
- Cherchez le PDF du manuel dans l'index. Vous ne le trouverez pas, et c'est normal : l'index est une représentation dérivée du corpus, pas un stockage de documents.

---

## 03 · Runtime externalisé : Streamlit Community Cloud (40 min)

### TP3 · Préparation du dépôt applicatif (10 min)

Objectif : un dépôt GitHub **privé** qui décrit le logiciel, pas une copie de votre disque.

Sur une machine neuve, définir d'abord votre identité Git :

```bash
git config --global user.name "Prénom Nom"
git config --global user.email "vous@exemple.com"
```

Puis :

```bash
git init -b main
git status --ignored
```

Dans la liste *Ignored files*, on doit voir `.env`, `.env.cloud`, `.venv/`, `.index/` et `data/corpus/`. Si l'un d'eux apparaît dans *Untracked files*, stop : corrigez `.gitignore` avant d'aller plus loin.

```bash
git add .
git commit -m "V1 : application de référence"
git ls-files
git grep -n -E "gsk_|pcsk_"
```

`git ls-files` : environ 24 fichiers, aucun document du corpus. `git grep` cherche les préfixes des clés Groq et Pinecone : une seule ligne doit sortir, celle de ce fichier. Une deuxième ligne, c'est une clé dans le dépôt.

Publier avec la CLI GitHub (`gh`, à installer depuis https://cli.github.com/ si besoin) :

```bash
gh auth login
gh repo create inpt-prusa-rag --private --source=. --push
```

Pour `gh auth login`, choisir GitHub.com, HTTPS, connexion par navigateur.

Une clé poussée sur GitHub est compromise, même si vous la supprimez au commit suivant : l'historique la garde. La seule réponse est de la révoquer et d'en créer une autre.

### TP4 · Déploiement sur Streamlit Community Cloud (13 min)

Objectif : faire tourner l'application ailleurs que sur votre PC, avec une configuration injectée par la plateforme.

1. Dans Pinecone, créer une deuxième clé : `inpt-prusa-streamlit`. Elle sert uniquement à l'app en ligne. La clé d'ingestion reste sur votre poste.
2. Sur https://share.streamlit.io/, se connecter avec GitHub. Si votre dépôt privé n'apparaît pas dans la liste : *Settings > Linked accounts > Private access > Connect here*, puis *Authorize streamlit* côté GitHub.
3. *Create app > Deploy a public app from GitHub*. L'intitulé dit « public », mais une app issue d'un dépôt privé reste privée. Renseigner :
   - Repository : `votre-compte/inpt-prusa-rag`
   - Branch : `main`
   - Main file path : `app.py`. Le champ est pré-rempli avec `streamlit_app.py` : corrigez-le.
   - App URL : un sous-domaine libre.
4. *Advanced settings* : Python **3.12** (la valeur par défaut est plus récente), puis les secrets :

   ```toml
   RAG_MODE = "cloud"
   PINECONE_INDEX = "prusa-v1"
   PINECONE_API_KEY = "votre_cle_streamlit"
   GROQ_API_KEY = "votre_cle_groq"
   GROQ_MODEL = "openai/gpt-oss-20b"
   ```

   Guillemets obligatoires. Ne créez pas de fichier `.streamlit/secrets.toml` sur votre poste : les secrets vivent dans la plateforme, nulle part ailleurs.

5. *Deploy*, puis ouvrir les logs (*Manage app*, en bas à droite). Vous devez voir l'installation de `requirements.txt`, sans PyTorch et sans téléchargement d'E5.

Sur Starter, aucune clé Pinecone n'est en lecture seule : l'app en ligne a donc le droit d'écrire dans l'index. Deux clés ne règlent pas ce problème, mais vous pouvez révoquer celle de l'app sans casser l'ingestion.

Quand ça ne démarre pas, lisez la première vraie erreur des logs et classez-la : dépendances, point d'entrée, configuration, authentification ou service distant. Le tableau de `docs/DEPLOIEMENT_CLOUD.md` donne le symptôme de chaque catégorie. Un build vert ne garantit pas que le service fonctionne : avec une clé Pinecone invalide, le déploiement passe et l'app échoue à l'initialisation.

### Validation du déploiement distant (10 min)

Smoke test : on vérifie l'essentiel juste après chaque déploiement, avant de chercher plus loin. Section 3 du relevé :

| Vérification | Attendu |
|---|---|
| Streamlit local arrêté | l'URL répond toujours |
| Retrieval | dense, BM25 et hybride répondent |
| Conversation | deux onglets, deux historiques séparés |
| Traçabilité | sources et passages sous chaque réponse |
| Configuration | aucune clé visible dans l'interface ni dans le dépôt |
| Accès | fenêtre de navigation privée : « You do not have access » |
| Démarrage à froid | réveil en quelques dizaines de secondes |

Pour ouvrir l'accès : *Share*, puis invitez les e-mails de votre équipe et le mien. Les invités se connectent à Streamlit avec cette adresse. Ne passez pas l'app en public : n'importe qui consommerait votre quota Groq et lirait des extraits d'un corpus non redistribuable. L'offre gratuite autorise une seule app privée par compte.

Ensuite, rejouez le relevé de référence sur votre URL et notez la latence perçue, démarrage à froid compris.

---

## 04 · Cycle logiciel automatisé (20 min)

### TP5 · Premier cycle CI/CD (15 min)

Objectif : livrer une modification de votre poste jusqu'à l'app en ligne, par le chemin standard : branche, pull request, CI, merge, redéploiement. Aucun push direct sur `main`.

```bash
git switch -c v1.1
mkdir -p .github/workflows
cp ci/ci.yml .github/workflows/ci.yml
```

PowerShell : `New-Item -ItemType Directory -Force .github/workflows` puis `Copy-Item ci/ci.yml .github/workflows/ci.yml`.

Dans `app.py`, passer `VERSION = "RAG v1"` à `VERSION = "RAG v1.1"`. Puis :

```bash
python -m pytest -q
git add .github/workflows/ci.yml app.py
git commit -m "V1.1 : CI GitHub Actions et étiquette de version"
git push -u origin v1.1
gh pr create --fill --base main
gh pr checks --watch
```

Si `gh pr checks` répond `no checks reported`, GitHub n'a pas encore créé le job : attendez quelques secondes et relancez. En répétition, la CI passait au vert en 31 à 34 s.

CI verte, on fusionne :

```bash
gh pr merge --merge --delete-branch
```

Streamlit détecte le push sur `main` et redéploie seul. Une à deux minutes plus tard, rechargez l'app : `RAG v1.1`.

**Critères :** CI verte sur la PR · `main` à jour sans push direct · nouvelle version en ligne sans action manuelle.

Deux remarques. La CI et le déploiement sont deux mécanismes indépendants : Streamlit redéploie à chaque push sur `main`, que la CI soit verte ou rouge. Et sur un dépôt privé gratuit, GitHub ne peut pas bloquer un merge tant que la CI est rouge : « pas de merge sans CI verte » reste une règle d'équipe, à vous de la tenir.

Ouvrez `ci/ci.yml` : la CI installe `requirements.txt` et lance `pytest`, sans secret ni appel réseau. Elle est rapide et gratuite, mais elle ne dit rien de la qualité des réponses. C'est le sujet de la séance 4.

---

## 05 · Exploitation et limites (45 min)

### TP6 · Mettre à jour la base de connaissances (15 min)

Le code et les données n'ont pas le même cycle de vie. Le code suit PR, CI, merge et redéploiement. Les données suivent fichier, ingestion et index. Ici, vous mettez à jour la base sans toucher au dépôt.

Le dossier `TP6_ATELIER-872/` livré à côté du projet contient une note fictive et son entrée de manifeste.

1. Copier la note dans le corpus :

   ```bash
   cp ../TP6_ATELIER-872/tp_atelier.md data/corpus/documents/articles/
   ```

   PowerShell : `Copy-Item ..\TP6_ATELIER-872\tp_atelier.md data\corpus\documents\articles\`

2. Ouvrir `data/corpus/manifest.json` et ajouter le contenu de `TP6_ATELIER-872/manifest_entry.json` **à la fin** de la liste. N'oubliez pas la virgule après l'entrée précédente. L'ajouter à la fin préserve les identifiants des passages existants. Vérifier :

   ```bash
   python -c "import json; print(len(json.load(open('data/corpus/manifest.json', encoding='utf-8'))))"
   ```

   Attendu : `12`.

3. Réindexer (mode cloud, puisque `.env.cloud` existe) :

   ```bash
   python -m rag.ingestion --replace
   ```

   Attendu : `466 passages`. `--replace` réécrit tout l'index : ne l'utilisez que sur le vôtre.

4. Recharger **l'app en ligne** et demander : « Quel est le code de suivi de l'atelier de démonstration ? ». Attendu : `ATELIER-872 [1]`, bandeau à 466 passages.
5. `git status` : rien à committer. La base a changé, le dépôt non.

Le remplacement complet est simple, mais il n'est pas atomique : pendant l'opération, l'app en ligne interroge un index incomplet. L'indexation incrémentale est le sujet de la séance 5.

### Analyse des défaillances et diagnostic (25 min)

Sur votre app en ligne, jouez ces scénarios et remplissez la section 4 du relevé :

| Scénario |
|---|
| « Bonjour, comment vas-tu ? » |
| « Qui es-tu ? » |
| « Quel est le principe de fonctionnement de la SuperPINDA ? » |
| Incident #5201 : identifier le firmware et le port série |
| Une question technique sur la Bambu Lab X1 Carbon |
| Une question de suivi ambiguë, qui renvoie à l'échange précédent |
| La même question avec top-k = 1, 5 puis 10 |
| Cinq ou six questions envoyées très vite |

Pour chaque anomalie, notez : la requête, la configuration (méthode, top-k, filtre), les passages récupérés, la réponse, et l'élément qui localise la défaillance. Puis classez-la : routage conversationnel, reformulation, retrieval, génération, latence ou quotas d'API.

Pour localiser une défaillance, ouvrez *Passages et diagnostics* : la requête recherchée, les passages et leurs scores, les temps de chaque étape, les tokens. Si le bon passage n'est pas dans la liste, regardez du côté du retrieval ou de la reformulation. S'il y est et que la réponse est fausse, c'est la génération.

Une mauvaise réponse est un symptôme, pas un diagnostic. On ne corrige rien aujourd'hui : vos anomalies deviennent le jeu de test de la séance 4.

---

## Rendu

1. Invitez-moi sur l'app (*Share*) et sur le dépôt (*Settings > Collaborators*). Je vous donne l'adresse en séance.
2. Committez le relevé sur une branche, faites-le passer par une PR, puis fusionnez.
3. Envoyez l'URL de l'app et le lien du dépôt.

Gardez vos clés et votre index : ils servent jusqu'à la séance 7. Si une clé fuit, révoquez-la dans la console et créez-en une autre.

## Documentation

- Pinecone, inférence intégrée : https://docs.pinecone.io/guides/index-data/indexing-overview
- Pinecone, clés API : https://docs.pinecone.io/guides/projects/manage-api-keys
- Streamlit, déploiement : https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy
- Streamlit, secrets : https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management
- GitHub Actions : https://docs.github.com/en/actions
- Groq, limites : https://console.groq.com/docs/rate-limits
