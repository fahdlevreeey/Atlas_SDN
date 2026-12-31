import sante

RESEAU_BAS = {"healthScore": 75}
RESEAU_OK = {"healthScore": 90}
EQUIP_OK = [{"hostname": "sw1", "reachabilityStatus": "Reachable"}]
EQUIP_KO = [{"hostname": "sw1", "reachabilityStatus": "Reachable"},
            {"hostname": "sw2", "reachabilityStatus": "Unreachable"}]
INCIDENTS = [
    {"status": "active", "priority": "P3"},
    {"status": "resolved", "priority": "P1"},
    {"status": "active", "priority": "P1"},
]


def test_incidents_ouverts_filtre_et_trie():
    res = sante.incidents_ouverts(INCIDENTS)
    assert [i["priority"] for i in res] == ["P1", "P3"]


def test_alerte_score_sous_seuil():
    alertes = sante.calculer_alertes(RESEAU_BAS, EQUIP_OK, [])
    assert len(alertes) == 1
    assert "75" in alertes[0]


def test_aucune_alerte_si_tout_va_bien():
    assert sante.calculer_alertes(RESEAU_OK, EQUIP_OK, []) == []


def test_alerte_equipement_injoignable():
    alertes = sante.calculer_alertes(RESEAU_OK, EQUIP_KO, [])
    assert len(alertes) == 1
    assert "sw2" in alertes[0]


def test_alerte_incident_p1_actif():
    alertes = sante.calculer_alertes(RESEAU_OK, EQUIP_OK, INCIDENTS)
    assert any("P1 ou P2" in a for a in alertes)


def test_incident_p3_seul_ne_declenche_pas():
    incidents = [{"status": "active", "priority": "P3"}]
    assert sante.calculer_alertes(RESEAU_OK, EQUIP_OK, incidents) == []