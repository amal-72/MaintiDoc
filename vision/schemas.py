from typing import Literal, Optional
from pydantic import BaseModel, Field


class PhotoAnalysis(BaseModel):
    equipement: Literal["pompe", "moteur", "autre", "incertain"]
    elements_visibles: list[str]
    texte_lisible: str
    anomalies_visibles: list[str]


class Reponse(BaseModel):
    analyse: PhotoAnalysis
    reponse: Optional[str] = None
    citations: list[str] = Field(default_factory=list)
    incertitudes: list[str] = Field(default_factory=list)
    demande_clarification: Optional[str] = None
