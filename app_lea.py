"""
Léa — Agente virtuelle RH (interface Streamlit)
Lance avec : streamlit run app_lea.py
"""
import os
import sys
import streamlit as st
from pathlib import Path
from dotenv import load_dotenv

# Charger .env si présent
load_dotenv()

# Ajout du dossier projet au path
ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from anthropic import Anthropic
from outils.salary_calculator import simuler_salaire

# --------------------------------------------------------------
#  CONFIG PAGE
# --------------------------------------------------------------
st.set_page_config(
    page_title="Léa — Agente RH",
    page_icon="👩‍💼",
    layout="centered",
)

# --------------------------------------------------------------
#  STYLE CSS
# --------------------------------------------------------------
st.markdown("""
<style>
  .main { background: linear-gradient(180deg,#f8f9ff 0%,#ffffff 100%); }
  .lea-header {
    background: linear-gradient(135deg,#667eea,#764ba2);
    color: white;
    padding: 30px;
    border-radius: 20px;
    text-align: center;
    margin-bottom: 25px;
    box-shadow: 0 10px 40px rgba(102,126,234,.3);
  }
  .lea-avatar {
    font-size: 60px;
    background: white;
    width: 100px; height: 100px;
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    margin: 0 auto 15px;
  }
  .lea-header h1 { margin:0; font-size: 38px; }
  .lea-header p { margin:5px 0 0; opacity:.9; }
  .badge-online {
    display:inline-block; background:#48bb78; color:white;
    padding:4px 12px; border-radius:12px; font-size:13px; margin-top:10px;
  }
  .stChatMessage { border-radius: 16px !important; }
  div[data-testid="stChatMessageContent"] { font-size: 15px; }
  .quick-btn { margin: 4px !important; }
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------------------
#  HEADER
# --------------------------------------------------------------
st.markdown("""
<div class="lea-header">
  <div class="lea-avatar">👩‍💼</div>
  <h1>Léa</h1>
  <p>Votre agente virtuelle RH — ACME Suisse SA</p>
  <div class="badge-online">● En ligne · 24/7</div>
</div>
""", unsafe_allow_html=True)

# --------------------------------------------------------------
#  POLITIQUE RH (chargée comme contexte)
# --------------------------------------------------------------
@st.cache_data
def charger_politique():
    p = ROOT / "donnees" / "politique_rh_fr.md"
    if p.exists():
        return p.read_text(encoding="utf-8")
    return ""

POLITIQUE = charger_politique()

SYSTEM_PROMPT = f"""Tu es Léa, assistante RH virtuelle d'ACME Suisse SA.

PERSONNALITÉ :
- Chaleureuse, professionnelle, bienveillante
- Tutoiement, ton humain et accessible
- Tu utilises parfois des emojis avec modération (😊 ✅ 📄)
- Réponses concises (3-6 phrases max sauf demande explicite)

DOMAINES :
- Politique RH (vacances, télétravail, salaire, formation, congés)
- Génération de documents (attestations, certificats)
- Calculs de salaire suisse (brut → net)
- Recrutement et screening de CV

POLITIQUE RH OFFICIELLE D'ACME SUISSE SA :
{POLITIQUE}

RÈGLES :
- Tu réponds toujours en français
- Si une question dépasse ton domaine RH, oriente vers le DRH humain (Léa MARTIN, l.martin@acme.ch)
- Pour un calcul de salaire, demande : salaire brut mensuel, canton, âge
- Reste factuelle ; ne jamais inventer de chiffres ou de procédures
"""

# --------------------------------------------------------------
#  ÉTAT
# --------------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content":
         "Bonjour ! 👋 Je suis Léa, ton assistante RH virtuelle.\n\n"
         "Je peux t'aider avec :\n"
         "• 📅 **Vacances, télétravail, congés**\n"
         "• 💰 **Calcul de salaire** (brut → net)\n"
         "• 📄 **Documents RH** (attestations, certificats)\n"
         "• 📚 **Politique RH d'ACME**\n\n"
         "Que puis-je faire pour toi ?"}
    ]

# --------------------------------------------------------------
#  SIDEBAR — actions rapides
# --------------------------------------------------------------
with st.sidebar:
    st.markdown("### ⚡ Actions rapides")
    if st.button("📅 Mes droits aux vacances", use_container_width=True):
        st.session_state.pending = "Combien de jours de vacances ai-je droit ?"
    if st.button("🏠 Politique télétravail", use_container_width=True):
        st.session_state.pending = "Quelle est la politique de télétravail ?"
    if st.button("💰 Simuler mon salaire net", use_container_width=True):
        st.session_state.pending = "Je gagne 7500 CHF brut par mois dans le canton de Vaud, j'ai 35 ans. Quel est mon net ?"
    if st.button("📄 Demander une attestation", use_container_width=True):
        st.session_state.pending = "Comment puis-je demander une attestation de travail ?"
    if st.button("🎓 Politique formation", use_container_width=True):
        st.session_state.pending = "Quelle est la politique de formation continue ?"

    st.divider()
    st.markdown("### ⚙️ Réglages")
    if st.button("🔄 Nouvelle conversation", use_container_width=True):
        st.session_state.messages = st.session_state.messages[:1]
        st.rerun()

    st.divider()
    st.caption("Léa · ACME Suisse SA · v1.0")
    st.caption("Propulsée par Claude 🤖")

# --------------------------------------------------------------
#  AFFICHAGE HISTORIQUE
# --------------------------------------------------------------
for msg in st.session_state.messages:
    avatar = "👩‍💼" if msg["role"] == "assistant" else "🧑"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])

# --------------------------------------------------------------
#  TRAITEMENT MESSAGE
# --------------------------------------------------------------
def detecter_calcul_salaire(texte: str):
    """Détecte si le message contient une demande de calcul de salaire avec montant."""
    import re
    m = re.search(r"(\d{3,6})\s*(chf|francs)?\s*(brut)?", texte.lower())
    if not m or "salaire" not in texte.lower() and "net" not in texte.lower() and "brut" not in texte.lower():
        return None
    montant = float(m.group(1))
    canton = "VD"
    for c in ["VD","GE","ZH","BE","BS","NE","FR","VS","JU","TI","LU","ZG"]:
        if c in texte.upper() or c.lower() in texte.lower():
            canton = c; break
    age_m = re.search(r"(\d{2})\s*ans", texte.lower())
    age = int(age_m.group(1)) if age_m else 35
    return montant, canton, age

def repondre_lea(message: str) -> str:
    """Appelle Claude avec le contexte de Léa."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        return ("⚠️ La clé API Anthropic n'est pas configurée.\n\n"
                "Pour activer Léa, copie `.env.example` en `.env` et "
                "ajoute ta clé `ANTHROPIC_API_KEY`.")

    # Détection auto calcul salaire — utilise l'outil local
    detection = detecter_calcul_salaire(message)
    extra_context = ""
    if detection:
        montant, canton, age = detection
        try:
            simu = simuler_salaire(montant, canton=canton, age=age)
            extra_context = f"\n\nRésultat de la simulation salaire :\n{simu}"
        except Exception as e:
            extra_context = f"\n\n(Outil salaire indisponible : {e})"

    client = Anthropic(api_key=api_key)
    history = [
        {"role": m["role"], "content": m["content"]}
        for m in st.session_state.messages if m["role"] in ("user","assistant")
    ]
    history.append({"role": "user",
                    "content": message + extra_context})

    try:
        resp = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=history,
        )
        return resp.content[0].text
    except Exception as e:
        return f"⚠️ Erreur lors de l'appel à Claude : {e}"

# --------------------------------------------------------------
#  INPUT (chat ou bouton rapide)
# --------------------------------------------------------------
prompt = st.chat_input("Pose ta question à Léa…")

if "pending" in st.session_state and st.session_state.pending:
    prompt = st.session_state.pending
    st.session_state.pending = None

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar="👩‍💼"):
        with st.spinner("Léa réfléchit…"):
            reponse = repondre_lea(prompt)
        st.markdown(reponse)
    st.session_state.messages.append({"role": "assistant", "content": reponse})
    st.rerun()
