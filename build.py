#!/usr/bin/env python3
"""
Static site generator for a math/physics notes site — bilingual (EN/FR),
with notes, projects, and the CV all as plain PDFs.

Usage:
    python3 build.py

WHAT'S TRANSLATED vs NOT:
  - Site chrome (tab names, headings, buttons, empty states): fully
    bilingual — edit the STRINGS dict below.
  - About: separate source files per language — edit both
    content/about.en.md and content/about.fr.md.
  - Notes, Projects, and the CV are all PDFs and are NOT translated —
    they show up identically regardless of language. Only the page
    chrome around them switches.

NOTES & PROJECTS ARE JUST PDFs. To add one:
  1. Drop a .pdf into content/notes/math/, content/notes/physics/,
     content/projects/math/, or content/projects/physics/.
  2. (Optional) Name it like "2026-08-01_Quantum-Tunneling.pdf" — the
     leading date and the dashes-to-spaces title are read automatically.
  3. Run: python3 build.py

CV: replace content/cv.pdf with your own file and rebuild.

PHOTOS WITH CAPTIONS: put an image in content/images/, then reference
it from content/about.en.md (or any markdown file) with:

    <figure class="photo">
      <img src="images/yourphoto.jpg" alt="Description">
      <figcaption>Your caption here.</figcaption>
    </figure>

Add class="photo float-right" instead of class="photo" to float it
beside a paragraph on wide screens.

MUSIC TAB:
  - Favorite recordings: edit content/music/recordings.yaml (title,
    performer, cover image path, link to Spotify/YouTube/etc.). Cover
    images go in content/music/covers/.
  - Concerts attended: edit content/music/concerts.csv (columns:
    date, program, venue). Easiest to bulk-edit in a spreadsheet —
    just keep the same column headers and export back to CSV. Dates
    should be YYYY-MM-DD so they sort and group by year correctly.
"""

import os
import re
import shutil
import urllib.parse
from datetime import datetime

import frontmatter
import markdown as md
from jinja2 import Environment, FileSystemLoader

ROOT = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(ROOT, "content")
TEMPLATES = os.path.join(ROOT, "templates")
STATIC = os.path.join(ROOT, "static")
OUT = os.path.join(ROOT, "docs")

# Custom domain for GitHub Pages. The build wipes docs/ each time, so the
# CNAME file GitHub needs is rewritten here. Set to "" to go back to github.io.
CUSTOM_DOMAIN = "kraziz.com"

LANGS = ["en", "fr", "de"]  # "ar" temporarily disabled — content/about.ar.md, cv.ar.md, etc. still on disk, add "ar" back here to re-enable
OUT_ROOT = {"en": OUT, "fr": os.path.join(OUT, "fr"), "de": os.path.join(OUT, "de"), "ar": os.path.join(OUT, "ar")}
TEXT_DIR = {"en": "ltr", "fr": "ltr", "de": "ltr", "ar": "rtl"}

SITE = {
    "name": "Karim Ramy Aziz",
    "description": "Course notes, research, and projects in mathematics and physics.",
}

SUBJECTS = [
    {"slug": "math", "prefix": "M"},
    {"slug": "physics", "prefix": "P"},
]

