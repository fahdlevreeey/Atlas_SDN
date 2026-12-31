import requests
from commun import DELAI, executer, param

URL_MESSAGES = "https://webexapis.com/v1/messages"
FICHIER_RAPPORT = "rapport_sante.md"
LIMITE = 7000


def envoyer(texte):
    """Poste le texte (Markdown) dans l'espace Webex et renvoie l'id du message."""
    r = requests.post(
        URL_MESSAGES,
        headers={"Authorization": f"Bearer {param('WEBEX_TOKEN')}"},
        json={"roomId": param("WEBEX_ROOM_ID"), "markdown": texte[:LIMITE]},
        timeout=DELAI,
    )
    r.raise_for_status()
    return r.json()["id"]


def principal():
    with open(FICHIER_RAPPORT, encoding="utf-8") as f:
        envoyer(f.read())
    print("Rapport envoyé dans Webex")


if __name__ == "__main__":
    executer(principal)