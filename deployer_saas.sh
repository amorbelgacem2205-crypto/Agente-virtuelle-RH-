#!/bin/bash
# =============================================================
# Léa — Préparation au déploiement SaaS sur Streamlit Cloud
# =============================================================
# Ce script :
#   1. Nettoie un éventuel verrou git resté
#   2. Vérifie qu'aucun secret ne sera poussé
#   3. Stage + commit + push tout ce qu'il faut
#
# Lance-le depuis le dossier du projet :
#   bash deployer_saas.sh
# =============================================================

set -e
cd "$(dirname "$0")"

echo ""
echo "=== Étape 1/4 : nettoyage des verrous git ==="
rm -f .git/index.lock
echo "OK"

echo ""
echo "=== Étape 2/4 : vérification que les secrets sont ignorés ==="
for f in .env auth.db .streamlit/secrets.toml; do
  if git check-ignore -q "$f" 2>/dev/null; then
    echo "  ✓ $f ignoré"
  else
    if [ -e "$f" ]; then
      echo "  ✗ ATTENTION : $f n'est PAS ignoré et existe — ajoute-le au .gitignore avant de continuer."
      exit 1
    else
      echo "  ✓ $f absent (rien à ignorer)"
    fi
  fi
done

echo ""
echo "=== Étape 3/4 : ajout des fichiers + commit ==="
git add -A
git status --short
echo ""
git diff --cached --stat | tail -1

# Vérification de dernière minute : pas de vraie clé API dans le diff
if git diff --cached | grep -E "sk-ant-api03-[A-Za-z0-9_-]{20,}" >/dev/null; then
  echo ""
  echo "✗ STOP : une vraie clé Anthropic apparaît dans le diff. Annule (git reset) et retire-la avant de continuer."
  exit 1
fi

git commit -m "Préparation du déploiement SaaS (Streamlit Cloud)

- README : guide complet local + déploiement Streamlit Cloud
- .gitignore : exclut auth.db, secrets.toml, documents générés
- .streamlit/config.toml : thème (couleurs Léa)
- .streamlit/secrets.toml.example : modèle de secrets
- Ajout de auth.py, app_lea.py, lancer_lea.sh, contexte.py"

echo ""
echo "=== Étape 4/4 : push sur GitHub ==="
git push origin main

echo ""
echo "=========================================================="
echo "  ✅  Code poussé. Prochaine étape : Streamlit Cloud"
echo "=========================================================="
echo ""
echo "  1. Ouvre https://share.streamlit.io"
echo "  2. 'Create app' → 'Deploy from GitHub'"
echo "  3. Repo : amorbelgacem2205-crypto/Agente-virtuelle-RH-"
echo "     Branch : main"
echo "     Main file : app_web.py"
echo "  4. Une fois déployée : ⋮ → Settings → Secrets, colle :"
echo ""
echo "       ANTHROPIC_API_KEY = \"sk-ant-api03-...\""
echo "       LANGUE = \"FR\""
echo ""
echo "  5. Save → l'app redémarre. Partage l'URL avec tes collègues."
echo ""
