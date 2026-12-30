import requests
import csv
from commun import DELAI, PLAN_B, VERIFIER_TLS, executer, param, planb


def jeton():
    """Demande un jeton d'authentification à Catalyst Center."""
    if PLAN_B:
        return planb("dnac_token.json")["Token"]
    r = requests.post(f"{param('DNAC_URL')}/dna/system/api/v1/auth/token",
                      auth=(param("DNAC_USER"), param("DNAC_PASSWORD")),
                      verify=VERIFIER_TLS, timeout=DELAI)
    r.raise_for_status()
    return r.json()["Token"]


def lire(chemin, token, fichier_planb):
    """GET sur Catalyst Center ; renvoie la liste contenue dans 'response'.

    En mode plan B, lit le fichier enregistré à la place.
    """
    if PLAN_B:
        return planb(fichier_planb)["response"]
    r = requests.get(f"{param('DNAC_URL')}{chemin}",
                     headers={"X-Auth-Token": token, "Accept": "application/json"},
                     verify=VERIFIER_TLS, timeout=DELAI)
    r.raise_for_status()
    return r.json()["response"]


def equipements(token):
    """Renvoie la liste des équipements du campus."""
    return lire("/dna/intent/api/v1/network-device", token, "dnac_network_device.json")

def afficher_tableau(liste):
    """Affiche les équipements sous forme de tableau aligné."""
    print(f"{'Nom':<20}{'Adresse IP':<16}{'Modèle':<18}{'Version':<14}État")
    for e in liste:
        print(f"{e.get('hostname') or '-':<20}"
              f"{e.get('managementIpAddress') or '-':<16}"
              f"{e.get('platformId') or '-':<18}"
              f"{e.get('softwareVersion') or '-':<14}"
              f"{e.get('reachabilityStatus') or '-'}")
    print(f"{len(liste)} équipements")

def exporter_csv(liste, fichier="inventaire.csv"):
    """Écrit les équipements dans un fichier CSV (séparateur ';')."""
    with open(fichier, "w", newline="", encoding="utf-8-sig") as f:
        ecrivain = csv.writer(f, delimiter=";")
        ecrivain.writerow(["Nom", "Adresse IP", "Modèle", "Version", "État"])
        for e in liste:
            ecrivain.writerow([e.get("hostname") or "-",
                               e.get("managementIpAddress") or "-",
                               e.get("platformId") or "-",
                               e.get("softwareVersion") or "-",
                               e.get("reachabilityStatus") or "-"])


def principal():
    token = executer(jeton)
    liste = executer(equipements, token)
    afficher_tableau(liste)
    exporter_csv(liste)
    print("fichier : inventaire.csv")


if __name__ == "__main__":
    principal()