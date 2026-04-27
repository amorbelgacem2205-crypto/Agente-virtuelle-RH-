# Léa — Assistante RH virtuelle

Léa est une assistante RH propulsée par Claude (Anthropic). Elle gère :

- politique RH (vacances, télétravail, congés, formation)
- calcul de salaire suisse (brut → net, par canton)
- génération de documents (attestations, certificats, contrats)
- recherche d'employés, statistiques RH
- screening de CV
- lecture / réponse d'emails (optionnel)
- multi-entreprise : chaque société a son propre compte et son espace de données isolé

Interface : Streamlit. Backend : Anthropic API (Claude Sonnet 4.5).

---

## Démo SaaS — partager Léa avec mes collègues

L'app est déployable en un clic sur **Streamlit Community Cloud** (gratuit). Tes collègues recevront une URL `https://...streamlit.app` qu'ils ouvrent dans n'importe quel navigateur.

### Étapes

1. **Pousser le code sur GitHub** (le repo doit être public ou accessible à ton compte Streamlit)
   ```bash
   git push origin main
   ```

2. **Déployer**
   - Va sur https://share.streamlit.io
   - Clique sur **"Create app"** → **"Deploy from GitHub"**
   - Sélectionne le repo `Agente-virtuelle-RH-`
   - Branch : `main`
   - Main file path : **`app_web.py`**
   - Clique **"Deploy"**

3. **Configurer la clé API**
   - Une fois l'app déployée, clique sur le menu **⋮** en haut à droite → **Settings** → **Secrets**
   - Colle :
     ```toml
     ANTHROPIC_API_KEY = "sk-ant-api03-TA-CLE-ICI"
     LANGUE = "FR"
     ```
   - Clique **Save**. L'app redémarre automatiquement.

4. **Partager l'URL** avec tes collègues. Chacun crée son compte entreprise et teste Léa avec ses propres données.

> **À savoir** : sur Streamlit Cloud, le système de fichiers est éphémère. Les comptes créés et les données importées sont conservés tant que l'app n'est pas redémarrée par Streamlit (souvent plusieurs jours, mais pas une garantie). Pour un usage production avec persistance, prévoir une base PostgreSQL externe (Supabase, Neon).

---

## Lancement en local

### Pré-requis
- Python 3.11+
- Une clé API Anthropic (https://console.anthropic.com/settings/keys)

### Installation
```bash
git clone https://github.com/amorbelgacem2205-crypto/Agente-virtuelle-RH-.git
cd "Agente virtuelle (RH)"

python3 -m venv venv
source venv/bin/activate            # Windows : venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env                # puis éditer .env et ajouter ta clé
```

### Lancer Léa
```bash
streamlit run app_web.py
```
Le navigateur s'ouvre automatiquement sur http://localhost:8501.

Alternative : `./lancer_lea.sh` (script tout-en-un).

---

## Structure du projet

```
.
├── app_web.py                 # Interface Streamlit principale (multi-tenant + auth)  ← entry point
├── app_lea.py                 # Interface simple mono-tenant (démo ACME, sans auth)
├── agente_rh.py               # Boucle d'agent (Claude + outils)
├── auth.py                    # Inscription / connexion entreprise (bcrypt + SQLite)
├── outils/
│   ├── salary_calculator.py   # Calcul de salaire suisse
│   ├── faq_rh.py              # Politique RH (FAQ)
│   ├── data_processor.py      # Statistiques, recherche employés
│   ├── contrat_generator.py   # Génération de documents PDF/DOCX
│   ├── facturation.py         # Génération de factures
│   ├── exports.py             # Exports Excel
│   ├── email_handler.py       # Lecture/envoi Gmail/Outlook
│   ├── screening_cv.py        # Screening de CV
│   └── contexte.py            # Isolation des données par entreprise
├── donnees/                   # Données démo + données par entreprise
├── .streamlit/
│   ├── config.toml            # Thème
│   └── secrets.toml.example   # Modèle de secrets pour le déploiement
└── requirements.txt
```

---

## Variables d'environnement / secrets

| Clé                  | Obligatoire | Usage                               |
|----------------------|:----------:|--------------------------------------|
| `ANTHROPIC_API_KEY`  | ✅          | Appel à Claude                       |
| `LANGUE`             | non        | `FR` (défaut) ou `DE`                |
| `GMAIL_ADDRESS`      | non        | Email Gmail pour lecture/envoi       |
| `GMAIL_APP_PASSWORD` | non        | Mot de passe d'application Gmail     |
| `OUTLOOK_ADDRESS`    | non        | Email Outlook                        |
| `OUTLOOK_APP_PASSWORD`| non       | Mot de passe d'application Outlook   |

En local : ces variables sont dans `.env`.
Sur Streamlit Cloud : Settings → Secrets (format TOML).

---

## Sécurité

- Mots de passe entreprise hashés avec **bcrypt** — jamais en clair.
- Chaque entreprise a un **espace de données isolé** (`donnees/<id_entreprise>/`).
- Le fichier `auth.db` (comptes) n'est **jamais** poussé sur Git.
- Les secrets sont chargés depuis `.env` (local) ou `st.secrets` (cloud), jamais en dur.

---

## Licence

Projet interne — usage à discuter avec l'auteur.
