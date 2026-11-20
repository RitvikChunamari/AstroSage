import re
import urllib.request
import urllib.parse
from urllib.parse import urlparse
import json
import ssl
import certifi

SMALL_TALK_PHRASES = {
    'hello', 'hello there', 'hi', 'hi there', 'hey', 'hey there',
    'how are you', 'how are you today', 'good morning', 'good evening',
    'thanks', 'thank you', 'who are you', 'what is your name'
}

def is_small_talk(query: str) -> bool:
    clean_q = re.sub(r'[^\w\s]', '', query.lower()).strip()
    words = clean_q.split()
    if len(words) <= 6 and any(w in {'hello', 'hi', 'hey', 'greetings'} for w in words[:2]):
        if any(p in clean_q for p in ['how are you', 'how are things', 'how do you do', 'good morning', 'good evening', 'whats up', 'what is up', 'who are you', 'what is your name']):
            return True
        if len(words) <= 2:
            return True
    return clean_q in SMALL_TALK_PHRASES

from .relevance import (
    intent, score, data_for, preview_url, image_kind, is_person_query,
    clean, contains, REJECT_TERRESTRIAL, KNOWN_SUBJECT_NAMES, PERSON_SUBJECTS, STOP,
)
from .mission_photos import reviewed_mission_visual
from .annotations import enrich_visual_with_regions
from collections import OrderedDict
from threading import Lock
from time import monotonic

_CACHE = OrderedDict()
_CACHE_LOCK = Lock()
_CACHE_LIMIT = 128

def detect_cosmic_target(text):
    subjects = intent(text)
    return subjects[0][0] if len(subjects) == 1 else None

def extract_cosmic_keywords(query):
    return " ".join(name for name, _ in intent(query))

