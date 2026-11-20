"""Spatial image annotations and interactive pointing engine for AstroSage.

Maps curated celestial imagery and dynamic NASA observations to clickable
named regions (`x`, `y` percentages, focal `radius`, recommended `zoom`,
and docent descriptions) so the AI docent can point out features in the
displayed image when asked or when the user clicks directly on a region.
"""
from __future__ import annotations

import math
import re
from copy import deepcopy
from typing import Any, Dict, List, Optional, Tuple

_POINT_INTENT_RE = re.compile(
    r"\b(point out|show me|what is that|what's that|what is right here|what is this|"
    r"look at|highlight|zoom|circle|mark|in the image|on the screen|in this photo|"
    r"center|middle|left|right|top|bottom|corner|edge|spot|ring|rings|pillar|pillars|"
    r"band|bands|cloud|clouds|shadow|flare|jet|arc|halo|cap|canyon|sunspot|crater)\b",
    re.IGNORECASE,
)

# Regions use percentage coordinates (0..100) verified against bundled visual assets.
VISUAL_REGIONS_BY_KEY: Dict[str, List[Dict[str, Any]]] = {
    "cosmic_cliffs": [
        {
            "id": "cliff_peak",
            "label": "Ionized Dust Cliff Peak",
            "x": 18,
            "y": 31,
            "radius": 11,
            "zoom": 1.85,
            "position_hint": "upper-left ridge",
            "keywords": ["left", "peak", "cliff", "tower", "horn", "pillar", "ultraviolet", "erode"],
            "detail": "Fierce ultraviolet radiation from hot newborn stars carves this seven-light-year-tall mountain of gas and dust.",
        },
        {
            "id": "uv_cavity",
            "label": "Ionized Blue Cavity & Diffraction Stars",
            "x": 42,
            "y": 21,
            "radius": 13,
            "zoom": 1.75,
            "position_hint": "upper center sky",
            "keywords": ["blue", "top", "sky", "stars", "spike", "diffraction", "bright star", "cavity"],
            "detail": "Massive young blue stars off-frame above sweep away thin gas and flash iconic six-pointed Webb telescope spikes.",
        },
        {
            "id": "protostar_canyon",
            "label": "Golden Stellar Nursery Ridge",
            "x": 54,
            "y": 54,
            "radius": 14,
            "zoom": 1.8,
            "position_hint": "center amber canyon",
            "keywords": ["center", "middle", "amber", "gold", "orange", "nursery", "protostar", "canyon", "dust"],
            "detail": "Deep inside these glowing orange dust cocoons, baby stars ignite for the first time and blast twin jets outward.",
        },
    ],
    "jupiter": [
        {
            "id": "great_red_spot",
            "label": "Great Red Spot Anticyclone",
            "x": 67,
            "y": 66,
            "radius": 10,
            "zoom": 2.0,
            "position_hint": "lower-right cloud belt",
            "keywords": ["red spot", "spot", "storm", "vortex", "crimson", "oval", "right", "lower right", "bottom"],
            "detail": "A spinning high-pressure crimson hurricane wider than Earth that has churned for over three centuries.",
        },
        {
            "id": "moon_shadow_transit",
            "label": "Moon Shadow Transit",
            "x": 37,
            "y": 67,
            "radius": 8,
            "zoom": 2.05,
            "position_hint": "lower-left dark dot",
            "keywords": ["black dot", "dark spot", "dot", "shadow", "moon", "left", "lower left", "transit", "eclipse"],
            "detail": "That ink-black circle is the shadow of one of Jupiter's Galilean moons gliding across icy upper cloud tops.",
        },
        {
            "id": "equatorial_bands",
            "label": "Turbulent Equatorial Jet Bands",
            "x": 50,
            "y": 43,
            "radius": 14,
            "zoom": 1.75,
            "position_hint": "mid-disk ammonia bands",
            "keywords": ["band", "bands", "stripe", "stripes", "belt", "clouds", "swirl", "center", "middle", "equator"],
            "detail": "Alternating counter-flowing belts and zones whipped past 300 miles per hour by Jupiter's rapid ten-hour spin.",
        },
    ],
    "saturn": [
        {
            "id": "cassini_division",
            "label": "Cassini Division Ring Gap",
            "x": 34,
            "y": 50,
            "radius": 9,
            "zoom": 1.95,
            "position_hint": "left middle ring gap",
            "keywords": ["gap", "cassini", "division", "ring", "rings", "left", "ice"],
            "detail": "A 3,000-mile dark highway carved right through Saturn's bright main rings by gravitational resonance with its moon Mimas.",
        },
        {
            "id": "nightside_crescent",
            "label": "Backlit Nightside Globe & Limb Arc",
            "x": 49,
            "y": 50,
            "radius": 12,
            "zoom": 1.8,
            "position_hint": "center shadowed globe",
            "keywords": ["center", "middle", "dark globe", "shadow", "planet", "crescent", "bottom", "sunlight"],
            "detail": "With the Sun tucked behind Saturn, sunlight filters sideways through its hazy atmosphere while rings cast sweeping stripes below.",
        },
        {
            "id": "outer_e_ring",
            "label": "Translucent Outer Ring Halo",
            "x": 76,
            "y": 50,
            "radius": 12,
            "zoom": 1.85,
            "position_hint": "outer right faint ring",
            "keywords": ["right", "outer", "faint", "halo", "enceladus", "plume", "dust"],
            "detail": "Microscopic ice grains sprayed into orbit by active geysers on Saturn's ocean moon Enceladus feed this ghostly outer halo.",
        },
    ],
    "sun": [
        {
            "id": "sunspot_pair",
            "label": "Magnetic Sunspot Group",
            "x": 32,
            "y": 49,
            "radius": 9,
            "zoom": 2.1,
            "position_hint": "center-left dark pores",
            "keywords": ["spot", "sunspot", "dark", "left", "center", "magnetic", "dot"],
            "detail": "Cooler pockets on the photosphere where twisted magnetic fields choke off rising hot plasma—each spot dwarfs Earth.",
        },
        {
            "id": "limb_active_region",
            "label": "Western Limb Sunspot & Bright Faculae",
            "x": 14,
            "y": 59,
            "radius": 9,
            "zoom": 2.1,
            "position_hint": "lower-left solar limb",
            "keywords": ["edge", "limb", "lower left", "faculae", "bright patch"],
            "detail": "Dark umbral core ringed by bright magnetic faculae glowing warmer than surrounding solar granules.",
        },
        {
            "id": "limb_darkening",
            "label": "Photosphere & Limb Darkening",
            "x": 78,
            "y": 48,
            "radius": 14,
            "zoom": 1.75,
            "position_hint": "right sunlit edge",
            "keywords": ["edge", "right", "surface", "photosphere", "darkening", "glow"],
            "detail": "Along the right limb we peer obliquely through cooler upper photospheric layers, giving the Sun a softly shaded edge.",
        },
    ],
    "mars": [
        {
            "id": "valles_marineris",
            "label": "Valles Marineris Grand Canyon",
            "x": 38,
            "y": 74,
            "radius": 13,
            "zoom": 1.9,
            "position_hint": "lower-left tectonic scar",
            "keywords": ["canyon", "scar", "crack", "trench", "valles", "bottom", "lower", "left"],
            "detail": "A tectonic rift valley over 2,500 miles long—long enough to stretch from coast to coast across the entire United States.",
        },
        {
            "id": "north_polar_cap",
            "label": "North Polar Water & CO2 Ice Cap",
            "x": 49,
            "y": 7,
            "radius": 11,
            "zoom": 1.95,
            "position_hint": "top bright polar swirl",
            "keywords": ["top", "ice", "white", "pole", "polar", "north", "cap", "snow"],
            "detail": "Layered spirals of permanent water ice crowned by seasonal dry-ice frost carved by polar winds.",
        },
        {
            "id": "tharsis_volcanoes",
            "label": "Tharsis Rise Shield Volcanoes",
            "x": 16,
            "y": 59,
            "radius": 11,
            "zoom": 1.9,
            "position_hint": "left volcanic chain",
            "keywords": ["volcano", "volcanoes", "olympus", "mountain", "crater", "left"],
            "detail": "Gigantic ancient shield volcanoes towering miles higher than Everest above Mars's rust-red basaltic plains.",
        },
    ],
    "earth": [
        {
            "id": "africa_arabia",
            "label": "Africa, Red Sea & Arabian Desert",
            "x": 48,
            "y": 34,
            "radius": 14,
            "zoom": 1.8,
            "position_hint": "upper-center landmass",
            "keywords": ["land", "africa", "desert", "top", "red sea", "continent", "brown"],
            "detail": "The rust-ochre Sahara and Arabian Peninsula split cleanly by the diagonal ribbon of the Red Sea.",
        },
        {
            "id": "cyclone_swirls",
            "label": "Southern Ocean Cyclone Spiral",
            "x": 54,
            "y": 70,
            "radius": 13,
            "zoom": 1.85,
            "position_hint": "lower-center cloud swirl",
            "keywords": ["cloud", "clouds", "storm", "swirl", "white", "ocean", "spiral"],
            "detail": "Warm solar energy and Earth's rotation spin planetary weather spirals over the Indian and Southern Oceans.",
        },
        {
            "id": "antarctica_cap",
            "label": "Antarctic Polar Ice Sheet",
            "x": 53,
            "y": 82,
            "radius": 12,
            "zoom": 1.85,
            "position_hint": "bottom polar ice",
            "keywords": ["bottom", "ice", "south", "antarctica", "white", "pole"],
            "detail": "Earth's blindingly bright southern ice shield locking away roughly 60 percent of the planet's fresh water.",
        },
    ],
    "moon": [
        {
            "id": "lunar_maria",
            "label": "Dark Volcanic Maria Basins",
            "x": 45,
            "y": 42,
            "radius": 15,
            "zoom": 1.8,
            "position_hint": "central dark basalt plains",
            "keywords": ["dark", "mare", "maria", "lava", "basalt", "sea", "center", "middle"],
            "detail": "Ancient solidified lava seas that flooded giant impact basins over three billion years ago.",
        },
        {
            "id": "tycho_rays",
            "label": "Bright Highland Ejecta & Craters",
            "x": 62,
            "y": 68,
            "radius": 13,
            "zoom": 1.85,
            "position_hint": "bright southern highlands",
            "keywords": ["crater", "bright", "white", "ray", "rays", "bottom", "right"],
            "detail": "Fresh pulverized highland rock excavated by asteroid impacts and flung hundreds of miles across the surface.",
        },
        {
            "id": "lunar_terminator",
            "label": "Sunlit Horizon & Rim Relief",
            "x": 24,
            "y": 54,
            "radius": 13,
            "zoom": 1.85,
            "position_hint": "left curved limb",
            "keywords": ["edge", "left", "shadow", "crater", "limb", "horizon"],
            "detail": "Low-angle sunlight along the curved limb stretches dramatic shadows across ancient crater rims.",
        },
    ],
    "black_hole": [
        {
            "id": "event_horizon_shadow",
            "label": "Event Horizon Shadow & Photon Ring",
            "x": 59,
            "y": 55,
            "radius": 11,
            "zoom": 2.0,
            "position_hint": "center-right dark core",
            "keywords": ["shadow", "center", "hole", "horizon", "black", "dark", "ring", "circle"],
            "detail": "No light escapes inside this event horizon—the golden crescent halo is starlight warped right around trapped spacetime.",
        },
        {
            "id": "orbiting_flare",
            "label": "Magnetic Reconnection Flare",
            "x": 33,
            "y": 59,
            "radius": 10,
            "zoom": 1.95,
            "position_hint": "left bright hotspot",
            "keywords": ["left", "bright", "flare", "light", "white", "star", "blob", "dot"],
            "detail": "An intense burst of superheated plasma flaring as twisted magnetic field lines snap in the inner disk.",
        },
        {
            "id": "accretion_vortex",
            "label": "Relativistic Accretion Disk",
            "x": 48,
            "y": 76,
            "radius": 14,
            "zoom": 1.8,
            "position_hint": "lower glowing swirl",
            "keywords": ["disk", "swirl", "orange", "red", "gas", "bottom", "lower", "accretion"],
            "detail": "Friction heats infalling gas and dust to billions of degrees as it spirals inward at a fraction of light speed.",
        },
    ],
    "supermassive_black_hole": [
        {
            "id": "m87_core_box",
            "label": "M87 Core & Zoom Region",
            "x": 35,
            "y": 50,
            "radius": 11,
            "zoom": 1.85,
            "position_hint": "left white box",
            "keywords": ["left", "core", "galaxy", "box", "center", "white"],
            "detail": "The luminous heart of giant elliptical galaxy M87, housing a black hole weighing 6.5 billion suns.",
        },
        {
            "id": "m87_jet_plume",
            "label": "Relativistic Synchrotron Plasma Jet",
            "x": 76,
            "y": 53,
            "radius": 13,
            "zoom": 1.85,
            "position_hint": "right zoomed panel",
            "keywords": ["right", "jet", "zoom", "beam", "orange", "plasma", "panel", "streak"],
            "detail": "Twisted polar magnetic fields launch a blazing beam of subatomic particles 5,000 light-years out into space.",
        },
        {
            "id": "stellar_halo",
            "label": "Elliptical Galaxy Star Halo",
            "x": 25,
            "y": 32,
            "radius": 13,
            "zoom": 1.7,
            "position_hint": "upper-left diffuse glow",
            "keywords": ["halo", "blue", "glow", "stars", "top", "outer"],
            "detail": "Trillions of ancient stars and globular clusters orbiting together around M87's supermassive core.",
        },
    ],
    "pillars_of_creation": [
        {
            "id": "left_pillar_tip",
            "label": "Upper Pillar Ionized Crown",
            "x": 74,
            "y": 21,
            "radius": 11,
            "zoom": 1.85,
            "position_hint": "upper-right finger tip",
            "keywords": ["top", "crown", "blue", "peak", "upper", "right"],
            "detail": "Blistering stellar winds sculpt dense knots of molecular hydrogen, turning the column crest electric blue.",
        },
        {
            "id": "crimson_protostar_jet",
            "label": "Supersonic Protostar Jet Knot",
            "x": 85,
            "y": 36,
            "radius": 10,
            "zoom": 2.0,
            "position_hint": "mid-right crimson tip",
            "keywords": ["red", "crimson", "jet", "middle", "tip", "finger", "newborn", "lava"],
            "detail": "Shockwaves from newborn stars inside the dust fingers heat surrounding gas into glowing ruby knots.",
        },
        {
            "id": "lower_stellar_egg",
            "label": "Evaporating Gaseous Globules (EGGs)",
            "x": 25,
            "y": 76,
            "radius": 12,
            "zoom": 1.9,
            "position_hint": "lower-left crimson spire",
            "keywords": ["bottom", "lower", "left", "red", "globule", "egg", "base"],
            "detail": "Dense pockets resisting ultraviolet erosion until their cores collapse into brand-new solar systems.",
        },
    ],
    "dark_matter": [
        {
            "id": "mach_bow_shock",
            "label": "Supersonic Mach Cone Bow Shock",
            "x": 59,
            "y": 44,
            "radius": 10,
            "zoom": 2.0,
            "position_hint": "right wedge shock front",
            "keywords": ["bullet", "cone", "shock", "tip", "wedge", "bright", "right", "white"],
            "detail": "The sharp bullet-shaped bow shock carved by a subcluster plowing through plasma at nearly 10 million mph.",
        },
        {
            "id": "dragged_hot_gas",
            "label": "Colliding X-Ray Baryonic Gas Core",
            "x": 47,
            "y": 47,
            "radius": 12,
            "zoom": 1.85,
            "position_hint": "center glowing pink/white cloud",
            "keywords": ["center", "middle", "gas", "plasma", "pink", "magenta", "cloud", "left"],
            "detail": "Normal hydrogen plasma slowed down by electromagnetic drag, lagging behind the invisible dark matter halos.",
        },
        {
            "id": "dark_matter_offset",
            "label": "Collisionless Dark Matter Lensing Zone",
            "x": 70,
            "y": 41,
            "radius": 12,
            "zoom": 1.8,
            "position_hint": "ahead of right shock",
            "keywords": ["dark matter", "halo", "ahead", "invisible", "lensing", "gravity"],
            "detail": "Gravitational lensing shows the cluster's true mass sped straight through untouched—smoking-gun proof of dark matter.",
        },
    ],
    "gravitational_lensing": [
        {
            "id": "lens_core",
            "label": "Foreground Elliptical Lens Galaxy",
            "x": 47,
            "y": 54,
            "radius": 10,
            "zoom": 1.95,
            "position_hint": "golden galaxy at center",
            "keywords": ["center", "middle", "golden", "yellow", "core", "galaxy", "bright"],
            "detail": "A colossal foreground galaxy whose gravity warps spacetime itself like a giant cosmic magnifying glass.",
        },
        {
            "id": "einstein_ring_arc",
            "label": "Warped Blue Einstein Ring Arc",
            "x": 46,
            "y": 73,
            "radius": 12,
            "zoom": 1.9,
            "position_hint": "lower blue horseshoe ring",
            "keywords": ["ring", "arc", "blue", "circle", "horseshoe", "bottom", "lower", "bent"],
            "detail": "That luminous blue curve is actually a single distant background galaxy stretched into a ring around bent spacetime.",
        },
        {
            "id": "field_galaxy",
            "label": "Background Spiral Companion",
            "x": 85,
            "y": 49,
            "radius": 11,
            "zoom": 1.85,
            "position_hint": "far-right spiral galaxy",
            "keywords": ["right", "spiral", "companion", "outer", "edge"],
            "detail": "An undistorted spiral galaxy sitting far outside the core's strongest gravitational lens zone.",
        },
    ],
    "solar_eclipse": [
        {
            "id": "chromosphere_prominence",
            "label": "Ruby Chromosphere & Solar Prominence",
            "x": 67,
            "y": 35,
            "radius": 9,
            "zoom": 2.0,
            "position_hint": "upper-right pink rim",
            "keywords": ["red", "pink", "rim", "edge", "flare", "prominence", "chromosphere", "right", "top"],
            "detail": "Looped magnetic arches of glowing hydrogen gas erupting off the Sun's edge right past the Moon's silhouette.",
        },
        {
            "id": "lunar_occultation",
            "label": "Lunar Silhouette Disk",
            "x": 50,
            "y": 50,
            "radius": 15,
            "zoom": 1.75,
            "position_hint": "center black circle",
            "keywords": ["black", "moon", "dark", "circle", "center", "middle", "shadow"],
            "detail": "Because the Moon is 400 times smaller yet 400 times closer than the Sun, it matches the Sun's apparent width to perfection.",
        },
        {
            "id": "solar_corona",
            "label": "Pearly Coronal Streamers",
            "x": 21,
            "y": 50,
            "radius": 13,
            "zoom": 1.8,
            "position_hint": "left silver plumes",
            "keywords": ["corona", "white", "glow", "left", "plume", "streamers", "outer"],
            "detail": "The Sun's wispy million-degree outer atmosphere shaped into sweeping plumes by solar magnetism.",
        },
    ],
}

