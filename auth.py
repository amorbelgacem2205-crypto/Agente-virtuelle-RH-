"""
Authentification — gestion des comptes RH (multi-entreprise).

- 1 entreprise = 1 compte RH (modèle simple choisi pour la v1)
- Mots de passe stockés en bcrypt (jamais en clair)
- Base SQLite locale (auth.db) — passera à PostgreSQL si on déploie sur SaaS
"""

from __future__ import annotations

import re
import sqlite3
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Optional

import bcrypt

from outils import contexte

# ----------------------------------------------------------------------
# Emplacement de la base de comptes
# ----------------------------------------------------------------------
RACINE_PROJET = Path(__file__).parent
BASE_AUTH = RACINE_PROJET / "auth.db"


# ----------------------------------------------------------------------
# Initialisation de la base
# ----------------------------------------------------------------------
def _connexion() -> sqlite3.Connection:
    conn = sqlite3.connect(BASE_AUTH)
    conn.row_factory = sqlite3.Row
    return conn


def initialiser_base() -> None:
    """Crée la table des entreprises si elle n'existe pas."""
    with _connexion() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS entreprises (
                id_entreprise   TEXT PRIMARY KEY,
                nom_entreprise  TEXT NOT NULL,
                email           TEXT NOT NULL UNIQUE,
                mot_de_passe    TEXT NOT NULL,
                langue          TEXT NOT NULL DEFAULT 'FR',
                date_creation   TEXT NOT NULL,
                derniere_connexion TEXT
            )
        """)
        conn.commit()


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def _slug(texte: str) -> str:
    """Transforme 'Ma Super Boîte' → 'ma-super-boite' (pour l'ID d'entreprise)."""
    texte = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    texte = texte.lower()
    texte = re.sub(r"[^a-z0-9]+", "-", texte).strip("-")
    return texte or "entreprise"


def _hash(mot_de_passe: str) -> str:
    return bcrypt.hashpw(mot_de_passe.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _verifier_hash(mot_de_passe: str, hash_stocke: str) -> bool:
    try:
        return bcrypt.checkpw(mot_de_passe.encode("utf-8"), hash_stocke.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def _id_unique(nom_entreprise: str) -> str:
    """Renvoie un id_entreprise unique en base, en suffixant -2, -3… si besoin."""
    base = _slug(nom_entreprise)
    candidat = base
    n = 2
    with _connexion() as conn:
        while conn.execute(
            "SELECT 1 FROM entreprises WHERE id_entreprise = ?", (candidat,)
        ).fetchone() is not None:
            candidat = f"{base}-{n}"
            n += 1
    return candidat


# ----------------------------------------------------------------------
# Inscription / connexion
# ----------------------------------------------------------------------
class ErreurAuth(Exception):
    """Erreur applicative côté authentification (à afficher à l'utilisateur)."""


def inscrire(
    nom_entreprise: str,
    email: str,
    mot_de_passe: str,
    langue: str = "FR",
    copier_demo: bool = False,
) -> dict:
    """Crée un compte entreprise + son espace de données.

    Returns :
        { "id_entreprise", "nom_entreprise", "email", "langue" }
    """
    initialiser_base()

    nom_entreprise = (nom_entreprise or "").strip()
    email = (email or "").strip().lower()
    mot_de_passe = mot_de_passe or ""

    if not nom_entreprise:
        raise ErreurAuth("Le nom de l'entreprise est obligatoire.")
    if not email or "@" not in email:
        raise ErreurAuth("Email invalide.")
    if len(mot_de_passe) < 8:
        raise ErreurAuth("Le mot de passe doit faire au moins 8 caractères.")

    with _connexion() as conn:
        existe = conn.execute(
            "SELECT 1 FROM entreprises WHERE email = ?", (email,)
        ).fetchone()
        if existe:
            raise ErreurAuth(
                "Un compte existe déjà avec cet email. Essaie de te connecter."
            )

        id_ent = _id_unique(nom_entreprise)
        conn.execute(
            """
            INSERT INTO entreprises
                (id_entreprise, nom_entreprise, email, mot_de_passe, langue, date_creation)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                id_ent,
                nom_entreprise,
                email,
                _hash(mot_de_passe),
                langue.upper(),
                datetime.utcnow().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()

    # Création de l'espace de données isolé pour cette entreprise
    contexte.initialiser_espace_entreprise(id_ent, copier_demo=copier_demo)

    return {
        "id_entreprise": id_ent,
        "nom_entreprise": nom_entreprise,
        "email": email,
        "langue": langue.upper(),
    }


def se_connecter(email: str, mot_de_passe: str) -> dict:
    """Vérifie les identifiants. Renvoie les infos du compte ou lève ErreurAuth."""
    initialiser_base()

    email = (email or "").strip().lower()
    mot_de_passe = mot_de_passe or ""

    if not email or not mot_de_passe:
        raise ErreurAuth("Email et mot de passe obligatoires.")

    with _connexion() as conn:
        ligne = conn.execute(
            "SELECT * FROM entreprises WHERE email = ?", (email,)
        ).fetchone()

        if not ligne or not _verifier_hash(mot_de_passe, ligne["mot_de_passe"]):
            raise ErreurAuth("Email ou mot de passe incorrect.")

        # Mise à jour de la dernière connexion
        conn.execute(
            "UPDATE entreprises SET derniere_connexion = ? WHERE id_entreprise = ?",
            (datetime.utcnow().isoformat(timespec="seconds"), ligne["id_entreprise"]),
        )
        conn.commit()

    return {
        "id_entreprise": ligne["id_entreprise"],
        "nom_entreprise": ligne["nom_entreprise"],
        "email": ligne["email"],
        "langue": ligne["langue"],
    }


def changer_mot_de_passe(email: str, ancien: str, nouveau: str) -> None:
    """Change le mot de passe d'un compte (après vérification de l'ancien)."""
    if len(nouveau) < 8:
        raise ErreurAuth("Le nouveau mot de passe doit faire au moins 8 caractères.")
    se_connecter(email, ancien)  # lève si l'ancien est faux
    with _connexion() as conn:
        conn.execute(
            "UPDATE entreprises SET mot_de_passe = ? WHERE email = ?",
            (_hash(nouveau), email.strip().lower()),
        )
        conn.commit()


def info_entreprise(id_entreprise: str) -> Optional[dict]:
    """Renvoie les infos d'une entreprise (pour affichage / debug)."""
    with _connexion() as conn:
        ligne = conn.execute(
            "SELECT id_entreprise, nom_entreprise, email, langue, date_creation, derniere_connexion "
            "FROM entreprises WHERE id_entreprise = ?",
            (id_entreprise,),
        ).fetchone()
    return dict(ligne) if ligne else None
