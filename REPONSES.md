# Réponses du projet Atlas - étudiant E93

## Niveau 0 : Découverte avec Postman

### Question 1 : méthode HTTP du jeton
La méthode est POST. Obtenir un jeton crée une session côté serveur : la requête n'est pas une simple lecture. De plus, les identifiants sont envoyés dans l'en-tête Authorization (Basic) et non dans l'URL : avec un GET, les paramètres d'URL se retrouvent facilement dans les journaux, l'historique et les caches.

### Question 2 : en-tête du jeton et expiration
Le jeton est envoyé dans l'en-tête X-Auth-Token. Il expire au bout d'environ 1 heure (l'écart entre ses champs iat et exp est de 3600 s). Une fois expiré, le serveur répond 401 Unauthorized : il faut redemander un jeton avec la requête « Obtenir un jeton ».

### Question 3 : équipements du campus
Le campus compte 4 équipements : sw1, sw2, sw3 et sw4 (Catalyst 9000 virtuels, IOS XE 17.12.1prd9, adresses 10.10.20.175 à 10.10.20.178). Aucun n'est injoignable : tous ont reachabilityStatus = Reachable.

### Question 4 : requête sans jeton
Le code est 401 Unauthorized, avec le corps {"message": "Unauthorized"}. Il signifie que le serveur ne sait pas qui envoie la requête : aucune authentification valide n'a été présentée. Ce n'est pas un 403, qui voudrait dire « identifié mais non autorisé ».

### Question 5 : codes HTTP
- 200 OK : la requête a réussi et la réponse contient des données.
- 201 Created : une ressource a été créée (par exemple la Loopback au niveau 3).
- 204 No Content : l'opération a réussi, mais la réponse n'a pas de corps (par exemple une suppression).
- 401 Unauthorized : authentification absente ou invalide.
- 404 Not Found : la ressource demandée n'existe pas.

### Question 6 : JSON de la liste des équipements
La liste est dans la clé "response". Trois champs d'un équipement : hostname, managementIpAddress, reachabilityStatus (on trouve aussi platformId et softwareVersion).

### Preuve : requête « Un équipement par son nom »
- Méthode : GET
- URL : https://sandboxdnac.cisco.com/dna/intent/api/v1/network-device?hostname=sw1
- En-têtes : X-Auth-Token (jeton), Accept: application/json
- Code : 200 OK
- Corps : un JSON avec la clé "response", qui contient une liste d'un seul élément (hostname "sw1", managementIpAddress 10.10.20.175, reachabilityStatus Reachable), et "version": "1.0"


## Niveau 1 : Premier script Python, l'inventaire

### Question 1 : le paramètre timeout
timeout fixe le temps maximal d'attente d'une réponse (ici 15 secondes). Sans lui, requests n'impose aucun délai : si la sandbox cesse de répondre, le script reste bloqué indéfiniment. Avec lui, une exception Timeout est levée et le script affiche un message clair.

### Question 2 : raise_for_status()
Elle lève une exception HTTPError quand le code de retour est une erreur (4xx ou 5xx, par exemple 401 ou 404). Sans elle, le script traiterait une réponse d'erreur comme une réponse normale et planterait plus loin, avec un message difficile à comprendre.

### Question 3 : mots de passe dans .env
Le fichier .env est exclu de Git par le .gitignore : les secrets ne sont donc pas publiés avec le code, ni conservés dans l'historique. Le même code fonctionne aussi avec d'autres identifiants ou d'autres environnements, sans le modifier.

### Question 4 : verify=False
Le certificat du serveur n'est plus vérifié : le client ne peut plus s'assurer qu'il parle au vrai serveur. En production, un attaquant placé sur le chemin (attaque de l'homme du milieu) pourrait se faire passer pour le contrôleur et récupérer les identifiants ou le jeton. Sur les sandboxes, on l'accepte parce que leur certificat est auto-signé.

### Preuves
- captures/niveau1_inventaire.png : script exécuté sur la sandbox réelle (4 équipements).
- captures/niveau1_faux_mdp.png : message obtenu avec un faux mot de passe.

## Niveau 2 — Superviser le campus

**1. Les trois ressources ont-elles la même structure ? Laquelle est la plus difficile à lire ?**
Non. `network-health` renvoie dans `response` une liste d'un élément avec des compteurs
à plat (`healthScore`, `goodCount`, `badCount`...). `issues` renvoie une liste d'incidents
(vide sur ma sandbox, `totalCount` à "0"). `client-health` est la plus difficile : les
données sont imbriquées (`response[0].scoreDetail`), le type de client (ALL, WIRED, WIRELESS)
est caché dans `scoreCategory.value`, et WIRED et WIRELESS contiennent en plus une
sous-liste `scoreList` (POOR, FAIR, GOOD...). Il faut parcourir la liste pour la
réorganiser par type.

**2. Combien de requêtes ? Comment accélérer un lancement toutes les 5 minutes ?**
5 requêtes par exécution : jeton, santé du réseau, santé des clients, incidents, équipements.
Pour la rendre plus rapide : réutiliser le jeton tant qu'il est valide au lieu d'en
redemander un à chaque fois, lancer les 4 lectures en parallèle (threads), et ne demander
que les données utiles (filtres de l'API) ; ne relire un équipement que si son état a changé.

**3. Comparaison avec la supervision SNMP.**
SNMP interroge chaque équipement séparément et renvoie des compteurs bruts (octets,
erreurs) qu'il faut interpréter soi-même. Catalyst Center centralise tout dans une
seule API REST/JSON, calcule des scores de santé, regroupe les clients, et corrèle les
problèmes en incidents classés par priorité (P1 à P4). On passe de la donnée brute à
une information directement exploitable.

**Preuves.** `captures/niveau2_rapport.md` (sandbox réelle, aucune alerte) et
`captures/niveau2_rapport_seuil100.md` (seuil à 100, en mode plan B, score 75 :
l'alerte de score apparaît). Le score réel de la sandbox vaut 100 ; la règle étant
« strictement inférieur », l'alerte ne peut apparaître en réel qu'avec un seuil supérieur à 100.