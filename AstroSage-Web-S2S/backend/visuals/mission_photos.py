"""Small reviewed source registry; URLs and pixels checked against ISRO on 2026-10-15.

No guessed asset IDs, invented metadata, or substitution across numbered missions.
The gallery photograph shows the integrated lander and propulsion module.
"""
from .relevance import clean, intent, image_kind

SOURCE = 'https://www.isro.gov.in/ISRO_EN/chandrayaan3_gallery.html'
DETAILS = 'https://www.isro.gov.in/Chandrayaan3_Details.html'
PHOTO = 'https://www.isro.gov.in/media_isro/image/index/Chandrayaan3/resized/ch3_9_large.jpg.webp'
DIAGRAM = 'https://www.isro.gov.in/media_isro/image/index/Chandrayaan3/Picture8.jpg.webp'

CU_REGISTRY = {}

def reviewed_mission_visual(query):
    subjects = {name for name, _ in intent(query)}
    if subjects not in ({'chandrayaan'}, {'chandrayaan 3'}): return None
    text = clean(query)
    # These ask for a different subject/view. Do not substitute the whole stack.
    if any(word in text.split() for word in ('rover','pragyan','propulsion','launch','rocket','orbit','trajectory','landing','site','surface')):
        return None
    kind = image_kind(query)
    if kind == 'graph': return None
    if kind == 'diagram':
        return {'id':'isro_ch3_lander_diagram', 'title':'Chandrayaan-3 lander — labelled diagram',
                'agency':'ISRO', 'target':'Chandrayaan-3 lander', 'image_url':DIAGRAM,
                'source_url':DETAILS,'image_fit':'contain',
                'caption':'ISRO’s labelled engineering illustration of the Chandrayaan-3 lander and its instruments.',
                'relevance':'Reviewed hardware diagram'}
    return {'id':'isro_ch3_integrated_photo', 'title':'Chandrayaan-3 spacecraft',
            'agency':'ISRO', 'target':'Lander and propulsion module', 'image_url':PHOTO,
            'source_url':SOURCE,'image_fit':'contain',
            'caption':'Photograph of Chandrayaan-3 hardware during pre-launch preparation: the lander above the propulsion module. A representative spacecraft image for the Chandrayaan programme.',
            'relevance':'Visually reviewed official spacecraft photograph'}