_MATCH_KEYWORDS = [
    ("cosmic_cliffs", ("cosmic cliffs", "carina", "ngc 3324", "space-bg")),
    ("jupiter", ("jupiter", "pia02873")),
    ("saturn", ("saturn", "pia08329")),
    ("sun", ("sun in white light", "sun-sdo", "photosphere")),
    ("mars", ("mars", "valles marineris", "pia00407")),
    ("earth", ("blue marble", "earth-blue-marble", "view of the earth")),
    ("moon", ("nearside of the moon", "apollo11-near-side", "lunar")),
    ("supermassive_black_hole", ("m87", "pia23122", "m87-event-horizon")),
    ("black_hole", ("sagittarius a", "sagittarius-a", "event horizon", "black hole")),
    ("pillars_of_creation", ("pillars of creation", "pillars-of-creation", "eagle nebula")),
    ("dark_matter", ("bullet cluster", "bullet-cluster", "dark matter", "1e 0657")),
    ("gravitational_lensing", ("gravitational lens", "einstein ring", "gravitational-lensing")),
    ("solar_eclipse", ("solar eclipse", "solar corona", "solar-eclipse")),
]

_SPATIAL_WORDS = {
    "top": (50, 20),
    "upper": (50, 22),
    "bottom": (50, 78),
    "lower": (50, 75),
    "left": (24, 50),
    "right": (76, 50),
    "center": (50, 50),
    "middle": (50, 50),
}