STRINGS = {
    "en": {
        "lang_label": "EN", "other_lang_label": "FR",
        "site_tagline": "Boston University",
        "research_tab": "Research", "research_desc": "Posters and talks from my research in mathematics and physics.", "kinds": {"poster": "Poster", "talk": "Talk"}, "home": "Home", "cv": "CV", "math_tab": "Mathematics", "physics_tab": "Physics", "music_tab": "Music",
        "subject_label": {"math": "Mathematics", "physics": "Physics"},
        "subject_desc": {
            "math": "Course notes and projects from my math coursework and independent study.",
            "physics": "Course notes and projects from my physics coursework and independent study.",
        },
        "notes_heading": "Notes",
        "projects_heading": "Projects",
        "cv_eyebrow": "Curriculum Vitae",
        "cv_title": "CV",
        "cv_open": "Download as PDF",
        "no_notes": "Coming soon.",
        "no_projects": "Coming soon.",
        "music_eyebrow": "Music",
        "music_title": "Music",
        "music_desc": "What I'm currently listening to, my improvisations, and the concerts I've given and attended this season.",
        "recordings_heading": "Currently Listening",
        "improvisations_heading": "Improvisations",
        "concerts_given_heading": "Concerts Given This 2026/2027 Season",
        "no_improvisations": "Coming soon.",
        "no_concerts_given": "Coming soon.",
        "concerts_heading": "Concerts Attended This 2026/2027 Season",
        "no_recordings": "Coming soon.",
        "no_concerts": "Coming soon.",
        "footer_built": "built with a hand-rolled site generator",
        "footer_school": "Boston University",
    },
    "fr": {
        "lang_label": "FR", "other_lang_label": "EN",
        "site_tagline": "Université de Boston",
        "research_tab": "Recherche", "research_desc": "Affiches et exposés issus de mes recherches en mathématiques et en physique.", "kinds": {"poster": "Poster", "talk": "Exposé"}, "home": "Accueil", "cv": "CV", "math_tab": "Mathématiques", "physics_tab": "Physique", "music_tab": "Musique",
        "subject_label": {"math": "Mathématiques", "physics": "Physique"},
        "subject_desc": {
            "math": "Notes de cours et projets issus de mes études de mathématiques.",
            "physics": "Notes de cours et projets issus de mes études de physique.",
        },
        "notes_heading": "Notes",
        "projects_heading": "Projets",
        "cv_eyebrow": "Curriculum Vitae",
        "cv_title": "CV",
        "cv_open": "Télécharger en PDF",
        "no_notes": "Bientôt disponible.",
        "no_projects": "Bientôt disponible.",
        "music_eyebrow": "Musique",
        "music_title": "Musique",
        "music_desc": "Ce que j'écoute en ce moment, mes improvisations, et les concerts que j'ai donnés et auxquels j'ai assisté cette saison.",
        "recordings_heading": "Écoute actuelle",
        "improvisations_heading": "Improvisations",
        "concerts_given_heading": "Concerts donnés cette saison 2026/2027",
        "no_improvisations": "Bientôt disponible.",
        "no_concerts_given": "Bientôt disponible.",
        "concerts_heading": "Concerts de la saison 2026/2027",
        "no_recordings": "Bientôt disponible.",
        "no_concerts": "Bientôt disponible.",
        "footer_built": "généré avec un petit générateur de site",
        "footer_school": "Université de Boston",
    },
    "de": {
        "lang_label": "DE",
        "site_tagline": "Boston University",
        "research_tab": "Forschung", "research_desc": "Poster und Vorträge aus meiner Forschung in Mathematik und Physik.", "kinds": {"poster": "Poster", "talk": "Vortrag"}, "home": "Startseite", "cv": "CV", "math_tab": "Mathematik", "physics_tab": "Physik", "music_tab": "Musik",
        "subject_label": {"math": "Mathematik", "physics": "Physik"},
        "subject_desc": {
            "math": "Vorlesungsnotizen und Projekte aus meinem Mathematikstudium und eigenständigen Studien.",
            "physics": "Vorlesungsnotizen und Projekte aus meinem Physikstudium und eigenständigen Studien.",
        },
        "notes_heading": "Notizen",
        "projects_heading": "Projekte",
        "cv_eyebrow": "Lebenslauf",
        "cv_title": "CV",
        "cv_open": "Als PDF herunterladen",
        "no_notes": "Demnächst verfügbar.",
        "no_projects": "Demnächst verfügbar.",
        "music_eyebrow": "Musik",
        "music_title": "Musik",
        "music_desc": "Was ich gerade höre, meine Improvisationen und die Konzerte, die ich in dieser Saison gegeben und besucht habe.",
        "recordings_heading": "Aktuell gehört",
        "improvisations_heading": "Improvisationen",
        "concerts_given_heading": "Gegebene Konzerte der Saison 2026/2027",
        "no_improvisations": "Demnächst verfügbar.",
        "no_concerts_given": "Demnächst verfügbar.",
        "concerts_heading": "Besuchte Konzerte der Saison 2026/2027",
        "no_recordings": "Demnächst verfügbar.",
        "no_concerts": "Demnächst verfügbar.",
        "footer_built": "erstellt mit einem selbstgeschriebenen Site-Generator",
        "footer_school": "Boston University",
    },
    "ar": {
        "lang_label": "AR",
        "site_tagline": "جامعة بوسطن",
        "research_tab": "البحث", "research_desc": "ملصقات ومحاضرات من أبحاثي في الرياضيات والفيزياء.", "kinds": {"poster": "ملصق", "talk": "محاضرة"}, "home": "الرئيسية", "cv": "السيرة الذاتية", "math_tab": "الرياضيات", "physics_tab": "الفيزياء", "music_tab": "الموسيقى",
        "subject_label": {"math": "الرياضيات", "physics": "الفيزياء"},
        "subject_desc": {
            "math": "ملاحظات دراسية ومشاريع من مقرراتي في الرياضيات ودراستي المستقلة.",
            "physics": "ملاحظات دراسية ومشاريع من مقرراتي في الفيزياء ودراستي المستقلة.",
        },
        "notes_heading": "الملاحظات",
        "projects_heading": "المشاريع",
        "cv_eyebrow": "السيرة الذاتية",
        "cv_title": "السيرة الذاتية",
        "cv_open": "تحميل بصيغة PDF",
        "no_notes": "قريبًا.",
        "no_projects": "قريبًا.",
        "music_eyebrow": "الموسيقى",
        "music_title": "الموسيقى",
        "music_desc": "ما أستمع إليه حاليًا، وقائمة مستمرة بالحفلات الموسيقية التي حضرتها.",
        "recordings_heading": "أستمع إليه الآن",
        "improvisations_heading": "ارتجالات",
        "concerts_given_heading": "الحفلات التي قدّمتها هذا الموسم 2026/2027",
        "no_improvisations": "قريبًا.",
        "no_concerts_given": "قريبًا.",
        "concerts_heading": "الحفلات الموسيقية التي حضرتها هذا الموسم 2026/2027",
        "no_recordings": "قريبًا.",
        "no_concerts": "قريبًا.",
        "footer_built": "بُني باستخدام مولّد موقع مُصمَّم يدويًا",
        "footer_school": "جامعة بوسطن",
    },
}

