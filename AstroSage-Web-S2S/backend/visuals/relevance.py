"""Conservative metadata verification, with no model inference or image download.

A match means NASA's title/keywords identify the requested subject, not that
pixels have been independently authenticated. Uncertain results are withheld.
"""
import html
import re
from urllib.parse import urlparse

# Only equivalences: moons, phenomena and instruments stay distinct.
GROUPS = [
 ('vera rubin', ('vera rubin', 'dr vera rubin', 'vera c rubin', 'rubin observatory')),
 ('carl sagan', ('carl sagan', 'sagan')),
 ('edwin hubble', ('edwin hubble', 'edwin powell hubble')),
 ('stephen hawking', ('stephen hawking', 'professor stephen hawking', 'hawking')),
 ('cecilia payne', ('cecilia payne', 'cecilia payne gaposchkin', 'payne gaposchkin')),
 ('jocelyn bell', ('jocelyn bell', 'jocelyn bell burnell', 'bell burnell')),
 ('subrahmanyan chandrasekhar', ('subrahmanyan chandrasekhar', 'chandrasekhar')),
 ('katherine johnson', ('katherine johnson', 'katherine g johnson')),
 ('sally ride', ('sally ride', 'dr sally ride')),
 ('nancy grace roman', ('nancy grace roman', 'nancy roman', 'nancy grace roman space telescope', 'roman space telescope')),
 ('albert einstein', ('albert einstein', 'einstein')),
 ('galileo galilei', ('galileo galilei', 'galileo')),
 ('johannes kepler', ('johannes kepler', 'kepler s laws', 'keplers laws')),
 ('isaac newton', ('isaac newton', 'sir isaac newton', 'newton', 'newton s laws', 'newtons laws')),
 ('women in space', (
     'women in space', 'woman in space', 'female astronauts', 'women astronauts',
     'woman astronaut', 'women in astronomy', 'women astronomers', 'female astronomers',
     'pioneering women in space', 'women of nasa',
 )),
 ('chandrayaan 1', ('chandrayaan 1', 'chandrayaan1')),
 ('chandrayaan 2', ('chandrayaan 2', 'chandrayaan2')),
 ('chandrayaan 3', ('chandrayaan 3', 'chandrayaan3')),
 ('chandrayaan', ('chandrayaan',)),
 ('total solar eclipse', ('total solar eclipse',)),
 ('partial solar eclipse', ('partial solar eclipse',)),
 ('solar eclipse', ('solar eclipse',)), ('lunar eclipse', ('lunar eclipse',)),
 ('solar flare', ('solar flare', 'solar flares', 'coronal mass ejection', 'cme')),
 ('great red spot', ('great red spot',)),
 ('stellar fusion', ('nuclear fusion', 'stellar fusion', 'stars shine', 'stars produce energy')),
 ('star formation', ('star formation', 'stars form', 'stars born', 'stellar nursery', 'protostar')),
 ('cosmic web', ('cosmic web', 'large scale structure', 'cosmic filaments')),
 ('gravitational lensing', ('gravitational lens', 'gravitational lensing', 'einstein ring')),
 ('gravitational waves', ('gravitational waves', 'gravitational wave', 'ligo', 'ripples in spacetime')),
 ('cosmic microwave background', ('cosmic microwave background', 'cmb', 'planck cmb')),
 ('big bang', ('big bang', 'big bang theory', 'cosmic inflation', 'early universe')),
 ('dark energy', ('dark energy', 'accelerating universe', 'cosmic acceleration', 'cosmological constant')),
 ('dark matter', ('dark matter', 'bullet cluster')),
 ('hawking radiation', ('hawking radiation',)),
 ('supermassive black hole', ('supermassive black hole', 'sagittarius a', 'sagittarius a*', 'sgr a*', 'm87 black hole', 'm87*')),
 ('black hole', ('black hole', 'black holes', 'event horizon', 'accretion disk')),
 ('wormhole', ('wormhole', 'wormholes', 'einstein rosen bridge')),
 ('quasar', ('quasar', 'quasars', 'blazar')),
 ('pulsar', ('pulsar', 'pulsars', 'magnetar', 'magnetars')),
 ('neutron star', ('neutron star', 'neutron stars')),
 ('white dwarf', ('white dwarf', 'white dwarfs')),
 ('red giant', ('red giant', 'red giants', 'red supergiant', 'red supergiants')),
 ('brown dwarf', ('brown dwarf', 'brown dwarfs')),
 ('red dwarf', ('red dwarf', 'red dwarfs')),
 ('hertzsprung russell', ('hertzsprung russell', 'hertzsprung russell diagram', 'hr diagram', 'h r diagram')),
 ('binary star', ('binary star', 'binary stars', 'binary system')),
 ('kilonova', ('kilonova', 'kilonovae')),
 ('supernova', ('supernova', 'supernovae', 'supernova remnant')),
 ('exoplanet', ('exoplanet', 'exoplanets', 'trappist', 'trappist 1', 'hot jupiter', 'protoplanetary disk')),
 ('milky way', ('milky way', 'our galaxy', 'milkyway')),
 ('andromeda', ('andromeda', 'm31', 'messier 31')),
 ('sombrero galaxy', ('sombrero galaxy', 'm104', 'messier 104')),
 ('whirlpool galaxy', ('whirlpool galaxy', 'm51', 'messier 51')),
 ('triangulum galaxy', ('triangulum galaxy', 'm33', 'messier 33')),
 ('pinwheel galaxy', ('pinwheel galaxy', 'm101', 'messier 101')),
 ('centaurus a', ('centaurus a', 'ngc 5128')),
 ('magellanic clouds', ('magellanic cloud', 'large magellanic cloud', 'small magellanic cloud')),
 ('pillars of creation', ('pillars of creation',)),
 ('crab nebula', ('crab nebula', 'messier 1', 'm1')),
 ('orion nebula', ('orion nebula', 'm42', 'messier 42')),
 ('ring nebula', ('ring nebula', 'm57', 'messier 57')),
 ('carina nebula', ('carina nebula', 'cosmic cliffs', 'ngc 3324')),
 ('eagle nebula', ('eagle nebula', 'm16', 'messier 16')),
 ('horsehead nebula', ('horsehead nebula', 'barnard 33')),
 ('helix nebula', ('helix nebula', 'ngc 7293')),
 ('tarantula nebula', ('tarantula nebula', '30 doradus', 'ngc 2070')),
 ('cats eye nebula', ('cat s eye nebula', 'cats eye nebula', 'ngc 6543')),
 ('veil nebula', ('veil nebula', 'cygnus loop', 'ngc 6960')),
 ('betelgeuse', ('betelgeuse', 'alpha orionis')),
 ('proxima centauri', ('proxima centauri', 'alpha centauri')),
 ('rigel', ('rigel', 'beta orionis')),
 ('sirius', ('sirius', 'dog star', 'alpha canis majoris')),
 ('uy scuti', ('uy scuti', 'uy sct', 'biggest star')),
 ('perseverance rover', ('perseverance', 'perseverance rover', 'mars 2020')),
 ('curiosity rover', ('curiosity rover', 'mars science laboratory', 'msl curiosity')),
 ('international space station', ('international space station', 'space station', 'iss')),
 ('space shuttle', ('space shuttle', 'space shuttles', 'shuttle orbiter')),
 ('spacecraft', ('spacecraft', 'spacecrafts', 'space probe', 'space probes', 'spaceship', 'spaceships')),
 ('voyager', ('voyager 1', 'voyager 2', 'voyager spacecraft')),
 ('cassini', ('cassini', 'cassini huygens')),
 ('new horizons', ('new horizons', 'pluto flyby')),
 ('earth', ('earth', 'planet earth', 'blue marble', 'earth from space', 'view of earth', 'pale blue dot')),
 ('spacewalk', ('spacewalk', 'spacewalks', 'extravehicular activity', 'eva', 'astronaut')),
 ('deep space', (
     'deep space', 'deep field', 'hubble deep field', 'ultra deep field', 'webb deep field',
     'outer space', 'observable universe', 'cosmos', 'universe', 'spacetime', 'space',
 )),
 ('solar system', ('solar system', 'planetary system')),
 ('bennu', ('bennu', 'asteroid bennu', '101955 bennu')),
 ('ceres', ('ceres', 'dwarf planet ceres')),
 ('vesta', ('vesta', 'asteroid vesta')),
 ('halley', ('halley', 'halley comet', 'halleys comet', 'halley s comet', '1p halley')),
 ('neowise', ('neowise', 'comet neowise', 'c 2020 f3')),
 ('asteroid', ('asteroid', 'asteroids', 'asteroid belt', 'main belt asteroid')),
 ('comet', ('comet', 'comets', 'dirty snowball', 'comet tail')),
 ('meteor', ('meteor', 'meteors', 'meteorite', 'meteorites', 'meteor shower', 'perseids', 'geminids')),
 ('kuiper belt', ('kuiper belt', 'kuiper belt object', 'oort cloud')),
 ('jupiter', ('jupiter', 'jovian')), ('mars', ('mars', 'martian', 'red planet')),
 ('moon', ('moon', 'lunar')), ('sun', ('sun', 'solar')),
 ('nebula', ('nebula', 'nebulae')),
 ('galaxy', ('galaxy', 'galaxies')),
 ('aurora', ('aurora', 'auroras', 'aurora borealis', 'northern lights', 'aurora australis', 'southern lights')),
 ('james webb telescope', ('james webb space telescope', 'webb space telescope', 'james webb', 'jwst', 'webb')),
 ('hubble telescope', ('hubble space telescope', 'hubble telescope', 'hubble', 'hst')),
 ('kepler telescope', ('kepler space telescope', 'kepler telescope', 'kepler mission', 'kepler')),
]
for subject in ('europa ganymede titan enceladus triton charon saturn venus mercury '
                'neptune uranus pluto io').split():
    if not any(name == subject for name, _ in GROUPS):
        GROUPS.insert(0, (subject, (subject,)))