CELESTIAL_CATALOG = {
    "sun": {
        "id": "nasa_sdo_sun_white_light",
        "title": "The Sun in White Light",
        "agency": "NASA / SDO",
        "target": "The Sun",
        "image_url": "/images/astronomy/sun-sdo.jpg",
        "source_url": "https://commons.wikimedia.org/wiki/File:The_Sun_in_white_light.jpg",
        "caption": "Full-disk white-light view of the Sun from NASA's Solar Dynamics Observatory showing sunspot groups across the bright photosphere.",
        "relevance": "Verified local NASA / SDO archive match",
    },
    "jupiter": {
        "id": "nasa_PIA02873",
        "title": "High Resolution Globe of Jupiter",
        "agency": "NASA / JPL / University of Arizona",
        "target": "Jupiter",
        "image_url": "/images/astronomy/jupiter.jpg",
        "source_url": "https://images.nasa.gov/details/PIA02873",
        "caption": "Full-disc mosaic of Jupiter taken by NASA's Cassini spacecraft, showing the Great Red Spot and turbulent atmospheric bands.",
        "relevance": "Verified NASA celestial archive match",
    },
    "saturn": {
        "id": "nasa_PIA08329",
        "title": "In Saturn Shadow",
        "agency": "NASA / JPL / Space Science Institute",
        "target": "Saturn",
        "image_url": "/images/astronomy/saturn.jpg",
        "source_url": "https://images.nasa.gov/details/PIA08329",
        "caption": "Backlit view of Saturn and its expansive ring system captured from orbit by the Cassini spacecraft.",
        "relevance": "Verified NASA celestial archive match",
    },
    "mars": {
        "id": "nasa_PIA00407",
        "title": "Global Color Views of Mars",
        "agency": "NASA / JPL / USGS",
        "target": "Mars",
        "image_url": "/images/astronomy/mars-globe.jpg",
        "source_url": "https://images.nasa.gov/details/PIA00407",
        "caption": "Geometric mosaic of Mars showing Valles Marineris canyon system and rusty, iron-rich terrain.",
        "relevance": "Verified NASA celestial archive match",
    },
    "moon": {
        "id": "local_apollo11_moon",
        "title": "Nearside of the Moon",
        "agency": "NASA / Apollo 11",
        "target": "Moon",
        "image_url": "/images/deepdive/apollo11-near-side.jpg",
        "source_url": "https://images.nasa.gov/",
        "caption": "View of the Moon's cratered nearside and maria basins captured during the Apollo 11 lunar mission.",
        "relevance": "Verified local NASA archive match",
    },
    "earth": {
        "id": "nasa_as17_148_22727",
        "title": "View of the Earth (The Blue Marble)",
        "agency": "NASA / Apollo 17 Crew",
        "target": "Earth",
        "image_url": "/images/astronomy/earth-blue-marble.jpg",
        "source_url": "https://images.nasa.gov/details/ARC-1972-AS17-148-22727",
        "caption": "Classic photograph of the Earth taken by Apollo 17 crew en route to the Moon, showing the sunlit Southern Hemisphere.",
        "relevance": "Verified NASA celestial archive match",
    },
    "black hole": {
        "id": "local_sagittarius_a",
        "title": "Sagittarius A* Event Horizon Shadow",
        "agency": "Event Horizon Telescope Collaboration",
        "target": "Sagittarius A* · Supermassive Black Hole",
        "image_url": "/images/astronomy/sagittarius-a.jpg",
        "source_url": "https://eventhorizontelescope.org",
        "caption": "First direct radio image of Sagittarius A*, the 4-million-solar-mass supermassive black hole at the center of the Milky Way.",
        "relevance": "Verified EHT astronomical archive match",
    },
    "supermassive black hole": {
        "id": "local_m87_event_horizon",
        "title": "M87* Supermassive Black Hole Shadow",
        "agency": "Event Horizon Telescope Collaboration / NASA",
        "target": "M87* · Supermassive Black Hole",
        "image_url": "/images/deepdive/m87-event-horizon.jpg",
        "source_url": "https://images.nasa.gov/details/PIA23122",
        "caption": "Direct Event Horizon Telescope image revealing the glowing accretion ring and dark shadow of the 6.5-billion-solar-mass black hole in M87.",
        "relevance": "Verified EHT astronomical archive match",
    },
    "andromeda": {
        "id": "nasa_PIA15416",
        "title": "Andromeda Galaxy (M31)",
        "agency": "NASA / JPL-Caltech",
        "target": "Andromeda Galaxy",
        "image_url": "https://images-assets.nasa.gov/image/PIA15416/PIA15416~medium.jpg",
        "source_url": "https://images.nasa.gov/details/PIA15416",
        "caption": "Ultraviolet mosaic of our neighbor, the Andromeda Galaxy, captured by NASA's Galaxy Evolution Explorer (GALEX).",
        "relevance": "Verified NASA celestial archive match",
    },
    "milky way": {
        "id": "nasa_PIA12348",
        "title": "Great Observatories View of the Milky Way",
        "agency": "NASA / ESA / SSC / CXC / STScI",
        "target": "Milky Way",
        "image_url": "https://images-assets.nasa.gov/image/PIA12348/PIA12348~medium.jpg",
        "source_url": "https://images.nasa.gov/details/PIA12348",
        "caption": "Composite view of the central region of the Milky Way, combining data from Hubble, Spitzer, and Chandra.",
        "relevance": "Verified NASA celestial archive match",
    },
    "deep space": {
        "id": "local_webb_deep_field_smacs",
        "title": "Webb's First Deep Field (SMACS 0723)",
        "agency": "NASA / ESA / CSA / STScI",
        "target": "Deep Space · Observable Universe",
        "image_url": "/images/deepdive/webb-deep-field-smacs.jpg",
        "source_url": "https://images.nasa.gov/details/PIA25340",
        "caption": "Deep-field infrared view of thousands of distant galaxies across cosmic time, captured by the James Webb Space Telescope.",
        "relevance": "Verified JWST deep-space cosmos view",
    },
    "pillars of creation": {
        "id": "local_pillars_of_creation",
        "title": "Pillars of Creation in the Eagle Nebula",
        "agency": "NASA / ESA / CSA / STScI",
        "target": "Pillars of Creation",
        "image_url": "/images/astronomy/pillars-of-creation.jpg",
        "source_url": "https://images.nasa.gov/details/GSFC_20171208_Archive_e000842",
        "caption": "Towering interstellar columns of cool gas and dust sculpting newborn stars in the Eagle Nebula (M16).",
        "relevance": "Verified local space telescope archive match",
    },
    "dark matter": {
        "id": "local_bullet_cluster_dark_matter",
        "title": "Bullet Cluster Dark Matter Lensing Composite",
        "agency": "NASA / CXC / CfA / STScI",
        "target": "Dark Matter · Bullet Cluster (1E 0657-56)",
        "image_url": "/images/astronomy/bullet-cluster-dark-matter.jpg",
        "source_url": "https://chandra.harvard.edu/photo/2006/1e0657/",
        "caption": "X-ray and gravitational lensing composite showing collisionless dark matter halos (blue) separated from hot normal gas (pink) after two galaxy clusters collided.",
        "relevance": "Verified dark matter observational evidence",
    },
    "gravitational lensing": {
        "id": "local_gravitational_lensing",
        "title": "Gravitational Lensing Einstein Ring & Arcs",
        "agency": "NASA / ESA / Hubble",
        "target": "Gravitational Lensing",
        "image_url": "/images/astronomy/gravitational-lensing.jpg",
        "source_url": "https://science.nasa.gov/",
        "caption": "Massive foreground galaxy cluster curving spacetime and bending light from distant background galaxies into luminous arcs.",
        "relevance": "Verified gravitational lensing observation",
    },
    "solar eclipse": {
        "id": "local_solar_eclipse",
        "title": "Total Solar Eclipse & Solar Corona",
        "agency": "NASA",
        "target": "Solar Eclipse",
        "image_url": "/images/astronomy/solar-eclipse.jpg",
        "source_url": "https://science.nasa.gov/eclipses/",
        "caption": "The Moon passing directly between Earth and the Sun, revealing the pearly filaments of the Sun's outer corona.",
        "relevance": "Verified solar eclipse observation",
    },
    "aurora": {
        "id": "local_aurora_borealis",
        "title": "Aurora Borealis & Charged Solar Particles",
        "agency": "NASA / ISS",
        "target": "Aurora Borealis",
        "image_url": "/images/astronomy/aurora-borealis.jpg",
        "source_url": "https://images.nasa.gov/",
        "caption": "Glowing green and violet curtains of the aurora borealis as charged solar wind particles excite Earth's upper atmosphere.",
        "relevance": "Verified aurora observation",
    },
    "crab nebula": {
        "id": "local_crab_nebula",
        "title": "Crab Nebula (M1) Supernova Remnant",
        "agency": "NASA / ESA / STScI",
        "target": "Crab Nebula",
        "image_url": "/images/astronomy/crab-nebula.jpg",
        "source_url": "https://science.nasa.gov/",
        "caption": "Expanding filamentary wreckage of the 1054 CE supernova, powered from its heart by a rapidly spinning pulsar.",
        "relevance": "Verified Hubble supernova remnant image",
    },
    "cosmic microwave background": {
        "id": "local_cmb_planck",
        "title": "Cosmic Microwave Background (CMB)",
        "agency": "ESA / Planck Collaboration",
        "target": "Cosmic Microwave Background",
        "image_url": "/images/astronomy/cosmic-microwave-background.jpg",
        "source_url": "https://www.esa.int/Planck",
        "caption": "All-sky map of relic thermal light from 380,000 years after the Big Bang, revealing tiny temperature ripples that seeded all galaxies.",
        "relevance": "Verified Planck cosmology archive",
    },
    "big bang": {
        "id": "local_cosmic_evolution_timeline",
        "title": "Deep-Space Galactic & Cosmic Evolution View",
        "agency": "NASA / ESA / CXC",
        "target": "Big Bang & Cosmic Evolution",
        "image_url": "/images/deepdive/cosmic-evolution-timeline.jpg",
        "source_url": "https://science.nasa.gov/",
        "caption": "Multi-wavelength view across cosmic structures tracing how stars and galaxies evolved over 13.8 billion years from the Big Bang.",
        "relevance": "Verified NASA cosmology visualization",
    },
    "exoplanet": {
        "id": "local_exoplanet_transit",
        "title": "Exoplanet & Jupiter Size Comparison",
        "agency": "NASA / Ames / JPL-Caltech",
        "target": "Exoplanet",
        "image_url": "/images/astronomy/exoplanet-transit.jpg",
        "source_url": "https://exoplanets.nasa.gov/",
        "caption": "Distant gas-giant exoplanet compared beside Jupiter, illustrating diverse alien worlds detected around other stars.",
        "relevance": "Verified NASA exoplanet archive",
    },
    "perseverance rover": {
        "id": "local_perseverance_jezero",
        "title": "NASA Perseverance Rover in Jezero Crater",
        "agency": "NASA / JPL-Caltech / MSSS",
        "target": "Perseverance Rover · Mars",
        "image_url": "/images/astronomy/perseverance-rover.jpg",
        "source_url": "https://images.nasa.gov/details/PIA26574",
        "caption": "NASA's Perseverance rover on Mars inside Jezero Crater, investigating ancient sedimentary rock and planetary habitability.",
        "relevance": "Verified Mars rover archive",
    },
    "centaurus a": {
        "id": "local_centaurus_a",
        "title": "Relativistic Jet of Centaurus A (NGC 5128)",
        "agency": "NASA / CXC / ESO",
        "target": "Centaurus A",
        "image_url": "/images/deepdive/centaurus-a-jet.jpg",
        "source_url": "https://images.nasa.gov/details/PIA16695",
        "caption": "X-ray and submillimeter composite showing high-energy plasma jets blasted across space by Centaurus A's active black hole.",
        "relevance": "Verified Chandra active galaxy observation",
    },
    "fiske": {
        "id": "cu_fiske_dome",
        "title": "Fiske Planetarium 65-Foot Star Dome",
        "agency": "CU Boulder / Fiske Planetarium",
        "target": "Fiske Planetarium",
        "image_url": "/images/cu/fiske-planetarium.jpg",
        "source_url": "https://www.colorado.edu/fiske/",
        "caption": "Inside the 65-foot fulldome theater at Fiske Planetarium on the CU Boulder campus, featuring 8K projection and a Minolta Megastar IIA.",
        "relevance": "Verified CU Boulder facility",
    },
    "lasp": {
        "id": "cu_lasp_cleanroom",
        "title": "LASP Space Exploration Hardware (CU Boulder)",
        "agency": "NASA / CU Boulder LASP",
        "target": "LASP · CU Boulder",
        "image_url": "/images/cu/lasp-space-tech.jpg",
        "source_url": "https://lasp.colorado.edu/",
        "caption": "Spacecraft cleanrooms at CU Boulder's Laboratory for Atmospheric and Space Physics (LASP), builder of instruments sent to every planet.",
        "relevance": "Verified CU Boulder LASP facility",
    },
    "maven": {
        "id": "cu_lasp_maven_mars",
        "title": "MAVEN Mars Atmospheric Orbiter (CU Boulder LASP)",
        "agency": "NASA / CU Boulder LASP",
        "target": "MAVEN · Mars Upper Atmosphere",
        "image_url": "/images/cu/maven-mars.jpg",
        "source_url": "https://lasp.colorado.edu/missions/maven/",
        "caption": "MAVEN spacecraft studying how solar wind stripped Mars's ancient atmosphere, conceived and led by CU Boulder LASP.",
        "relevance": "Verified CU Boulder LASP mission",
    },
    "kepler": {
        "id": "nasa_kepler_telescope",
        "title": "Kepler Space Telescope Planet Hunter",
        "agency": "NASA / CU Boulder LASP",
        "target": "Kepler · CU Boulder LASP",
        "image_url": "/images/cu/kepler-telescope.jpg",
        "source_url": "https://images.nasa.gov/",
        "caption": "Kepler Space Telescope detecting thousands of exoplanets via the transit method, with flight operations managed at CU Boulder LASP.",
        "relevance": "Verified NASA / CU Boulder LASP mission",
    },
    "jila": {
        "id": "cu_jila_clocks",
        "title": "JILA Precision Optical Lattice Clock (CU Boulder)",
        "agency": "CU Boulder / NIST / JILA",
        "target": "JILA · CU Boulder",
        "image_url": "/images/cu/jila.jpg",
        "source_url": "https://jila.colorado.edu/",
        "caption": "JILA quantum physics laboratories at CU Boulder, birthplace of Bose-Einstein Condensates and strontium optical atomic clocks.",
        "relevance": "Verified CU Boulder JILA institute",
    },
    "sommers-bausch": {
        "id": "cu_sommers_bausch",
        "title": "Sommers-Bausch Observatory (CU Boulder)",
        "agency": "CU Boulder APS",
        "target": "Sommers-Bausch Observatory · CU Boulder",
        "image_url": "/images/cu/sommers-bausch.jpg",
        "source_url": "https://www.colorado.edu/aps/",
        "caption": "On-campus research and teaching telescopes at Sommers-Bausch Observatory operated by CU Boulder's Astrophysical and Planetary Sciences department.",
        "relevance": "Verified CU Boulder observatory",
    },
    "new horizons": {
        "id": "cu_new_horizons_sdc",
        "title": "New Horizons & Student Dust Counter (CU Boulder LASP)",
        "agency": "CU Boulder LASP / NASA",
        "target": "New Horizons · Student Dust Counter",
        "image_url": "/images/cu/new-horizons-sdc.jpg",
        "source_url": "https://lasp.colorado.edu/home/missions-projects/quick-facts-sdc",
        "caption": "The Student Dust Counter aboard New Horizons, designed and operated by CU Boulder students to measure dust past Pluto into the Kuiper Belt.",
        "relevance": "Verified CU Boulder LASP student instrument",
    },
    "cos-hubble": {
        "id": "cu_cos_hubble",
        "title": "Cosmic Origins Spectrograph on Hubble (CU Boulder CASA)",
        "agency": "NASA / CU Boulder CASA",
        "target": "Cosmic Origins Spectrograph · CU Boulder CASA",
        "image_url": "/images/cu/cos-hubble.jpg",
        "source_url": "https://www.colorado.edu/casa",
        "caption": "Ultraviolet spectrograph designed and built by CU Boulder's CASA and installed on Hubble to map the intergalactic cosmic web.",
        "relevance": "Verified CU Boulder CASA instrument",
    },
    "neutron star": {
        "id": "local_neutron_star_pulsar",
        "title": "Pulsar and Magnetized Neutron Star",
        "agency": "NASA / CXC",
        "target": "Neutron Star · Pulsar",
        "image_url": "/images/astronomy/neutron-star-pulsar.jpg",
        "source_url": "https://images.nasa.gov/",
        "caption": "Rapidly spinning collapsed stellar core with extreme magnetic fields sweeping beams of radiation across space like a cosmic lighthouse.",
        "relevance": "Verified NASA astrophysical object match",
    },
    "women in space": {
        "id": "local_women_in_space",
        "title": "Women in Space · NASA STS-131 & Expedition 23 Crew",
        "agency": "NASA",
        "target": "Women in Space",
        "image_url": "/images/astronomy/women-in-space.jpg",
        "image_position": "center 20%",
        "source_url": "https://images.nasa.gov/details/iss023e025551",
        "caption": "Four women astronauts together aboard the International Space Station during STS-131 and Expedition 23: Stephanie Wilson, Dorothy Metcalf-Lindenburger, Naoko Yamazaki, and Tracy Caldwell Dyson.",
        "relevance": "Verified NASA women in space crew photograph",
    },
    "vera rubin": {
        "id": "local_vera_rubin_lab",
        "title": "Dr. Vera Rubin Measuring Galaxy Spectra",
        "agency": "Carnegie Institution for Science",
        "target": "Vera Rubin",
        "image_url": "/images/astronomy/vera-rubin.jpg",
        "image_position": "center 18%",
        "source_url": "https://commons.wikimedia.org/wiki/File:Vera_Rubin_measuring_spectra_(cropped).jpg",
        "caption": "Astronomer Dr. Vera Rubin measuring galaxy spectra at Carnegie's Department of Terrestrial Magnetism. Her observations of flat galaxy rotation curves provided the decisive evidence for dark matter.",
        "relevance": "Verified historical astronomer portrait",
    },
    "carl sagan": {
        "id": "local_carl_sagan",
        "title": "Astronomer Carl Sagan with Viking Lander Model",
        "agency": "NASA / JPL",
        "target": "Carl Sagan",
        "image_url": "/images/astronomy/carl-sagan.jpg",
        "image_position": "center 18%",
        "source_url": "https://images.nasa.gov/details/PIA04216",
        "caption": "Planetary astronomer Carl Sagan alongside a Viking Mars lander model, championing planetary science and the Pale Blue Dot perspective.",
        "relevance": "Verified NASA astronomer portrait",
    },
    "edwin hubble": {
        "id": "local_edwin_hubble",
        "title": "Edwin Hubble at the 100-Inch Hooker Telescope",
        "agency": "Carnegie Observatories",
        "target": "Edwin Hubble",
        "image_url": "/images/astronomy/edwin-hubble.jpg",
        "image_position": "center 18%",
        "source_url": "https://commons.wikimedia.org/wiki/File:Edwin_Hubble.jpg",
        "caption": "Astronomer Edwin Hubble at Mount Wilson Observatory, where he proved galaxies exist beyond the Milky Way and discovered the expansion of the universe.",
        "relevance": "Verified historical astronomer portrait",
    },
    "stephen hawking": {
        "id": "local_stephen_hawking",
        "title": "Physicist Stephen Hawking",
        "agency": "NASA / Science Archive",
        "target": "Stephen Hawking",
        "image_url": "/images/astronomy/stephen-hawking.jpg",
        "image_position": "center 18%",
        "source_url": "https://commons.wikimedia.org/wiki/File:Stephen_Hawking.StarChild.jpg",
        "caption": "Theoretical physicist and cosmologist Stephen Hawking, renowned for unifying general relativity and quantum mechanics in Hawking radiation.",
        "relevance": "Verified physicist portrait",
    },
    "cecilia payne": {
        "id": "local_cecilia_payne",
        "title": "Astronomer Cecilia Payne-Gaposchkin",
        "agency": "Harvard College Observatory Archive",
        "target": "Cecilia Payne-Gaposchkin",
        "image_url": "/images/astronomy/cecilia-payne.jpg",
        "image_position": "center 18%",
        "source_url": "https://commons.wikimedia.org/wiki/File:Cecilia_Payne-Gaposchkin.jpg",
        "caption": "Astrophysicist Cecilia Payne-Gaposchkin, whose 1925 doctoral thesis proved that stars are composed predominantly of hydrogen and helium.",
        "relevance": "Verified historical astronomer portrait",
    },
    "jocelyn bell": {
        "id": "local_jocelyn_bell_burnell",
        "title": "Astrophysicist Jocelyn Bell Burnell",
        "agency": "Science Archive",
        "target": "Jocelyn Bell Burnell",
        "image_url": "/images/astronomy/jocelyn-bell-burnell.jpg",
        "image_position": "center 18%",
        "source_url": "https://commons.wikimedia.org/wiki/File:Jocelyn_Bell_Burnell_(cropped).jpg",
        "caption": "Radio astronomer Dame Jocelyn Bell Burnell, who discovered the first radio pulsars in 1967 while analyzing interplanetary scintillation data.",
        "relevance": "Verified astrophysicist portrait",
    },
    "subrahmanyan chandrasekhar": {
        "id": "local_subrahmanyan_chandrasekhar",
        "title": "Astrophysicist Subrahmanyan Chandrasekhar",
        "agency": "NASA / Chandra Archive",
        "target": "Subrahmanyan Chandrasekhar",
        "image_url": "/images/astronomy/subrahmanyan-chandrasekhar.jpg",
        "image_position": "center 18%",
        "source_url": "https://chandra.harvard.edu/",
        "caption": "Nobel laureate astrophysicist Subrahmanyan Chandrasekhar, who derived the 1.4-solar-mass Chandrasekhar limit governing white dwarf stability and supernovae.",
        "relevance": "Verified astrophysicist portrait",
    },
    "katherine johnson": {
        "id": "local_katherine_johnson",
        "title": "NASA Mathematician Katherine Johnson",
        "agency": "NASA Langley Research Center",
        "target": "Katherine Johnson",
        "image_url": "/images/astronomy/katherine-johnson.jpg",
        "image_position": "center 18%",
        "source_url": "https://images.nasa.gov/",
        "caption": "NASA mathematician Katherine Johnson at Langley Research Center, whose orbital mechanics calculations guided Project Mercury and Apollo 11.",
        "relevance": "Verified NASA pioneer portrait",
    },
    "sally ride": {
        "id": "local_sally_ride",
        "title": "Astronaut & Astrophysicist Sally Ride",
        "agency": "NASA",
        "target": "Sally Ride",
        "image_url": "/images/astronomy/sally-ride.jpg",
        "image_position": "center 18%",
        "source_url": "https://images.nasa.gov/",
        "caption": "Physicist and NASA astronaut Sally Ride, the first American woman in space aboard Space Shuttle Challenger on STS-7 in 1983.",
        "relevance": "Verified NASA astronaut portrait",
    },
    "nancy grace roman": {
        "id": "local_nancy_grace_roman",
        "title": "Astronomer Nancy Grace Roman",
        "agency": "NASA",
        "target": "Nancy Grace Roman",
        "image_url": "/images/astronomy/nancy-grace-roman.jpg",
        "image_position": "center 18%",
        "source_url": "https://images.nasa.gov/",
        "caption": "NASA's first Chief of Astronomy Dr. Nancy Grace Roman, champion of space telescopes and namesake of the Nancy Grace Roman Space Telescope.",
        "relevance": "Verified NASA astronomer portrait",
    },
    "albert einstein": {
        "id": "local_albert_einstein",
        "title": "Physicist Albert Einstein",
        "agency": "Science Archive",
        "target": "Albert Einstein",
        "image_url": "/images/astronomy/albert-einstein.jpg",
        "image_position": "center 18%",
        "source_url": "https://commons.wikimedia.org/wiki/File:Einstein_1921_by_F_Schmutzer_-_restoration.jpg",
        "caption": "Theoretical physicist Albert Einstein, whose theories of special and general relativity transformed modern cosmology, black holes, and gravitational lensing.",
        "relevance": "Verified physicist portrait",
    },
    "galileo galilei": {
        "id": "local_galileo_galilei",
        "title": "Astronomer Galileo Galilei",
        "agency": "Science Archive",
        "target": "Galileo Galilei",
        "image_url": "/images/astronomy/galileo-galilei.jpg",
        "image_position": "center 18%",
        "source_url": "https://commons.wikimedia.org/wiki/File:Justus_Sustermans_-_Portrait_of_Galileo_Galilei,_1636.jpg",
        "caption": "Italian astronomer and physicist Galileo Galilei, who pioneered telescopic observation in 1609 and discovered Jupiter's four largest moons.",
        "relevance": "Verified historical astronomer portrait",
    },
}

