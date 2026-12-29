# Vault Context

Dieses Vault ist das Zweite Gehirn von **[DEIN NAME]** ([DEIN FACHGEBIET, z.B. „Jurist:in mit Schwerpunkt Medien- und Datenschutzrecht"]).

> **Hinweis für Nachbauer:** Diese Datei ist die agnostische Kontext-/Instruktionsdatei für deinen KI-Agenten. Codex und OpenCode lesen sie als `AGENTS.md` nativ; für Claude Code und Gemini CLI per Symlink `CLAUDE.md`/`GEMINI.md → AGENTS.md` einbinden (siehe `template/agent-config/symlinks.sh`). Ersetze alle `[…]`-Platzhalter durch deine Angaben — insbesondere `[WIKI-ORDNER]` (s.u.).

## Über mich

[Kurzprofil: Wer du bist, Fachgebiet, Schwerpunkte, Arbeitsweise. Der Agent liest diesen Abschnitt für inhaltliche Aufgaben (Texte, Anträge, Lehre). Ausführliches Profil optional in einer eigenen Notiz.]

## Ordnerstruktur

Du legst deine Ordnerstruktur **selbst** fest — es wird keine bestimmte Methode vorgeschrieben. Das LLMWiki benötigt nur **einen Wiki-Ordner**, dessen Ort du frei wählst. Trage ihn hier ein und ersetze im Folgenden überall `[WIKI-ORDNER]` durch diesen Pfad:

- **`[WIKI-ORDNER]/`** — enthält `wiki-schema.md`, `index.md`, `log.md` sowie alle Wiki-Seiten (s. „LLMWiki" unten). Frei wählbar, z.B. `Wiki/`, `Ressourcen/` oder `.` (Vault-Root).

Alle weiteren Ordner sind optional und ganz dir überlassen (z.B. für Inbox, Projekte, tägliche Notizen, Archiv, Anhänge). Die Routinen und Regeln unten greifen jeweils nur, soweit du solche Ordner führst. Eine verbreitete (nicht erforderliche) Konvention ist [PARA](https://fortelabs.com/blog/para/).

## Regeln für dieses Vault

- Nutze [[Wikilinks]] für Verknüpfungen zwischen Notizen
- Halte Notizen atomar: eine Idee pro Notiz wo möglich (Ausnahme: Tageszusammenfassungen)
- Nutze YAML Frontmatter: tags, status (aktiv/abgeschlossen/pausiert), date
- Dateinamen in normaler Schreibweise mit Leerzeichen und Großbuchstaben: `Beschreibender Name.md`
- Tägliche Notizen (falls genutzt) im Format `YYYY-MM-DD.md`
- Wenn du Dateien erstellst oder verschiebst, erkläre kurz warum
- Bevor du Dateien löschst oder überschreibst, frag nach
- Dateien verschieben/archivieren nur auf Anweisung des Nutzers, nicht eigenständig
- Wenn der Nutzer sagt „merk dir das"/„speicher das": fachliche Erkenntnisse ins Wiki (`[WIKI-ORDNER]/`), Vault-Regeln in diese `AGENTS.md`, alles andere dort, wo es thematisch passt. Im Zweifel kurz fragen.

## Session-Routinen

### Bei Session-Start
Falls du einen Ordner für unsortierte Notizen (Inbox o.Ä.) führst: prüfe ihn auf neue Einträge, zeige was drin liegt, und biete an, sie einzusortieren.

### Kontext bei Bedarf
Bei Fragen wie „Was ist gerade aktuell?" / „Wo war ich stehen geblieben?": Lies — soweit vorhanden — die letzten Tagesnotizen und die aktiven Projekt-Dateien für ein Briefing.

### Bei Session-Ende
Biete an: (1) eine Tageszusammenfassung zu notieren (falls du Daily Notes führst), (2) neue Erkenntnisse als Wiki-/Notiz-Seiten zu sichern, (3) Unsortiertes aufzuräumen.

## LLMWiki

Der Ordner `[WIKI-ORDNER]/` enthält ein LLM-gepflegtes Wiki nach dem Karpathy-LLMWiki-Muster. Zotero dient als unveränderlicher Rohdaten-Speicher. Der Agent schreibt und pflegt alle Wiki-Seiten autonom. Technische Details in `[WIKI-ORDNER]/wiki-schema.md` — diese Datei bei jedem Ingest lesen.

**Single Point of Truth:** Das LLMWiki ist die verbindliche Wissensreferenz dieses Vaults. Andere (inhaltsgenerierende) Skills konsultieren es vor dem Arbeiten, nutzen seine Inhalte vorrangig, belegen mit [[Wikilinks]] und schlagen Ergänzungen via `ingest` vor.

### Wiki-Themenordner
Lege deine eigenen Themenordner unter `[WIKI-ORDNER]/` an — je ein Ordner pro Fachgebiet — und trage sie hier ein:
`[Thema 1]` · `[Thema 2]` · `[Thema 3]` · …

Eigene Nicht-Wiki-Ordner sind **nicht** Teil des Wikis. `Workflows/` ist ein **Infrastruktur-Ordner** und kein Themenordner: Dort liegen aufrufbare Verfahrensseiten (`type: wiki-workflow`), die von thematischen Auswertungen und vom Tiefenstandard nicht erfasst werden.

### Ingest-Trigger

| Befehl | Verhalten |
|---|---|
| `ingest @citekey` | Holt genau diese Zotero-Quelle (Metadaten, Abstract, Annotationen) und verarbeitet sie |
| `Wiki aktualisieren` | Bulk-Ingest: listet alle Zotero-Quellen, die weder auf einer Wiki-Seite noch in `[WIKI-ORDNER]/log.md` vorkommen, und lässt den Nutzer auswählen (s. *Bulk-Abgleich*) |
| `Aktualisiere Wiki: [Thema]` | Sucht Zotero nach diesem Thema/Tag, verarbeitet alle Treffer |
| `lint wiki` | Prüft Wiki-Integrität mit Schweregrad-Klassifikation — Details in `wiki-schema.md` |
| `query wiki: [Frage]` | Durchsucht `[WIKI-ORDNER]/` (Index + Grep), synthetisiert Antwort mit [[Wikilinks]], bietet Synthese-Seite an |
| `verify wiki [Seite\|Thema\|letzter Ingest]` | Verifikations-Pass: frischer Subagent prüft jede Aussage gegen ihre Quellenstelle, markiert Unbelegtes, entfernt Hard-Fails |
| `bench wiki` | Führt den Gold-Benchmark aus `[BENCHMARK-ORT]/benchmark.md` aus (Wissensfragen und Out-of-Scope-Fragen) |
| `workflow: [Name]` | Liest die Workflow-Seite `[WIKI-ORDNER]/Workflows/Workflow - [Name].md` und arbeitet sie Schritt für Schritt ab |

### Bulk-Abgleich (`Wiki aktualisieren`)

Maßgeblich ist der **Abgleich der citekeys, kein Stichtag**. Ein Stichtag aus `log.md` rückt auch bei Lint- und Verifikationseinträgen vor; Quellen, die vorher in Zotero kamen und noch nicht verarbeitet waren, bleiben dann unbemerkt liegen.

1. Alle Zotero-Einträge über die lokale API holen (`http://localhost:23119/api/users/0/items`, seitenweise je 100) und das Feld `citationKey` lesen. Anhänge, Notizen und Annotationen auslassen.
2. Jeden Eintrag abziehen, dessen citekey als **ganzes Wort** auf einer Wiki-Seite oder in `log.md` steht. Teiltreffer zählen nicht (`mustermannPlattform` ist nicht `mustermannPlattform2024`).
3. Den Rest auflisten, neueste zuerst: Titel, Typ, Volltext ja/nein. Bei großem Altbestand nur die Zugänge seit Beginn des Wikis einzeln nennen, den Rest als Anzahl.
4. Der Nutzer wählt aus. **Ohne Auswahl kein Ingest.** Abgewählte Quellen in `log.md` als `[übersprungen] @citekey` vermerken, damit sie nicht erneut erscheinen.

Quellen, die `log.md` nicht nach citekey führt (etwa Newsletter nach Kalenderwoche), erfasst dieser Abgleich nicht. Für sie ein eigenes Kriterium festlegen.

### Ingest-Ablauf (immer gleich, unabhängig vom Trigger)
1. `[WIKI-ORDNER]/wiki-schema.md` lesen
2. Zotero MCP-Server (nativer Endpoint `http://127.0.0.1:23120/mcp`): Metadaten + Abstract per `get_item_details` (bzw. `get_item_abstract`); Volltext per `get_content` (`mode: "complete"` = ganzes Dokument, kein `page`-Parameter); Annotationen per `get_annotations`. Bei `ingest @citekey`: zuerst `search_library` mit q=citekey → `itemKey`, dann `get_item_details`.
3. **Volltext-Vorbedingung prüfen (Abbruchkriterium).** Liefert `get_content` tatsächlich Text? **Ein vorhandenes PDF-Attachment genügt nicht** — ein Scan ohne OCR-Ebene liefert null Zeichen, sieht in der Attachment-Liste aber versorgt aus. Dasselbe gilt für einen HTML-Snapshot, der nur eine Katalog-, Verlags- oder Shopseite enthält. Gegenprobe: `pdftotext -q <datei> -`. Bei einem Scan: **Ingest anhalten** und OCR anbieten. Ohne beschaffbaren Volltext: **ausdrücklich warnen und Entscheidung einholen**, nicht stillschweigend aus Metadaten schreiben (Details in `wiki-schema.md`, Abschnitt *Volltext-Vorbedingung des Ingests*)
4. `[WIKI-ORDNER]/index.md` lesen — existierende Wiki-Seiten prüfen
5. Betroffene Konzepte/Entitäten identifizieren, Themenordner bestimmen
6. Wiki-Seiten schreiben/aktualisieren (max. ~15 pro Ingest), [[Wikilinks]] setzen und **Locator setzen**: `Beleg:`-Zeile im `[!recht]`-Callout bei juristischen Aussagen, sonst Inline-Locator `(@citekey, S. N)`
7. **Verifikations-Pass:** frischer Subagent prüft jede Aussage gegen ihre Quellenstelle, markiert Unbelegtes mit `[!unbelegt]`, entfernt Hard-Fails, setzt bei sauberem Befund `verifiziert:` (Details in `wiki-schema.md`)
8. `[WIKI-ORDNER]/index.md` aktualisieren: Kurzbeschreibung höchstens 160 Zeichen, bestehende Einträge **ersetzen statt verlängern**
9. `[WIKI-ORDNER]/log.md` Eintrag anhängen

Bei großen Ingests (mehr als 3 Quellen oder Einzelquellen mit mehr als ~50 Seiten Volltext) den Ablauf in Sub-Agenten mit JSON-Handoff zerlegen, statt alles in ein Kontextfenster zu laden (Abschnitt *Ingest-Dekomposition* in `wiki-schema.md`).

### Belegdisziplin
Jede Kernaussage trägt ihren eigenen Locator: bei juristischen Aussagen eine `Beleg:`-Zeile im `[!recht]`-Callout (`Beleg: @citekey S. 142 Rn. 18`), sonst einen Inline-Locator am Satzende (`(@citekey, S. 14)`). Stützt sich eine Aussage unmittelbar auf den Normtext, genügt der Normverweis im Callout. Der Verifikations-Pass prüft anschließend jede Aussage gegen ihre Quellenstelle. **Geprüft wird Belegtheit, nicht Richtigkeit.** Aussagen, die die Prüfung nicht bestehen und nicht korrigiert werden können, werden mit `[!unbelegt]` markiert statt stillschweigend behalten; erfundene ECLI, Normbezeichnungen, Fundstellen oder citekeys werden entfernt. Details in `wiki-schema.md`.

### Neue Themenordner
Neuen Ordner anlegen, wenn eine Quelle keinem bestehenden Ordner sinnvoll zugeordnet werden kann (mind. 2–3 Konzepte). Dann: Hub-Datei `[Thema].md` erstellen, Ordner in `wiki-schema.md`-Themenliste, `index.md` und diese `AGENTS.md`-Liste ergänzen, in `log.md` dokumentieren. Bei Grenzfällen kurz beim Nutzer rückfragen.

### Token-Budget
Falls das Kontext-Limit absehbar erreicht wird: Stand in `log.md` mit `[unterbrochen nach N Quellen, N ausstehend]` dokumentieren, den Nutzer informieren. Nicht verarbeitete Quellen erscheinen im *Bulk-Abgleich* der nächsten Session von selbst wieder.

### Wiki-Seiten-Kennzeichen
Alle Wiki-Seiten haben `type: wiki-page` im Frontmatter. Quellenüberblick-Seiten aus dem Zotero-Import-Template (`tags: [literatur]`) sind **keine** Wiki-Seiten.

### Normknoten und Leitentscheidungen
Leitnormen (Artikel/Paragraphen) und Grundsatzentscheidungen erhalten eigene Anker-Seiten (`wiki-category: entitaet`, mit `rang:`; bei Urteilen zusätzlich `ecli:`). Konzeptseiten verlinken auf diese Knoten, statt Normen nur im Fließtext zu nennen — die Backlinks ersetzen die SPARQL-Abfrage eines klassischen Wissensgraphen. Beim Ingest juristischer Quellen: betroffene Normen/Urteile in den Frontmatter-Feldern `normen:`/`urteile:`/`rechtsgebiet:` führen und auf vorhandene Normknoten verlinken. Fehlt der Knoten und wird die Norm in ≥3 Seiten zitiert → Knoten anlegen. Beziehungen mit typisiertem Relationsvokabular (setzt um / verdrängt / konkretisiert / wendet an — Details in `wiki-schema.md`). **ECLI niemals erfinden.** Anker-Seiten tragen zusätzlich `behandelt:` (wovon die Seite *handelt* — genau ein Wert, trennt Knoten von Zitat), `relationen:` (die typisierten Kanten als maschinenlesbare Projektion des Fließtexts; Verneinungen erzeugen keine Kante) und `resource_element:` (Elementanker im Rechtsakt — macht elementgenau, **nicht** novellenfest).

**Gesetz-Entitäten sind ebenfalls Anker-Seiten**. Nicht nur Einzelnormen, sondern auch die Seite zum Rechtsakt als Ganzem ([[DSGVO]], [[MStV]], [[NetzDG]] …) trägt `rang:` und `behandelt:`; der Rang folgt dem Akt (EU-VO 2 · EU-RL 3 · Bundesgesetz und Staatsvertrag der Länder 5), `resource_element:` bleibt leer. **Keinen Rang** bekommen trotz `wiki-category: entitaet`: Personen, Institutionen (auch Gerichte und Behörden), technische Spezifikationen und vor allem **nicht-bindende Instrumente** (Leitlinien, Codes of Practice, Positionspapiere, Pressekodex, UN-GA-Resolutionen) sowie ausländisches Recht.

### Rechtshierarchie-Annotation
Rechtlich fundierte Aussagen werden mit einem `[!recht]`-Callout annotiert (steht *unter* der Aussage). Format: `⚖️ Rang [N] ([Normkategorie]) · [Gericht/Norm] → [Referenz]`. Rang folgt der Norm, nicht dem Gericht (6-stufige Hierarchietabelle in `wiki-schema.md`). Nur bei konkreten Normen/Entscheidungen setzen — nicht bei allgemeinen Literaturmeinungen.

**Drei Regeln, an denen Bestände erfahrungsgemäß am häufigsten scheitern:**
- **Nie das Gericht in die Klammer.** Dort steht die Normkategorie. Das gilt auch, wenn ein nationales Gericht Unionsrecht anwendet: Ein BGH-Urteil zu Art. 82 DSGVO ist **Rang 2**, nicht Rang 5 — und ein OGH-Urteil zur DSGVO ebenso.
- **Völkerrecht wird über seinen innerstaatlichen Rang geführt.** Vertrag mit Zustimmungsgesetz (Art. 59 Abs. 2 GG) → **Rang 5**; allgemeine Regeln (Art. 25 GG) → Rang 5 mit Vermerk des Zwischenrangs. Bei der **EMRK** ist der Görgülü-Vermerk (BVerfGE 111, 307: Auslegungsleitlinie für die Grundrechte) **Pflicht**.
- **Nicht-bindende Instrumente bekommen keinen Rang** (UN-GA-Resolutionen, OECD-Empfehlungen, Policy-Papiere) — und in der Regel auch keinen `[!recht]`-Callout; sie werden mit normalem Inline-Locator belegt.

Kanonische Normkategorie je Rang: 1 `EU-Primärrecht` · 2 `EU-Sekundärrecht — Verordnung` · 3 `EU-Richtlinie` · 4 `Verfassungsrecht` · 5 `Bundesgesetz` / `Staatsvertrag der Länder` / `Völkerrechtlicher Vertrag` · 6 `Landesgesetz` / `Landesrecht`.

### Wiki-MCP-Server
Das Wiki lässt sich zusätzlich als lokaler MCP-Server einbinden: read-only, Kommunikation über stdio, kein Netzwerk-Port und kein Zugriff von außen. Acht Tools:

| Tool | Zweck |
|---|---|
| `wiki_info` | Kennzahlen und Konfiguration des Wikis |
| `search_wiki` | Volltextsuche über alle Wiki-Seiten, nach Relevanz sortiert; `total` nennt die Zahl aller Treffer |
| `get_page` | Eine Seite mit Frontmatter und Inhalt |
| `get_norm` | Normknoten zu einer Normreferenz |
| `get_relations` | Typisierte Beziehungen einer Seite aus `relationen:`, in beide Richtungen |
| `get_backlinks` | Eingehende Wikilinks einer Seite |
| `list_unverified` | Seiten ohne `verifiziert:`-Feld |
| `list_stale` | Seiten mit veraltetem `rechtsstand:` |

Einrichtung und Details in `docs/de/08-mcp-server.md`.
