import sys
from ncclient import manager
from xml.dom import minidom
import requests
from commun import (DELAI, ETUDIANT, PLAN_B, VERIFIER_TLS, executer,
                    numero_etudiant, param, planb)

ENTETES = {"Accept": "application/yang-data+json",
           "Content-Type": "application/yang-data+json"}


def nom_loopback():
    return f"Loopback1{numero_etudiant():02d}"


def adresse_loopback():
    return f"10.100.{numero_etudiant()}.1"


def url_restconf(chemin):
    hote = param("XE_HOST")
    port = param("XE_RESTCONF_PORT", "443")
    return f"https://{hote}:{port}/restconf/data/{chemin}"


def restconf_get(chemin, fichier_plan_b):
    """GET RESTCONF ; renvoie le JSON (ou la réponse enregistrée en plan B)."""
    if PLAN_B:
        return planb(fichier_plan_b)
    r = requests.get(url_restconf(chemin),
                     auth=(param("XE_USER"), param("XE_PASSWORD")),
                     headers=ENTETES, verify=VERIFIER_TLS, timeout=DELAI)
    r.raise_for_status()
    return r.json()


def nom_routeur():
    donnees = restconf_get("Cisco-IOS-XE-native:native/hostname",
                           "restconf_hostname.json")
    return donnees["Cisco-IOS-XE-native:hostname"]


def interfaces():
    donnees = restconf_get("ietf-interfaces:interfaces",
                           "restconf_interfaces.json")
    return donnees["ietf-interfaces:interfaces"]["interface"]


def adresse_de(interface):
    adresses = interface.get("ietf-ip:ipv4", {}).get("address", [])
    if not adresses:
        return "-"
    return f"{adresses[0]['ip']}/{adresses[0]['netmask']}"


def lire():
    print("Routeur", nom_routeur())
    print(f"{'Interface':<20}{'Adresse':<34}{'Active':<8}Description")
    for i in interfaces():
        print(f"{i['name']:<20}{adresse_de(i):<34}{str(i['enabled']):<8}"
              f"{i.get('description', '')}")

def restconf_put(chemin, corps):
    """PUT RESTCONF ; renvoie le code HTTP (201 = créé, 204 = remplacé)."""
    if PLAN_B:
        raise SystemExit("Écriture impossible en mode plan B : aucune requête envoyée")
    r = requests.put(url_restconf(chemin), json=corps,
                     auth=(param("XE_USER"), param("XE_PASSWORD")),
                     headers=ENTETES, verify=VERIFIER_TLS, timeout=DELAI)
    r.raise_for_status()
    return r.status_code


def creer():
    nom = nom_loopback()
    if not nom.startswith("Loopback"):
        raise SystemExit("Refus : seules les Loopback de l'étudiant peuvent être modifiées")
    corps = {"ietf-interfaces:interface": {
        "name": nom,
        "description": f"Projet Atlas - etudiant {ETUDIANT}",
        "type": "iana-if-type:softwareLoopback",
        "enabled": True,
        "ietf-ip:ipv4": {"address": [
            {"ip": adresse_loopback(), "netmask": "255.255.255.255"}]}}}
    code = restconf_put(f"ietf-interfaces:interfaces/interface={nom}", corps)
    etat = "créée" if code == 201 else "mise à jour"
    print(f"{nom} {etat} (HTTP {code})")


def verifier():
    nom, adresse = nom_loopback(), adresse_loopback()
    trouvee = next((i for i in interfaces() if i["name"] == nom), None)
    if trouvee is None:
        raise SystemExit(f"Vérification échouée : {nom} est absente")
    adresses = trouvee.get("ietf-ip:ipv4", {}).get("address", [])
    if not any(a["ip"] == adresse for a in adresses):
        raise SystemExit(f"Vérification échouée : {nom} n'a pas l'adresse {adresse}")
    print(f"Vérification OK : {nom} {adresse_de(trouvee)} "
          f"{trouvee.get('description', '')}")


def netconf():
    nom = nom_loopback()
    if PLAN_B:
        print("(plan B : réponse enregistrée, exemple d'un autre étudiant)")
        print(planb("netconf_loopback.xml"))
        return
    filtre = ('<interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">'
              f"<interface><name>{nom}</name></interface></interfaces>")
    try:
        with manager.connect(
                host=param("XE_HOST"),
                port=int(param("XE_NETCONF_PORT", "830")),
                username=param("XE_USER"), password=param("XE_PASSWORD"),
                hostkey_verify=VERIFIER_TLS, allow_agent=False, look_for_keys=False,
                device_params={"name": "iosxe"}, timeout=DELAI) as m:
            reponse = m.get_config(source="running", filter=("subtree", filtre)).xml
    except Exception as e:
        raise SystemExit(f"NETCONF impossible ({type(e).__name__}) : port 830 bloqué "
                         "ou identifiants refusés, passez en plan B (PLAN_B=1)")
    joli = minidom.parseString(reponse).toprettyxml(indent="  ")
    print("\n".join(l for l in joli.splitlines() if l.strip()))


def restconf_delete(chemin):
    """DELETE RESTCONF ; renvoie le code HTTP (404 si l'objet est déjà absent)."""
    if PLAN_B:
        raise SystemExit("Écriture impossible en mode plan B : aucune requête envoyée")
    r = requests.delete(url_restconf(chemin),
                        auth=(param("XE_USER"), param("XE_PASSWORD")),
                        headers=ENTETES, verify=VERIFIER_TLS, timeout=DELAI)
    if r.status_code != 404:
        r.raise_for_status()
    return r.status_code


def supprimer():
    nom = nom_loopback()
    if not nom.startswith("Loopback"):
        raise SystemExit("Refus : seules les Loopback de l'étudiant peuvent être supprimées")
    code = restconf_delete(f"ietf-interfaces:interfaces/interface={nom}")
    if code == 404:
        print(f"{nom} déjà absente (HTTP 404), rien à faire")
    else:
        print(f"{nom} supprimée (HTTP {code})")



def loopback_existe():
    return any(i["name"] == nom_loopback() for i in interfaces())


ACTIONS = {"lire": lire, "creer": creer, "verifier": verifier,
           "netconf": netconf, "supprimer": supprimer}
ORDRE_DEFAUT = ["lire", "creer", "verifier", "netconf"]


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else None
    if action and action not in ACTIONS:
        raise SystemExit(f"Action inconnue : {action}. Choix : {', '.join(ACTIONS)}")
    for nom in ([action] if action else [n for n in ORDRE_DEFAUT if n in ACTIONS]):
        executer(ACTIONS[nom])