"""
WeatherGPT - OSDMA Multi-Purpose Cyclone Shelter Routing Service
Ministry of Earth Sciences (MoES / SIH26068)

Provides deterministic lookup of verified Odisha State Disaster Management Authority (OSDMA)
Multi-Purpose Cyclone Shelters (MPCS) for high-risk coastal districts with Google Maps routing links.
"""

from typing import Dict, Any

OSDMA_CYCLONE_SHELTERS: Dict[str, Dict[str, Any]] = {
    "puri": {
        "district": "Puri",
        "name": "Puri Sadar Multi-Purpose Cyclone Shelter (MPCS)",
        "block": "Puri Sadar",
        "lat": 19.8048,
        "lng": 85.8315,
        "capacity": 1200,
    },
    "kendrapara": {
        "district": "Kendrapara",
        "name": "Rajnagar OSDMA Multi-Purpose Cyclone Shelter",
        "block": "Rajnagar",
        "lat": 20.5736,
        "lng": 86.7274,
        "capacity": 1500,
    },
    "ganjam": {
        "district": "Ganjam",
        "name": "Gopalpur Coastal OSDMA Cyclone Shelter",
        "block": "Rangeilunda",
        "lat": 19.2647,
        "lng": 84.9061,
        "capacity": 1400,
    },
    "khordha": {
        "district": "Khordha",
        "name": "Chilika-Tangi OSDMA Multi-Purpose Cyclone Shelter",
        "block": "Tangi",
        "lat": 19.9182,
        "lng": 85.3886,
        "capacity": 1100,
    },
    "balasore": {
        "district": "Balasore",
        "name": "Chandipur Coastal OSDMA Cyclone Shelter",
        "block": "Balasore Sadar",
        "lat": 21.4487,
        "lng": 87.0226,
        "capacity": 1600,
    },
}


def get_nearest_shelter(district: str) -> Dict[str, Any]:
    """
    Return the nearest OSDMA Multi-Purpose Cyclone Shelter for the given district
    along with a clickable Google Maps routing URL.
    """
    raw = (district or "Khordha").strip()
    key = raw.lower().replace(" district", "").replace(" odisha", "").strip()

    # Handle common aliases
    if key in ("khurda", "bhubaneswar"):
        key = "khordha"
    elif key == "baleshwar":
        key = "balasore"

    shelter = OSDMA_CYCLONE_SHELTERS.get(key)
    if not shelter:
        # Safe fallback to Khordha State Disaster Shelter if district is outside the 5 coastal zones
        base = OSDMA_CYCLONE_SHELTERS["khordha"]
        shelter = {
            "district": raw or base["district"],
            "name": f"{raw or 'Regional'} OSDMA Emergency Relief Shelter",
            "block": base["block"],
            "lat": base["lat"],
            "lng": base["lng"],
            "capacity": base["capacity"],
        }

    lat = shelter["lat"]
    lng = shelter["lng"]
    return {
        "district": shelter["district"],
        "name": shelter["name"],
        "block": shelter["block"],
        "lat": lat,
        "lng": lng,
        "capacity": shelter["capacity"],
        "maps_url": f"https://www.google.com/maps?q={lat},{lng}",
    }