INSTRUMENTS = {'james webb telescope', 'hubble telescope', 'kepler telescope'}
KNOWN_SUBJECT_NAMES = frozenset(name for name, _ in GROUPS)
PERSON_SUBJECTS = frozenset({
    'vera rubin', 'carl sagan', 'edwin hubble', 'stephen hawking',
    'cecilia payne', 'jocelyn bell', 'subrahmanyan chandrasekhar',
    'katherine johnson', 'sally ride', 'nancy grace roman',
    'albert einstein', 'galileo galilei', 'johannes kepler', 'isaac newton',
    'women in space',
})
_EXPLICIT_DEEP_SPACE_ALIASES = frozenset({
    'deep space', 'deep field', 'hubble deep field', 'ultra deep field', 'webb deep field',
})
_BROAD_DEEP_SPACE_ALIASES = frozenset({'space', 'cosmos', 'universe', 'spacetime'})
_CATALOG_ID_RE = re.compile(r'^(?:ngc|ic|messier|m)\s*\d+$')
_PERSON_QUERY_RE = re.compile(
    r'\b(who was|who is|who were|astronomer|astrophysicist|cosmologist|physicist|scientist|astronaut|cosmonaut|portrait|headshot)\b',
    re.IGNORECASE,
)
STOP = set(
    'a an the of in on at to for from and or with without about please show me image images '
    'picture pictures photo photos tell explain describe what why how when where which who whom whose '
    'do does did is are was were will would can could should may might must has have had been being '
    'you your yours your\'s we our ours they them their theirs she her hers he him his it its '
    'this that these those there here into onto upon out off over under through during while '
    'look like see want know more actually really famous important notable great pioneering '
    'called known work works worked happen happens happened mean means meant define defined definition '
    'history role discover discovered discovers invent invented difference between compare comparison '
    'create created makes make made cause causes caused form forms formed'
    .split()
)
EVENT = re.compile(r'\b(portrait|headshot|press conference|briefing|ceremony|ribbon cutting|luncheon|speaks at|speaks to|award|visits|tour)\b')
NON_PORTRAIT_EVENT = re.compile(r'\b(press conference|briefing|ceremony|ribbon cutting|luncheon|speaks at|speaks to|award|visits|tour)\b')
PORTRAIT_TERMS = re.compile(r'\b(portrait|headshot)\b')
REJECT_TERRESTRIAL = re.compile(
    r'\b('
    r'pennsylvania|\bpa\b|celebration|festival|parade|costume|carnival|fair|'
    r'town|borough|city|downtown|street|hotel|school|classroom|students|kids|children|'
    r'press conference|briefing|ceremony|ribbon cutting|luncheon|'
    r'speaks at|speaks to|speaks with|award|visits|tour|audience|stage|podium|panel|keynote|'
    r'administrator|headquarters|\bhq\b|building|facility|lobby|conference room|auditorium|hallway|'
    r'gathering|dinner|banquet|gala|reception|interns?|staff|employees|personnel|group photo|team photo|'
    r'cake|cookie|t shirt|stamp|stamps|postage|coin|coins|quarter|quarterscoin|penny|numismatic|numismatics|banknote|currency|'
    r'plaque|trophy|commemorative|medal|medals|patch|emblem|badge|merchandise|book cover|'
    r'prize|demonstration event|demonstration|contest|competition|exhibition|expo|symposium|forum|meeting|workshop|convention|'
    r'antenna|dish|ground station|deep space network|'
    r'vial|test tube|sample tube|cleanroom|glovebox|microscope slide|petri dish|'
    r'sample delivered to earth|curation facility|'
    r'neutral buoyancy|swimming pool|training pool|underwater training|simulator|training session|training facility|'
    r'scale model|mockup|lego|toy|'
    r'mercury redstone|project mercury|mercury atlas|mercury capsule'
    r')\b',
    re.IGNORECASE
)