MD_EXTENSIONS = ["extra", "sane_lists", "toc", "codehilite", "smarty"]
env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=False)
DATE_PREFIX_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})[_\-\s]*(.*)$")


def render_md(text):
    return md.markdown(text, extensions=MD_EXTENSIONS)


def title_from_slug(slug):
    words = re.split(r"[_\-]+", slug)
    return " ".join(w if w.isupper() else w.capitalize() for w in words if w)


def read_pdfs(folder):
    """Scan a folder of PDFs, parsing an optional leading YYYY-MM-DD date
    from the filename. Used for both notes and projects."""
    items = []
    if not os.path.isdir(folder):
        return items
    for fname in sorted(os.listdir(folder)):
        if not fname.lower().endswith(".pdf"):
            continue
        stem = os.path.splitext(fname)[0]
        m = DATE_PREFIX_RE.match(stem)
        if m:
            date_str, rest = m.groups()
            try:
                date_obj = datetime.strptime(date_str, "%Y-%m-%d")
            except ValueError:
                date_obj = None
            title_slug = rest or stem
        else:
            date_obj = None
            title_slug = stem
        items.append({
            "fname": fname, "slug": title_slug, "title": title_from_slug(title_slug),
            "date_obj": date_obj,
            "date": date_obj.strftime("%b %-d, %Y") if date_obj else "",
        })
    items.sort(key=lambda n: (n["date_obj"] is None, n["date_obj"] or datetime.min, n["title"]), reverse=True)
    return items


