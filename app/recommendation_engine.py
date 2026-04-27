from __future__ import annotations

from typing import Dict, List, Any

from app.mock_services import get_member_profile, get_partner_config, MemberProfile


BASE_RECOMMENDATIONS: List[Dict[str, Any]] = [
    {"id": "rec-hawaii-resort", "category": "hotel", "destination": "Kauai", "title": "Oceanfront resort stay in Kauai", "reason": "Similar to previous Maui hotel booking."},
    {"id": "rec-caribbean-cruise", "category": "cruise", "destination": "Caribbean", "title": "7-night Caribbean cruise", "reason": "Warm-weather trip pattern detected."},
    {"id": "rec-cancun-package", "category": "package", "destination": "Cancun", "title": "All-inclusive Cancun package", "reason": "Member previously booked Cancun and package travel."},
    {"id": "rec-ski-flight", "category": "flight", "destination": "Aspen", "title": "Winter flight deal to Aspen", "reason": "Mountain destination based on Denver history."},
    {"id": "rec-paris-luxury", "category": "luxury", "destination": "Paris", "title": "Luxury Paris weekend", "reason": "Premium city break for higher-tier members."},
]

TIER_BONUS = {"Silver": 0, "Gold": 10, "Platinum": 20}


def _score_recommendation(rec: Dict[str, Any], member: MemberProfile) -> int:
    score = 50 + TIER_BONUS.get(member.loyalty_tier, 0)
    destinations = {trip["destination"].lower() for trip in member.travel_history}
    booking_types = {trip["booking_type"].lower() for trip in member.travel_history}
    if rec["destination"].lower() in destinations:
        score += 15
    if rec["category"].lower() in booking_types:
        score += 10
    if member.loyalty_tier == "Silver" and rec["category"] == "luxury":
        score -= 20
    return score


def build_recommendations(member_id: str) -> Dict[str, Any]:
    member = get_member_profile(member_id)
    partner_config = get_partner_config(member.partner_id)

    excluded = {c.lower() for c in partner_config.get("excluded_categories", [])}
    cap = partner_config.get("recommendation_cap")

    candidates = []
    for rec in BASE_RECOMMENDATIONS:
        if rec["category"].lower() in excluded:
            continue
        enriched = dict(rec)
        enriched["score"] = _score_recommendation(rec, member)
        candidates.append(enriched)

    candidates.sort(key=lambda r: r["score"], reverse=True)
    if isinstance(cap, int):
        candidates = candidates[:cap]

    return {
        "member": {
            "member_id": member.member_id,
            "loyalty_tier": member.loyalty_tier,
            "partner_id": member.partner_id,
        },
        "partner_config_applied": {
            "recommendation_cap": cap,
            "excluded_categories": partner_config.get("excluded_categories", []),
            "brand_name": partner_config.get("brand_name"),
        },
        "recommendations": candidates,
    }