_PERSON_CATALOG_KEYS = (
    'vera rubin', 'carl sagan', 'edwin hubble', 'stephen hawking',
    'cecilia payne', 'jocelyn bell', 'subrahmanyan chandrasekhar',
    'katherine johnson', 'sally ride', 'nancy grace roman',
    'albert einstein', 'galileo galilei',
)

_DIRECT_LOCAL_CATALOG_ALIASES = {
    'sun': 'sun',
    'jupiter': 'jupiter',
    'great red spot': 'jupiter',
    'saturn': 'saturn',
    'mars': 'mars',
    'earth': 'earth',
    'moon': 'moon',
    'andromeda': 'andromeda',
    'milky way': 'milky way',
    'deep space': 'deep space',
    'women in space': 'women in space',
    'dark matter': 'dark matter',
    'gravitational lensing': 'gravitational lensing',
    'solar eclipse': 'solar eclipse',
    'total solar eclipse': 'solar eclipse',
    'aurora': 'aurora',
    'crab nebula': 'crab nebula',
    'neutron star': 'neutron star',
    'pulsar': 'neutron star',
    'black hole': 'black hole',
    'supermassive black hole': 'supermassive black hole',
    'pillars of creation': 'pillars of creation',
    'cosmic microwave background': 'cosmic microwave background',
    'big bang': 'big bang',
    'exoplanet': 'exoplanet',
    'perseverance rover': 'perseverance rover',
    'centaurus a': 'centaurus a',
    'new horizons': 'new horizons',
    'kepler telescope': 'kepler',
}

