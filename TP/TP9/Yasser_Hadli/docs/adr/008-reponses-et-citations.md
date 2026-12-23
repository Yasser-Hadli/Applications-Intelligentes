# ADR 008 : réponses et citations

Date : 23/12/2026 · Auteurs : Yasser Hadli

## Contexte

L'assistant de maintenance doit répondre à partir du corpus et identifier les documents transmis au modèle. Il doit s'abstenir en l'absence de contexte pertinent ou de source vérifiable, tout en respectant les droits d'accès.

## Options étudiées

1. Réponse libre sans contrôle : simple, mais une source inventée ou une affirmation non étayée peut être présentée comme certaine.
2. Recherche top-k, réponse JSON et validation des sources transmises : coût de recherche et de génération, mais contrôle des noms de sources et abstention possible.
3. Refus systématique : aucun risque de réponse inventée, mais aucune assistance utile.

## Décision

Retenir la deuxième option, avec **k = 3** et **SCORE_MIN = 0,35**. Les trois morceaux autorisés les plus proches sont filtrés par score, puis placés entre balises portant le nom du fichier. Le modèle rend une réponse et une liste de noms de fichiers ; seuls les noms effectivement transmis sont conservés, sans doublons. En l'absence de morceau pertinent, de JSON valide ou de citation autorisée, rendre « Je ne trouve pas la réponse dans les documents. » avec une liste vide. Les droits sont appliqués avant la sélection des morceaux.

Ces paramètres sont ceux du TP, conservés après observation et non considérés comme un optimum démontré. Sur cinq questions hors corpus avant contrôle d'accès, trois ont conduit à une abstention ; une a divulgué le prix fictif d'un document alors non protégé et une autre a confondu durée de vie et durée de charge. Après filtrage des accès, le technicien n'a pas reçu le contrat réservé, contrairement à l'administrateur.

## Conséquences

La recherche limite la quantité de contexte et les noms inventés ne sont pas présentés comme des sources. Elle ne vérifie ni l'exactitude des affirmations, ni la pertinence réelle d'une citation : le modèle a donné un conseil incorrect pour un moteur brûlant malgré des citations existantes. La mise à jour de la périodicité d'entretien a également été ignorée après filtrage. Le seuil peut rejeter une réponse utile ou garder un document sans réponse ; les essais sont trop peu nombreux pour établir sa performance générale. Les expressions régulières ne couvrent pas toutes les injections, et la vérification humaine reste nécessaire.
