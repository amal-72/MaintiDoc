import json

KEYS = ["doc_id", "titre", "famille", "version", "actif", "roles_autorises"]


def doc_meta(name):
    with open("catalogue.json", encoding="utf-8-sig") as f:
        catalogue = json.load(f)
    if name not in catalogue:
        raise ValueError(f"{name} absent de catalogue.json")
    return {k: catalogue[name][k] for k in KEYS}
