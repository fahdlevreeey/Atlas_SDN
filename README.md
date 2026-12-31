# Atlas Distribution — outil NetOps (étudiant E93)

Outil Python qui inventorie, supervise et configure le réseau d'Atlas Distribution
à travers les API de trois sandboxes Cisco DevNet : Catalyst Center (campus),
Catalyst 8000 IOS XE (routeur) et ACI (datacenter).

## Installation

Prérequis : Python 3.10 ou plus, Git.

```bash
python -m venv venv
source venv/Scripts/activate      # Git Bash sous Windows ; sinon : source venv/bin/activate
pip install -r requirements.txt
```

## Configuration (.env)

Copier le modèle puis le remplir (le fichier `.env` n'est jamais versionné) :

```bash
cp .env.exemple .env
```

| Variable | Rôle |
|---|---|
| `ETUDIANT` | code de l'étudiant (E93) : détermine `Loopback193` et le tenant `Atlas-E93` |
| `DNAC_URL`, `DNAC_USER`, `DNAC_PASSWORD` | Catalyst Center |
| `XE_HOST`, `XE_USER`, `XE_PASSWORD` | routeur IOS XE (`XE_HOST` sans `https://`) ; identifiants générés au lancement de la sandbox |
| `XE_RESTCONF_PORT`, `XE_NETCONF_PORT` | ports 443 et 830 |
| `APIC_URL`, `APIC_USER`, `APIC_PASSWORD` | APIC (`APIC_URL` avec `https://`) |
| `PLAN_B` | `1` = réponses enregistrées du dossier `planb`, aucune requête envoyée |
| `VERIFIER_TLS` | `0` pour les sandboxes (certificats non vérifiés) |

## Commandes

```bash
python atlas.py -h           # aide
python atlas.py inventaire   # tableau des équipements + inventaire.csv
python atlas.py sante        # rapport_sante.md (alertes, équipements, clients, incidents)
python atlas.py deployer     # crée la Loopback193 et le tenant Atlas-E93, puis vérifie
python atlas.py etat         # indique si la Loopback et le tenant sont présents
python atlas.py nettoyer     # supprime la Loopback et le tenant
```

`deployer` et `nettoyer` sont idempotents : relancés, ils indiquent « déjà là » ou
« déjà absent » sans erreur ni doublon.

Les modules restent utilisables seuls : `python sante.py`, `python routeur.py <action>`
(lire, creer, verifier, netconf, supprimer) et `python datacenter.py <action>`
(lister, deployer, verifier, supprimer).

## Mode plan B

Si une sandbox ne répond plus, mettre `PLAN_B=1` dans `.env` : les lectures utilisent les
réponses enregistrées du dossier `planb`, et les écritures sont refusées. Les données du
plan B sont des exemples d'un autre étudiant (E07), pas les miennes.

## Pannes constatées

- 30/12/2026 : le RESTCONF du routeur a répondu `502 Bad Gateway` puis expiré (15 s) juste
  après un redémarrage de la sandbox ; rétabli en quelques minutes, sans passage en plan B.

## Règles respectées

Aucun mot de passe dans le code ni dans Git ; seules la Loopback193 et le tenant
Atlas-E93 sont créés ou supprimés ; GigabitEthernet1 n'est jamais modifiée ; sandboxes
nettoyées après chaque séance.

## Bonus : tests automatiques (pytest)

Les tests tournent en mode plan B, sans sandbox ni mot de passe :

    pip install -r requirements.txt
    python -m pytest -v

Ils vérifient l'inventaire, les règles d'alerte de santé, le tri des incidents et les conventions de nommage (Loopback, tenant, sous-réseau).

## Bonus : rapport de santé dans Webex

Le rapport `rapport_sante.md` est envoyé dans un espace Webex par l'API REST (bot Webex).

1. Créer un bot sur developer.webex.com, l'ajouter à un espace Webex.
2. Renseigner `WEBEX_TOKEN` et `WEBEX_ROOM_ID` dans `.env` (voir `.env.exemple`).
3. Générer puis envoyer le rapport :

       python sante.py
       python webex.py


## Bonus : playbook Ansible (collection cisco.aci)

Équivalent du niveau 4 : `ansible/deployer.yml` crée le tenant Atlas-E93,
`ansible/supprimer.yml` le supprime. 

Statut : Tester avec succes sur la VM Debian.

    pip install ansible
    ansible-galaxy collection install cisco.aci
    export APIC_HOST=... APIC_USER=... APIC_PASSWORD=...
    ansible-playbook ansible/deployer.yml
    ansible-playbook ansible/supprimer.yml