_SKIP_IMAGE_EXTENSIONS = ('.webm', '.ogv', '.mp4', '.svg', '.gif', '.stl', '.tif', '.tiff', '.pdf', '.ogg')
_WIKIMEDIA_USER_AGENT = "AstroSage/1.0 (https://colorado.edu/fiske; astronomy education)"
_WIKI_REJECT_RE = re.compile(
    r'\b(disambiguation|may refer to|list of|meme|album|song|film|movie|video game|novel|tv series|'
    r'band|football|basketball|baseball|politician|flag of|coat of arms|emblem|logo|signature|autograph|'
    r'(?:german|french|spanish|italian|russian|polish|dutch|portuguese|japanese|chinese|korean|arabic)\s+version)\b',
    re.IGNORECASE,
)
_TERTIARY_FALLBACK_ALIASES = {
    **_DIRECT_LOCAL_CATALOG_ALIASES,
    'hawking radiation': 'black hole',
    'wormhole': 'black hole',
    'dark energy': 'deep space',
    'cosmic web': 'deep space',
    'stellar fusion': 'crab nebula',
    'white dwarf': 'crab nebula',
    'red giant': 'crab nebula',
    'star formation': 'pillars of creation',
}
_ASTRO_ARTICLE_RE = re.compile(
    r'\b(astronomy|astronomer|astronomical|astrophysics|astrophysicist|astrophysical|'
    r'cosmology|cosmologist|cosmological|celestial|celestial mechanics|'
    r'planet|planets|planetary|exoplanet|exoplanets|star|stars|stellar|'
    r'galaxy|galaxies|galactic|nebula|nebulae|black hole|event horizon|singularity|'
    r'spacetime|relativity|gravity|gravitational|tidal|orbit|orbital|moon|lunar|solar|sun|'
    r'comet|asteroid|meteor|cosmos|cosmic|universe|spacecraft|space station|spaceflight|'
    r'astronaut|cosmonaut|telescope|observatory|nasa|esa|isro|jaxa|'
    r'spectroscopy|spectrum|redshift|supernova|pulsar|quasar|neutron star|white dwarf|red giant|'
    r'dwarf planet|kuiper|oort|dark matter|dark energy|big bang|radiation|photon|'
    r'physicist|physics|quantum gravity|hawking radiation|lagrange|parsec|light year|constellation|eclipse|aurora)\b',
    re.IGNORECASE,
)