AUDIO_EXTS = (".mp3", ".m4a", ".wav", ".aac", ".ogg", ".flac")


def read_audio(folder):
    """Scan a folder of audio files (improvisations). Name them
    "DATE_PLACE_TITLE.m4a", e.g. "2026-12-06_Boston_B-flat minor.m4a".
    The place is optional ("2026-12-06_B-flat minor.m4a" works too).
    The title is shown exactly as typed."""
    items = []
    if not os.path.isdir(folder):
        return items
    for fname in sorted(os.listdir(folder)):
        if not fname.lower().endswith(AUDIO_EXTS):
            continue
        stem = os.path.splitext(fname)[0]
        date_obj, place, title = None, "", stem
        m = re.match(r"^(\d{4}-\d{2}-\d{2})_(.*)$", stem)
        if m:
            try:
                date_obj = datetime.strptime(m.group(1), "%Y-%m-%d")
                parts = m.group(2).split("_", 1)
                if len(parts) == 2:
                    place, title = parts[0].strip(), parts[1].strip()
                else:
                    title = parts[0].strip()
            except ValueError:
                pass
        items.append({
            "fname": fname, "title": title, "place": place, "date_obj": date_obj,
            "ext": os.path.splitext(fname)[1].lower(),
        })
    items.sort(key=lambda n: (n["date_obj"] is None, n["date_obj"] or datetime.min, n["title"]), reverse=True)
    return items


KEY_RE = re.compile(r"\bin ([A-G])(-flat|-sharp)? (major|minor)\b")
FR_NOTES = {"C": "ut", "D": "ré", "E": "mi", "F": "fa", "G": "sol", "A": "la", "B": "si"}
DE_FLATS = {"B": "B", "E": "Es", "A": "As"}


def translate_key(title, lang):
    """Translate a key in an English title, e.g. "Intermezzo in B-flat minor"
    becomes "Intermezzo en si bémol mineur" (FR) and "Intermezzo b-Moll" (DE)."""
    def fr(m):
        note, acc, mode = m.groups()
        acc_fr = {"-flat": " bémol", "-sharp": " dièse"}.get(acc, "")
        return f"en {FR_NOTES[note]}{acc_fr} {'majeur' if mode == 'major' else 'mineur'}"

    def de(m):
        note, acc, mode = m.groups()
        if acc == "-flat":
            name = DE_FLATS.get(note, note + "es")
        elif acc == "-sharp":
            name = note + "is"
        else:
            name = "H" if note == "B" else note
        if mode == "minor":
            return f"{name.lower()}-Moll"
        return f"{name}-Dur"

    if lang == "fr":
        return KEY_RE.sub(fr, title)
    if lang == "de":
        return KEY_RE.sub(de, title)
    return title


