#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Struktureller Wiki-Lint nach wiki-schema.md, Abschnitt "Lint-Spezifikation".
Rein mechanisch, kein Netzzugriff (Trigger: `lint wiki`).

Deckt alle 22 dort spezifizierten Checks ab (4 Fehler / 10 Warnungen / 8 Info).
Die uebrigen Skripte in diesem Ordner pruefen, was hier fehlt: citekeys und
Volltext (wiki_integrity_check.py), resource:-URIs (knoten_check.py), Normtext
(normtext_check.py), Zeitachse (staffelung_check.py), Datum gegen ECLI
(rang_check.py).

Mehrere Checks (Rang-Klassifikation, Frontmatter-Drift, Stale-Claims) sind
Heuristiken. Rohtreffer IMMER gegen den Dateikontext pruefen, bevor sie als
Befund gelten. Insbesondere:
  - Broken-Link-Check klammert log.md aus (Changelog, keine Live-Struktur) und
    entfernt Code-Fences/Inline-Code vor der Linkextraktion (Template-Beispiele).
  - Rang-Klassifikation ist bewusst konservativ: Der Default-Fall ohne
    spezifischen Gesetzestreffer zaehlt nicht als "spezifisch".
  - Frontmatter-Drift prueft nur die LEITNORM des Callouts (Mittelpunkt/Pfeil),
    nicht jede Randerwaehnung im Kommentartext -- sonst dominieren Querverweise.

Aufruf: python3 lint_check.py WIKI-ROOT [VAULT-ROOT] [--seit=YYYY-MM-DD]

VAULT-ROOT  Obsidian loest Wikilinks vault-weit auf; Linkziele werden deshalb gegen
            den ganzen Vault geprueft. Standard: der Ordner ueber WIKI-ROOT.
--seit      Einfuehrungsdatum des Verifikations-Passes. Aeltere Seiten stehen unter
            Bestandsschutz und werden nicht als unverifiziert gemeldet.
            Ohne Angabe gilt kein Bestandsschutz.

