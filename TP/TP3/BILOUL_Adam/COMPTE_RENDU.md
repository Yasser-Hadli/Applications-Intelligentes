# TP3 — Interface de supervision
Adam Biloul · EMSI Anfa · G1

Démarrer l’API du TP2, installer streamlit, pandas et httpx puis lancer `streamlit run app.py` depuis ce dossier. Saisir la même clé que celle configurée sur le serveur.

L’onglet Données charge le CSV du TP2 ou un fichier fourni. Le taux de pannes se calcule comme la moyenne de la cible binaire. Le nuage de points permet de comparer température et vibration pour les deux classes. Ces mesures décrivent le fichier chargé, tandis que l’onglet Prédiction interroge le modèle entraîné.

Le formulaire groupe les quatre mesures pour effectuer une requête par validation. Le client transmet la clé en en-tête et impose un délai de cinq secondes. Une erreur HTTP apparaît dans l’interface. Le bouton de santé reste accessible avant la saisie de la clé. Un seuil de 0,30 déclenche une alerte dès que le risque atteint 30 %.
