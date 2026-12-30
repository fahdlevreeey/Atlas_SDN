from commun import executer
from inventaire import equipements, jeton, lire
from datetime import datetime

SEUIL_SANTE = 80
PRIORITES_ALERTE = ("P1", "P2")


def sante_reseau(token):
    """Renvoie l'élément de santé global du réseau (dictionnaire)."""
    reponse = lire("/dna/intent/api/v1/network-health", token, "dnac_network_health.json")
    return reponse[0] if reponse else {}


def sante_clients(token):
    """Renvoie la santé des clients, rangée par type : ALL, WIRED, WIRELESS."""
    reponse = lire("/dna/intent/api/v1/client-health", token, "dnac_client_health.json")
    details = reponse[0]["scoreDetail"] if reponse else []
    return {d["scoreCategory"]["value"]: d for d in details}


def incidents(token):
    """Renvoie la liste des incidents."""
    return lire("/dna/intent/api/v1/issues", token, "dnac_issues.json")

LIBELLES_CLIENTS = {"ALL": "Tous", "WIRED": "Filaires", "WIRELESS": "Sans fil"}


def incidents_ouverts(liste_incidents):
    """Garde les incidents actifs, triés par priorité (P1 d'abord)."""
    ouverts = [i for i in liste_incidents if i.get("status") == "active"]
    return sorted(ouverts, key=lambda i: i.get("priority", "P9"))


def calculer_alertes(reseau, liste_equipements, liste_incidents):
    """Applique les trois règles d'alerte et renvoie une liste de messages."""
    alertes = []
    score = reseau.get("healthScore")
    if score is not None and score < SEUIL_SANTE:
        alertes.append(f"Santé du réseau à {score}, sous le seuil de {SEUIL_SANTE}")
    injoignables = [e.get("hostname", "?") for e in liste_equipements
                    if e.get("reachabilityStatus") != "Reachable"]
    if injoignables:
        alertes.append("Équipements injoignables : " + ", ".join(injoignables))
    critiques = [i for i in incidents_ouverts(liste_incidents)
                 if i.get("priority") in PRIORITES_ALERTE]
    if critiques:
        alertes.append(f"{len(critiques)} incident(s) actif(s) de priorité P1 ou P2")
    return alertes


def construire_rapport(reseau, clients, liste_equipements, liste_incidents):
    """Assemble le texte Markdown du rapport."""
    lignes = [f"# État du campus Atlas · {datetime.now():%d/%m/%Y %H:%M}", "",
              "## Alertes", ""]
    alertes = calculer_alertes(reseau, liste_equipements, liste_incidents)
    lignes += [f"- {a}" for a in alertes] or ["- Aucune alerte"]

    lignes += ["", "## Équipements", "",
               f"Score de santé du réseau : {reseau.get('healthScore', 'n/a')} "
               f"({reseau.get('goodCount', 0)} bons, {reseau.get('fairCount', 0)} moyens, "
               f"{reseau.get('badCount', 0)} mauvais sur {reseau.get('totalCount', 0)})", "",
               "| Nom | Adresse IP | Modèle | État |", "|---|---|---|---|"]
    for e in liste_equipements:
        lignes.append(f"| {e.get('hostname', '-')} | {e.get('managementIpAddress', '-')} "
                      f"| {e.get('platformId', '-')} | {e.get('reachabilityStatus', '-')} |")

    lignes += ["", "## Clients", ""]
    for code, libelle in LIBELLES_CLIENTS.items():
        d = clients.get(code, {})
        score = d.get("scoreValue", -1)
        texte_score = "aucun client" if score == -1 else f"score {score}"
        lignes.append(f"- {libelle} : {d.get('clientCount', 0)} client(s), {texte_score}")

    lignes += ["", "## Incidents ouverts", ""]
    ouverts = incidents_ouverts(liste_incidents)
    if not ouverts:
        lignes.append("Aucun incident ouvert.")
    else:
        lignes += ["| Priorité | Incident | Catégorie |", "|---|---|---|"]
        for i in ouverts:
            lignes.append(f"| {i.get('priority', '-')} | {i.get('name', '-')} "
                          f"| {i.get('category', '-')} |")
    return "\n".join(lignes) + "\n"


def principal():
    token = executer(jeton)
    reseau = executer(sante_reseau, token)
    clients = executer(sante_clients, token)
    liste_incidents = executer(incidents, token)
    liste_equipements = executer(equipements, token)
    rapport = construire_rapport(reseau, clients, liste_equipements, liste_incidents)
    with open("rapport_sante.md", "w", encoding="utf-8") as f:
        f.write(rapport)
    print(rapport)
    print("fichier : rapport_sante.md")


if __name__ == "__main__":
    principal()