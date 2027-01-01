"""Réglages de Gunicorn, lus d'office au démarrage depuis ce dossier (WorkingDirectory du service)."""


def post_worker_init(worker):
    """Prépare l'export CSV des listes dans chaque processus, l'un après l'autre (listes/prechauffage.py)."""
    from listes.prechauffage import demarrer

    demarrer(attente=30 + 30 * (worker.age % 2))