def verify_celestial_relevance(item, query_keyword):
    subjects = intent(query_keyword)
    return bool(subjects and score(item, subjects, image_kind(query_keyword)) > 0)

def _subject_matches_text(subjects, title_text, body_text):
    clean_title = clean(title_text)
    clean_body = clean(body_text[:400])
    combined = clean_title + ' ' + clean_body
    for name, aliases in subjects:
        if any(contains(clean_title, a) or contains(clean_body, a) for a in aliases):
            return True
        tokens = [w for w in clean(name).split() if w not in STOP and len(w) >= 3]
        if not tokens:
            continue
        if len(tokens) == 1:
            t = tokens[0]
            if contains(combined, t) or (len(t) >= 4 and contains(combined, t[:-1] if t.endswith('s') and not t.endswith('ss') else t + 's')):
                return True
        else:
            hits = 0
            title_hits = 0
            for t in tokens:
                variants = [t]
                if len(t) >= 4:
                    variants.append(t[:-1] if t.endswith('s') and not t.endswith('ss') else t + 's')
                in_t = any(contains(clean_title, v) for v in variants)
                in_c = in_t or any(contains(clean_body, v) for v in variants)
                title_hits += int(in_t)
                hits += int(in_c)
            required = 2 if len(tokens) == 2 else max(2, (len(tokens) + 1) // 2)
            if hits >= required and (title_hits >= 1 or hits == len(tokens)):
                return True
    return False

def _title_has_subject_token(subjects, title_text):
    clean_title = clean(title_text)
    for name, aliases in subjects:
        if any(contains(clean_title, a) for a in aliases):
            return True
        tokens = [w for w in clean(name).split() if w not in STOP and len(w) >= 3]
        if any(contains(clean_title, t) for t in tokens):
            return True
    return False


def fetch_wikimedia_open_image_sync(query_keyword, names, subjects, kind='photo'):
    try:
        is_person = is_person_query(subjects, query_keyword)
        search_query = " ".join(names)
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": search_query,
            "gsrnamespace": "6",
            "gsrlimit": "16",
            "prop": "imageinfo",
            "iiprop": "url|size|extmetadata",
            "iiurlwidth": "1280",
            "format": "json"
        }
        url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": _WIKIMEDIA_USER_AGENT})
        with urllib.request.urlopen(req, context=ssl.create_default_context(cafile=certifi.where()), timeout=3) as resp:
            data = json.loads(resp.read(2_000_000).decode("utf-8"))
        pages = data.get("query", {}).get("pages", {})
        candidates = []
        for pid, pinfo in pages.items():
            raw_title = pinfo.get("title", "").replace("File:", "").strip()
            if any(raw_title.lower().endswith(ext) for ext in _SKIP_IMAGE_EXTENSIONS):
                continue
            imageinfo = pinfo.get("imageinfo", [{}])[0]
            thumburl = imageinfo.get("thumburl") or imageinfo.get("url")
            if not thumburl or not thumburl.startswith("https://"):
                continue
            extmetadata = imageinfo.get("extmetadata", {})
            desc = re.sub(r"<[^>]*>", "", extmetadata.get("ImageDescription", {}).get("value", ""))
            combined = clean(raw_title) + " " + clean(desc[:400])
            if REJECT_TERRESTRIAL.search(combined) or _WIKI_REJECT_RE.search(combined):
                continue
            if not _title_has_subject_token(subjects, raw_title):
                continue
            if _subject_matches_text(subjects, raw_title, desc):
                title_lower = raw_title.lower()
                desc_lower = desc.lower()
                priority = 0
                if is_person and any(w in title_lower or w in desc_lower for w in ("portrait", "headshot", "astronomer", "astrophysicist", "physicist", "astronaut", "scientist")):
                    priority += 25
                if any(w in title_lower for w in ("portrait", "spectra", "measuring", "telescope", "observatory", "working")):
                    priority += 20
                if any(w in desc_lower for w in ("spectra", "telescope", "observatory", "astronomer", "galaxy rotation")):
                    priority += 10
                if any(w in title_lower or w in desc_lower for w in ("quarter", "coin", "stamp", "medal", "currency", "postage", "patch")):
                    priority -= 50
                candidates.append((priority, raw_title, thumburl, desc, imageinfo.get("descriptionurl", "")))
        if candidates:
            candidates.sort(key=lambda x: x[0], reverse=True)
            best = candidates[0]
            if best[0] < -20:
                return None
            _, cand_title, cand_thumb, cand_desc, cand_source = best
            desc_clean = cand_desc.strip()
            item = {
                "id": "wiki_" + re.sub(r'[^a-zA-Z0-9_]', '_', cand_title)[:30],
                "title": cand_title,
                "agency": "Wikimedia Commons / Science Archive",
                "target": " · ".join(names).title(),
                "image_url": cand_thumb,
                "source_url": cand_source or "https://commons.wikimedia.org",
                "caption": (desc_clean[:350] + ("…" if len(desc_clean) > 350 else "")) if desc_clean else f"Astronomical observation of {' · '.join(names).title()}.",
                "relevance": "Astronomical archive match",
            }
            if is_person:
                item["image_position"] = "center 18%"
            return item
    except Exception as exc:
        print(f"[Wikimedia lookup unavailable] {type(exc).__name__}")
    return None