def clean(text):
    return re.sub(r'[^a-z0-9]+', ' ', html.unescape(str(text)).lower()).strip()

def contains(text, phrase):
    return bool(re.search(r'\b' + re.escape(clean(phrase)) + r'\b', clean(text)))

_MISSIONS = frozenset({
    'chandrayaan', 'chandrayaan 1', 'chandrayaan 2', 'chandrayaan 3',
    'voyager', 'cassini', 'new horizons', 'perseverance rover',
    'curiosity rover', 'international space station', 'space shuttle',
})

def is_person_query(subjects, query_text=''):
    if any(name in PERSON_SUBJECTS for name, _ in (subjects or [])):
        return True
    if query_text and _PERSON_QUERY_RE.search(clean(query_text)):
        return True
    return False

def intent(query):
    text = clean(query)
    matches = [(name, aliases) for name, aliases in GROUPS if any(contains(text, a) for a in aliases)]
    # Specific phrases win over contained terms (solar eclipse over sun).
    matches = [(n, a) for n, a in matches if not any(
        n != other and any(contains(alias, short) and clean(alias) != clean(short)
                           for alias in others for short in a if contains(text, alias))
        for other, others in matches)]
    # Named individuals take precedence over general group labels (e.g. Sally Ride over women in space).
    if len(matches) > 1 and any(n in PERSON_SUBJECTS and n != 'women in space' for n, _ in matches):
        matches = [(n, a) for n, a in matches if n != 'women in space']
    # Specific named missions take precedence over generic "spacecraft".
    if len(matches) > 1 and any(n in _MISSIONS for n, _ in matches):
        matches = [(n, a) for n, a in matches if n != 'spacecraft']
    # Suppress generic backdrop "deep space" ("space", "universe", "cosmos") when a specific topic matched.
    if len(matches) > 1 and any(n == 'deep space' for n, _ in matches):
        deep_aliases = next(a for n, a in matches if n == 'deep space')
        has_explicit_deep = any(contains(text, a) for a in _EXPLICIT_DEEP_SPACE_ALIASES)
        has_non_instrument = any(n != 'deep space' and n not in INSTRUMENTS for n, _ in matches)
        has_only_broad_deep = not has_explicit_deep and not any(
            contains(text, a) for a in deep_aliases if a not in _BROAD_DEEP_SPACE_ALIASES
        )
        if not has_explicit_deep and (has_non_instrument or has_only_broad_deep):
            matches = [(n, a) for n, a in matches if n != 'deep space']
    # Preserve explicit telescope and catalogue constraints as well as subjects.
    for identifier in re.findall(r'\b(?:ngc|ic|messier|m)\s*\d+\b', text):
        compact = identifier.replace(' ', '')
        spaced = re.sub(r'(\D+)(\d+)', r'\1 \2', compact)
        if not any(contains(alias, identifier) for _, aliases in matches for alias in aliases):
            matches.append((spaced, (compact, spaced)))
    if matches:
        return matches
    words = [w for w in text.split() if w not in STOP]
    phrase = ' '.join(words)[:100]
    return [(phrase, (phrase,))] if phrase else []

