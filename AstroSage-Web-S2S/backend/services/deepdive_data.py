"""
Curated Deep Dive Knowledge & Multimedia Catalog for AstroSage.
Defines the 6 foundational topics:
1. Supermassive Black Holes
2. Origin of the Cosmos
3. Quest to Find Other Life
4. Great Buff Astronomers (CU Boulder & Colorado Astrophysics)
5. Space Travel in the Years Ahead
6. The Dark Side of the Moon

Each topic contains pre-saved high-resolution local imagery, chaptered narratives
tailored for Kokoro-82M neural TTS spoken delivery, verified scientific dossiers,
and interactive inquiry prompts.
"""
from typing import Any, Dict, List, Optional

DEEP_DIVE_TOPICS: List[Dict[str, Any]] = [
    {
        "id": "black-holes",
        "slug": "black-holes",
        "title": "Supermassive Black Holes",
        "category": "Cosmic Titans",
        "tagline": "Spacetime curvature, event horizons, and galactic cores",
        "overview": "Supermassive black holes contain millions to billions of solar masses packed into a region smaller than our solar system. Anchoring the hearts of virtually every large galaxy, they drive relativistic jets and shape cosmic evolution.",
        "spokenIntro": "Supermassive black holes are the most extreme gravitational engines in the universe. Anchoring the hearts of galaxies, they warp spacetime so severely that not even light can escape.",
        "icon": "CircleDot",
        "color": "#e5b77b",
        "images": [
            {
                "id": "sagittarius-a-eht",
                "title": "Sagittarius A* Event Horizon",
                "agency": "Event Horizon Telescope (EHT) Collaboration",
                "observatory": "Global Millimeter VLBI Array",
                "target": "Sagittarius A* · Galactic Center",
                "distance": "26,673 light-years",
                "image_url": "/images/astronomy/sagittarius-a.jpg",
                "source_url": "https://eventhorizontelescope.org",
                "caption": "First direct radio image of the supermassive black hole at the center of the Milky Way, showing light bent by its 4.1 million solar-mass gravitational well.",
            },
            {
                "id": "m87-event-horizon",
                "title": "M87* Black Hole Shadow",
                "agency": "EHT Collaboration / NASA",
                "observatory": "Event Horizon Telescope",
                "target": "Messier 87 Core",
                "distance": "53.5 million light-years",
                "image_url": "/images/deepdive/m87-event-horizon.jpg",
                "source_url": "https://images.nasa.gov/details/PIA23122",
                "caption": "Historic first direct image of a black hole, revealing the bright accretion disk and dark central shadow of M87*, containing 6.5 billion solar masses.",
            },
            {
                "id": "centaurus-a-jet",
                "title": "Relativistic Jet of Centaurus A",
                "agency": "NASA / CXC / ESO",
                "observatory": "Chandra X-ray Observatory",
                "target": "Centaurus A (NGC 5128)",
                "distance": "12 million light-years",
                "image_url": "/images/deepdive/centaurus-a-jet.jpg",
                "source_url": "https://images.nasa.gov/details/PIA16695",
                "caption": "X-ray and submillimeter composite showing high-energy plasma jets blasted half a million light-years across space by a feeding central black hole.",
            },
            {
                "id": "cygnus-x1-chandra",
                "title": "Cygnus X-1 X-ray Accretion Disk",
                "agency": "NASA / CXC",
                "observatory": "Chandra X-ray Observatory",
                "target": "Cygnus X-1",
                "distance": "7,300 light-years",
                "image_url": "/images/deepdive/cygnus-x1-chandra.jpg",
                "source_url": "https://images.nasa.gov/details/PIA14094",
                "caption": "Chandra X-ray emission from gas stripped off a companion blue supergiant star and spiraling into Cygnus X-1, the first confirmed black hole.",
            },
            {
                "id": "black-hole-simulation",
                "title": "Spacetime Curvature & Photon Sphere",
                "agency": "NASA / Goddard Space Flight Center",
                "observatory": "Supercomputing Visualization",
                "target": "Kerr Black Hole Simulation",
                "distance": "Theoretical Model",
                "image_url": "/images/deepdive/black-hole-simulation.jpg",
                "source_url": "https://images.nasa.gov/details/PIA23645",
                "caption": "Astrophysical simulation showing gravitational lensing twisting the view of the accretion disk above and beneath the black hole shadow.",
            }
        ],
        "chapters": [
            {
                "id": "ch1-shadows",
                "shortTitle": "Event Horizons",
                "title": "Imaging the Unseen: The Event Horizon",
                "imageId": "sagittarius-a-eht",
                "spokenText": "In 2019 and 2022, the Event Horizon Telescope combined radio dishes across our planet to capture the first true shadows of black holes. What we observe is not the black hole itself, but glowing gas orbiting at nearly the speed of light.",
                "dossier": [
                    "The event horizon marks the boundary of no return, where escape velocity strictly exceeds the speed of light (300,000 km/s).",
                    "Sagittarius A* at the heart of the Milky Way possesses a mass of 4.15 million Suns and spans roughly 44 million kilometers across.",
                    "The glowing ring is created by synchrotron emission from relativistic electrons swirling in powerful magnetic fields.",
                    "Photons passing within 1.5 Schwarzschild radii are pulled into a circular orbit known as the photon sphere."
                ]
            },
            {
                "id": "ch2-monsters",
                "shortTitle": "Galactic Titans",
                "title": "Cosmic Behemoths & Quasar Engines",
                "imageId": "m87-event-horizon",
                "spokenText": "While our galaxy's black hole is relatively quiet, giants like M87* swallow vast amounts of gas every year. These feeding black holes power active galactic nuclei, shining brighter than hundreds of entire galaxies combined.",
                "dossier": [
                    "M87* spans nearly 40 billion kilometers across—larger than the entire orbit of Neptune.",
                    "Matter falling toward the black hole converts gravitational potential energy into radiation with up to 40% efficiency, far exceeding nuclear fusion.",
                    "Supermassive black holes and their host galaxies grow together in lockstep, governed by the M-sigma relation between black hole mass and galactic bulge velocity.",
                    "Feedback from quasar winds sweeps gas out of host galaxies, effectively shutting down runaway star formation."
                ]
            },
            {
                "id": "ch3-jets",
                "shortTitle": "Relativistic Jets",
                "title": "Particle Accelerators on a Galactic Scale",
                "imageId": "centaurus-a-jet",
                "spokenText": "Magnetic fields twisted by spinning black holes can channel matter away before it crosses the event horizon. These relativistic jets fire particles at over 99 percent the speed of light, piercing deep into intergalactic space.",
                "dossier": [
                    "The Blandford-Znajek mechanism extracts rotational energy directly from a spinning Kerr black hole to power jets.",
                    "Jets can extend hundreds of thousands of light-years, creating enormous radio lobes and heating intergalactic gas.",
                    "NASA's Chandra and Fermi observatories detect gamma rays and X-rays generated by inverse Compton scattering along these cosmic beams."
                ]
            },
            {
                "id": "ch4-paradox",
                "shortTitle": "Quantum Frontiers",
                "title": "Hawking Radiation & Spacetime Curvature",
                "imageId": "black-hole-simulation",
                "spokenText": "At the black hole's core lies the singularity, where general relativity meets quantum mechanics. Stephen Hawking showed that black holes slowly evaporate over unthinkably long timescales through quantum particle creation.",
                "dossier": [
                    "Hawking radiation predicts that virtual particle-antiparticle pairs near the horizon cause black holes to slowly lose mass and radiate thermally.",
                    "The black hole information paradox remains one of modern physics' greatest unsolved puzzles: whether information falling in is preserved or destroyed.",
                    "Supermassive black holes will be the final surviving macro-structures of our universe, lingering for more than ten to the power of one hundred years."
                ]
            }
        ],
        "suggestedQuestions": [
            "What would happen if you fell into Sagittarius A*?",
            "How did the Event Horizon Telescope photograph a black hole?",
            "Can a supermassive black hole ever swallow its entire galaxy?",
            "How do black holes launch relativistic jets across space?"
        ]
    },
    {
        "id": "cosmos-origin",
        "slug": "cosmos-origin",
        "title": "Origin of the Cosmos",
        "category": "Fundamental Cosmology",
        "tagline": "The Big Bang, cosmic inflation, and the ancient echo of light",
        "overview": "The universe expanded 13.8 billion years ago from a hot, dense initial state. Cosmic inflation, relic radiation, and primordial light trace the beginnings of cosmic history.",
        "spokenIntro": "The universe began 13.8 billion years ago in an expansion of space and time. By studying the afterglow of the Big Bang, we trace the opening moments of cosmic history.",
        "icon": "Sparkles",
        "color": "#9abaae",
        "images": [
            {
                "id": "cmb-radiation",
                "title": "Cosmic Microwave Background (CMB)",
                "agency": "ESA / Planck Collaboration",
                "observatory": "Planck Space Observatory",
                "target": "Full Sky Afterglow",
                "distance": "13.8 billion light-years (z = 1100)",
                "image_url": "/images/astronomy/cosmic-microwave-background.jpg",
                "source_url": "https://www.esa.int/Planck",
                "caption": "The thermal afterglow of the Big Bang captured by ESA's Planck satellite, revealing minute temperature fluctuations that seeded all galaxies.",
            },
            {
                "id": "webb-deep-field-smacs",
                "title": "Webb's First Deep Field (SMACS 0723)",
                "agency": "NASA / ESA / CSA / STScI",
                "observatory": "James Webb Space Telescope",
                "target": "Galaxy Cluster SMACS 0723",
                "distance": "13.1 billion light-years",
                "image_url": "/images/deepdive/webb-deep-field-smacs.jpg",
                "source_url": "https://images.nasa.gov/details/PIA25340",
                "caption": "JWST infrared view showing gravitationally magnified primordial galaxies that formed just hundreds of millions of years after the Big Bang.",
            },
            {
                "id": "hubble-ultra-deep-field",
                "title": "Hubble Ultra Deep Field",
                "agency": "NASA / ESA / S. Beckwith (STScI)",
                "observatory": "Hubble Space Telescope",
                "target": "Fornax Constellation",
                "distance": "13 billion light-years",
                "image_url": "/images/deepdive/hubble-ultra-deep-field.jpg",
                "source_url": "https://images.nasa.gov/details/GSFC_20171208_Archive_e001435",
                "caption": "A tiny patch of sky containing nearly 10,000 galaxies, looking back through cosmic time to when the first stars began to ignite.",
            },
            {
                "id": "webb-stephans-quintet",
                "title": "Stephan's Quintet Galactic Collisions",
                "agency": "NASA / ESA / CSA / STScI",
                "observatory": "James Webb Space Telescope (MIRI/NIRCam)",
                "target": "Compact Galaxy Group",
                "distance": "290 million light-years",
                "image_url": "/images/deepdive/webb-stephans-quintet.jpg",
                "source_url": "https://images.nasa.gov/details/PIA25344",
                "caption": "JWST composite showing shockwaves and star formation triggered by early galactic mergers, shedding light on structure assembly in the early universe.",
            },
            {
                "id": "pillars-of-creation",
                "title": "Pillars of Creation Star Nursery",
                "agency": "NASA / ESA / CSA / STScI",
                "observatory": "James Webb Space Telescope",
                "target": "Eagle Nebula (M16)",
                "distance": "6,500 light-years",
                "image_url": "/images/astronomy/pillars-of-creation.jpg",
                "source_url": "https://images.nasa.gov",
                "caption": "Towering columns of cold molecular gas and dust where new stars condense out of primordial interstellar material.",
            },
            {
                "id": "cosmic-evolution-timeline",
                "title": "Cosmic Evolution Timeline",
                "agency": "NASA / WMAP Science Team",
                "observatory": "WMAP & Planck Synthesis",
                "target": "Universe History (0 to 13.8 Gyr)",
                "distance": "13.8 Billion Years Span",
                "image_url": "/images/deepdive/cosmic-evolution-timeline.jpg",
                "source_url": "https://images.nasa.gov/details/PIA12348",
                "caption": "Diagram of cosmic expansion from quantum fluctuations and rapid inflation through the dark ages to modern star-forming galaxies.",
            }
        ],
        "chapters": [
            {
                "id": "ch1-bigbang",
                "shortTitle": "The Big Bang",
                "title": "Expansion, Heat & Primordial Nucleosynthesis",
                "imageId": "cosmic-evolution-timeline",
                "spokenText": "The Big Bang was not an explosion into existing empty space, but the rapid expansion of space itself. In the first three minutes, the universe forged the fundamental elements of hydrogen, helium, and trace lithium.",
                "dossier": [
                    "The universe originated 13.787 ± 0.020 billion years ago from a state of near-infinite density and temperature.",
                    "Cosmic inflation expanded the fabric of spacetime exponentially by a factor of 10^26 in less than 10^-32 seconds.",
                    "Big Bang Nucleosynthesis accurately predicted that 75% of ordinary matter would be hydrogen and 25% helium, perfectly matching astronomical measurements.",
                    "As space expanded, temperatures plummeted, allowing quarks to bind into protons and neutrons, and eventually nuclei."
                ]
            },
            {
                "id": "ch2-cmb",
                "shortTitle": "First Light",
                "title": "Recombination and the Cosmic Microwave Background",
                "imageId": "cmb-radiation",
                "spokenText": "For 380,000 years, the universe was an opaque fog of plasma. When it cooled enough for electrons to join protons, the universe suddenly became transparent, releasing the oldest light in existence.",
                "dossier": [
                    "Recombination occurred at roughly 3,000 Kelvin when neutral hydrogen atoms formed.",
                    "The released photons have traveled for 13.8 billion years, stretched by cosmic expansion into microwave frequencies with a temperature of 2.725 Kelvin.",
                    "Temperature variations across the CMB are tiny—just one part in 100,000—yet these microkelvin ripples seeded the gravity wells that created every galaxy cluster.",
                    "Measurements of the CMB power spectrum confirm our universe is geometrically flat with roughly 68% dark energy, 27% dark matter, and 5% normal baryonic matter."
                ]
            },
            {
                "id": "ch3-dark-ages",
                "shortTitle": "Cosmic Dawn",
                "title": "The Cosmic Dark Ages & Reionization",
                "imageId": "webb-deep-field-smacs",
                "spokenText": "Following recombination, space entered the cosmic dark ages with no stars to illuminate it. Hundreds of millions of years later, gravity pulled gas into the first generation of massive stars, bringing light back to the cosmos.",
                "dossier": [
                    "Population III stars were enormous, pristine stars containing zero heavy metals, with masses hundreds of times greater than the Sun.",
                    "Ultraviolet radiation from these first stars stripped electrons from neutral hydrogen, an epoch known as the reionization era.",
                    "The James Webb Space Telescope was specifically engineered to detect infrared light from these very first galaxies.",
                    "JWST has observed mature galaxy candidates as early as 300 million years after the Big Bang, challenging standard early-growth models."
                ]
            },
            {
                "id": "ch4-web",
                "shortTitle": "The Cosmic Web",
                "title": "Large-Scale Structure & The Accelerating Universe",
                "imageId": "hubble-ultra-deep-field",
                "spokenText": "Today, galaxies are arranged along vast filaments of dark matter known as the cosmic web. In 1998, astronomers discovered that rather than slowing down, the expansion of the universe is accelerating due to mysterious dark energy.",
                "dossier": [
                    "Supernovae observations in 1998 revealed the accelerated cosmic expansion, awarded the 2011 Nobel Prize in Physics.",
                    "Dark energy acts as a repulsive pressure opposing gravity, dominating the cosmic energy budget.",
                    "Galaxies cluster along cosmic filaments, leaving gargantuan cosmic voids hundreds of millions of light-years across.",
                    "The ultimate fate of our universe appears to be continuous expansion toward an ultra-cold, sparse Big Freeze."
                ]
            }
        ],
        "suggestedQuestions": [
            "What existed before the Big Bang?",
            "How do we know the age of the universe is 13.8 billion years?",
            "What is the cosmic microwave background telling us?",
            "How did the first galaxies form so quickly after the Big Bang?"
        ]
    },
    {
        "id": "other-life",
        "slug": "other-life",
        "title": "Quest to Find Other Life",
        "category": "Astrobiology",
        "tagline": "Habitable worlds, biosignatures, and subsurface ocean moons",
        "overview": "From the thousands of exoplanets discovered by Kepler to the active geysers of Enceladus and Europa, astrobiologists are hunting for life beyond Earth across our solar system and the galaxy.",
        "spokenIntro": "Are we alone in the cosmos? Astronomers are discovering thousands of planets orbiting distant stars, while exploring subsurface oceans right here in our own solar system.",
        "icon": "Search",
        "color": "#e5b77b",
        "images": [
            {
                "id": "exoplanet-transit",
                "title": "Transiting Exoplanet in the Habitable Zone",
                "agency": "NASA / Ames / JPL-Caltech",
                "observatory": "Kepler Space Telescope",
                "target": "Exoplanet System",
                "distance": "Varies (40 to 3,000 light-years)",
                "image_url": "/images/astronomy/exoplanet-transit.jpg",
                "source_url": "https://images.nasa.gov",
                "caption": "Artist concept of a temperate terrestrial exoplanet crossing its host star, dimming starlight and allowing atmospheric spectroscopic analysis.",
            },
            {
                "id": "trappist-1-planets",
                "title": "TRAPPIST-1 Seven Earth-Sized Worlds",
                "agency": "NASA / JPL-Caltech",
                "observatory": "Spitzer & Webb Space Telescopes",
                "target": "TRAPPIST-1 System",
                "distance": "39.6 light-years",
                "image_url": "/images/deepdive/trappist-1-planets.jpg",
                "source_url": "https://images.nasa.gov/details/PIA21422",
                "caption": "A compact system of seven rocky worlds orbiting an ultracool red dwarf star, with three planets located in the habitable Goldilocks zone.",
            },
            {
                "id": "europa-ocean-world",
                "title": "Europa's Fractured Ice Crust",
                "agency": "NASA / JPL / University of Arizona",
                "observatory": "Galileo & Europa Clipper",
                "target": "Europa · Jovian Moon",
                "distance": "628 million kilometers",
                "image_url": "/images/deepdive/europa-ocean-world.jpg",
                "source_url": "https://images.nasa.gov/details/PIA19048",
                "caption": "Crisscrossing linear fractures and reddish salts on Europa, shielding a global liquid saltwater ocean containing more water than all of Earth.",
            },
            {
                "id": "enceladus-geysers",
                "title": "Enceladus Water Vapor Geysers",
                "agency": "NASA / JPL / Space Science Institute",
                "observatory": "Cassini Spacecraft (UVIS by CU Boulder LASP)",
                "target": "Enceladus · Saturnian Moon",
                "distance": "1.27 billion kilometers",
                "image_url": "/images/deepdive/enceladus-geysers.jpg",
                "source_url": "https://images.nasa.gov/details/PIA08329",
                "caption": "Backlit view of cryovolcanic plumes spraying water vapor, simple organic molecules, and salts into space from hydrothermal vents beneath the ice.",
            },
            {
                "id": "perseverance-jezero-delta",
                "title": "Jezero Crater River Delta",
                "agency": "NASA / JPL-Caltech / MSSS / ASU",
                "observatory": "Perseverance Mars Rover",
                "target": "Jezero Crater Fan",
                "distance": "225 million kilometers",
                "image_url": "/images/deepdive/perseverance-jezero-delta.jpg",
                "source_url": "https://images.nasa.gov/details/PIA25447",
                "caption": "Stratified sedimentary rock formations left by an ancient lake and river system on Mars, prime targets for preserving fossil biosignatures.",
            },
            {
                "id": "cassini-titan-atmosphere",
                "title": "Titan Hydrocarbon Atmosphere & Haze",
                "agency": "NASA / JPL-Caltech / SSI",
                "observatory": "Cassini Spacecraft",
                "target": "Titan · Saturnian Moon",
                "distance": "1.4 billion kilometers",
                "image_url": "/images/deepdive/cassini-titan-atmosphere.jpg",
                "source_url": "https://images.nasa.gov/details/PIA17151",
                "caption": "Natural color view of Titan's multi-layered nitrogen and methane atmosphere, shielding surface liquid ethane and methane seas.",
            }
        ],
        "chapters": [
            {
                "id": "ch1-exoplanets",
                "shortTitle": "Habitable Worlds",
                "title": "Goldilocks Zones & Rocky Exoplanets",
                "imageId": "exoplanet-transit",
                "spokenText": "NASA's Kepler mission proved that planets are more common than stars in our galaxy. Today we have confirmed over 5,500 exoplanets, with many rocky worlds resting comfortably in their stars' habitable zones.",
                "dossier": [
                    "The habitable zone is the orbital range where liquid water can pool stably on a rocky planet's surface.",
                    "Kepler used high-precision transit photometry, detecting dips in brightness as subtle as 0.01% as planets crossed host stars.",
                    "Statistically, on average every star in the Milky Way hosts at least one planet, suggesting billions of Earth-sized worlds in our galaxy.",
                    "Red dwarf stars (M-dwarfs) host the majority of rocky exoplanets, though intense stellar flares pose challenges for surface atmospheres."
                ]
            },
            {
                "id": "ch2-biosignatures",
                "shortTitle": "Biosignatures",
                "title": "Reading Alien Atmospheres with Spectroscopy",
                "imageId": "trappist-1-planets",
                "spokenText": "When starlight filters through an exoplanet's atmosphere, gases absorb specific wavelengths like chemical fingerprints. Telescopes like James Webb search for chemical imbalances like oxygen, ozone, and methane.",
                "dossier": [
                    "Transmission spectroscopy analyzes filtered starlight to reveal atmospheric composition.",
                    "Simultaneous detection of methane and oxygen is a potent biosignature, as these gases react and neutralize unless continuously replenished by biological processes.",
                    "JWST is currently characterizing the atmospheres of the TRAPPIST-1 worlds, checking for water vapor, carbon dioxide, and atmospheric retention.",
                    "Future space observatories like the Habitable Worlds Observatory aim to photograph Earth-like exoplanets directly."
                ]
            },
            {
                "id": "ch3-ocean-moons",
                "shortTitle": "Ocean Moons",
                "title": "Subsurface Oceans of Europa & Enceladus",
                "imageId": "enceladus-geysers",
                "spokenText": "The best places to find life in our own solar system may be icy moons. Beneath the frozen crusts of Jupiter's moon Europa and Saturn's moon Enceladus lie warm, global oceans heated by tidal friction.",
                "dossier": [
                    "CU Boulder LASP Professor Larry Esposito led the UVIS instrument on Cassini that helped discover water plumes erupting from Enceladus.",
                    "Enceladus plumes contain water vapor, salts, methane, complex organic macromolecules, and molecular hydrogen—evidence of active hydrothermal seafloor vents.",
                    "NASA's Europa Clipper mission launched in 2024 to determine if Europa's subsurface ocean possesses conditions suitable for life.",
                    "Chemosynthesis at hydrothermal ocean vents on Earth supports thriving ecosystems independently of sunlight."
                ]
            },
            {
                "id": "ch4-fermi",
                "shortTitle": "The Fermi Paradox",
                "title": "The Drake Equation & The Great Filter",
                "imageId": "europa-ocean-world",
                "spokenText": "If intelligent life is possible, why hasn't anyone visited or sent signals? This is Fermi's Paradox. Hypotheses range from the Great Filter to civilizations communicating with technology we cannot yet detect.",
                "dossier": [
                    "Enrico Fermi famously asked: 'Where is everybody?' if intelligent civilizations naturally emerge in a 13-billion-year-old galaxy.",
                    "The Drake Equation quantifies the factors needed to estimate active communicative civilizations in our galaxy.",
                    "The Great Filter concept suggests that a nearly insurmountable barrier prevents life from reaching interstellar capability.",
                    "SETI and radio observatories continue searching the cosmic water hole for technosignatures."
                ]
            }
        ],
        "suggestedQuestions": [
            "What is the most promising world for extraterrestrial life in our solar system?",
            "How does James Webb detect gases on planets light-years away?",
            "What makes Enceladus and Europa so exciting for astrobiologists?",
            "What is the Fermi Paradox and how do scientists explain it?"
        ]
    },
    {
        "id": "buff-astronomers",
        "slug": "buff-astronomers",
        "title": "Great Buff Astronomers",
        "category": "Colorado Astrophysics",
        "tagline": "CU Boulder pioneers, Nobel laureates, and deep space exploration",
        "overview": "From founding Fiske Planetarium and building instruments for every planet in the Solar System at LASP, to winning Nobel Prizes at JILA and launching 20 NASA astronauts, explore CU Boulder's legacy.",
        "spokenIntro": "University of Colorado Boulder is an undisputed global capital of astrophysics. CU Buffs have designed instruments that visited every planet, created the world's most precise atomic clocks, and walked in space.",
        "icon": "Award",
        "color": "#cfb87c",
        "images": [
            {
                "id": "fiske-planetarium",
                "title": "Fiske Planetarium 65-Foot Star Dome",
                "agency": "University of Colorado Boulder",
                "observatory": "Fiske Planetarium / Sommers-Bausch",
                "target": "Wallace Fiske Star Theater",
                "distance": "CU Boulder Campus",
                "image_url": "/images/cu/fiske-planetarium.jpg",
                "source_url": "https://www.colorado.edu/fiske",
                "caption": "Inside the landmark 65-foot fulldome theater at Fiske Planetarium, projecting 10 million optical stars and 8K digital cosmic journeys.",
            },
            {
                "id": "jila-lab",
                "title": "JILA & Precision Strontium Optical Clocks",
                "agency": "CU Boulder / NIST / JILA",
                "observatory": "Jun Ye Quantum Lab",
                "target": "Strontium Optical Lattice Clock",
                "distance": "JILA Tower · Boulder, CO",
                "image_url": "/images/cu/jila.jpg",
                "source_url": "https://jila.colorado.edu",
                "caption": "JILA quantum physics labs, birthplace of the world's first Bose-Einstein Condensate and the atomic clock accurate to 1 second in 30 billion years.",
            },
            {
                "id": "lasp-cleanroom",
                "title": "LASP Space Exploration Cleanrooms",
                "agency": "Laboratory for Atmospheric and Space Physics",
                "observatory": "CU Boulder East Campus",
                "target": "Planetary Flight Hardware",
                "distance": "CU Boulder East Campus",
                "image_url": "/images/cu/lasp-space-tech.jpg",
                "source_url": "https://lasp.colorado.edu",
                "caption": "Spacecraft cleanrooms where CU Boulder engineers and students built instruments visiting every planet, Pluto, and the Sun.",
            },
            {
                "id": "maven-mars",
                "title": "MAVEN Mars Atmospheric Orbiter",
                "agency": "NASA / CU Boulder LASP",
                "observatory": "Planetary Flight Mission",
                "target": "Mars Upper Atmosphere",
                "distance": "225 million kilometers",
                "image_url": "/images/cu/maven-mars.jpg",
                "source_url": "https://lasp.colorado.edu/maven",
                "caption": "Built and managed by CU Boulder's LASP, MAVEN has circled Mars since 2014 measuring how solar wind stripped the Martian atmosphere.",
            },
            {
                "id": "new-horizons-sdc",
                "title": "Student Dust Counter (SDC)",
                "agency": "CU Boulder LASP / NASA",
                "observatory": "New Horizons Spacecraft",
                "target": "Kuiper Belt & Pluto",
                "distance": "58 Astronomical Units",
                "image_url": "/images/cu/new-horizons-sdc.jpg",
                "source_url": "https://lasp.colorado.edu/home/missions-projects/quick-facts-sdc",
                "caption": "The first student-designed, built, and operated instrument sent into deep space, measuring interplanetary dust beyond Pluto.",
            },
            {
                "id": "cos-hubble",
                "title": "Cosmic Origins Spectrograph (COS)",
                "agency": "NASA / CU Boulder CASA",
                "observatory": "Hubble Space Telescope",
                "target": "Intergalactic Medium",
                "distance": "540 km Low Earth Orbit",
                "image_url": "/images/cu/cos-hubble.jpg",
                "source_url": "https://www.colorado.edu/casa",
                "caption": "High-throughput ultraviolet spectrograph conceived and built by CU Boulder astronomers, installed on Hubble during STS-125.",
            },
            {
                "id": "sommers-bausch-tel",
                "title": "Sommers-Bausch Observatory",
                "agency": "CU Boulder Department of Astrophysical & Planetary Sciences",
                "observatory": "Sommers-Bausch Observatory",
                "target": "Research Telescopes",
                "distance": "Regent Drive · CU Boulder",
                "image_url": "/images/cu/sommers-bausch.jpg",
                "source_url": "https://www.colorado.edu/aps",
                "caption": "The premier teaching and research observatory on campus, housing 24-inch and 18-inch optical telescopes overlooking the Flatirons.",
            }
        ],
        "chapters": [
            {
                "id": "ch1-lasp-legacy",
                "shortTitle": "LASP Record",
                "title": "Every Planet in the Solar System",
                "imageId": "lasp-cleanroom",
                "spokenText": "Founded in 1948 before NASA existed, CU Boulder's Laboratory for Atmospheric and Space Physics is the only university institute to send hardware to every planet in the Solar System, plus Pluto and the Sun.",
                "dossier": [
                    "LASP began launching suborbital rockets to study Earth's upper atmosphere in 1948.",
                    "Conceived, built, and operates NASA's MAVEN Mars orbiter, revealing how solar wind stripped Mars' atmosphere.",
                    "CU students designed and built the Student Dust Counter on New Horizons, holding the world record for the most distant student-operated instrument.",
                    "Built TSIS-1 aboard the ISS to monitor solar energy input with part-per-million accuracy."
                ]
            },
            {
                "id": "ch2-jila-nobel",
                "shortTitle": "JILA Discoveries",
                "title": "Quantum Matter & Ultra-Precise Clocks",
                "imageId": "jila-lab",
                "spokenText": "At JILA, a joint institute of CU Boulder and NIST, researchers cooled atoms to billionths of a degree above absolute zero to create the first Bose-Einstein Condensate, winning the 2001 Nobel Prize in Physics.",
                "dossier": [
                    "Carl Wieman and Eric Cornell won the 2001 Nobel Prize in Physics for creating the first Bose-Einstein Condensate.",
                    "Jan Hall won the 2005 Nobel Prize for optical frequency comb technology, revolutionizing laser spectroscopy.",
                    "CU Professor Jun Ye developed the world's most accurate 3D strontium optical lattice atomic clock, losing less than 1 second in 30 billion years.",
                    "These clocks are so sensitive they can measure Einstein's gravitational time dilation across height differences of just a millimeter."
                ]
            },
            {
                "id": "ch3-fiske-casa",
                "shortTitle": "Fiske & CASA",
                "title": "Fiske Planetarium & Hubble Cosmic Spectrograph",
                "imageId": "fiske-planetarium",
                "spokenText": "Fiske Planetarium opened in 1975 from Wallace Fiske's bequest, inspiring hundreds of thousands of learners. Meanwhile, CU's Center for Astrophysics and Space Astronomy designed Hubble's Cosmic Origins Spectrograph.",
                "dossier": [
                    "Fiske's 65-foot dome is powered by an 8K Digistar system and an optical Megastar IIA projecting 10 million distinct stars.",
                    "CASA built the Cosmic Origins Spectrograph (COS) installed on the Hubble Space Telescope during STS-125.",
                    "Sommers-Bausch Observatory trains undergraduate and graduate astrophysicists directly on research-grade telescopes.",
                    "CU Boulder is among the top university recipients of NASA research funding worldwide."
                ]
            },
            {
                "id": "ch4-astronauts",
                "shortTitle": "Astronaut Heritage",
                "title": "20 Astronaut Alumni & Cosmic Voyagers",
                "imageId": "sommers-bausch-tel",
                "spokenText": "Twenty NASA astronauts graduated from CU Boulder, including Mercury 7 pioneer Scott Carpenter, mission specialist Kalpana Chawla, and astrophysicist John Grunsfeld, who repaired Hubble five times.",
                "dossier": [
                    "Scott Carpenter: Mercury 7 astronaut who flew Aurora 7 in 1962.",
                    "Kalpana Chawla: Aerospace engineer, first woman of Indian origin in space, honored across campus.",
                    "John Grunsfeld: Known as the 'Hubble Repairman', an astrophysicist astronaut who performed five spacewalks on Hubble.",
                    "Ellison Onizuka and Vance Brand: Celebrated CU alumni who advanced human spaceflight."
                ]
            }
        ],
        "suggestedQuestions": [
            "What makes CU Boulder's LASP unique in planetary exploration?",
            "How does JILA's strontium atomic clock measure Einstein's relativity?",
            "What role did CU Boulder play in repairing the Hubble Space Telescope?",
            "Which NASA astronauts graduated from CU Boulder?"
        ]
    },
    {
        "id": "space-travel",
        "slug": "space-travel",
        "title": "Space Travel in the Years Ahead",
        "category": "Exploration Horizons",
        "tagline": "Artemis lunar bases, Mars transit, and deep space exploration",
        "overview": "Long-duration human missions to the Moon and Mars require new propulsion systems, radiation shielding, and in-situ resource utilization.",
        "spokenIntro": "Human spaceflight is expanding beyond low Earth orbit. The Artemis program establishes a permanent presence at the lunar south pole as a foundation for Mars transit.",
        "icon": "Rocket",
        "color": "#e5b77b",
        "images": [
            {
                "id": "artemis-orion-moon",
                "title": "Orion Spacecraft Over the Lunar Limb",
                "agency": "NASA",
                "observatory": "Artemis I Mission Camera",
                "target": "Orion & Moon / Earth",
                "distance": "432,210 km from Earth",
                "image_url": "/images/deepdive/artemis-orion-moon.jpg",
                "source_url": "https://images.nasa.gov/details/art002e009567",
                "caption": "External camera view of the Orion spacecraft during Artemis I, capturing Earth and the Moon in a single deep space frame.",
            },
            {
                "id": "gateway-lunar-station",
                "title": "Lunar Gateway Space Station",
                "agency": "NASA / ESA / JAXA / CSA",
                "observatory": "Artemis Program Architecture",
                "target": "Near-Rectilinear Halo Orbit",
                "distance": "384,400 km from Earth",
                "image_url": "/images/deepdive/gateway-lunar-station.jpg",
                "source_url": "https://images.nasa.gov",
                "caption": "Artist concept of the international Gateway station orbiting the Moon, serving as a staging post for human lunar surface missions and Mars transport.",
            },
            {
                "id": "artemis-sls-liftoff",
                "title": "Space Launch System (SLS) Liftoff",
                "agency": "NASA / Kennedy Space Center",
                "observatory": "Artemis Launch Complex 39B",
                "target": "Trans-Lunar Injection",
                "distance": "Earth Orbit to Moon",
                "image_url": "/images/deepdive/artemis-sls-liftoff.jpg",
                "source_url": "https://images.nasa.gov",
                "caption": "The 8.8-million-pound thrust launch of the SLS rocket and Orion capsule, inaugurating humanity's return to the Moon.",
            },
            {
                "id": "mars-future-base",
                "title": "Human Outpost on Mars",
                "agency": "NASA / JPL-Caltech",
                "observatory": "Mars Architecture Concept",
                "target": "Martian Surface Habitat",
                "distance": "225 million kilometers (avg)",
                "image_url": "/images/deepdive/mars-future-base.jpg",
                "source_url": "https://images.nasa.gov/details/PIA24343",
                "caption": "Visualization of human exploration on the Red Planet, combining surface habitats, pressurized rovers, and in-situ resource utilization.",
            },
            {
                "id": "artemis-far-side-earth",
                "title": "Earthrise Beyond the Far Side",
                "agency": "NASA",
                "observatory": "Artemis I Optical Navigation",
                "target": "Lunar Horizon & Crescent Earth",
                "distance": "400,000 km",
                "image_url": "/images/deepdive/artemis-far-side-earth.jpg",
                "source_url": "https://images.nasa.gov/details/art002e012216",
                "caption": "Earth rising majestically above the crater-pocked terrain of the lunar far side, taken from the furthest distance a crew-rated capsule has ever flown.",
            }
        ],
        "chapters": [
            {
                "id": "ch1-artemis",
                "shortTitle": "Artemis Base",
                "title": "Returning to the Moon: The Artemis Program",
                "imageId": "artemis-orion-moon",
                "spokenText": "Through the Artemis program, NASA and its international partners will land the first woman and first person of color on the Moon. Unlike Apollo, Artemis is designed for sustainable, permanent human presence.",
                "dossier": [
                    "Artemis targets the Lunar South Pole, where permanently shadowed craters contain hundreds of millions of tons of water ice.",
                    "Water ice can be broken down through electrolysis into liquid oxygen and hydrogen for rocket propellant and life support.",
                    "The Space Launch System (SLS) is the most powerful operational rocket ever built, producing 8.8 million pounds of thrust.",
                    "Commercial lunar landers, including SpaceX Starship and Blue Origin Blue Moon, will ferry astronauts from lunar orbit to the surface."
                ]
            },
            {
                "id": "ch2-gateway",
                "shortTitle": "Lunar Gateway",
                "title": "The First Space Station in Deep Space",
                "imageId": "gateway-lunar-station",
                "spokenText": "Orbiting the Moon in a specialized halo orbit, Gateway will serve as a science laboratory, communications relay, and staging post. Astronauts will live and work outside Earth's protective magnetic field.",
                "dossier": [
                    "Gateway will operate in a Near-Rectilinear Halo Orbit (NRHO), balancing Earth and Moon gravity with minimal propellant consumption.",
                    "Built with international contributions: NASA's HALO and PPE modules, ESA's I-Hab and ESPRIT, JAXA life support, and CSA's Canadarm3.",
                    "Serves as the testing ground for long-duration deep space radiation shielding and life support systems required for Mars.",
                    "Can be visited by astronauts or operated autonomously via robotics when uncrewed."
                ]
            },
            {
                "id": "ch3-mars",
                "shortTitle": "Journey to Mars",
                "title": "The First Human Footprints on Mars",
                "imageId": "mars-future-base",
                "spokenText": "A crewed mission to Mars requires a three-year round trip. Engineers are developing nuclear thermal propulsion to cut transit time in half, along with technology to manufacture fuel directly from the Martian atmosphere.",
                "dossier": [
                    "A standard Hohmann transfer orbit to Mars requires 6 to 9 months of travel each way.",
                    "Nuclear thermal propulsion (NTP) heats liquid hydrogen to high temperatures, doubling fuel efficiency compared to conventional chemical rockets.",
                    "In-Situ Resource Utilization (ISRU), like the MOXIE experiment on Perseverance, extracts breathable oxygen directly from carbon dioxide.",
                    "Crew radiation protection requires active magnetic shielding, subsurface regolith shelters, or water-jacketed habitat walls."
                ]
            },
            {
                "id": "ch4-interstellar",
                "shortTitle": "Interstellar Horizon",
                "title": "Proxima Centauri & Lightsail Probes",
                "imageId": "artemis-far-side-earth",
                "spokenText": "Beyond Mars lies the interstellar frontier. While chemical rockets would take tens of thousands of years to reach the nearest star, laser-driven lightsails could propel micro-probes to 20 percent the speed of light.",
                "dossier": [
                    "Proxima Centauri, the nearest star to our Sun, is located 4.24 light-years (40 trillion kilometers) away.",
                    "Voyager 1 and 2 are traveling through interstellar space at roughly 17 km/s, taking over 70,000 years to cross that distance.",
                    "Breakthrough Starshot plans to shoot gigawatt-class laser arrays at gram-scale microchips attached to reflective sails, reaching Proxima in just 20 years.",
                    "Antimatter catalyzed fusion and fusion torch drives represent theoretical pathways for future crewed interstellar flight."
                ]
            }
        ],
        "suggestedQuestions": [
            "Why is NASA returning to the Moon before going to Mars?",
            "How will astronauts survive deep space radiation on the way to Mars?",
            "What is the Lunar Gateway and why is its orbit special?",
            "How could a lightsail reach the nearest star in 20 years?"
        ]
    },
    {
        "id": "dark-side-moon",
        "slug": "dark-side-moon",
        "title": "The Dark Side of the Moon",
        "category": "Lunar Science",
        "tagline": "Tidal locking, the lunar far side, and the ultimate radio sanctuary",
        "overview": "Because of tidal locking, the Moon always shows the same face to Earth. Explore the rugged far side: its colossal South Pole-Aitken basin, mysterious lack of dark volcanic plains, and role as an unprecedented radio quiet haven.",
        "spokenIntro": "The so-called dark side of the Moon is not actually dark; it receives as much sunlight as the near side. But because it never faces Earth, it remained unseen by human eyes until the dawn of the space age.",
        "icon": "Moon",
        "color": "#9abaae",
        "images": [
            {
                "id": "moon-far-side-lro",
                "title": "The Lunar Far Side Mosaic",
                "agency": "NASA / GSFC / Arizona State University",
                "observatory": "Lunar Reconnaissance Orbiter (LRO)",
                "target": "Lunar Far Side Hemisphere",
                "distance": "384,400 km from Earth",
                "image_url": "/images/deepdive/moon-far-side-lro.jpg",
                "source_url": "https://images.nasa.gov/details/GSFC_20171208_Archive_e001939",
                "caption": "Full global mosaic of the Moon's far side, revealing a heavily cratered, ancient highland crust strikingly different from the near side.",
            },
            {
                "id": "moon-south-pole-shadows",
                "title": "South Pole-Aitken Basin & Shadowed Craters",
                "agency": "NASA / LRO / ASU",
                "observatory": "Lunar Reconnaissance Orbiter",
                "target": "Shackleton Crater & South Pole",
                "distance": "Lunar South Pole",
                "image_url": "/images/deepdive/moon-south-pole-shadows.jpg",
                "source_url": "https://images.nasa.gov/details/PIA14011",
                "caption": "Topographic map of the colossal South Pole-Aitken basin, spanning 2,500 kilometers across, containing craters where the sun never shines.",
            },
            {
                "id": "apollo11-near-side",
                "title": "Near Side Mare Tranquillitatis",
                "agency": "NASA",
                "observatory": "Apollo 11 Hasselblad Camera",
                "target": "Lunar Near Side Basalt Plain",
                "distance": "384,400 km",
                "image_url": "/images/deepdive/apollo11-near-side.jpg",
                "source_url": "https://images.nasa.gov/details/as11-40-5875",
                "caption": "Smooth basaltic volcanic plain of the near side, contrasting starkly with the rugged, crater-dense crust of the lunar far side.",
            },
            {
                "id": "artemis-far-side-earth",
                "title": "Radio Quiet Zone Over Far Side",
                "agency": "NASA",
                "observatory": "Artemis I Optical Navigation",
                "target": "Far Side Limb with Earth Behind",
                "distance": "400,000 km",
                "image_url": "/images/deepdive/artemis-far-side-earth.jpg",
                "source_url": "https://images.nasa.gov/details/art002e012216",
                "caption": "The lunar far side blocks all terrestrial radio interference, creating the quietest location in the inner solar system for observing the cosmic dark ages.",
            }
        ],
        "chapters": [
            {
                "id": "ch1-tidal-lock",
                "shortTitle": "Tidal Locking",
                "title": "Why the Far Side Never Faces Earth",
                "imageId": "moon-far-side-lro",
                "spokenText": "The Moon rotates on its axis at the exact same rate it orbits Earth, roughly 27.3 days. This phenomenon, known as tidal locking, means Earth-bound observers only ever see one hemisphere.",
                "dossier": [
                    "Tidal locking is caused by Earth's gravitational pull distorting the Moon into a slight oblong shape, dissipating orbital energy over billions of years.",
                    "Both hemispheres experience day and night equally, with each day and night lasting roughly two Earth weeks.",
                    "The lunar far side was first photographed by the Soviet Luna 3 probe in October 1959.",
                    "The Apollo 8 astronauts were the first humans to view the lunar far side directly with their own eyes in December 1968."
                ]
            },
            {
                "id": "ch2-dichotomy",
                "shortTitle": "Lunar Dichotomy",
                "title": "The Mystery of the Missing Maria",
                "imageId": "moon-south-pole-shadows",
                "spokenText": "The far side looks completely alien compared to the familiar near side. It has almost none of the smooth dark basaltic plains called maria, featuring instead a thick, rugged crust scarred by impact craters.",
                "dossier": [
                    "Lunar maria cover 31% of the near side but only about 1% of the far side.",
                    "The far side's crust is roughly 15 to 20 kilometers thicker than the near side crust, making it much harder for ancient volcanic magma to breach the surface.",
                    "The Lunar Dichotomy is hypothesized to have arisen from uneven cooling of the early magma ocean when Earth was still glowing hot, or a primordial collision with a second companion moon.",
                    "China's Chang'e 4 and Chang'e 6 missions achieved the first robotic landings and sample returns from the lunar far side."
                ]
            },
            {
                "id": "ch3-aitken-ice",
                "shortTitle": "Aitken Basin",
                "title": "South Pole-Aitken Basin & Water Ice",
                "imageId": "moon-south-pole-shadows",
                "spokenText": "Covering the southern far side is the South Pole-Aitken Basin, one of the largest impact structures in the entire solar system. Deep inside its permanently shadowed craters lie billions of kilograms of ancient water ice.",
                "dossier": [
                    "The South Pole-Aitken Basin is over 2,500 kilometers in diameter and reaches depths of over 8 kilometers.",
                    "Because the Moon has an axial tilt of only 1.5 degrees, crater rims at the poles cast permanent shadows where temperatures drop below 40 Kelvin (-233°C).",
                    "These cold traps preserve volatile water ice delivered by cometary impacts over billions of years.",
                    "Shackleton and Malapert craters are top landing candidate sites for NASA's Artemis III and IV missions."
                ]
            },
            {
                "id": "ch4-radio-quiet",
                "shortTitle": "Radio Sanctuary",
                "title": "The Ultimate Radio Quiet Cosmic Sanctuary",
                "imageId": "artemis-far-side-earth",
                "spokenText": "The far side is shielded by 3,500 kilometers of solid rock from Earth's radio chatter. CU Boulder astrophysicists are developing lunar far-side radio telescopes like LuSEE-Night to listen to the birth of the first stars.",
                "dossier": [
                    "Earth's ionosphere and human telecommunications drown out low-frequency radio waves below 30 MHz.",
                    "The lunar far side is the only location in the inner solar system completely shielded from terrestrial radio frequency interference (RFI).",
                    "CU Boulder Professor Jack Burns and CASA researchers are co-investigators on NASA's LuSEE-Night (Lunar Surface Electromagnetics Experiment-Night) instrument.",
                    "LuSEE-Night will operate during the frigid lunar night to tune into the 21-centimeter hydrogen line from the cosmic dark ages before the first stars ignited."
                ]
            }
        ],
        "suggestedQuestions": [
            "Why is the far side of the Moon not actually 'dark'?",
            "Why does the far side have almost no smooth dark maria?",
            "How does the far side block radio noise to help astronomers?",
            "What is CU Boulder's role in far-side lunar cosmology with LuSEE-Night?"
        ]
    }
]

def get_deep_dive_topics() -> List[Dict[str, Any]]:
    return DEEP_DIVE_TOPICS

def get_deep_dive_topic(topic_id: str) -> Optional[Dict[str, Any]]:
    for t in DEEP_DIVE_TOPICS:
        if t["id"] == topic_id or t["slug"] == topic_id:
            return t
    return None
