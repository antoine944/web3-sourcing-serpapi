## WebApp de sourcing (Streamlit + SerpApi)

### Installation

Depuis le dossier `webapp/` :

```bash
cd /Users/antoinebremond/Applications/webapp
python3 -m venv .venv
PYTHONPYCACHEPREFIX="$PWD/.pycache" PIP_NO_CACHE_DIR=1 .venv/bin/python -m pip install --no-compile -r requirements.txt
```

### Configurer la clé SerpApi

Option A (recommandé) : variable d’environnement

```bash
export SERPAPI_API_KEY="TA_CLE_SERPAPI"
```

Option B : la coller dans l’interface (sidebar) au lancement.

### Lancer la WebApp

```bash
cd /Users/antoinebremond/Applications/webapp
PYTHONPYCACHEPREFIX="$PWD/.pycache" .venv/bin/streamlit run app.py
```

### Launch the English WebApp

```bash
cd /Users/antoinebremond/Applications/webapp
PYTHONPYCACHEPREFIX="$PWD/.pycache" .venv/bin/streamlit run app_en.py
```

### Partage avec tes collègues

- **Interne** : vous lancez tous l’app localement, chacun avec sa clé (ou une clé partagée).
- **Hébergé** : déploiement sur Streamlit Community Cloud / serveur interne.
  - Dans ce cas, mets la clé dans les **Secrets** (ou variable d’environnement du serveur), pas dans le code.

