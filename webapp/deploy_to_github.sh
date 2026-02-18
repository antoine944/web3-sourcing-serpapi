#!/bin/bash

# Script pour pousser le projet sur GitHub
# Exécute-le depuis le dossier Applications

cd /Users/antoinebremond/Applications

# Initialiser Git (si pas déjà fait)
git init

# Ajouter tous les fichiers
git add main.py requirements.txt README.md webapp/

# Créer le premier commit
git commit -m "Initial version: Web3 sourcing tool with Streamlit app"

# Renommer la branche en main
git branch -M main

# Ajouter le remote GitHub
git remote add origin https://github.com/antoine944/web3-sourcing-serpapi.git

# Pousser vers GitHub
git push -u origin main

echo "✅ Code poussé sur GitHub !"
echo "Tu peux maintenant aller sur Streamlit Cloud pour déployer l'app."