def _quadrant_label(x: float, y: float) -> str:
    vert = "upper" if y < 38 else "lower" if y > 62 else "mid"
    horiz = "left" if x < 38 else "right" if x > 62 else "center"
    if vert == "mid" and horiz == "center":
        return "center frame"
    if vert == "mid":
        return f"mid-{horiz} frame"
    if horiz == "center":
        return f"{vert} center"
    return f"{vert}-{horiz} quadrant"


def _default_regions_for_visual(visual: Dict[str, Any]) -> List[Dict[str, Any]]:
    title = (visual.get("title") or visual.get("target") or "this observation").strip()
    caption = (visual.get("caption") or "").strip()
    lead = caption.split(".")[0].strip() if caption else f"Inspecting the main core structure of {title}."
    return [
        {
            "id": "center_core",
            "label": f"{visual.get('target') or title} — Core Structure",
            "x": 50,
            "y": 50,
            "radius": 13,
            "zoom": 1.8,
            "position_hint": "center frame",
            "keywords": ["center", "middle", "core", "bright", "main"],
            "detail": lead[:180],
        },
        {
            "id": "upper_detail",
            "label": "Outer Rim & Filament Detail",
            "x": 32,
            "y": 34,
            "radius": 11,
            "zoom": 1.85,
            "position_hint": "upper-left field",
            "keywords": ["left", "top", "upper", "edge", "outer", "rim"],
            "detail": f"Notice the fine structural gradient along the upper-left edge of {title}.",
        },
        {
            "id": "lower_feature",
            "label": "Companion Features & Surroundings",
            "x": 68,
            "y": 66,
            "radius": 11,
            "zoom": 1.85,
            "position_hint": "lower-right field",
            "keywords": ["right", "bottom", "lower", "surrounding", "background"],
            "detail": f"Look toward the lower-right field for contrast and faint companion structures around {title}.",
        },
    ]