AUDIO_MIME = {".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".wav": "audio/wav", ".aac": "audio/aac", ".ogg": "audio/ogg", ".flac": "audio/flac"}


def read_research(folder):
    """Research PDFs named DATE_KIND_PLACE_TITLE.pdf, e.g.
    "2026-03-16_Talk_APS March Meeting, Denver_Non-Adiabatic Corrections to the Born-Oppenheimer Approximation in Classical Systems.pdf".
    KIND is Poster or Talk (anything else is shown as typed). The title is kept exactly as typed."""
    items = []
    if not os.path.isdir(folder):
        return items
    for fname in sorted(os.listdir(folder)):
        if not fname.lower().endswith(".pdf"):
            continue
        parts = os.path.splitext(fname)[0].split("_", 3)
        date_obj = None
        try:
            date_obj = datetime.strptime(parts[0], "%Y-%m-%d")
        except (ValueError, IndexError):
            pass
        if date_obj and len(parts) == 4:
            kind, place, title = parts[1].strip(), parts[2].strip(), parts[3].strip()
        else:
            kind, place, title = "", "", os.path.splitext(fname)[0]
        items.append({"fname": fname, "date_obj": date_obj, "kind": kind, "place": place, "title": title})
    items.sort(key=lambda n: (n["date_obj"] is None, n["date_obj"] or datetime.min, n["title"]), reverse=True)
    return items


def read_recordings(yaml_path, out_covers_dir, content_music_dir):
    """Load favorite recordings from YAML. If a recording's link points to a
    Spotify album, expose a Spotify embed URL (official iframe widget --
    loads cover art and a preview player live from Spotify's own servers,
    nothing downloaded or copied). Otherwise fall back to a local cover
    image if one is given."""
    import re as re_module
    import yaml
    if not os.path.exists(yaml_path):
        return []
    with open(yaml_path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or []
    items = []
    spotify_re = re_module.compile(r"open\.spotify\.com/album/([A-Za-z0-9]+)")
    for entry in data:
        link = entry.get("link", "")
        spotify_embed_url = None
        m = spotify_re.search(link)
        if m:
            spotify_embed_url = f"https://open.spotify.com/embed/album/{m.group(1)}?utm_source=generator"

        cover_rel = entry.get("cover", "")
        cover_abs = None
        if cover_rel:
            src = os.path.join(content_music_dir, cover_rel)
            if os.path.exists(src):
                dst = os.path.join(out_covers_dir, os.path.basename(cover_rel))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                cover_abs = dst

        items.append({
            "title": entry.get("title", ""),
            "performer": entry.get("performer", ""),
            "link": link,
            "cover_abs": cover_abs,
            "spotify_embed_url": spotify_embed_url,
        })
    return items


def read_concerts(csv_path):
    """Load concert list from CSV, sorted most-recent first."""
    import csv as csv_module
    if not os.path.exists(csv_path):
        return []
    rows = []
    with open(csv_path, encoding="utf-8") as f:
        reader = csv_module.DictReader(f)
        for row in reader:
            date_raw = (row.get("date") or "").strip()
            try:
                date_obj = datetime.strptime(date_raw, "%Y-%m-%d")
            except ValueError:
                date_obj = None
            rows.append({
                "date_obj": date_obj,
                "date": date_obj.strftime("%-d %b") if date_obj else date_raw,
                "year": date_obj.strftime("%Y") if date_obj else "",
                "title": (row.get("title") or "").strip(),
                "conductor": (row.get("conductor") or "").strip(),
                "orchestra": (row.get("orchestra") or "").strip(),
                "program": (row.get("program") or "").strip(),
                "venue": (row.get("venue") or "").strip(),
                "link": (row.get("link") or "").strip(),
            })
    rows.sort(key=lambda r: (r["date_obj"] is None, r["date_obj"] or datetime.min), reverse=True)
    return rows


def write(path, html):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)


def href(out_path, target_abs_path):
    return os.path.relpath(target_abs_path, start=os.path.dirname(out_path))


def page_href(out_path, target_abs_path):
    """Link to another page without the .html ending, so the address bar
    shows kraziz.com/cv instead of kraziz.com/cv.html, and plain
    kraziz.com/ instead of kraziz.com/index.html. GitHub Pages serves
    cv.html when someone visits /cv, so no extra files are needed."""
    rel = href(out_path, target_abs_path)
    if os.path.basename(rel) == "index.html":
        folder = os.path.dirname(rel)
        return folder + "/" if folder else "./"
    if rel.endswith(".html"):
        return rel[:-5]
    return rel


CSS_VERSION = ""


def build():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    if CUSTOM_DOMAIN:
        with open(os.path.join(OUT, "CNAME"), "w") as f:
            f.write(CUSTOM_DOMAIN + "\n")
    shutil.copytree(STATIC, os.path.join(OUT, "static"))
    if os.path.isdir(os.path.join(CONTENT, "images")):
        # Copied into every language root so a plain "images/x.jpg" path
        # in about.<lang>.md resolves correctly from any of them.
        shutil.copytree(os.path.join(CONTENT, "images"), os.path.join(OUT, "images"))
        for lang_code in LANGS:
            if lang_code == "en":
                continue
            os.makedirs(OUT_ROOT[lang_code], exist_ok=True)
            shutil.copytree(os.path.join(CONTENT, "images"), os.path.join(OUT_ROOT[lang_code], "images"))

    year = datetime.now().year

    # A fingerprint of style.css, added to its link as ?v=... so browsers
    # fetch the new stylesheet as soon as it changes instead of using an old saved copy.
    import hashlib
    global CSS_VERSION
    with open(os.path.join(STATIC, "css", "style.css"), "rb") as f:
        CSS_VERSION = hashlib.md5(f.read()).hexdigest()[:8]

    # ---- notes & projects: PDFs, language-independent, copied once ----
    notes_by_subject = {}
    projects_by_subject = {}
    for subj in SUBJECTS:
        slug, prefix = subj["slug"], subj["prefix"]

        notes = read_pdfs(os.path.join(CONTENT, "notes", slug))
        for i, n in enumerate(notes, start=1):
            n["num"] = f"§{prefix}{len(notes) - i + 1}"
            n["abs_path"] = os.path.join(OUT, "notes", slug, n["fname"])
            src = os.path.join(CONTENT, "notes", slug, n["fname"])
            os.makedirs(os.path.dirname(n["abs_path"]), exist_ok=True)
            shutil.copy2(src, n["abs_path"])
        notes_by_subject[slug] = notes

        projects = read_pdfs(os.path.join(CONTENT, "projects", slug))
        for i, p in enumerate(projects, start=1):
            p["num"] = f"§{prefix}R{len(projects) - i + 1}"
            p["abs_path"] = os.path.join(OUT, "projects", slug, p["fname"])
            src = os.path.join(CONTENT, "projects", slug, p["fname"])
            os.makedirs(os.path.dirname(p["abs_path"]), exist_ok=True)
            shutil.copy2(src, p["abs_path"])
        projects_by_subject[slug] = projects

    research = read_research(os.path.join(CONTENT, "research"))
    for r in research:
        r["abs_path"] = os.path.join(OUT, "research", r["fname"])
        os.makedirs(os.path.dirname(r["abs_path"]), exist_ok=True)
        shutil.copy2(os.path.join(CONTENT, "research", r["fname"]), r["abs_path"])

    # ---- CV PDFs: content/cv.pdf (English), content/cv.fr.pdf, content/cv.de.pdf ----
    # Each language's CV page links to its own PDF; a language without one
    # falls back to the English cv.pdf.
    cv_pdf_by_lang = {}
    for lang_code in LANGS:
        src = os.path.join(CONTENT, f"cv.{lang_code}.pdf")
        if lang_code == "en" or not os.path.exists(src):
            src = os.path.join(CONTENT, "cv.pdf")
            dst = os.path.join(OUT, "cv.pdf")
        else:
            dst = os.path.join(OUT, f"cv.{lang_code}.pdf")
        if os.path.exists(src):
            shutil.copy2(src, dst)
            cv_pdf_by_lang[lang_code] = dst

    # ---- Music: favorite recordings (YAML + cover images); concerts loaded per-language below ----
    music_content_dir = os.path.join(CONTENT, "music")
    recordings = read_recordings(
        os.path.join(music_content_dir, "recordings.yaml"),
        os.path.join(OUT, "music", "covers"),
        music_content_dir,
    )

    improvisations = read_audio(os.path.join(music_content_dir, "improvisations"))
    for a in improvisations:
        a["abs_path"] = os.path.join(OUT, "music", "improvisations", a["fname"])
        os.makedirs(os.path.dirname(a["abs_path"]), exist_ok=True)
        shutil.copy2(os.path.join(music_content_dir, "improvisations", a["fname"]), a["abs_path"])

    def base_ctx(out_path, lang, active, rel_page, page_title="", page_description=""):
        S = STRINGS[lang]
        out_root = OUT_ROOT[lang]
        lang_links = [{
            "code": code,
            "label": STRINGS[code]["lang_label"],
            "href": page_href(out_path, os.path.join(OUT_ROOT[code], rel_page)),
            "active": code == lang,
        } for code in LANGS]
        return {
            "site": SITE, "year": year, "S": S, "lang": lang, "active": active,
            "text_dir": TEXT_DIR[lang],
            "page_title": page_title, "page_description": page_description or SITE["description"],
            "css_href": href(out_path, os.path.join(OUT, "static", "css", "style.css")) + "?v=" + CSS_VERSION,
            "home_href": page_href(out_path, os.path.join(out_root, "index.html")),
            "cv_href": page_href(out_path, os.path.join(out_root, "cv.html")),
            "research_href": page_href(out_path, os.path.join(out_root, "research.html")),
            "music_href": page_href(out_path, os.path.join(out_root, "music.html")),
            "lang_links": lang_links,
        }

    for lang in LANGS:
        S = STRINGS[lang]
        out_root = OUT_ROOT[lang]

        # ---- Research tab (replaces the old Mathematics and Physics tabs) ----
        rel_page = "research.html"
        out_path = os.path.join(out_root, rel_page)
        research_rows = [{
            "date": r["date_obj"].strftime("%b %Y") if r["date_obj"] else "",
            "title": r["title"],
            "kind": S["kinds"].get(r["kind"].lower(), r["kind"]),
            "place": r["place"],
            "href": urllib.parse.quote(href(out_path, r["abs_path"])),
        } for r in research]
        # PDFs still in content/projects/<subject>/ and content/notes/<subject>/ are listed here too.
        legacy_projects = [{"title": p["title"], "date": p["date"], "href": href(out_path, p["abs_path"])}
                           for subj in SUBJECTS for p in projects_by_subject[subj["slug"]]]
        notes = [{"title": n["title"], "date": n["date"], "href": href(out_path, n["abs_path"])}
                 for subj in SUBJECTS for n in notes_by_subject[subj["slug"]]]
        ctx = base_ctx(out_path, lang, "research", rel_page, page_title=S["research_tab"], page_description=S["research_desc"])
        ctx.update({
            "research_rows": research_rows,
            "legacy_projects": legacy_projects,
            "notes": notes,
        })
        write(out_path, env.get_template("research.html").render(**ctx))

        # Old Mathematics / Physics addresses forward to the Research tab.
        for old in ("math.html", "physics.html"):
            old_path = os.path.join(out_root, old)
            target = page_href(old_path, out_path)
            write(old_path, f'<!DOCTYPE html><html><head><meta charset="UTF-8"><meta http-equiv="refresh" content="0; url={target}"><link rel="canonical" href="{target}"><title>{S["research_tab"]}</title></head><body><a href="{target}">{S["research_tab"]}</a></body></html>')

        # ---- CV ----
        cv_out = os.path.join(out_root, "cv.html")
        cv_md_path = os.path.join(CONTENT, f"cv.{lang}.md")
        cv_body_html = ""
        if os.path.exists(cv_md_path):
            with open(cv_md_path, encoding="utf-8") as f:
                cv_body_html = render_md(f.read())
        ctx = base_ctx(cv_out, lang, "cv", "cv.html", page_title=S["cv_title"])
        ctx.update({
            "eyebrow": S['cv_eyebrow'],
            "cv_body_html": cv_body_html,
            "cv_pdf_href": href(cv_out, cv_pdf_by_lang[lang]) if lang in cv_pdf_by_lang else None,
        })
        write(cv_out, env.get_template("cv.html").render(**ctx))

        # ---- Music ----
        music_out = os.path.join(out_root, "music.html")
        recordings_ctx = [{
            "title": r["title"], "performer": r["performer"], "link": r["link"],
            "cover_href": href(music_out, r["cover_abs"]) if r["cover_abs"] else None,
            "spotify_embed_url": r["spotify_embed_url"],
        } for r in recordings]

        concerts = read_concerts(os.path.join(music_content_dir, f"concerts.{lang}.csv"))
        concert_years = []
        seen_years = set()
        for c in concerts:
            y = c["year"] or "Undated"
            if y not in seen_years:
                seen_years.add(y)
                concert_years.append(y)
        concerts_by_year = {y: [c for c in concerts if (c["year"] or "Undated") == y] for y in concert_years}
        concert_groups = [{
            "year": y,
            "rows": [{
                "date": c["date"], "conductor": c["conductor"], "orchestra": c["orchestra"],
                "program_lines": re.split(r"\s*[;؛]\s*", c["program"]) if c["program"] else [],
                "venue": c["venue"], "link": c["link"],
            } for c in concerts_by_year[y]],
        } for y in concert_years]

        concerts_given = [{
            "date": c["date"], "title": c["title"] or ", ".join(x for x in (c["conductor"], c["orchestra"]) if x),
            "program_lines": re.split(r"\s*[;؛]\s*", c["program"]) if c["program"] else [],
            "venue": c["venue"], "link": c["link"],
        } for c in read_concerts(os.path.join(music_content_dir, f"concerts_given.{lang}.csv"))]
        improv_ctx = [{
            "title": translate_key(a["title"], lang),
            "date": a["date_obj"].strftime("%-d %b") if a["date_obj"] else "",
            "place": a["place"],
            "href": urllib.parse.quote(href(music_out, a["abs_path"])),
            "mime": AUDIO_MIME.get(a["ext"], ""),
            "year": a["date_obj"].strftime("%Y") if a["date_obj"] else "",
        } for a in improvisations]
        improv_groups = []
        for a in improv_ctx:
            y = a["year"] or "Undated"
            if not improv_groups or improv_groups[-1]["year"] != y:
                improv_groups.append({"year": y, "rows": []})
            improv_groups[-1]["rows"].append(a)

        ctx = base_ctx(music_out, lang, "music", "music.html", page_title=S["music_title"], page_description=S["music_desc"])
        ctx.update({
            "eyebrow": S["music_eyebrow"],
            "music_description": S["music_desc"],
            "recordings": recordings_ctx,
            "concert_groups": concert_groups,
            "concert_count": len(concerts),
            "improvisations": improv_ctx,
            "improv_groups": improv_groups,
            "concerts_given": concerts_given,
        })
        write(music_out, env.get_template("music.html").render(**ctx))

        # ---- Home ----
        about_path = os.path.join(CONTENT, f"about.{lang}.md")
        about_post = frontmatter.load(about_path) if os.path.exists(about_path) else frontmatter.loads("")
        index_out = os.path.join(out_root, "index.html")

        ctx = base_ctx(index_out, lang, "home", "index.html", page_title=S["home"])
        ctx.update({
            "about_title": about_post.get("title", "About"),
            "about_html": render_md(about_post.content),
        })
        write(index_out, env.get_template("index.html").render(**ctx))

    total_notes = sum(len(v) for v in notes_by_subject.values())
    total_projects = sum(len(v) for v in projects_by_subject.values())
    print(f"Built site (EN + FR + DE): {total_notes} notes, {total_projects} projects, CV → {OUT}/")


if __name__ == "__main__":
    build()
