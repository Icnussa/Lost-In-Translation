"""
Make natural-sounding recordings of the visitor for every country.

Run it once on your computer from the project folder:
    pip install edge-tts
    python make_voices.py

It reads the sentences from public/phrases.js and the countries from public/index.html,
and writes MP3 files to public/audio/<country>/ :
    s0.mp3 ... s5.mp3   the six visitor sentences
    count.mp3           counting to five
    thanks.mp3          thank you
    hello.mp3           a quick hello
Files that already exist are skipped, so you can stop it and run it again.
"""
import ast
import asyncio
import json
import os
import re
import sys
import unicodedata

try:
    import edge_tts
except ImportError:
    sys.exit("First run:  pip install edge-tts")

HERE = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(HERE, "public")
OUT = os.path.join(PUBLIC, "audio")

# Preferred voice for each country (local accent). If a voice isn't available,
# the script picks another one with the same accent, then the same language.
PREFERRED = {
    "Italy": "it-IT-ElsaNeural", "France": "fr-FR-DeniseNeural", "Germany": "de-DE-KatjaNeural",
    "Spain": "es-ES-ElviraNeural", "Mexico": "es-MX-DaliaNeural", "Argentina": "es-AR-ElenaNeural",
    "Portugal": "pt-PT-RaquelNeural", "Brazil": "pt-BR-FranciscaNeural", "Netherlands": "nl-NL-ColetteNeural",
    "Greece": "el-GR-AthinaNeural", "Russia": "ru-RU-SvetlanaNeural", "Japan": "ja-JP-NanamiNeural",
    "China": "zh-CN-XiaoxiaoNeural", "South Korea": "ko-KR-SunHiNeural", "India": "hi-IN-SwaraNeural",
    "Turkey": "tr-TR-EmelNeural", "Poland": "pl-PL-ZofiaNeural", "Sweden": "sv-SE-SofieNeural",
    "Egypt": "ar-EG-SalmaNeural", "Thailand": "th-TH-PremwadeeNeural", "Vietnam": "vi-VN-HoaiMyNeural",
    "Indonesia": "id-ID-GadisNeural", "Canada": "fr-CA-SylvieNeural", "Austria": "de-AT-IngridNeural",
    "Ukraine": "uk-UA-PolinaNeural", "Israel": "he-IL-HilaNeural", "Philippines": "fil-PH-BlessicaNeural",
    "Finland": "fi-FI-NooraNeural", "Hungary": "hu-HU-NoemiNeural", "Czech Republic": "cs-CZ-VlastaNeural",
    "Romania": "ro-RO-AlinaNeural", "Denmark": "da-DK-ChristelNeural", "Norway": "nb-NO-PernilleNeural",
    "Iceland": "is-IS-GudrunNeural", "Croatia": "hr-HR-GabrijelaNeural", "Serbia": "sr-RS-SophieNeural",
    "Bulgaria": "bg-BG-KalinaNeural", "Slovakia": "sk-SK-ViktoriaNeural", "Lithuania": "lt-LT-OnaNeural",
    "Latvia": "lv-LV-EveritaNeural", "Estonia": "et-EE-AnuNeural", "Georgia": "ka-GE-EkaNeural",
    "Armenia": "hy-AM-AnahitNeural", "Iran": "fa-IR-DilaraNeural", "Pakistan": "ur-PK-UzmaNeural",
    "Bangladesh": "bn-BD-NabanitaNeural", "Malaysia": "ms-MY-YasminNeural", "Cambodia": "km-KH-SreymomNeural",
    "Mongolia": "mn-MN-YesuiNeural", "Nepal": "ne-NP-HemkalaNeural", "Sri Lanka": "si-LK-ThiliniNeural",
    "Myanmar": "my-MM-NilarNeural", "Ethiopia": "am-ET-MekdesNeural", "Kenya": "sw-KE-ZuriNeural",
    "South Africa": "af-ZA-AdriNeural", "Saudi Arabia": "ar-SA-ZariyahNeural", "Morocco": "ar-MA-MounaNeural",
    "Lebanon": "ar-LB-LaylaNeural", "Chile": "es-CL-CatalinaNeural", "Colombia": "es-CO-SalomeNeural",
    "Peru": "es-PE-CamilaNeural", "Cuba": "es-CU-BelkysNeural", "Taiwan": "zh-TW-HsiaoChenNeural",
    "Wales": "cy-GB-NiaNeural", "Albania": "sq-AL-AnilaNeural",
    "Slovenia": "sl-SI-PetraNeural", "Kazakhstan": "kk-KZ-AigulNeural", "Uzbekistan": "uz-UZ-MadinaNeural",
    "Azerbaijan": "az-AZ-BanuNeural", "Bosnia and Herzegovina": "bs-BA-VesnaNeural", "North Macedonia": "mk-MK-MarijaNeural",
    "Malta": "mt-MT-GraceNeural", "Ireland": "ga-IE-OrlaNeural", "Laos": "lo-LA-KeomanyNeural",
    "Somalia": "so-SO-UbaxNeural", "Tanzania": "sw-TZ-RehemaNeural", "Algeria": "ar-DZ-AminaNeural",
    "Tunisia": "ar-TN-ReemNeural", "Iraq": "ar-IQ-RanaNeural", "Jordan": "ar-JO-SanaNeural",
    "Venezuela": "es-VE-PaolaNeural", "Uruguay": "es-UY-ValentinaNeural", "Switzerland": "de-CH-LeniNeural",
    "Belgium": "nl-BE-DenaNeural",
}


