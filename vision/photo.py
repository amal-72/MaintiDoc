import io, re, sys, uuid
from typing import Literal, Optional

import ollama
from PIL import Image
from pydantic import BaseModel

import config
from agent.agent import ask, REFUSAL
from vision.clarification import clarification_si_inconnu


class PhotoAnalysis(BaseModel):
    equipement: Literal["pompe", "moteur", "autre", "incertain"]
    elements_visibles: list[str]
    texte_lisible: str
    anomalies_visibles: list[str]


class Reponse(BaseModel):
    analyse: PhotoAnalysis
    reponse: Optional[str] = None
    citations: list[str] = []
    incertitudes: list[str] = []
    demande_clarification: Optional[str] = None


PROMPT = ("Analyze this photo of industrial equipment. equipement: pompe (pump), "
          "moteur (electric motor), autre, or incertain if unsure. List only what "
          "is visible. Copy readable text. Do not guess.")


def analyze(path):
    img = Image.open(path).convert("RGB")
    img.thumbnail((896, 896))
    buf = io.BytesIO()
    img.save(buf, "JPEG")
    r = ollama.chat(model=config.VLM_MODEL,
                    messages=[{"role": "user", "content": PROMPT,
                               "images": [buf.getvalue()]}],
                    format=PhotoAnalysis.model_json_schema(),
                    options={"temperature": 0, "num_predict": 400})
    return PhotoAnalysis.model_validate_json(r["message"]["content"])


def answer(path, question):
    a = analyze(path)
    kind = {"pompe": "pump", "moteur": "electric motor"}.get(a.equipement)
    if not kind or not question.strip():
        return Reponse(analyse=a, demande_clarification=
                       "Precisez l'equipement (pompe ou moteur), sa reference et votre question.")
    query = f"{question} ({kind})"
    text = ask(query, thread_id=str(uuid.uuid4()))[0]
    if text.startswith(REFUSAL[:25]) or re.search(
            r"ne figure pas|not (provided|specified|mentioned)|does not",
            text.split(".")[0], re.I):
        return Reponse(analyse=a, demande_clarification=
                       "Aucun passage pertinent. Envoyez la plaque signaletique ou la reference.")
    citations = re.findall(r"[\w.-]+\.pdf p\.\d+", text)
    message = clarification_si_inconnu(a.texte_lisible, citations)
    if message:
        return Reponse(analyse=a, demande_clarification=message)
    return Reponse(
        analyse=a, reponse=text,
        citations=re.findall(r"[\w.-]+\.pdf p\.\d+", text),
        incertitudes=["Identification a partir d'une seule photo.",
                      f"Les manuels cites peuvent ne pas correspondre au modele photographie (texte lu : {a.texte_lisible[:40]}).",
                      "Pas un diagnostic : verification par un technicien habilite."])


if __name__ == "__main__":
    q = sys.argv[2] if len(sys.argv) > 2 else ""
    print(answer(sys.argv[1], q).model_dump_json(indent=2))