Exit-Code 2: keine Wiki-Seite gefunden (Pfad falsch), also kein Ergebnis.
"""
import os, re, io, sys, unicodedata, collections, datetime

_args = [a for a in sys.argv[1:] if not a.startswith("--")]
WIKI = os.path.abspath(_args[0]) if _args else "/PFAD/ZU/DEINEM/VAULT/[WIKI-ORDNER]"
VAULT = os.path.abspath(_args[1]) if len(_args) > 1 else os.path.dirname(WIKI)
EXCLUDE = {"Persönlich", "Werkzeuge"}  # Nicht-Wiki-Ordner, anpassen
# macOS/iCloud legt Ordnernamen teils in NFD ab; ohne NFC greift der Ausschluss nicht.
NFC = lambda s: unicodedata.normalize("NFC", s)
TODAY = datetime.date.today()
_seit = re.search(r'--seit=(\d{4})-(\d{2})-(\d{2})', " ".join(sys.argv[1:]))
BESTANDSSCHUTZ = datetime.date(*map(int, _seit.groups())) if _seit else datetime.date.min

if not os.path.isdir(WIKI):
    print("ABBRUCH: Wiki-Ordner nicht gefunden: %s\nAufruf: python3 lint_check.py WIKI-ROOT "
          "[VAULT-ROOT] [--seit=YYYY-MM-DD]" % WIKI, file=sys.stderr)
    sys.exit(2)

# ============================================================ Stage A: Laden

all_files = []       # alle Dateien, (abspath, relpath-from-vault)
all_md_files = []    # nur .md
for dp, dn, fn in os.walk(VAULT):
    dn[:] = [d for d in dn if not d.startswith(".")]
    for f in fn:
        if f.startswith("."):
            continue
        p = os.path.join(dp, f)
        rel = os.path.relpath(p, VAULT)
        all_files.append((p, rel))
        if f.endswith(".md"):
            all_md_files.append((p, rel))

basename_index = collections.defaultdict(list)   # NFC(basename, mit+ohne .md-ext) -> [relpaths]
relpath_index = {}                                # NFC(relpath, mit+ohne .md-ext) -> relpath
for p, rel in all_files:
    variants = {rel}
    if rel.endswith(".md"):
        variants.add(rel[:-3])
    for v in variants:
        nfc_rel = NFC(v)
        relpath_index[nfc_rel] = rel
        base = NFC(os.path.basename(v))
        basename_index[base].append(rel)

print("Vault gesamt: %d Dateien (%d .md)" % (len(all_files), len(all_md_files)))

wiki_files = []
for dp, dn, fn in os.walk(WIKI):
    dn[:] = [d for d in dn if not d.startswith(".") and NFC(d) not in EXCLUDE]
    for f in fn:
        if not f.endswith(".md"):
            continue
        p = os.path.join(dp, f)
        rel = NFC(os.path.relpath(p, WIKI))
        try:
            text = io.open(p, encoding="utf-8").read()
        except Exception as e:
            print("LESEFEHLER: %s (%s)" % (rel, e))
            continue
        wiki_files.append({"path": p, "rel": rel, "text": text})

print("Wiki-Bereich (ohne %s): %d Content-Dateien" % ("/".join(sorted(EXCLUDE)) or "Ausschluss", len(wiki_files)))

# ---- Frontmatter-Parser (kein YAML verfuegbar -> schlanker Eigenbau) --------
def parse_fm(text):
    if not text.startswith("---"):
        return {}, text
    parts = text.split("\n---", 1)
    head = parts[0]
    if head.startswith("---"):
        head = head[3:]
    body = parts[1] if len(parts) > 1 else ""
    if body.startswith("\n"):
        body = body[1:]
    lines = head.split("\n")
    fm = {}
    i = 0
    cur_key = None
    while i < len(lines):
        line = lines[i]
        m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$', line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            if val == "":
                # Block-Liste oder leer; folgende eingerueckte "- " Zeilen sammeln
                items = []
                j = i + 1
                while j < len(lines) and re.match(r'^\s+-\s*(.*)$', lines[j]):
                    im = re.match(r'^\s+-\s*(.*)$', lines[j])
                    item = im.group(1).strip()
                    # relationen: Unterschluessel (typ:/ziel:/seit:) -> als dict sammeln
                    if re.match(r'^[a-z_]+:\s*', item):
                        # nested dict-Eintrag; sammle folgende Unterzeilen
                        sub = {}
                        km = re.match(r'^([a-z_]+):\s*(.*)$', item)
                        sub[km.group(1)] = km.group(2).strip().strip('"')
                        k = j + 1
                        while k < len(lines) and re.match(r'^\s{4,}[a-z_]+:\s*', lines[k]):
                            sm = re.match(r'^\s{4,}([a-z_]+):\s*(.*)$', lines[k])
                            sub[sm.group(1)] = sm.group(2).strip().strip('"')
                            k += 1
                        items.append(sub)
                        j = k
                        continue
                    items.append(item.strip('"'))
                    j += 1
                fm[key] = items
                i = j
                continue
            elif val.startswith("["):
                # Inline-Liste [a, b, "c"]
                inner = val.strip()
                if inner.endswith("]"):
                    inner = inner[1:-1]
                else:
                    inner = inner[1:]
                parts2 = [x.strip().strip('"').strip("'") for x in inner.split(",") if x.strip()]
                fm[key] = parts2
                i += 1
                continue
            else:
                fm[key] = val.strip('"')
                i += 1
                continue
        i += 1
    return fm, body

for wf in wiki_files:
    fm, body = parse_fm(wf["text"])
    wf["fm"] = fm
    wf["body"] = body
    wf["type"] = fm.get("type")
    wf["is_wikipage"] = (fm.get("type") == "wiki-page")

by_type = collections.Counter(wf["type"] for wf in wiki_files)
print("Typverteilung:", dict(by_type))

# Ohne Seiten waeren alle Zaehler unten 0 und saehen wie ein sauberer Lauf aus.
if not by_type.get("wiki-page"):
    print("ABBRUCH: 0 Wiki-Seiten unter %s gefunden. Pfad pruefen; das ist KEIN fehlerfreies Ergebnis." % WIKI, file=sys.stderr)
    sys.exit(2)

print("\n=== STAGE A OK ===")

# ============================================================ Helper: Wikilinks

WIKILINK_RE = re.compile(r'\[\[([^\[\]]+)\]\]')
FENCE_RE = re.compile(r'```.*?```', re.S)
INLINECODE_RE = re.compile(r'`[^`\n]+`')

def strip_code(text):
    """Entfernt Fenced-Code-Bloecke und Inline-Code, damit Beispiel-Wikilinks in
    Template-/Beispielblöcken (z.B. wiki-schema.md, log.md-Syntax-Beispiele)
    nicht als echte Links gezaehlt werden."""
    t = FENCE_RE.sub(" ", text)
    t = INLINECODE_RE.sub(" ", t)
    return t

def resolve_link(raw):
    """raw = Inhalt zwischen [[ ]]. Liefert (ziel_normalisiert, aufgeloest:bool, grund, resolved_key)."""
    inner = raw.strip()
    if inner.startswith("@"):
        return None, True, "citekey", None
    target = re.split(r'\\\||\|', inner, maxsplit=1)[0]
    target = target.split('#', 1)[0]
    target = target.strip()
    if target.endswith(".md"):
        target = target[:-3]
    if not target:
        return None, True, "leer", None
    nfc_t = NFC(target)
    if nfc_t in relpath_index:
        resolved = relpath_index[nfc_t]
        resolved_key = NFC(resolved[:-3] if resolved.endswith(".md") else resolved)
        return nfc_t, True, "pfad-treffer", resolved_key
    base = NFC(os.path.basename(nfc_t))
    if base in basename_index:
        resolved = basename_index[base][0]
        resolved_key = NFC(resolved[:-3] if resolved.endswith(".md") else resolved)
        return nfc_t, True, "basis-treffer", resolved_key
    return nfc_t, False, "nicht gefunden", None

def find_links(text):
    out = []
    for m in WIKILINK_RE.finditer(text):
        out.append(m.group(1))
    return out

# ============================================================ F1: Broken Wikilinks

broken_links = []           # (quelle_rel, rohlink, ziel_norm)
all_link_targets = collections.defaultdict(set)   # ziel_norm(nicht aufgeloest) -> set(quelle_rel)
outgoing = collections.defaultdict(set)            # quelle(NFC relpath ohne ext, wiki-root-relativ) -> set(aufgeloeste ziel NFC relpath vault-relativ)

# log.md ist Changelog/Tagebuch: Prosa-Erwaehnungen zitieren den Seitennamen,
# der zum ZEITPUNKT des Eintrags galt. Seiten werden spaeter verschmolzen/umbenannt
# (etwa eine Konzeptseite, die spaeter in einem Normknoten aufgeht)
# -- ein "broken link" dort ist historisch korrekt, kein struktureller Defekt.
# wiki-schema.md/index.md selbst enthalten nach Code-Fence-Filter nur noch echte Links.
CHANGELOG_FILES = {"log.md"}

for wf in wiki_files:
    cleaned = strip_code(wf["text"])
    links = find_links(cleaned)
    src_abs_rel = NFC(os.path.relpath(wf["path"], VAULT)[:-3])
    for raw in links:
        ziel, ok, grund, reskey = resolve_link(raw)
        if ziel is None:
            continue
        if not ok:
            broken_links.append((wf["rel"], raw, ziel))
            if wf["rel"] not in CHANGELOG_FILES:
                all_link_targets[ziel].add(wf["rel"])
        else:
            outgoing[src_abs_rel].add(reskey)

print("\n--- F1 Broken Wikilinks (Fehler) ---")
real_broken = [b for b in broken_links if b[0] not in CHANGELOG_FILES]
changelog_broken = [b for b in broken_links if b[0] in CHANGELOG_FILES]
print("Rohtreffer gesamt: %d (davon %d in log.md = Changelog, nicht gewertet)" % (len(broken_links), len(changelog_broken)))
print("Zu pruefende Treffer (Wiki-Content, nicht log.md): %d" % len(real_broken))
for src, raw, ziel in real_broken[:300]:
    print("  %s :: [[%s]] -> ziel '%s' nicht gefunden" % (src, raw, ziel))

print("\n--- Missing pages (Warnung): nicht existierendes Ziel, >=2 zitierende Seiten ---")
missing_pages = {z: srcs for z, srcs in all_link_targets.items() if len(srcs) >= 2}
for z, srcs in sorted(missing_pages.items(), key=lambda kv: -len(kv[1])):
    print("  '%s' <- %d Seiten: %s" % (z, len(srcs), ", ".join(sorted(srcs))[:300]))

print("\n=== F1 OK (broken=%d, missing_candidates=%d) ===" % (len(broken_links), len(missing_pages)))

# ============================================================ F2: Index-Konsistenz

index_wf = next((wf for wf in wiki_files if wf["rel"] == "index.md"), None)
index_entries = []   # (section, raw_link, ziel_norm, resolved_bool)
cur_section = None
if index_wf:
    for line in index_wf["text"].split("\n"):
        hm = re.match(r'^##\s+(.*)$', line)
        if hm:
            cur_section = hm.group(1).strip()
            continue
        lm = re.match(r'^\s*-\s*(?:\*\*)?\[\[([^\]]+)\]\]', line)
        if lm:
            ziel, ok, grund, reskey = resolve_link(lm.group(1))
            index_entries.append((cur_section, lm.group(1), ziel, ok))

print("\n--- F2 Index-Konsistenz (Fehler) ---")
print("index.md: %d Eintraege gefunden, in %d Sektionen" % (
    len(index_entries), len(set(s for s, *_ in index_entries))))
print("Sektionen:", sorted(set(s for s, *_ in index_entries)))

# (a) Index-Eintraege ohne Datei ueberhaupt
no_file = [(s, raw, ziel) for s, raw, ziel, ok in index_entries if not ok]
print("\n(a) Index-Eintraege ohne jede Datei: %d" % len(no_file))
for s, raw, ziel in no_file[:100]:
    print("  [%s] [[%s]] -> '%s' nicht gefunden" % (s, raw, ziel))

# indexierte NFC-Namen (Basisname, ohne Sektionsfilter) fuer Abgleich (b)
indexed_basenames = set()
for s, raw, ziel, ok in index_entries:
    if ok and ziel:
        indexed_basenames.add(NFC(os.path.basename(ziel)))

# (b) wiki-page Dateien, deren Basisname in KEINEM Index-Eintrag vorkommt
wikipages = [wf for wf in wiki_files if wf["is_wikipage"]]
INDEX_MAX = 160
index_lang = []
for _l in (index_wf["text"].split("\n") if index_wf else []):
    _m = re.match(r'\s*- (?:\*\*)?\[\[([^\]]+)\]\](?:\*\*)?\s*(?:—|–|-)?\s*(.*)$', NFC(_l))
    if _m and len(_m.group(2)) > INDEX_MAX:
        index_lang.append((_m.group(1), len(_m.group(2))))
print("\n--- Warnung: Index-Eintrag zu lang (> %d Zeichen): %d ---" % (INDEX_MAX, len(index_lang)))
for _n, _z in sorted(index_lang, key=lambda x: -x[1])[:50]:
    print("  %s (%d Zeichen)" % (_n, _z))

missing_from_index = []
for wf in wikipages:
    base = NFC(os.path.splitext(os.path.basename(wf["rel"]))[0])
    if base not in indexed_basenames:
        missing_from_index.append(wf["rel"])

print("\n(b) type:wiki-page Dateien ohne Index-Eintrag: %d" % len(missing_from_index))
for r in missing_from_index[:300]:
    print("  %s" % r)

print("\n=== F2 OK ===")

# ============================================================ Callout-Extraktion ([!recht])

RECHT_START_RE = re.compile(r'^\s*>\s*\[!recht\]\s*(.*)$')
CONT_RE = re.compile(r'^\s*>\s?(.*)$')
COURT_RE = re.compile(r'\b(BGH|BVerwG|BAG|BFH|BSG|OLG|OVG|VGH|LG|VG|AG|KG|EuGH|EGMR|OGH|'
                       r'Bundesgericht|Oberlandesgericht|Landgericht|Verwaltungsgericht|'
                       r'Amtsgericht|Kammergericht|Arbeitsgericht|Sozialgericht|Finanzgericht|'
                       r'Instanzgericht|Höchstgericht|Verfassungsgerichtshof)\b')
RANG_RE = re.compile(r'Rang\s+(\d+)\s*\(([^)]*)\)')
OHNE_RANG_RE = re.compile(r'Ohne\s+Rang\s*\(([^)]*)\)')

callouts = []  # dict: rel, lineno, title, lines(list), category_full, rang(int|None), ohne_rang(bool)

for wf in wiki_files:
    if not wf["is_wikipage"]:
        continue
    lines = wf["text"].split("\n")
    i = 0
    while i < len(lines):
        m = RECHT_START_RE.match(lines[i])
        if m:
            title = m.group(1).strip()
            block = [title]
            j = i + 1
            while j < len(lines):
                cm = CONT_RE.match(lines[j])
                if not cm:
                    break
                block.append(cm.group(1))
                j += 1
            # Variante "> [!recht]" allein, Titelzeile folgt als erste Fortsetzungszeile
            eff_title = title
            title_is_cont = False
            if not eff_title and len(block) > 1:
                eff_title = block[1]
                title_is_cont = True
            rang_m = RANG_RE.search(eff_title)
            ohne_m = OHNE_RANG_RE.search(eff_title)
            callouts.append({
                "rel": wf["rel"], "lineno": i + 1, "title": title, "block": block,
                "eff_title": eff_title, "title_is_cont": title_is_cont,
                "rang": int(rang_m.group(1)) if rang_m else None,
                "category_full": rang_m.group(2) if rang_m else (ohne_m.group(1) if ohne_m else None),
                "ohne_rang": bool(ohne_m) and not rang_m,
                "rang_m_end": rang_m.end() if rang_m else None,
            })
            i = j
            continue
        i += 1

print("\n--- Callouts geladen: %d [!recht]-Bloecke auf %d wiki-pages ---" %
      (len(callouts), len(set(c["rel"] for c in callouts))))
unparsed = [c for c in callouts if c["rang"] is None and not c["ohne_rang"]]
print("Davon ohne erkennbares 'Rang N (...)' oder 'Ohne Rang (...)' Muster: %d" % len(unparsed))
for c in unparsed[:50]:
    print("  %s:%d :: %s" % (c["rel"], c["lineno"], c["title"][:160]))

# ============================================================ F3: Gericht als Normkategorie

print("\n--- F3 Gericht als Normkategorie (Fehler) ---")
f3_hits = []
for c in callouts:
    if c["category_full"] is None:
        continue
    core = c["category_full"].split(" — ", 1)[0].strip()
    m = COURT_RE.search(core)
    if m:
        f3_hits.append((c, m.group(1)))
print("Treffer: %d" % len(f3_hits))
for c, token in f3_hits[:100]:
    print("  %s:%d :: Kategorie '(%s)' enthaelt Gericht '%s' :: %s" %
          (c["rel"], c["lineno"], c["category_full"], token, c["eff_title"][:160]))

# ============================================================ F4: Rang-Zahl vs. Leitnorm

MID_RE = re.compile(r'^\s*·\s*(.*)$')  # '·' mittelpunkt

RL_NAMED = re.compile(r'\w+-RL\b|\bRL\s*\(EU\)|\bRL\s*20\d{2}[/-]\d+|Richtlinie')
VO_NAMED_WORD = re.compile(r'\b(DSGVO|DSA|DMA|KI-VO|GDPR|ePrivacy-VO|Verordnung|CRA|UMV|DORA|Data Act|Datengesetz)\b')
VO_NAMED_PAREN = re.compile(r'\bVO\s*\(EU\)')
AI_ACT_RE = re.compile(r'\bAI\s+Act\b')
RVO_RE = re.compile(r'Rechtsverordnung')
PRIMARY_RE = re.compile(r'\b(AEUV|EUV|GRCh?|GRC)\b')
GG_RE = re.compile(r'\bGG\b|Grundgesetz|\bAPR\b|Landesverfassung')
VR_RE = re.compile(r'\bEMRK\b|völkerrechtlicher Vertrag|Genfer Abkommen|\bZP\s*I\b|UN-Charta|Völkergewohnheitsrecht')
LAND_RE = re.compile(r'\bLPG\b|\bLRfG\b|Landesgesetz|Landes-VO|Prüfungsordnung|Landesrecht')
BUNDESGESETZ_HINT = re.compile(r'\b(UrhG|UrhDaG|TKG|TTDSG|TDDDG|BGB|StGB|NetzDG|BDSG|VwVfG|TMG|DDG|UWG|BSIG|'
                                r'MStV|RStV|BVerfGG|KUG|VwGO|StPO|ZPO|AO|SGB|GWB|GewO|HWG|TelemedienG)\b')
UMSETZUNG_PAREN_RE = re.compile(r'\((?:Umsetzung|setzt um|Umsetzungsgesetz|implementiert)[^)]*\)', re.I)

def classify_norm(raw_seg):
    seg = UMSETZUNG_PAREN_RE.sub(' ', raw_seg)   # Umsetzungs-Zusatz zaehlt nicht als Leitnorm
    if PRIMARY_RE.search(seg):
        return 1, "EU-Primaerrecht (AEUV/EUV/GRC)", True
    if RVO_RE.search(seg):
        return 5, "Rechtsverordnung->Bundesrecht", True
    if RL_NAMED.search(seg):
        return 3, "EU-Richtlinie", True
    if VO_NAMED_WORD.search(seg) or VO_NAMED_PAREN.search(seg) or AI_ACT_RE.search(seg):
        return 2, "EU-Verordnung", True
    if GG_RE.search(seg):
        return 4, "Verfassungsrecht", True
    if VR_RE.search(seg):
        return 5, "Voelkerrechtlicher Vertrag", True
    if LAND_RE.search(seg):
        return 6, "Landesrecht", True
    if BUNDESGESETZ_HINT.search(seg):
        return 5, "Bundesgesetz (bekanntes Kuerzel)", True
    if re.search(r'§|Art\.', seg):
        return 5, "Bundesgesetz (Default bei Art./Paragraph ohne spezifischeren Treffer)", False
    return None, "nicht klassifizierbar", False

print("\n--- F4 Rang-Zahl widerspricht Leitnorm (Fehler, Kandidaten) ---")
f4_hits = []
for c in callouts:
    if c["rang"] is None or c["rang_m_end"] is None:
        continue
    rest = c["eff_title"][c["rang_m_end"]:]
    mm = MID_RE.match(rest)
    mid_and_arrow = mm.group(1) if mm else rest.strip(" ·")
    if "→" in mid_and_arrow:
        mid_part, arrow_part = mid_and_arrow.split("→", 1)
    else:
        mid_part, arrow_part = mid_and_arrow, ""
    court_in_mid = COURT_RE.search(mid_part) is not None
    leitnorm_source = arrow_part if (court_in_mid and arrow_part.strip()) else mid_part
    semi_first = leitnorm_source.split(";")[0].strip()
    ivm_first = re.split(r'i\.\s*V\.\s*m\.', semi_first)[0].strip()
    expected, rule, specific = classify_norm(ivm_first)
    used_seg = ivm_first
    if not specific:
        # Erstes i.V.m.-Segment traegt keinen eigenen Gesetzesnamen (z.B. "Art. 2 Abs. 1
        # i.V.m. Art. 1 Abs. 1 GG" -- GG steht nur am Kettenende). Gegen die GANZE
        # Kette (bis zum naechsten Semikolon) erneut klassifizieren, bevor Default greift.
        expected2, rule2, specific2 = classify_norm(semi_first)
        if specific2:
            expected, rule, used_seg = expected2, rule2 + " [aus Gesamtkette, da 1. i.V.m.-Segment ohne Gesetzesname]", semi_first
    c["leitnorm_seg"] = used_seg
    c["expected_rang"] = expected
    c["classify_rule"] = rule
    if expected is not None and expected != c["rang"]:
        f4_hits.append(c)

print("Kandidaten: %d" % len(f4_hits))
for c in f4_hits[:100]:
    print("  %s:%d :: Rang %s angegeben, Leitnorm-Segment '%s' -> erwartet Rang %s (%s) :: voller Titel: %s" %
          (c["rel"], c["lineno"], c["rang"], c["leitnorm_seg"], c["expected_rang"], c["classify_rule"], c["eff_title"][:200]))

print("\n=== F3/F4 OK ===")

# ============================================================ Info: Nicht-kanonisches Rangetikett

CANONICAL = {
    1: ["EU-Primärrecht"],
    2: ["EU-Sekundärrecht — Verordnung"],
    3: ["EU-Richtlinie"],
    4: ["Verfassungsrecht"],
    5: ["Bundesgesetz", "Staatsvertrag der Länder", "Völkerrechtlicher Vertrag",
        "Völkerrechtlicher Vertrag — EMRK", "Völkerrecht — allgemeine Regel", "Bundesrechtsverordnung"],
    6: ["Landesgesetz", "Landesrecht"],
}
print("\n--- Info: Nicht-kanonisches Rangetikett ---")
noncanon = []
for c in callouts:
    if c["rang"] is None or c["category_full"] is None:
        continue
    if c in [h for h in f4_hits]:
        continue  # Rang selbst schon falsch -> gehoert zu F4, nicht hier doppelt zaehlen
    cats = CANONICAL.get(c["rang"], [])
    full = c["category_full"].strip()
    if full in cats:
        continue
    base = full.split(" — ", 1)[0].strip()
    if base in cats:
        continue  # kanonische Basis + zulaessiger Praezisierungszusatz nach " — "
    noncanon.append(c)
print("Treffer: %d" % len(noncanon))
for c in noncanon[:100]:
    print("  %s:%d :: Rang %s, Etikett '(%s)' ist nicht die kanonische Bezeichnung (%s)" %
          (c["rel"], c["lineno"], c["rang"], c["category_full"], " / ".join(CANONICAL.get(c["rang"], []))))

# ============================================================ Info: Callout ohne Normangabe

print("\n--- Info: Callout ohne Normangabe ---")
NORM_TOKEN_RE = re.compile(r'(Art\.|§|§§)\s*\d+|VO\s*\(EU\)\s*\d+[/-]\d+|RL\s*\(EU\)?\s*\d{4}[/-]\d+|\w+-RL\b')
no_norm = []
for c in callouts:
    if c["rang"] is None:
        continue  # "Ohne Rang"-Callouts (Entwurf/Verwaltungsinnenrecht) ausgenommen
    after_cat = c["eff_title"][c["rang_m_end"]:]
    full_block_text = " ".join(c["block"])
    if not NORM_TOKEN_RE.search(after_cat) and not NORM_TOKEN_RE.search(full_block_text):
        no_norm.append(c)
print("Treffer: %d" % len(no_norm))
for c in no_norm[:100]:
    print("  %s:%d :: kein konkreter Normbezug in Titelzeile :: %s" % (c["rel"], c["lineno"], c["eff_title"][:180]))

# ============================================================ Warnung: Beleg ohne Locator (info lt. Spezifikation)

print("\n--- Info: Beleg ohne Locator ---")
BELEG_RE = re.compile(r'Beleg:')
by_page_callouts = collections.defaultdict(list)
for c in callouts:
    by_page_callouts[c["rel"]].append(c)

beleg_ohne_locator = []
for wf in wikipages:
    quellen = wf["fm"].get("quellen") or []
    if not quellen:
        continue
    page_callouts = by_page_callouts.get(wf["rel"], [])
    if not page_callouts:
        continue
    has_beleg = any(BELEG_RE.search(l) for c in page_callouts for l in c["block"])
    if not has_beleg:
        beleg_ohne_locator.append(wf["rel"])
print("Treffer: %d (Seiten mit quellen: + mind. 1 [!recht]-Callout, aber keine 'Beleg:'-Zeile)" % len(beleg_ohne_locator))
for r in beleg_ohne_locator[:200]:
    print("  %s" % r)

print("\n=== Info-Checks (Rang-bezogen) OK ===")

# ============================================================ Warnung: Unverifiziert

print("\n--- Warnung: Unverifiziert ---")
def parse_date(s):
    if not s:
        return None
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', s.strip())
    if not m:
        return None
    try:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None

unverified = []
for wf in wikipages:
    fm = wf["fm"]
    quellen = fm.get("quellen") or []
    if not quellen:
        continue
    if fm.get("verifiziert"):
        continue
    upd = parse_date(fm.get("updated"))
    if upd and upd > BESTANDSSCHUTZ:
        unverified.append((wf["rel"], fm.get("updated")))
print("Treffer: %d (quellen: nicht leer, kein verifiziert:, updated: nach %s)" % (len(unverified), BESTANDSSCHUTZ if _seit else "(kein Stichtag)"))
for r, u in sorted(unverified, key=lambda x: x[1]):
    print("  %s (updated: %s)" % (r, u))

# ============================================================ Warnung: Nach Pruefung geaendert

print("\n--- Warnung: Nach Pruefung geaendert (updated: nach verifiziert:) ---")
nach_pruefung = []
for wf in wikipages:
    ver, upd = parse_date(wf["fm"].get("verifiziert")), parse_date(wf["fm"].get("updated"))
    if ver and upd and upd > ver:
        nach_pruefung.append((wf["rel"], ver, upd))
print("Treffer: %d (vor dem Heben in log.md pruefen, ob die Aenderung rein mechanisch war)" % len(nach_pruefung))
for r, ver, upd in sorted(nach_pruefung):
    print("  %s (verifiziert: %s, updated: %s)" % (r, ver, upd))

# ============================================================ Info: Pruefstand gesamt

ungeprueft = [wf for wf in wikipages if not wf["fm"].get("verifiziert")]
_neu = [wf for wf in ungeprueft if (parse_date(wf["fm"].get("updated")) or datetime.date.min) > BESTANDSSCHUTZ]
neu_ohne_quellen = [wf["rel"] for wf in _neu if not (wf["fm"].get("quellen") or [])]
pruefstand = ("%d Wiki-Seiten: %d verifiziert, %d ungeprueft (davon %d Warnung 'Unverifiziert', "
              "%d neuer ohne quellen:, %d Bestandsschutz)"
              % (len(wikipages), len(wikipages) - len(ungeprueft), len(ungeprueft), len(unverified),
                 len(neu_ohne_quellen), len(ungeprueft) - len(_neu)))
print("\n--- Info: Pruefstand gesamt ---\n" + pruefstand)
for r in sorted(neu_ohne_quellen):
    print("  ohne quellen: %s" % r)

# ============================================================ Warnung: Offener Belegbefund

print("\n--- Warnung: Offener Belegbefund ([!unbelegt] > 30 Tage) ---")
UNBELEGT_RE = re.compile(r'\[!unbelegt\].*?gepr[üu]ft\s+(\d{4}-\d{2}-\d{2})', re.I)
offene_befunde = []
for wf in wiki_files:
    for m in UNBELEGT_RE.finditer(strip_code(wf["text"])):
        d = parse_date(m.group(1))
        if d and (TODAY - d).days > 30:
            offene_befunde.append((wf["rel"], m.group(1), (TODAY - d).days))
print("Treffer: %d" % len(offene_befunde))
for r, d, age in offene_befunde[:100]:
    print("  %s :: geprueft %s (%d Tage alt)" % (r, d, age))

# ============================================================ Warnung: Orphan-Seiten

print("\n--- Warnung: Orphan-Seiten (type:wiki-page, keine eingehenden Links aus dem Wiki-Bereich) ---")
incoming = collections.defaultdict(set)
for src, targets in outgoing.items():
    for t in targets:
        incoming[t].add(src)

orphans = []
for wf in wikipages:
    key = NFC(os.path.relpath(wf["path"], VAULT)[:-3])
    if key not in incoming or not incoming[key]:
        orphans.append(wf["rel"])
print("Treffer: %d" % len(orphans))
for r in orphans[:200]:
    print("  %s" % r)

# ============================================================ Info: Data gaps

print("\n--- Info: Data gaps (konzept/synthese mit < 2 Quellen) ---")
data_gaps = []
for wf in wikipages:
    cat = wf["fm"].get("wiki-category")
    if cat not in ("konzept", "synthese"):
        continue
    quellen = wf["fm"].get("quellen") or []
    if len(quellen) < 2:
        data_gaps.append((wf["rel"], len(quellen)))
print("Treffer: %d" % len(data_gaps))
for r, n in data_gaps[:300]:
    print("  %s (quellen: %d)" % (r, n))

# ============================================================ Info: Seiten ohne Frontmatter (type fehlt ganz)

print("\n--- Info: Seiten ohne type-Feld ueberhaupt ---")
no_type = [wf["rel"] for wf in wiki_files if wf["fm"].get("type") is None and wf["rel"] not in ("index.md", "log.md")]
print("Treffer: %d" % len(no_type))
for r in no_type:
    print("  %s" % r)

print("\n=== Warnungs-Basis-Checks OK ===")

# ============================================================ Warnung: Norm ohne Knoten / Urteil ohne Knoten

anker_pages = [wf for wf in wikipages if wf["fm"].get("wiki-category") == "entitaet" and wf["fm"].get("rang")]
anker_names = set(NFC(os.path.splitext(os.path.basename(wf["rel"]))[0]) for wf in anker_pages)
all_wikipage_names = set(NFC(os.path.splitext(os.path.basename(wf["rel"]))[0]) for wf in wikipages)

norm_citations = collections.Counter()
norm_citing_pages = collections.defaultdict(set)
urteil_citations = collections.Counter()
urteil_citing_pages = collections.defaultdict(set)
for wf in wikipages:
    for n in (wf["fm"].get("normen") or []):
        if isinstance(n, str):
            norm_citations[n.strip()] += 1
            norm_citing_pages[n.strip()].add(wf["rel"])
    for u in (wf["fm"].get("urteile") or []):
        if isinstance(u, str):
            urteil_citations[u.strip()] += 1
            urteil_citing_pages[u.strip()].add(wf["rel"])

STRIP_SUFFIXES = [
    re.compile(r'\s+lit\.\s*\w+\.?$'),
    re.compile(r'\s+(?:S\.|Satz)\s*\d+\.?$'),  # "Satz" ausgeschrieben = "S."
    re.compile(r'\s+Nr\.\s*\d+\.?$'),
    re.compile(r'\s+Ziff\.\s*\d+\.?$'),
    re.compile(r'\s+Abs\.\s*\d+[a-z]?\.?$'),
]

def norm_has_knoten(norm_str):
    """Probiert abnehmend spezifische Kurzformen gegen existierende Anker-Seiten
    (zuerst volle Form, dann schrittweise den letzten Zusatz strippen)."""
    cur = norm_str.strip()
    tried = [cur]
    if NFC(cur) in anker_names or NFC(cur) in all_wikipage_names:
        return True, cur
    changed = True
    while changed:
        changed = False
        for pat in STRIP_SUFFIXES:
            new = pat.sub('', cur)
            if new != cur:
                cur = new.strip()
                tried.append(cur)
                changed = True
                if NFC(cur) in anker_names or NFC(cur) in all_wikipage_names:
                    return True, cur
                break
    return False, tried

print("\n--- Warnung: Norm ohne Knoten (>=3x zitiert, kein Knoten gefunden) ---")
norm_ohne_knoten = []
for norm, cnt in norm_citations.items():
    if cnt < 3:
        continue
    found, info = norm_has_knoten(norm)
    if not found:
        norm_ohne_knoten.append((norm, cnt, info, sorted(norm_citing_pages[norm])))
print("Kandidaten: %d (von %d Normen mit >=3 Zitierungen)" % (
    len(norm_ohne_knoten), sum(1 for n, c in norm_citations.items() if c >= 3)))
for norm, cnt, tried, pages in norm_ohne_knoten[:100]:
    print("  '%s' (%dx zitiert von: %s) -- probiert: %s" % (norm, cnt, ", ".join(pages)[:200], tried))

print("\n--- Warnung: Urteil ohne Knoten (>=3x zitiert, keine Leitentscheidungs-Seite) ---")
urteil_ohne_knoten = []
for u, cnt in urteil_citations.items():
    if cnt < 3:
        continue
    if NFC(u.strip()) in all_wikipage_names:
        continue
    urteil_ohne_knoten.append((u, cnt, sorted(urteil_citing_pages[u])))
print("Kandidaten: %d (von %d Urteilen mit >=3 Zitierungen)" % (
    len(urteil_ohne_knoten), sum(1 for u, c in urteil_citations.items() if c >= 3)))
for u, cnt, pages in urteil_ohne_knoten[:100]:
    print("  '%s' (%dx zitiert von: %s)" % (u, cnt, ", ".join(pages)[:200]))

print("\n=== Norm/Urteil-Knoten-Check OK ===")

# ============================================================ Warnung: Frontmatter-Drift

def coarsen(norm_str):
    cur = norm_str.strip()
    changed = True
    while changed:
        changed = False
        for pat in STRIP_SUFFIXES:
            new = pat.sub('', cur)
            if new != cur:
                cur = new.strip()
                changed = True
    return cur

# Einzelnorm-Suffix im Callout-Block: nur "(Art.|§) <N>", Gesetzesname bewusst NICHT
# mitgeparst (Praeposition/Verb vor "Art." erzeugt sonst massenhaft Fehlalarme)
# -- Abgleich erfolgt ueber das Zahl-Suffix gegen die eigenen normen:-Eintraege.
EINZELNORM_RE = re.compile(r'(Art\.|§)\s*(\d+[a-z]?)\b')
RANGE_HINT_RE = re.compile(r'ff\.|–|-(?=\s*\d)|\bbis\b')  # Halbgeviertstrich UND Bindestrich als Rangeindiz (Bestand nicht immer kanonisch)

def artp_suffix(norm_str):
    m = re.search(r'(Art\.|§)\s*(\d+[a-z]?)\s*$', coarsen(norm_str))
    return (m.group(1), m.group(2)) if m else None

# Nur die LEITNORM des Callouts zaehlt (dieselbe Extraktion wie F4), nicht jede
# Randerwaehnung im Kommentartext -- sonst meldet jeder Querverweis in der
# Kommentarzeile (z.B. "Verhaeltnis zu Art. 113" auf einer Art.-16-Normknotenseite)
# faelschlich Drift. Die Pruefung des ganzen Blocks erzeugte im Referenzbestand fast
# ausschliesslich solche Querverweise und wurde verworfen.
frontmatter_drift = []
for c in callouts:
    if not c.get("leitnorm_seg"):
        continue
    span_text = c["leitnorm_seg"]
    if RANGE_HINT_RE.search(span_text):
        continue
    m = EINZELNORM_RE.search(span_text)
    if not m:
        continue
    wf = next((w for w in wikipages if w["rel"] == c["rel"]), None)
    if not wf or not wf["fm"].get("normen"):
        continue
    fm_suffixes = set(s for s in (artp_suffix(n) for n in wf["fm"]["normen"] if isinstance(n, str)) if s)
    suf = (m.group(1), m.group(2))
    if suf not in fm_suffixes:
        frontmatter_drift.append((c["rel"], c["lineno"], "%s%s" % suf, sorted("%s%s" % s for s in fm_suffixes), c["leitnorm_seg"]))

print("\n--- Warnung: Frontmatter-Drift (nur Leitnorm des Callouts, nicht Randerwaehnungen) ---")
print("Kandidaten: %d" % len(frontmatter_drift))
for r, lineno, suf, fm_suf, seg in frontmatter_drift[:80]:
    print("  %s:%d :: Leitnorm-Suffix %s ('%s') nicht unter normen:-Suffixen %s" % (r, lineno, suf, seg, fm_suf))

# ============================================================ Info: Workflow-Drift

print("\n--- Info: Workflow-Drift ---")
workflow_pages = [wf for wf in wiki_files if wf["fm"].get("type") == "wiki-workflow"]
workflow_drift = []
claude_md_text = ""
for _p in (os.path.join(VAULT, "AGENTS.md"), os.path.join(VAULT, "CLAUDE.md"),
           os.path.expanduser("~/.claude/CLAUDE.md")):
    if os.path.exists(_p):
        claude_md_text += NFC(io.open(_p, encoding="utf-8").read())
if not claude_md_text:
    print("  (keine AGENTS.md/CLAUDE.md gefunden)")

for wf in workflow_pages:
    name = NFC(os.path.splitext(os.path.basename(wf["rel"]))[0])
    short = re.sub(r'^Workflow\s*-\s*', '', name)  # AGENTS.md referenziert oft nur den Kurznamen
    referenced_in_wiki = any(name in other["text"] for other in wiki_files if other["rel"] != wf["rel"])
    referenced_in_claude = (name in claude_md_text) or (short in claude_md_text)
    status = []
    if not referenced_in_wiki:
        status.append("keine Wiki-Referenz")
    if not referenced_in_claude:
        status.append("nicht in AGENTS.md/CLAUDE.md")
    if not referenced_in_wiki and not referenced_in_claude:
        workflow_drift.append(name)
    print("  %s :: %s" % (name, "OK (referenziert)" if not status else "DRIFT: " + ", ".join(status)))

print("\n=== Frontmatter-Drift/Workflow-Drift OK ===")

# ============================================================ Warnung: Stale claims (best-effort)

print("\n--- Warnung: Stale claims (Signalwoerter, die eine ueberholte Aussage anzeigen koennen) ---")
# Aus der ALTEN Aussage gebildet, nicht aus der neuen. Um eigene Faelle ergaenzen.
STALE_SIGNALS = [
    r'weiterhin anwendbar', r'verbleibt bei', r'fortbestehend',
    r'bleibt eigenständig anwendbar',
]
stale_hits = []
for wf in wikipages:
    cleaned = strip_code(wf["text"])
    for sig in STALE_SIGNALS:
        for m in re.finditer(sig, cleaned, re.I):
            ctx = cleaned[max(0, m.start()-60):m.end()+60].replace("\n", " ")
            stale_hits.append((wf["rel"], sig, ctx))
print("Treffer: %d (Grep nach Signalformulierungen, kein generischer Rechtsstand-Check)" % len(stale_hits))
for r, sig, ctx in stale_hits[:50]:
    print("  %s :: /%s/ :: ...%s..." % (r, sig, ctx))

# ============================================================ Info: Fehlende Cross-Links (Naeherung)

print("\n--- Info: Fehlende Cross-Links (Naeherung ueber thema:-Gruppen) ---")
by_thema = collections.defaultdict(list)
for wf in wikipages:
    for t in (wf["fm"].get("thema") or []):
        by_thema[t.strip()].append(wf)

thema_stats = []
for thema, pages in by_thema.items():
    if len(pages) < 3:
        continue
    keys = {NFC(os.path.relpath(p["path"], VAULT)[:-3]) for p in pages}
    isolated = []
    for p in pages:
        k = NFC(os.path.relpath(p["path"], VAULT)[:-3])
        connected = any((k in outgoing.get(NFC(os.path.relpath(q["path"], VAULT)[:-3]), set())) or
                        (NFC(os.path.relpath(q["path"], VAULT)[:-3]) in outgoing.get(k, set()))
                        for q in pages if q is not p)
        if not connected:
            isolated.append(p["rel"])
    if isolated:
        thema_stats.append((thema, len(pages), len(isolated), isolated))

thema_stats.sort(key=lambda x: -x[2])
print("thema:-Gruppen mit >=3 Seiten: %d; davon mit mind. 1 unverlinkter Seite: %d" %
      (len(by_thema), len(thema_stats)))
print("(Naeherung: 'verlinkt' = irgendeine Wikilink-Verbindung zu/von irgendeiner anderen Seite "
      "derselben thema:-Gruppe, vault-weite Links eingerechnet. Kein Vollstaendigkeitsanspruch.)")
for thema, total, n_iso, isolated in thema_stats[:20]:
    print("  thema=%s: %d/%d Seiten ohne Link zu einer anderen Seite derselben Gruppe" % (thema, n_iso, total))
    for r in isolated[:5]:
        print("     - %s" % r)

print("\n=== Stale-Claims/Cross-Links OK ===")

# ============================================================ ZUSAMMENFASSUNG (Lint-Ausgabeformat)

print("\n\n#################### ZUSAMMENFASSUNG ####################")
print("""
In den Zaehlern unten nicht enthalten:
- log.md-Treffer beim Broken-Link-Check (Changelog, keine Strukturpruefung)
- Beispiele in Code-Fences und Inline-Code (wiki-schema.md, Workflow-Seiten)
""")

print("### Fehler (%d)" % (len(real_broken) + len(no_file) + len(missing_from_index) + len(f3_hits) + len(f4_hits)))
print("- Broken Wikilinks: %d" % len(real_broken))
print("- Index-Konsistenz: %d" % (len(no_file) + len(missing_from_index)))
print("- Gericht als Normkategorie: %d" % len(f3_hits))
print("- Rang-Zahl widerspricht Leitnorm: %d" % len(f4_hits))

warnungen_gesamt = (len(orphans) + len(norm_ohne_knoten) +
                     len(urteil_ohne_knoten) + len(frontmatter_drift) + len(unverified) + len(nach_pruefung) + len(offene_befunde) + len(index_lang))
print("\n### Warnungen (%d)" % warnungen_gesamt)
print("- Orphan-Seiten: %d" % len(orphans))
print("- Stale claims: %d Rohtreffer, in diesem Lauf NICHT geprueft, nicht in der Summe (Liste oben gegen den Kontext pruefen)" % len(stale_hits))
print("- Missing pages (>=2x referenziert, keine Datei): %d" % len(missing_pages))
print("- Norm ohne Knoten: %d" % len(norm_ohne_knoten))
print("- Urteil ohne Knoten: %d" % len(urteil_ohne_knoten))
print("- Frontmatter-Drift (Kandidaten): %d" % len(frontmatter_drift))
print("- Unverifiziert: %d" % len(unverified))
print("- Nach Pruefung geaendert: %d" % len(nach_pruefung))
print("- Index-Eintrag zu lang (> %d Zeichen): %d" % (INDEX_MAX, len(index_lang)))
print("- Offener Belegbefund (>30 Tage): %d (auf %d Seiten)" % (len(offene_befunde), len(set(r for r,_,_ in offene_befunde))))

print("\n### Info (%d)" % (len(beleg_ohne_locator) + len(no_norm) + len(noncanon) + len(workflow_drift) + len(data_gaps) +
                           len(thema_stats) + len(no_type)))
print("- Pruefstand (Kennzahl, nicht in der Summe): " + pruefstand)
print("- Beleg ohne Locator: %d" % len(beleg_ohne_locator))
print("- Callout ohne Normangabe: %d" % len(no_norm))
print("- Nicht-kanonisches Rangetikett: %d" % len(noncanon))
print("- Workflow-Drift: %d" % len(workflow_drift))
print("- Data gaps (konzept/synthese < 2 Quellen): %d" % len(data_gaps))
print("- Fehlende Cross-Links (thema-Gruppen mit isolierten Seiten): %d Gruppen" % len(thema_stats))
print("- Seiten ohne type-Feld: %d" % len(no_type))