def data_for(item):
    rows = item.get('data') or []
    return rows[0] if rows and isinstance(rows[0], dict) else {}

def preview_url(item):
    for link in item.get('links') or []:
        url = link.get('href', '')
        parsed = urlparse(url)
        if (parsed.scheme == 'https' and parsed.hostname == 'images-assets.nasa.gov'
                and link.get('rel') == 'preview' and link.get('render', 'image') == 'image'):
            return url
    return None

GRAPH = re.compile(r'\b(graph|chart|plot|spectrum|spectra|spectral comparison|reflectance)\b')
DIAGRAM = re.compile(r"\b(diagram|schematic|infographic|illustration|artist s|artist concept|rendering|sketch|simulation)\b")
HARDWARE = re.compile(r'\b(spacecraft|lander|rover|orbiter|telescope|hardware|instrument|module|satellite)\b')
# Visually inspected source assets, including sparse/misleading metadata.
REVIEWED_KINDS = {'PIA12227': 'graph'}

def image_kind(query):
    text = clean(query)
    text = re.sub(r'\b(?:no|not|without) (?:a |any )?(?:diagrams?|graphs?|charts?)\b', '', text)
    if re.search(r'\b(graphs?|charts?|plots?|spectra|spectrum)\b', text): return 'graph'
    if re.search(r'\b(diagrams?|schematics?|illustrations?|sketches)\b', text): return 'diagram'
    return 'photo'