def slug(name):
    n = unicodedata.normalize("NFD", name)
    n = "".join(ch for ch in n if not unicodedata.combining(ch)).lower()
    return re.sub(r"[^a-z0-9]+", "-", n).strip("-")


def load_phrases():
    js = open(os.path.join(PUBLIC, "phrases.js"), encoding="utf-8").read()
    obj = re.search(r"window\.PHRASES\s*=\s*(\{.*?\n\});", js, re.S).group(1)
    return json.loads(obj)


def load_countries():
    html = open(os.path.join(PUBLIC, "index.html"), encoding="utf-8").read()
    rows = []
    for line in re.findall(r"^\['[^\n]*\],?$", html, re.M):
        row = ast.literal_eval(line.rstrip(","))
        if len(row) == 11:
            rows.append(row)  # [name, language, code, ..., greeting]
    return rows


def same_accent(voice, code, voices):
    """Other voices with the same accent, to try if one keeps failing."""
    return [v["ShortName"] for v in voices if v["Locale"].lower() == code.lower() and v["ShortName"] != voice]


def pick_voice(country, code, voices):
    names = {v["ShortName"] for v in voices}
    pref = PREFERRED.get(country)
    if pref in names and pref.lower().startswith(code.lower() + "-"):
        return pref
    same_locale = [v["ShortName"] for v in voices if v["Locale"].lower() == code.lower()]
    if same_locale:
        return same_locale[0]
    lang = code.split("-")[0].lower()
    same_lang = [v["ShortName"] for v in voices if v["Locale"].split("-")[0].lower() == lang]
    return same_lang[0] if same_lang else None


async def main():
    phrases = load_phrases()
    countries = load_countries()
    print(f"Found {len(countries)} countries. Getting the list of voices...")
    voices = await edge_tts.list_voices()
    made = skipped = 0
    missing, failed = [], []
    seen = set()
    for c in countries:
        name, code, greeting = c[0], c[2], c[10]
        # A country's first language uses the country's folder; other languages add their code, e.g. india-ta-in
        folder_name = name if name not in seen else f"{name} {code}"
        seen.add(name)
        key = code if code in phrases else code.split("-")[0]
        ph = phrases.get(key)
        voice = pick_voice(name, code, voices)
        if not voice or not ph:
            missing.append(f"{name} ({c[1]})")
            print(f"  {name} ({c[1]}): no voice available, the game will use the phone's voice")
            continue
        folder = os.path.join(OUT, slug(folder_name))
        os.makedirs(folder, exist_ok=True)
        jobs = {f"s{i}": ph[i] for i in range(6)}
        jobs.update({"count": ph[6], "thanks": ph[7], "hello": greeting})
        print(f"  {name}, {c[1]} ({voice})")
        for fname, text in jobs.items():
            path = os.path.join(folder, fname + ".mp3")
            if os.path.exists(path) and os.path.getsize(path) > 0:
                skipped += 1
                continue
            ok = False
            tries = [voice, voice] + same_accent(voice, code, voices)[:2]
            waits = [0, 20, 45, 60]
            for attempt, v in enumerate(tries):
                if waits[attempt]:
                    print(f"    the voice service needs a rest, waiting {waits[attempt]} seconds...")
                    await asyncio.sleep(waits[attempt])
                try:
                    await edge_tts.Communicate(text, v, rate="-5%").save(path)
                    made += 1
                    ok = True
                    break
                except Exception:
                    if os.path.exists(path):
                        os.remove(path)
            if not ok:
                failed.append(f"{name} {fname}")
                print(f"    skipped {fname} for now")
            await asyncio.sleep(1.5)  # go gently so the service doesn't cut us off
    print(f"\nDone. Made {made} recordings, skipped {skipped} that already existed.")
    if missing:
        print("No voice for: " + ", ".join(missing))
    if failed:
        print(f"{len(failed)} recordings were skipped because the service was busy.")
        print("Wait 10 minutes, then run  python make_voices.py  again to fill them in.")
    else:
        print("All recordings are done.")
    print(f"The recordings are in: {OUT}")
    pack_new()


def pack_new():
    """Zip just the recordings made on this computer (newer than this script) into new_recordings.zip."""
    import zipfile
    since = os.path.getmtime(os.path.abspath(__file__))
    files = []
    for root, _, names in os.walk(OUT):
        for n in names:
            path = os.path.join(root, n)
            if n.endswith(".mp3") and os.path.getmtime(path) > since:
                files.append(path)
    if not files:
        print("No new recordings to pack.")
        return
    dest = os.path.join(HERE, "new_recordings.zip")
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for path in files:
            z.write(path, os.path.relpath(path, PUBLIC))
    print(f"\nPacked {len(files)} new recordings into: {dest}")
    print("Send new_recordings.zip in the chat.")


if __name__ == "__main__":
    asyncio.run(main())