def fetch_wikipedia_astronomy_image_sync(query_keyword, names, subjects, kind='photo'):
    try:
        is_person = is_person_query(subjects, query_keyword)
        search_query = " ".join(names).strip() or clean(query_keyword)
        if not search_query:
            return None
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": search_query,
            "gsrlimit": "6",
            "redirects": "1",
            "prop": "pageimages|extracts|info",
            "inprop": "url",
            "piprop": "thumbnail|original",
            "pithumbsize": "960",
            "exintro": "1",
            "explaintext": "1",
            "exsentences": "3",
            "format": "json",
        }
        url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": _WIKIMEDIA_USER_AGENT})
        with urllib.request.urlopen(req, context=ssl.create_default_context(cafile=certifi.where()), timeout=3) as resp:
            data = json.loads(resp.read(2_000_000).decode("utf-8"))
        pages = list((data.get("query", {}).get("pages", {}) or {}).values())
        pages.sort(key=lambda p: p.get("index", 999))
        for pinfo in pages:
            page_title = (pinfo.get("title") or "").strip()
            extract = (pinfo.get("extract") or "").strip()
            if not page_title:
                continue
            combined_text = f"{page_title} {extract}"
            combined_clean = clean(combined_text)
            if REJECT_TERRESTRIAL.search(combined_clean) or _WIKI_REJECT_RE.search(combined_clean):
                continue
            if not _ASTRO_ARTICLE_RE.search(combined_text):
                continue
            if not _subject_matches_text(subjects, page_title, extract):
                continue
            thumb = (pinfo.get("thumbnail") or {}).get("source") or (pinfo.get("original") or {}).get("source")
            if not thumb:
                continue
            parsed = urlparse(thumb)
            if parsed.scheme != "https":
                continue
            path_lower = parsed.path.lower()
            if any(path_lower.endswith(ext) for ext in _SKIP_IMAGE_EXTENSIONS):
                continue
            if any(bad in path_lower for bad in ("coin", "quarter", "stamp", "flag_of", "commons-logo", "disambig")):
                continue
            person_match = is_person or bool(re.search(r'\b(astronomer|astrophysicist|cosmologist|physicist|astronaut|cosmonaut)\b', extract, re.I))
            entry = {
                "id": "wikipedia_" + re.sub(r'[^a-zA-Z0-9_]', '_', page_title)[:40],
                "title": page_title,
                "agency": "Wikipedia / Wikimedia Science Archive",
                "target": " · ".join(names).title() if names else page_title,
                "image_url": thumb,
                "source_url": pinfo.get("fullurl") or f"https://en.wikipedia.org/wiki/{urllib.parse.quote(page_title.replace(' ', '_'))}",
                "caption": (extract[:350] + ("…" if len(extract) > 350 else "")) if extract else f"Astronomy reference for {page_title}.",
                "relevance": "Wikipedia astronomy article match",
            }
            if person_match:
                entry["image_position"] = "center 18%"
            return entry
    except Exception as exc:
        print(f"[Wikipedia lookup unavailable] {type(exc).__name__}")
    return None

def fetch_nasa_open_image_sync(query_keyword):
    if not query_keyword or is_small_talk(query_keyword):
        return None
    subjects = intent(query_keyword)
    if not subjects:
        return None
    names = tuple(name for name, _ in subjects)
    kind = image_kind(query_keyword)
    key = (names, kind)
    now = monotonic()
    with _CACHE_LOCK:
        cached = _CACHE.get(key)
        if cached and cached[0] > now:
            _CACHE.move_to_end(key)
            return dict(cached[1])
    result = {
        "title": "No confident image match", "target": " · ".join(names).title(),
        "agency": "NASA Image Library", "image_url": None,
        "caption": "No image could be confidently matched to this question. Your conversation can continue.",
    }
    success = False

    # Smart query formulation: optimize search terms for cosmic observations
    search_terms = []
    for name in names:
        if name in {"mars", "mercury", "venus", "jupiter", "saturn", "uranus", "neptune"}:
            search_terms.append(f"planet {name} observation")
        elif name == "earth":
            search_terms.append("planet earth space view")
        elif name == "pluto":
            search_terms.append("planet pluto observation")
        elif name == "deep space":
            search_terms.append("hubble ultra deep field space")
        elif name == "solar system":
            search_terms.append("solar system planets space")
        else:
            search_terms.append(name)
    nasa_query_str = " ".join(search_terms)

    network_error = False
    try:
        query = urllib.parse.urlencode({"q": nasa_query_str, "media_type": "image", "page_size": 40})
        req = urllib.request.Request("https://images-api.nasa.gov/search?" + query,
                                     headers={"User-Agent": "AstroSage/1.0"})
        with urllib.request.urlopen(req, context=ssl.create_default_context(cafile=certifi.where()), timeout=3) as resp:
            items = json.loads(resp.read(2_000_000)).get("collection", {}).get("items", [])
        ranked = sorted(((score(item, subjects, kind), item) for item in items[:40]),
                        key=lambda row: row[0], reverse=True)
        if ranked and ranked[0][0] > 0:
            item = ranked[0][1]
            data = data_for(item)
            description = re.sub(r"<[^>]*>", "", data.get("description", ""))
            result = {
                "id": "nasa_" + data.get("nasa_id", "image"),
                "title": data.get("title", "NASA image"),
                "agency": "NASA Image Library", "target": " · ".join(names).title(),
                "image_url": preview_url(item),
                "source_url": "https://images.nasa.gov/details/" + urllib.parse.quote(data.get("nasa_id", ""), safe=""),
                "caption": description[:350] + ("…" if len(description) > 350 else ""),
                "relevance": "NASA title/keyword match",
            }
            if is_person_query(subjects, query_keyword):
                result["image_position"] = "center 18%"
            success = True
    except Exception as exc:
        network_error = True
        print(f"[Visual lookup unavailable] {type(exc).__name__}")

    # Fallback to Wikipedia astronomy articles first, then Wikimedia Commons archives if NASA yielded no confident match
    if not network_error and not success:
        wp_result = fetch_wikipedia_astronomy_image_sync(query_keyword, names, subjects, kind)
        if wp_result and wp_result.get("image_url"):
            result = wp_result
            success = True
    if not network_error and not success:
        wiki_result = fetch_wikimedia_open_image_sync(query_keyword, names, subjects, kind)
        if wiki_result and wiki_result.get("image_url"):
            result = wiki_result
            success = True

    # Tertiary safety net: check verified local catalog aliases if live sources returned no confident match
    if not success:
        for name in names:
            mapped = _TERTIARY_FALLBACK_ALIASES.get(name, name)
            if mapped in CELESTIAL_CATALOG:
                result = dict(CELESTIAL_CATALOG[mapped])
                success = True
                break

    with _CACHE_LOCK:
        _CACHE[key] = (monotonic() + (3600 if success else 30), dict(result))
        _CACHE.move_to_end(key)
        while len(_CACHE) > _CACHE_LIMIT:
            _CACHE.popitem(last=False)
    return result

