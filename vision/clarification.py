import re


def clarification_si_inconnu(texte_lisible: str, citations: list[str]):
    mots = re.findall(r"\w{3,}", (texte_lisible or "").lower())
    sources = " ".join(citations).lower()
    if any(m in sources for m in mots):
        return None
    return ("Je ne peux pas relier cette photo à un manuel. "
            "Envoyez la plaque signalétique (marque, modèle, numéro de série).")
