# Image de l'API de gestion de tâches (FastAPI, servie par Uvicorn)

# Variante slim : Debian minimale, pour limiter la taille et la surface d'attaque
FROM python:3.12-slim

# Correctifs de sécurité Debian parus depuis la publication de l'image de base
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*

# Désactive la mise en tampon des sorties : les logs sont visibles en temps réel
ENV PYTHONUNBUFFERED=1

# Compte non privilégié, utilisé à l'exécution
RUN useradd --create-home appuser

WORKDIR /app

# Dépendances copiées avant le code : cette couche reste en cache tant que
# requirements.txt ne change pas
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ .

USER appuser

# Indicatif : EXPOSE documente le port, sans le publier
EXPOSE 8000

# 0.0.0.0 : écoute sur toutes les interfaces, pour être joignable hors du conteneur
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]