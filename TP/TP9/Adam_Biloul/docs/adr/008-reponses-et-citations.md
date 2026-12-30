# ADR 008 — Réponses et citations
Adam Biloul · 30 décembre 2026 · Décision retenue

## Contexte
Un technicien doit pouvoir retrouver la procédure justifiant une réponse. Le contrat fournisseur est réservé à l’administration. Une affirmation plausible peut être fausse même si le fichier cité existe.

## Options étudiées
1. Afficher les passages seuls. Leur origine est claire mais le technicien doit les synthétiser.
2. Générer librement une réponse. Le modèle peut inventer des noms de fichiers.
3. Imposer un schéma et vérifier les citations côté serveur. Cette option permet de rejeter les sorties inexploitables.

## Décision
Retenir la troisième option. Le serveur déduit le rôle de la clé et restreint la recherche aux passages autorisés. Il conserve au plus trois extraits dont le score cosinus atteint 0,35. Ces paramètres viennent du TP et restent à calibrer.

Chaque extrait porte son nom de fichier. Les champs reponse et sources sont obligatoires. Le serveur retire les doublons et les références absentes du contexte. En cas de contexte vide, de JSON invalide ou de réponse sans source vérifiable, il renvoie « Je ne trouve pas la réponse dans les documents. » avec une liste vide.

## Conséquences
Une demande légitime peut rester sans réponse. Le score mesure la proximité des textes et ne garantit pas la véracité. Pour une procédure critique, il faut contrôler le seuil et son unité dans le passage original. Une amélioration serait de citer aussi le numéro de section.
