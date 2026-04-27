"""
Contexte d'entreprise — gère l'isolation des données par entreprise (multi-tenant).

Quand une entreprise se connecte, on appelle `definir_entreprise(id_entreprise)`.
Tous les outils RH (data_processor, facturation, faq_rh, etc.) utilisent ensuite
les fonctions ci-dessous pour récupérer les chemins de fichiers de CETTE entreprise.

Structure de fichiers :
    entreprises/
        <id_entreprise>/
            employes.csv
            clients.csv
            factures.csv
            politique_rh_fr.md
            politique_rh_de.md
            documents_generes/
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

# ----------------------------------------------------------------------
# Racine du projet et dossier des entreprises
# ----------------------------------------------------------------------
RACINE_PROJET = Path(__file__).parent.parent
ENTREPRISES_DIR = RACINE_PROJET / "entreprises"
DONNEES_DEMO_DIR = RACINE_PROJET / "donnees"  # garde-fou : données de démo d'origine

# Variable d'environnement utilisée pour propager le contexte aux sous-processus
# (Streamlit, threads, etc.). Une session = une entreprise active.
_VAR_ENV = "AGENTE_RH_ENTREPRISE_ID"


# ----------------------------------------------------------------------
# Définition / lecture du contexte courant
# ----------------------------------------------------------------------
def definir_entreprise(id_entreprise: str) -> None:
    """Active l'entreprise courante (à appeler après le login)."""
    if not id_entreprise:
        raise ValueError("id_entreprise vide")
    os.environ[_VAR_ENV] = str(id_entreprise)


def entreprise_courante() -> str | None:
    """Renvoie l'ID de l'entreprise active, ou None si personne n'est connecté."""
    return os.environ.get(_VAR_ENV)


def reinitialiser() -> None:
    """Efface le contexte courant (à appeler au logout)."""
    os.environ.pop(_VAR_ENV, None)


# ----------------------------------------------------------------------
# Chemins de fichiers pour l'entreprise active
# ----------------------------------------------------------------------
def _exiger_entreprise() -> str:
    eid = entreprise_courante()
    if not eid:
        # Garde-fou : si aucun login n'est fait, on retombe sur les données de démo
        # (utile pour les tests CLI / le mode démo de agente_rh.py).
        return "_demo"
    return eid


def dossier_entreprise() -> Path:
    """Dossier racine de l'entreprise courante (créé si besoin)."""
    eid = _exiger_entreprise()
    chemin = ENTREPRISES_DIR / eid
    chemin.mkdir(parents=True, exist_ok=True)
    return chemin


def donnees_dir() -> Path:
    """Équivalent de l'ancien `donnees/` mais isolé par entreprise."""
    chemin = dossier_entreprise()
    chemin.mkdir(parents=True, exist_ok=True)
    return chemin


def documents_dir() -> Path:
    """Dossier où les attestations / contrats / PDF sont enregistrés."""
    chemin = dossier_entreprise() / "documents_generes"
    chemin.mkdir(parents=True, exist_ok=True)
    return chemin


# Raccourcis vers les fichiers usuels
def fichier_employes() -> Path:
    return donnees_dir() / "employes.csv"


def fichier_clients() -> Path:
    return donnees_dir() / "clients.csv"


def fichier_factures() -> Path:
    return donnees_dir() / "factures.csv"


def fichier_politique_rh(langue: str = "fr") -> Path:
    return donnees_dir() / f"politique_rh_{langue.lower()}.md"


# ----------------------------------------------------------------------
# Initialisation d'un nouvel espace entreprise
# ----------------------------------------------------------------------
# En-têtes des CSV de départ (cohérents avec les fichiers de démo existants)
_ENTETES_EMPLOYES = (
    "matricule,nom,prenom,email,date_naissance,date_embauche,service,poste,"
    "salaire_mensuel_chf,canton,jours_vacances_pris,solde_vacances\n"
)
_ENTETES_CLIENTS = (
    "id_client,nom,contact,email,telephone,adresse,npa,ville,pays,no_tva\n"
)
_ENTETES_FACTURES = (
    "numero,id_client,date_emission,montant_ht,taux_tva,montant_tva,montant_ttc,"
    "description,statut,date_echeance,date_paiement\n"
)


def initialiser_espace_entreprise(id_entreprise: str, copier_demo: bool = False) -> Path:
    """Crée la structure de fichiers pour une nouvelle entreprise.

    Args:
        id_entreprise : identifiant unique (slug) de l'entreprise
        copier_demo : si True, copie les fichiers de démo comme point de départ
                      (pratique pour qu'un nouveau client voie un exemple).
                      Si False, crée des CSV vides avec juste les en-têtes.

    Returns:
        Le chemin du dossier créé.
    """
    chemin = ENTREPRISES_DIR / id_entreprise
    chemin.mkdir(parents=True, exist_ok=True)
    (chemin / "documents_generes").mkdir(exist_ok=True)

    employes = chemin / "employes.csv"
    clients = chemin / "clients.csv"
    factures = chemin / "factures.csv"

    if copier_demo and DONNEES_DEMO_DIR.exists():
        # Copie les CSV et les politiques RH des données de démo
        for nom in ("employes.csv", "clients.csv", "factures.csv",
                    "politique_rh.md", "politique_rh_fr.md", "politique_rh_de.md"):
            src = DONNEES_DEMO_DIR / nom
            dst = chemin / nom
            if src.exists() and not dst.exists():
                shutil.copy2(src, dst)
    else:
        # Démarrage à vide : juste les en-têtes
        if not employes.exists():
            employes.write_text(_ENTETES_EMPLOYES, encoding="utf-8")
        if not clients.exists():
            clients.write_text(_ENTETES_CLIENTS, encoding="utf-8")
        if not factures.exists():
            factures.write_text(_ENTETES_FACTURES, encoding="utf-8")

        # Politique RH par défaut (texte minimal que le RH pourra remplacer)
        politique_defaut_fr = (
            "# Politique RH\n\n"
            "Ce document est un point de départ. Modifie-le pour décrire les règles "
            "de ton entreprise (congés, télétravail, code de conduite, etc.).\n\n"
            "## Congés\n\n"
            "- À compléter\n\n"
            "## Télétravail\n\n"
            "- À compléter\n\n"
            "## Code de conduite\n\n"
            "- À compléter\n"
        )
        politique_defaut_de = (
            "# HR-Richtlinie\n\n"
            "Dieses Dokument ist ein Ausgangspunkt. Passe es an, um die Regeln deines "
            "Unternehmens zu beschreiben (Ferien, Homeoffice, Verhaltenskodex usw.).\n\n"
            "## Ferien\n\n"
            "- Auszufüllen\n\n"
            "## Homeoffice\n\n"
            "- Auszufüllen\n\n"
            "## Verhaltenskodex\n\n"
            "- Auszufüllen\n"
        )
        for nom, contenu in (
            ("politique_rh_fr.md", politique_defaut_fr),
            ("politique_rh_de.md", politique_defaut_de),
            ("politique_rh.md", politique_defaut_fr),  # fallback sans suffixe
        ):
            cible = chemin / nom
            if not cible.exists():
                cible.write_text(contenu, encoding="utf-8")

    return chemin
