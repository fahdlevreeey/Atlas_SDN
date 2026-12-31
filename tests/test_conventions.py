import routeur
import datacenter
from commun import ETUDIANT, numero_etudiant


def test_nom_loopback():
    assert routeur.nom_loopback() == f"Loopback1{numero_etudiant():02d}"


def test_adresse_loopback():
    assert routeur.adresse_loopback() == f"10.100.{numero_etudiant()}.1"


def test_nom_tenant():
    assert datacenter.nom_tenant() == f"Atlas-{ETUDIANT}"


def test_sous_reseau_se_termine_par_24():
    assert datacenter.sous_reseau().endswith(".1.1/24")