def candidate_kind(item):
    data = data_for(item)
    if data.get('nasa_id') in REVIEWED_KINDS: return REVIEWED_KINDS[data['nasa_id']]
    text = clean(data.get('title', '') + ' ' + ' '.join(data.get('keywords') or []) + ' ' + data.get('description', '')[:300])
    if GRAPH.search(text): return 'graph'
    if DIAGRAM.search(text): return 'diagram'
    return 'unknown'

def _has_word(haystack, word):
    return bool(re.search(r'\b' + re.escape(word) + r'\b', haystack))

def _token_in_meta(token, clean_title, clean_keywords, allow_plural=False):
    variants = [token]
    if allow_plural and len(token) >= 4:
        if token.endswith('s') and not token.endswith('ss'):
            variants.append(token[:-1])
        else:
            variants.append(token + 's')
    in_title = any(_has_word(clean_title, v) for v in variants)
    in_kw = any(_has_word(ck, v) for ck in clean_keywords for v in variants)
    return in_title, in_kw

def score(item, subjects, kind='photo'):
    data = data_for(item)
    title = data.get('title', '')
    description = data.get('description', '')
    keywords = data.get('keywords') or []

    if data.get('media_type') != 'image' or not preview_url(item):
        return 0

    clean_title = clean(title)
    clean_keywords = [clean(k) for k in keywords]
    # Terrestrial rejection: towns, festivals, parades, press conferences, award ceremonies, schools, etc.
    meta_blob = clean_title + ' ' + ' '.join(clean_keywords) + ' ' + clean(description[:400])
    allow_portrait = is_person_query(subjects)
    if NON_PORTRAIT_EVENT.search(clean_title):
        return 0
    if not allow_portrait and PORTRAIT_TERMS.search(clean_title):
        return 0
    if REJECT_TERRESTRIAL.search(meta_blob):
        return 0

    classification = candidate_kind(item)
    if kind == 'photo' and classification in {'graph', 'diagram'}: return 0
    if kind in {'graph', 'diagram'} and classification != kind: return 0
    # A mission's scientific measurements are not a view of its hardware.
    if kind == 'photo' and any(name.startswith('chandrayaan') for name, _ in subjects):
        if not HARDWARE.search(clean_title): return 0

    is_single_free_text = (
        len(subjects) == 1
        and subjects[0][0] not in KNOWN_SUBJECT_NAMES
        and not _CATALOG_ID_RE.match(subjects[0][0])
    )

    total = 0
    for name, aliases in subjects:
        # Caption-only mentions are too weak: many unrelated images mention stars.
        title_match = any(contains(clean_title, a) for a in aliases)
        if is_single_free_text:
            keyword_match = any(
                (ck == clean(a) or contains(ck, a))
                for ck in clean_keywords for a in aliases
            )
        else:
            keyword_match = any(
                (ck == clean(a) or contains(ck, a) or (len(ck) >= 4 and contains(a, ck)))
                for ck in clean_keywords for a in aliases
            )

        # Token match for multi-word queries where words appear in different order (e.g. "asteroid bennu" vs "bennu asteroid")
        name_tokens = [w for w in clean(name).split() if w not in STOP and len(w) >= 3]
        token_match = bool(name_tokens and len(name_tokens) > 1) and all(
            _has_word(clean_title, t) or any(_has_word(ck, t) for ck in clean_keywords)
            for t in name_tokens
        )

        majority_bonus = 0
        if not (title_match or keyword_match or token_match):
            if is_single_free_text and len(name_tokens) >= 2:
                title_hits = 0
                kw_hits = 0
                meta_hits = 0
                for t in name_tokens:
                    in_t, in_k = _token_in_meta(t, clean_title, clean_keywords, allow_plural=True)
                    title_hits += int(in_t)
                    kw_hits += int(in_k)
                    meta_hits += int(in_t or in_k)
                required = 2 if len(name_tokens) == 2 else max(2, (len(name_tokens) + 1) // 2)
                if meta_hits >= required and (title_hits >= 1 or kw_hits >= required):
                    majority_bonus = 6 * title_hits + 3 * meta_hits
                else:
                    return 0
            else:
                return 0

        total += majority_bonus if majority_bonus else (10 * (title_match or token_match) + 4 * keyword_match)
        if clean_title in {clean(a) for a in aliases}:
            total += 8
        # Celestial reinforcement: reward authentic space observation context
        if any(term in clean_title for term in ('planet', 'space', 'telescope', 'hubble', 'webb', 'orbit', 'galaxy', 'nebula', 'deep field', 'celestial', 'asteroid', 'comet')):
            total += 4
    return total