def _match_cu_boulder_visual(query_lower, concept_id=None):
    if concept_id:
        cid_lower = str(concept_id).lower()
        if 'fiske' in cid_lower:
            return dict(CELESTIAL_CATALOG["fiske"])
        if 'jila' in cid_lower or 'jan-hall' in cid_lower:
            return dict(CELESTIAL_CATALOG["jila"])
        if 'sommers-bausch' in cid_lower or 'sbo' in cid_lower:
            return dict(CELESTIAL_CATALOG["sommers-bausch"])
        if 'new-horizons' in cid_lower or 'sdc' in cid_lower:
            return dict(CELESTIAL_CATALOG["new horizons"])
        if 'cosmic-origins-spectrograph' in cid_lower or 'casa' in cid_lower:
            return dict(CELESTIAL_CATALOG["cos-hubble"])
        if 'maven' in cid_lower:
            return dict(CELESTIAL_CATALOG["maven"])
        if 'kepler' in cid_lower:
            return dict(CELESTIAL_CATALOG["kepler"])
        if any(c in cid_lower for c in ('cu', 'lasp', 'grunsfeld', 'chawla', 'boulder', 'uvis', 'tsis', 'burns', 'gamow', 'carpenter', 'onizuka', 'vance-brand')):
            return dict(CELESTIAL_CATALOG["lasp"])

    if any(k in query_lower for k in ('fiske', 'megastar', 'wallace franz fiske')):
        return dict(CELESTIAL_CATALOG["fiske"])
    if 'maven' in query_lower:
        return dict(CELESTIAL_CATALOG["maven"])
    if any(k in query_lower for k in ('jila', 'bose-einstein', 'bose einstein', 'strontium', 'optical frequency comb', 'jun ye', 'jan hall')):
        return dict(CELESTIAL_CATALOG["jila"])
    if any(k in query_lower for k in ('sommers-bausch', 'sommers bausch')):
        return dict(CELESTIAL_CATALOG["sommers-bausch"])
    if any(k in query_lower for k in ('student dust counter', 'new horizons')):
        return dict(CELESTIAL_CATALOG["new horizons"])
    if 'cosmic origins spectrograph' in query_lower:
        return dict(CELESTIAL_CATALOG["cos-hubble"])
    if any(k in query_lower for k in ('lasp', 'atmosphere and space physics', 'tsis-1', 'tsis 1', 'cu boulder', 'university of colorado', 'boulder', 'alumni astronaut', 'kalpana chawla', 'john grunsfeld', 'scott carpenter', 'ellison onizuka', 'vance brand', 'jack burns')):
        return dict(CELESTIAL_CATALOG["lasp"])
    if 'kepler' in query_lower and not any(k in query_lower for k in ('johannes kepler', "kepler's laws", 'keplers laws')):
        return dict(CELESTIAL_CATALOG["kepler"])
    return None

def resolve_space_visual(query_text, concept_id=None, allow_fallback=False, **kwargs):
    res = _resolve_space_visual_raw(query_text, concept_id=concept_id, allow_fallback=allow_fallback, **kwargs)
    return enrich_visual_with_regions(res)


