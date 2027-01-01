"""API de gestion de tâches (FastAPI), avec stockage dans PostgreSQL."""
import os
import socket

import psycopg
from fastapi import FastAPI, HTTPException
from prometheus_fastapi_instrumentator import Instrumentator
from psycopg.rows import dict_row
from pydantic import BaseModel

# --- Configuration ---
# Lue dans les variables d'environnement ; valeurs par défaut pour le développement local.
APP_VERSION = os.getenv("APP_VERSION", "dev")
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "tasks"),
    "user": os.getenv("DB_USER", "tasks"),
    "password": os.getenv("DB_PASSWORD", "tasks"),
    "connect_timeout": 3,  # secondes : échoue vite si la base est injoignable
}

app = FastAPI(title="TP DevOps - API de tâches", version=APP_VERSION)

# Expose le nombre et la durée des requêtes HTTP sur /metrics, au format Prometheus.
# /metrics est exclu des mesures pour ne pas compter les collectes elles-mêmes.
Instrumentator(excluded_handlers=["/metrics"]).instrument(app).expose(app)

# Évite de relancer le CREATE TABLE à chaque requête (état propre à chaque processus)
table_prete = False


# Corps attendu par POST /tasks ; FastAPI répond 422 s'il est invalide
class NouvelleTache(BaseModel):
    title: str


# --- Accès à la base de données ---
def connexion():
    """Ouvre une connexion à PostgreSQL ; lève une erreur HTTP 503 si la base est injoignable."""
    try:
        return psycopg.connect(**DB_CONFIG, row_factory=dict_row)
    except psycopg.OperationalError as erreur:
        print(f"[ERREUR] Base injoignable : {erreur}", flush=True)
        raise HTTPException(
            status_code=503,
            detail=f"Base de données injoignable ({DB_CONFIG['host']}:{DB_CONFIG['port']})",
        )


def connexion_avec_table():
    """Ouvre une connexion et crée la table 'tasks' au premier appel si elle n'existe pas."""
    global table_prete
    conn = connexion()
    if not table_prete:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS tasks ("
            " id SERIAL PRIMARY KEY,"
            " title TEXT NOT NULL,"
            " done BOOLEAN NOT NULL DEFAULT FALSE)"
        )
        conn.commit()
        table_prete = True
    return conn


# --- Routes ---
# Utilisée avec « with », une connexion psycopg est validée (commit) puis fermée en sortie
# de bloc, ou annulée (rollback) en cas d'exception.
@app.get("/")
def accueil():
    # hostname = nom du pod : permet d'observer la répartition de charge entre réplicas
    return {
        "message": "Bonjour depuis l'API du TP DevOps, version Kubernetes !",
        "version": APP_VERSION,
        "hostname": socket.gethostname(),
    }


@app.get("/health")
def health():
    # Sonde liveness. Ne teste volontairement pas la base : une panne de PostgreSQL
    # ne doit pas provoquer le redémarrage des pods de l'API.
    return {"status": "ok"}


@app.get("/ready")
def ready():
    # Sonde readiness : répond 503 tant que la base est injoignable, ce qui retire
    # le pod du Service sans le redémarrer.
    with connexion() as conn:
        conn.execute("SELECT 1")
    return {"status": "ready"}


@app.get("/tasks")
def lister_taches():
    with connexion_avec_table() as conn:
        return conn.execute("SELECT id, title, done FROM tasks ORDER BY id").fetchall()


@app.post("/tasks", status_code=201)
def creer_tache(tache: NouvelleTache):
    with connexion_avec_table() as conn:
        # Requête paramétrée (%s) : protège contre les injections SQL
        return conn.execute(
            "INSERT INTO tasks (title) VALUES (%s) RETURNING id, title, done",
            (tache.title,),
        ).fetchone()