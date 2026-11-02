import os
import subprocess
import json

TARGET_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../frontend/public/images/deepdive"))
os.makedirs(TARGET_DIR, exist_ok=True)

IMAGES_TO_DOWNLOAD = [
    # 1. Supermassive Black Holes
    {
        "filename": "m87-event-horizon.jpg",
        "nasa_id": "PIA23122",
        "url": "https://images-assets.nasa.gov/image/PIA23122/PIA23122~medium.jpg",
    },
    {
        "filename": "black-hole-simulation.jpg",
        "nasa_id": "PIA23645",
        "url": "https://images-assets.nasa.gov/image/PIA23645/PIA23645~medium.jpg",
    },
    {
        "filename": "centaurus-a-jet.jpg",
        "nasa_id": "PIA16695",
        "url": "https://images-assets.nasa.gov/image/PIA16695/PIA16695~medium.jpg",
    },
    # 2. Origin of the Cosmos
    {
        "filename": "webb-deep-field-smacs.jpg",
        "nasa_id": "PIA25340",
        "url": "https://images-assets.nasa.gov/image/PIA25340/PIA25340~medium.jpg",
    },
    {
        "filename": "hubble-ultra-deep-field.jpg",
        "nasa_id": "GSFC_20171208_Archive_e001435",
        "url": "https://images-assets.nasa.gov/image/GSFC_20171208_Archive_e001435/GSFC_20171208_Archive_e001435~medium.jpg",
    },
    {
        "filename": "cosmic-evolution-timeline.jpg",
        "nasa_id": "PIA12348",
        "url": "https://images-assets.nasa.gov/image/PIA12348/PIA12348~medium.jpg",
    },
    # 3. Quest to Find Other Life
    {
        "filename": "trappist-1-planets.jpg",
        "nasa_id": "PIA21422",
        "url": "https://images-assets.nasa.gov/image/PIA21422/PIA21422~medium.jpg",
    },
    {
        "filename": "europa-ocean-world.jpg",
        "nasa_id": "PIA19048",
        "url": "https://images-assets.nasa.gov/image/PIA19048/PIA19048~medium.jpg",
    },
    {
        "filename": "enceladus-geysers.jpg",
        "nasa_id": "PIA08329",
        "url": "https://images-assets.nasa.gov/image/PIA08329/PIA08329~medium.jpg",
    },
    # 5. Space Travel In The Years Ahead
    {
        "filename": "artemis-orion-moon.jpg",
        "nasa_id": "art001e000660",
        "url": "https://images-assets.nasa.gov/image/art001e000660/art001e000660~medium.jpg",
    },
    {
        "filename": "mars-future-base.jpg",
        "nasa_id": "PIA04591",
        "url": "https://images-assets.nasa.gov/image/PIA04591/PIA04591~medium.jpg",
    },
    {
        "filename": "gateway-lunar-station.jpg",
        "nasa_id": "jsc2020e016834",
        "url": "https://images-assets.nasa.gov/image/jsc2020e016834/jsc2020e016834~medium.jpg",
    },
    # 6. The Dark Side of the Moon
    {
        "filename": "moon-far-side-lro.jpg",
        "nasa_id": "GSFC_20171208_Archive_e001939",
        "url": "https://images-assets.nasa.gov/image/GSFC_20171208_Archive_e001939/GSFC_20171208_Archive_e001939~medium.jpg",
    },
    {
        "filename": "moon-south-pole-shadows.jpg",
        "nasa_id": "PIA14011",
        "url": "https://images-assets.nasa.gov/image/PIA14011/PIA14011~medium.jpg",
    },
    {
        "filename": "artemis-far-side-earth.jpg",
        "nasa_id": "art002e012216",
        "url": "https://images-assets.nasa.gov/image/art002e012216/art002e012216~large.jpg",
    },
]

for item in IMAGES_TO_DOWNLOAD:
    dest = os.path.join(TARGET_DIR, item["filename"])
    if os.path.exists(dest) and os.path.getsize(dest) > 1000:
        print(f"✓ Exists: {item['filename']}")
        continue
    print(f"Downloading {item['filename']} from {item['url']}...")
    try:
        subprocess.run(["curl", "-sL", item["url"], "-o", dest], check=True, timeout=30)
        size = os.path.getsize(dest)
        if size < 5000:
            # Fallback to small or thumb if medium wasn't found
            fallback_url = item["url"].replace("~medium.jpg", "~small.jpg").replace("~large.jpg", "~medium.jpg")
            subprocess.run(["curl", "-sL", fallback_url, "-o", dest], check=True, timeout=30)
        print(f"  ✓ Saved {item['filename']} ({os.path.getsize(dest)} bytes)")
    except Exception as e:
        print(f"  ❌ Failed {item['filename']}: {e}")
