# ADR 001 — API et client web

FastAPI expose les prédictions et valide les relevés. Le modèle est chargé une fois au démarrage. Le client HTML appelle l’API avec Fetch et affiche le risque ainsi que le franchissement du seuil.

La route de prédiction demande une clé transmise dans l’en-tête `X-API-Key`. La clé est définie côté serveur dans l’environnement et saisie à la demande dans le navigateur. La route de santé est publique. Les requêtes du client web passent par une liste explicite d’origines CORS.
