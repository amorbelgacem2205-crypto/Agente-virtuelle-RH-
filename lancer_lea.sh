#!/bin/bash
# Lance Léa en local sur http://localhost:8501

cd "$(dirname "$0")"

# Active le venv
source venv/bin/activate

# Vérifie la clé API
if [ ! -f .env ]; then
  echo "⚠️  Fichier .env manquant. Copie .env.example en .env et ajoute ta clé ANTHROPIC_API_KEY."
  echo ""
  echo "    cp .env.example .env"
  echo "    nano .env   # puis colle ta clé"
  echo ""
  exit 1
fi

echo "🚀 Lancement de Léa sur http://localhost:8501"
echo "   (Ctrl+C pour arrêter)"
echo ""

streamlit run app_lea.py --server.port 8501 --browser.gatherUsageStats false
