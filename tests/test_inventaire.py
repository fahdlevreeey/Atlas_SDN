import inventaire

def test_equipements_planb():
    liste = inventaire.equipements(inventaire.jeton())
    assert len(liste) == 5
    noms = [e["hostname"] for e in liste]
    assert "atlas-acc-02" in noms