from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Any


@dataclass(frozen=True)
class MemberProfile:
    member_id: str
    loyalty_tier: str
    partner_id: str
    travel_history: List[Dict[str, Any]]


MEMBERS: Dict[str, MemberProfile] = {
    "m-1001": MemberProfile(
        member_id="m-1001",
        loyalty_tier="Platinum",
        partner_id="bank-alpha",
        travel_history=[
            {"destination": "Maui", "dates": "2025-12-10 to 2025-12-17", "booking_type": "hotel"},
            {"destination": "Miami", "dates": "2025-08-04 to 2025-08-09", "booking_type": "cruise"},
            {"destination": "Denver", "dates": "2025-02-12 to 2025-02-16", "booking_type": "flight"},
            {"destination": "Cancun", "dates": "2024-11-01 to 2024-11-08", "booking_type": "package"},
            {"destination": "Orlando", "dates": "2024-06-20 to 2024-06-25", "booking_type": "hotel"},
        ],
    ),
    "m-2002": MemberProfile(
        member_id="m-2002",
        loyalty_tier="Gold",
        partner_id="club-beta",
        travel_history=[
            {"destination": "Paris", "dates": "2025-09-05 to 2025-09-14", "booking_type": "flight"},
            {"destination": "Rome", "dates": "2025-05-10 to 2025-05-17", "booking_type": "hotel"},
            {"destination": "Barcelona", "dates": "2024-10-03 to 2024-10-10", "booking_type": "package"},
        ],
    ),
    "m-3003": MemberProfile(
        member_id="m-3003",
        loyalty_tier="Silver",
        partner_id="retail-gamma",
        travel_history=[
            {"destination": "Seattle", "dates": "2025-07-12 to 2025-07-16", "booking_type": "flight"},
            {"destination": "Portland", "dates": "2025-03-22 to 2025-03-25", "booking_type": "hotel"},
        ],
    ),
}


PARTNER_CONFIGS: Dict[str, Dict[str, Any]] = {
    "bank-alpha": {
        "partner_id": "bank-alpha",
        "recommendation_cap": 3,
        "excluded_categories": ["cruise"],
        "brand_name": "Bank Alpha Rewards",
    },
    "club-beta": {
        "partner_id": "club-beta",
        "recommendation_cap": None,
        "excluded_categories": [],
        "brand_name": "Club Beta Travel",
    },
    "retail-gamma": {
        "partner_id": "retail-gamma",
        "recommendation_cap": 2,
        "excluded_categories": ["cruise", "luxury"],
        "brand_name": "Retail Gamma Perks",
    },
}


def get_member_profile(member_id: str) -> MemberProfile:
    if member_id not in MEMBERS:
        raise KeyError(f"Member {member_id} not found")
    return MEMBERS[member_id]


def get_partner_config(partner_id: str) -> Dict[str, Any]:
    if partner_id not in PARTNER_CONFIGS:
        raise KeyError(f"Partner config {partner_id} not found")
    return PARTNER_CONFIGS[partner_id]
