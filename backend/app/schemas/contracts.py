"""Contrats d'extraction et des mutations API."""

from datetime import date as Date
from datetime import time as Time
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Kind = Literal["invoice", "receipt", "contract", "cv", "form", "administrative", "unknown"]
Currency = Literal["MAD", "EUR", "USD"]


class ContractModel(BaseModel):
    """Écarte les clés étrangères aux contrats applicatifs."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)


class Line(ContractModel):
    """Article et valeurs monétaires telles que présentes dans le document."""

    description: str | None = None
    quantity: Decimal | None = None
    unit_price: Decimal | None = None
    amount: Decimal | None = None


class Totals(ContractModel):
    """Montants compatibles avec les contrôles arithmétiques."""

    date: Date | None = None
    subtotal: Decimal | None = None
    tax: Decimal | None = None
    total: Decimal | None = None
    currency: Currency | None = None
    items: list[Line] | None = None


class Invoice(Totals):
    """Champs obligatoires à vérifier pour une facture."""

    invoice_number: str | None = None
    supplier: str | None = None
    customer: str | None = None
    due_date: Date | None = None


class Receipt(Totals):
    """Ticket marchand et mode de règlement."""

    merchant: str | None = None
    time: Time | None = None
    payment_method: str | None = None


class Contract(ContractModel):
    """Parties et termes d'un contrat."""

    parties: list[str] | None = None
    start_date: Date | None = None
    end_date: Date | None = None
    renewal: str | None = None
    obligations: list[str] | None = None


class CV(ContractModel):
    """Identité, contact et parcours d'un candidat."""

    name: str | None = None
    email: str | None = None
    phone: str | None = None
    education: list[str] | None = None
    skills: list[str] | None = None
    experience: list[str] | None = None


class Form(ContractModel):
    """Demande et références administratives."""

    requester: str | None = None
    reference: str | None = None
    date: Date | None = None
    service: str | None = None


class General(Form):
    """Champs libres pour les documents sans schéma spécialisé."""

    labels: dict[str, str] | None = None


SCHEMAS = {
    "invoice": Invoice,
    "receipt": Receipt,
    "contract": Contract,
    "cv": CV,
    "form": Form,
    "administrative": General,
    "unknown": General,
}


class Review(ContractModel):
    """Décision et correction présentées par la revue."""

    action: Literal["save", "approve", "reject", "request_correction", "refresh", "reclassify"]
    kind: Kind | None = None
    fields: dict | None = None
    note: str = Field("", max_length=2000)
    attempt: int | None = None


class CreateUser(ContractModel):
    """Création d'un compte par un administrateur."""

    username: str = Field(min_length=2, max_length=100, pattern=r"^[\w.@+-]+$")
    password: str = Field(min_length=12, max_length=256)
    role: Literal["admin", "operator", "reviewer"]


class Search(ContractModel):
    """Recherche éventuellement restreinte à un document ou une collection."""

    query: str = Field(min_length=2, max_length=1000)
    document_id: str | None = None
    collection: str | None = None
    semantic: bool = True
    limit: int = Field(8, ge=1, le=30)