def _resolve_space_visual_raw(query_text, concept_id=None, allow_fallback=False, **kwargs):
    if not query_text or not str(query_text).strip():
        return None
    if not concept_id and is_small_talk(query_text):
        return None
    query_lower = query_text.lower()

    cu_vis = _match_cu_boulder_visual(query_lower, concept_id=concept_id)
    if cu_vis is not None:
        return cu_vis

    vis = reviewed_mission_visual(query_text)
    if vis and vis.get('image_url'):
        return vis

    if 'sagittarius a*' in query_lower:
        return dict(CELESTIAL_CATALOG["black hole"])

    subjects = intent(query_text)
    kind = image_kind(query_text)

    if kind == 'photo' and subjects:
        subject_names = [name for name, _ in subjects]
        for person_key in _PERSON_CATALOG_KEYS:
            if person_key in subject_names and person_key in CELESTIAL_CATALOG:
                return dict(CELESTIAL_CATALOG[person_key])
        if 'women in space' in subject_names:
            return dict(CELESTIAL_CATALOG["women in space"])
        mapped_targets = {_DIRECT_LOCAL_CATALOG_ALIASES[n] for n in subject_names if n in _DIRECT_LOCAL_CATALOG_ALIASES}
        if len(mapped_targets) == 1 and all(
            (n in _DIRECT_LOCAL_CATALOG_ALIASES) or ('telescope' in n) or (n in ('hubble', 'jwst', 'chandra', 'spitzer', 'nasa'))
            for n in subject_names
        ):
            catalog_key = next(iter(mapped_targets))
            if catalog_key in CELESTIAL_CATALOG:
                return dict(CELESTIAL_CATALOG[catalog_key])

    if concept_id:
        cid_lower = str(concept_id).lower()
        for key in ('pillars of creation', 'black hole', 'neutron star', 'kepler', 'maven', 'jupiter', 'saturn', 'mars', 'moon', 'earth', 'andromeda'):
            if key in cid_lower:
                return dict(CELESTIAL_CATALOG[key])
        if 'cmb' in cid_lower:
            return dict(CELESTIAL_CATALOG["cosmic microwave background"])
        if 'dark-matter' in cid_lower:
            return dict(CELESTIAL_CATALOG["dark matter"])
        if 'lensing' in cid_lower:
            return dict(CELESTIAL_CATALOG["gravitational lensing"])
        if 'aurora' in cid_lower:
            return dict(CELESTIAL_CATALOG["aurora"])
        if 'crab-nebula' in cid_lower:
            return dict(CELESTIAL_CATALOG["crab nebula"])
        if 'perseverance' in cid_lower:
            return dict(CELESTIAL_CATALOG["perseverance rover"])
        if any(k in cid_lower for k in ('big-bang', 'inflation')):
            return dict(CELESTIAL_CATALOG["big bang"])
        if any(k in cid_lower for k in ('sun', 'solar', 'eclipse')):
            return dict(CELESTIAL_CATALOG["solar eclipse" if 'eclipse' in cid_lower else "earth"])
        if any(k in cid_lower for k in ('blackhole', 'singularity', 'event-horizon', 'sagittarius')):
            return dict(CELESTIAL_CATALOG["black hole"])
        if any(k in cid_lower for k in ('neutron', 'pulsar', 'magnetar')):
            return dict(CELESTIAL_CATALOG["neutron star"])
        if any(k in cid_lower for k in ('pillars', 'nebula', 'eagle', 'star-birth')):
            return dict(CELESTIAL_CATALOG["pillars of creation"])
        if any(k in cid_lower for k in ('exoplanet', 'transit', 'trappist')):
            return dict(CELESTIAL_CATALOG["exoplanet"])
        if any(k in cid_lower for k in ('telescope', 'webb', 'hubble', 'mirror')):
            return dict(CELESTIAL_CATALOG["kepler"])
        if any(k in cid_lower for k in ('galaxy', 'milkyway', 'milky-way', 'universe', 'multiverse', 'cosmic', 'cosmology', 'expansion', 'redshift', 'dark-energy', 'gravity', 'ligo', 'light-year', 'distance', 'star', 'stellar')):
            return dict(CELESTIAL_CATALOG["deep space"])
        if allow_fallback:
            return dict(CELESTIAL_CATALOG["deep space"])

    if allow_fallback or kwargs.get('fast_only'):
        if subjects:
            for name, _ in subjects:
                mapped = _DIRECT_LOCAL_CATALOG_ALIASES.get(name, name)
                if mapped in CELESTIAL_CATALOG:
                    return dict(CELESTIAL_CATALOG[mapped])
        return dict(CELESTIAL_CATALOG["deep space"])
    if kwargs.get('skip_network'):
        return dict(CELESTIAL_CATALOG["deep space"]) if allow_fallback else None
    res = fetch_nasa_open_image_sync(query_text)
    if (not res or not res.get('image_url')) and allow_fallback:
        res = dict(CELESTIAL_CATALOG["deep space"])
    return res

_FOLLOWUP_PRONOUN_RE = re.compile(
    r'\b(it|its|that|this|they|them|those|these|she|her|hers|he|him|his|there|else|more|again|simpler|elaborate|continue)\b',
    re.IGNORECASE,
)

def _has_explicit_subject(query_text):
    q_lower = query_text.lower()
    if _match_cu_boulder_visual(q_lower) is not None:
        return True
    if reviewed_mission_visual(query_text):
        return True
    subjects = intent(query_text)
    for name, _ in subjects:
        if name in KNOWN_SUBJECT_NAMES or re.match(r'^(?:ngc|ic|messier|m)\s*\d+$', name):
            return True
    return False

def _is_refusal_or_small_talk(text):
    if not text or not text.strip():
        return True
    if is_small_talk(text):
        return True
    lowered = text.lower()
    return (
        "strictly dedicated to astronomy" in lowered
        or "cannot answer questions outside of space science" in lowered
    )

def _first_catalog_match(subjects):
    for name, _ in (subjects or []):
        mapped = _DIRECT_LOCAL_CATALOG_ALIASES.get(name, name)
        if mapped in CELESTIAL_CATALOG:
            return dict(CELESTIAL_CATALOG[mapped])
    return None

def resolve_contextual_visual(query_text, history=None, assistant_reply='', allow_fallback=False, skip_network=False):
    res = _resolve_contextual_visual_raw(
        query_text, history=history, assistant_reply=assistant_reply,
        allow_fallback=allow_fallback, skip_network=skip_network,
    )
    return enrich_visual_with_regions(res)


def _resolve_contextual_visual_raw(query_text, history=None, assistant_reply='', allow_fallback=False, skip_network=False):
    if not query_text or not str(query_text).strip() or is_small_talk(query_text):
        return None
    has_history = bool(
        history
        and (
            len(history) > 1
            or any(isinstance(m, dict) and m.get("role") != "system" and (m.get("content") or "").strip() for m in history)
        )
    )
    has_valid_reply = bool(
        assistant_reply and assistant_reply.strip() and not _is_refusal_or_small_talk(assistant_reply)
    )
    try:
        from llm import is_astronomy_topic
    except Exception:
        is_astronomy_topic = None
    if is_astronomy_topic is not None and not is_astronomy_topic(query_text, has_history=(has_history or has_valid_reply)):
        return None

    explicit = _has_explicit_subject(query_text)
    subjects = intent(query_text)
    likely_followup = (has_history or has_valid_reply) and not explicit and (
        not subjects or bool(_FOLLOWUP_PRONOUN_RE.search(query_text))
    )

    if not likely_followup:
        vis = resolve_space_visual(query_text, allow_fallback=False, skip_network=skip_network)
        if vis and vis.get("image_url"):
            return vis

    if has_history:
        user_turns = []
        assistant_turns = []
        for msg in reversed(history):
            if not isinstance(msg, dict):
                continue
            role = msg.get("role")
            if role == "system":
                continue
            content = (msg.get("content") or "").strip()
            if _is_refusal_or_small_talk(content):
                continue
            if role == "user":
                user_turns.append(content)
            elif role == "assistant":
                assistant_turns.append(content)

        for prior in user_turns:
            if not _has_explicit_subject(prior) and not intent(prior):
                continue
            combined = f"{prior} {query_text}".strip()
            vis = resolve_space_visual(combined, allow_fallback=False, skip_network=skip_network)
            if vis and vis.get("image_url"):
                return vis
            vis = resolve_space_visual(prior, allow_fallback=False, skip_network=skip_network)
            if vis and vis.get("image_url"):
                return vis

        for prior in assistant_turns:
            cat_vis = _first_catalog_match(intent(prior[:240]))
            if cat_vis:
                return cat_vis
            combined = f"{query_text} {prior[:240]}".strip()
            vis = resolve_space_visual(combined, allow_fallback=False, skip_network=skip_network)
            if vis and vis.get("image_url"):
                return vis

    if has_valid_reply:
        snippet = assistant_reply[:240].strip()
        cat_vis = _first_catalog_match(intent(snippet))
        if cat_vis:
            return cat_vis
        vis = resolve_space_visual(f"{query_text} {snippet}".strip(), allow_fallback=False, skip_network=skip_network)
        if vis and vis.get("image_url"):
            return vis

    if allow_fallback:
        cat_vis = _first_catalog_match(subjects)
        if cat_vis:
            return cat_vis
        return dict(CELESTIAL_CATALOG["deep space"])

    return None
