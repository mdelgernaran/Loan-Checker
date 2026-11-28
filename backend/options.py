"""Local lender register lookup and Thai next steps for the analysis API."""

import json
import unicodedata
from collections.abc import Collection
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"

with (DATA_DIR / "lenders.json").open(encoding="utf-8") as file:
    LENDERS = json.load(file)

with (DATA_DIR / "options.json").open(encoding="utf-8") as file:
    OPTIONS = json.load(file)


def _normalize(value: str) -> str:
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def check_lender(name: str | None, product_type: str | None = None) -> dict:
    """Match a legal name or known alias against the local register snapshot.

    Pass a canonical product type (e.g. pico_finance) when the offer states it.
    An exact name match alone does not establish the offer's product type.
    """
    normalized_name = _normalize(name or "")
    matches = [
        entry for entry in LENDERS
        if normalized_name and normalized_name in {
            _normalize(candidate)
            for candidate in [entry["legal_name"], *entry["aliases"]]
        }
    ]
    result = {
        "status": "unverified",
        "matched_name": None,
        "licence_category": None,
        "source_url": None,
        "checked_on": None,
    }
    legal_names = {entry["legal_name"] for entry in matches}
    if len(legal_names) != 1:
        return result

    matching_products = [
        entry for entry in matches
        if entry["licence_category"] == _normalize(product_type or "")
    ]
    if len(matching_products) == 1:
        entry = matching_products[0]
        result["status"] = "verified"
        result["licence_category"] = entry["licence_category"]
    else:
        entry = matches[0]
        result["status"] = "product_unverified"

    result.update(
        matched_name=entry["legal_name"],
        source_url=entry["source_url"],
        checked_on=entry["checked_on"],
    )
    return result


def get_safer_options(lender_check: dict, flags: Collection[str] = ()) -> list[dict]:
    """Return Thai cards. Flags are stable codes from the rules engine."""
    card_ids = ["regulated_alternatives"]
    if lender_check["status"] != "verified":
        card_ids.insert(0, "verify_lender")
    if "repayment_difficulty" in flags or "debt_cycle" in flags:
        card_ids.append("repayment_help")
    return [dict(OPTIONS[card_id], id=card_id) for card_id in card_ids]
