import sys

import requests
from commun import (DELAI, ETUDIANT, PLAN_B, VERIFIER_TLS, executer,
                    numero_etudiant, param, planb)


def nom_tenant():
    return f"Atlas-{ETUDIANT}"


def sous_reseau():
    return f"10.1{numero_etudiant():02d}.1.1/24"


def url_apic(chemin):
    return f"{param('APIC_URL').rstrip('/')}/api/{chemin}"


def connexion():
    """Ouvre une session APIC ; le cookie APIC-cookie est gardé par la session."""
    session = requests.Session()
    session.verify = VERIFIER_TLS
    if PLAN_B:
        return session
    corps = {"aaaUser": {"attributes": {"name": param("APIC_USER"),
                                        "pwd": param("APIC_PASSWORD")}}}
    r = session.post(url_apic("aaaLogin.json"), json=corps, timeout=DELAI)
    r.raise_for_status()
    return session


def apic_get(session, chemin, fichier_plan_b):
    """GET sur l'APIC ; renvoie le JSON (ou la réponse enregistrée en plan B)."""
    if PLAN_B:
        return planb(fichier_plan_b)
    r = session.get(url_apic(chemin), timeout=DELAI)
    r.raise_for_status()
    return r.json()


def lister_tenants(session):
    donnees = apic_get(session, "class/fvTenant.json", "aci_tenants.json")
    return [o["fvTenant"]["attributes"]["name"] for o in donnees["imdata"]]


def lister(session):
    tenants = lister_tenants(session)
    print(f"{len(tenants)} tenants : {', '.join(tenants)}")
    etat = "existe déjà" if nom_tenant() in tenants else "n'existe pas encore"
    print(f"Le tenant {nom_tenant()} {etat}")


def modele_tenant():
    """Dictionnaire du tenant complet, objets enfants compris."""
    def objet(classe, enfants=None, **attributs):
        corps = {"attributes": attributs}
        if enfants:
            corps["children"] = enfants
        return {classe: corps}

    return objet(
        "fvTenant", name=nom_tenant(), descr=f"Projet NetOps, etudiant {ETUDIANT}",
        enfants=[
            objet("fvCtx", name="vrf-prod"),
            objet("fvBD", name="bd-boutique", enfants=[
                objet("fvRsCtx", tnFvCtxName="vrf-prod"),
                objet("fvSubnet", ip=sous_reseau())]),
            objet("vzFilter", name="postgresql", enfants=[
                objet("vzEntry", name="tcp-5432", etherT="ip", prot="tcp",
                      dFromPort="5432", dToPort="5432")]),
            objet("vzBrCP", name="web-vers-db", enfants=[
                objet("vzSubj", name="sql", enfants=[
                    objet("vzRsSubjFiltAtt", tnVzFilterName="postgresql")])]),
            objet("fvAp", name="boutique", enfants=[
                objet("fvAEPg", name="web", enfants=[
                    objet("fvRsBd", tnFvBDName="bd-boutique"),
                    objet("fvRsCons", tnVzBrCPName="web-vers-db")]),
                objet("fvAEPg", name="db", enfants=[
                    objet("fvRsBd", tnFvBDName="bd-boutique"),
                    objet("fvRsProv", tnVzBrCPName="web-vers-db")])]),
        ])


def apic_post(session, chemin, corps):
    if PLAN_B:
        raise SystemExit("Écriture impossible en mode plan B : aucune requête envoyée")
    r = session.post(url_apic(chemin), json=corps, timeout=DELAI)
    r.raise_for_status()
    return r.status_code


def deployer(session):
    nom = nom_tenant()
    if not nom.startswith("Atlas-"):
        raise SystemExit("Refus : seul le tenant Atlas-Exx de l'étudiant peut être déployé")
    existait = nom in lister_tenants(session)
    code = apic_post(session, "mo/uni.json", modele_tenant())
    print(f"Tenant {nom} {'mis à jour' if existait else 'créé'} (HTTP {code})")



OBJETS_ATTENDUS = {("fvCtx", "vrf-prod"), ("fvBD", "bd-boutique"),
                   ("fvAEPg", "web"), ("fvAEPg", "db"), ("vzBrCP", "web-vers-db")}


def contenu_tenant(session):
    chemin = (f"mo/uni/tn-{nom_tenant()}.json?query-target=subtree"
              "&target-subtree-class=fvCtx,fvBD,fvAEPg,vzBrCP")
    donnees = apic_get(session, chemin, "aci_tenant_contenu.json")
    objets = []
    for element in donnees["imdata"]:
        classe, contenu = next(iter(element.items()))
        objets.append((classe, contenu["attributes"]["name"]))
    return objets


def verifier(session):
    objets = contenu_tenant(session)
    for classe, nom in sorted(objets):
        print(f"{classe:<10}{nom}")
    manquants = OBJETS_ATTENDUS - set(objets)
    if manquants:
        raise SystemExit("Vérification échouée, objets manquants : "
                         + ", ".join(f"{c} {n}" for c, n in sorted(manquants)))
    print(f"Vérification OK : {len(objets)} objets ACI relus")


def apic_delete(session, chemin):
    if PLAN_B:
        raise SystemExit("Écriture impossible en mode plan B : aucune requête envoyée")
    r = session.delete(url_apic(chemin), timeout=DELAI)
    r.raise_for_status()
    return r.status_code


def supprimer(session):
    nom = nom_tenant()
    if not nom.startswith("Atlas-"):
        raise SystemExit("Refus : seul le tenant Atlas-Exx de l'étudiant peut être supprimé")
    if nom not in lister_tenants(session):
        print(f"Tenant {nom} déjà absent, rien à faire")
        return
    code = apic_delete(session, f"mo/uni/tn-{nom}.json")
    print(f"Tenant {nom} supprimé (HTTP {code})")


def tenant_existe(session):
    return nom_tenant() in lister_tenants(session)


ACTIONS = {"lister": lister, "deployer": deployer,
           "verifier": verifier, "supprimer": supprimer}
ORDRE_DEFAUT = ["lister", "deployer", "verifier"]


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else None
    if action and action not in ACTIONS:
        raise SystemExit(f"Action inconnue : {action}. Choix : {', '.join(ACTIONS)}")
    session = executer(connexion)
    for nom in ([action] if action else ORDRE_DEFAUT):
        executer(ACTIONS[nom], session)