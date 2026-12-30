import argparse

import datacenter
import inventaire
import routeur
import sante
from commun import ETUDIANT, executer


def cmd_inventaire(args):
    inventaire.principal()


def cmd_sante(args):
    sante.principal()


def cmd_deployer(args):
    print(f"Déploiement de l'application de l'étudiant {ETUDIANT}")
    print("[1/3] Routeur")
    if executer(routeur.loopback_existe):
        print(f"  {routeur.nom_loopback()} déjà là")
    else:
        executer(routeur.creer)
    print("[2/3] Datacenter")
    session = executer(datacenter.connexion)
    if executer(datacenter.tenant_existe, session):
        print(f"  {datacenter.nom_tenant()} déjà là")
    else:
        executer(datacenter.deployer, session)
    print("[3/3] Vérification")
    executer(routeur.verifier)
    executer(datacenter.verifier, session)


def cmd_etat(args):
    session = executer(datacenter.connexion)
    loopback = executer(routeur.loopback_existe)
    tenant = executer(datacenter.tenant_existe, session)
    print(f"Routeur {routeur.nom_loopback()} : {'présente' if loopback else 'absente'}")
    print(f"Datacenter {datacenter.nom_tenant()} : {'présent' if tenant else 'absent'}")


def cmd_nettoyer(args):
    executer(routeur.supprimer)
    session = executer(datacenter.connexion)
    executer(datacenter.supprimer, session)


COMMANDES = {
    "inventaire": (cmd_inventaire, "affiche l'inventaire du campus et l'exporte en CSV"),
    "sante": (cmd_sante, "génère le rapport de santé du campus (rapport_sante.md)"),
    "deployer": (cmd_deployer, "crée la Loopback du routeur et le tenant ACI, puis vérifie"),
    "etat": (cmd_etat, "indique si la Loopback et le tenant sont présents"),
    "nettoyer": (cmd_nettoyer, "supprime la Loopback et le tenant de l'étudiant"),
}


def construire_parseur():
    parseur = argparse.ArgumentParser(
        prog="atlas.py",
        description="Outil NetOps Atlas Distribution : campus, routeur et datacenter.")
    sous = parseur.add_subparsers(dest="commande", required=True)
    for nom, (fonction, aide) in COMMANDES.items():
        sous.add_parser(nom, help=aide, description=aide).set_defaults(fonction=fonction)
    return parseur


if __name__ == "__main__":
    args = construire_parseur().parse_args()
    args.fonction(args)