def _visual_region_key(visual: Dict[str, Any]) -> Optional[str]:
    blob = " ".join(
        str(visual.get(k) or "")
        for k in ("id", "target", "title", "image_url", "caption")
    ).lower()
    for key, patterns in _MATCH_KEYWORDS:
        if any(p in blob for p in patterns):
            return key
    return None


def enrich_visual_with_regions(visual: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Attach a normalized list of interactive focal regions to any visual dict."""
    if not visual or not isinstance(visual, dict):
        return visual
    enriched = deepcopy(visual)
    existing = enriched.get("regions")
    if isinstance(existing, list) and existing:
        return enriched
    key = _visual_region_key(enriched)
    regions = VISUAL_REGIONS_BY_KEY.get(key) if key else None
    enriched["regions"] = deepcopy(regions) if regions else _default_regions_for_visual(enriched)
    return enriched


def _callout_from_region(region: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "region_id": region["id"],
        "label": region["label"],
        "x": float(region["x"]),
        "y": float(region["y"]),
        "radius": float(region.get("radius", 11)),
        "zoom": float(region.get("zoom", 1.8)),
        "position_hint": region.get("position_hint") or _quadrant_label(region["x"], region["y"]),
        "detail": region.get("detail", ""),
    }


def resolve_visual_callout(
    query_text: str = "",
    assistant_text: str = "",
    visual: Optional[Dict[str, Any]] = None,
    requested_region_id: Optional[str] = None,
    click_xy: Optional[Tuple[float, float]] = None,
) -> Optional[Dict[str, Any]]:
    """Resolve a spoken question, assistant reply, or click coordinate to a visual callout."""
    vis = enrich_visual_with_regions(visual)
    if not vis or not vis.get("regions"):
        return None
    regions = vis["regions"]

    if requested_region_id:
        wanted = re.sub(r"[\s-]+", "_", str(requested_region_id).strip().lower())
        for region in regions:
            if region["id"].lower() == wanted:
                return _callout_from_region(region)

    if click_xy is not None and len(click_xy) == 2:
        try:
            cx = max(2.0, min(98.0, float(click_xy[0])))
            cy = max(2.0, min(98.0, float(click_xy[1])))
            nearest = min(regions, key=lambda r: math.hypot(float(r["x"]) - cx, float(r["y"]) - cy))
            dist = math.hypot(float(nearest["x"]) - cx, float(nearest["y"]) - cy)
            if dist <= 18.0:
                return _callout_from_region(nearest)
            title = vis.get("target") or vis.get("title") or "Observation"
            return {
                "region_id": "custom_spot",
                "label": f"{title} — Selected Region",
                "x": round(cx, 1),
                "y": round(cy, 1),
                "radius": 10.0,
                "zoom": 1.85,
                "position_hint": _quadrant_label(cx, cy),
                "detail": f"Zooming into your selected point in the {_quadrant_label(cx, cy)} of {title}.",
            }
        except (TypeError, ValueError):
            pass

    combined = f"{query_text or ''} {assistant_text or ''}".strip().lower()
    if not combined:
        return None

    best_region = None
    best_score = 0
    for region in regions:
        score = 0
        for kw in region.get("keywords", []):
            if kw.lower() in combined:
                score += 3 if " " in kw else 2
        if region["label"].lower() in combined:
            score += 4
        if score > best_score:
            best_score = score
            best_region = region

    if best_region is not None and best_score >= 2:
        return _callout_from_region(best_region)

    # Check explicit directional cues ("upper right", "in the center", "point out...")
    for word, (sx, sy) in _SPATIAL_WORDS.items():
        if re.search(rf"\b{word}\b", combined):
            nearest = min(regions, key=lambda r: math.hypot(float(r["x"]) - sx, float(r["y"]) - sy))
            return _callout_from_region(nearest)

    if _POINT_INTENT_RE.search(query_text or ""):
        return _callout_from_region(regions[0])

    return None
