[🇬🇧 English](README.md) · **🇩🇪 Deutsch**

# LegalLLMWiki

**Ein KI-gepflegtes, juristisch optimiertes Fach-Wiki für Obsidian — mit Zotero-Anbindung und Multi-Agent-Unterstützung.**

Ein KI-Agent baut in deinem Obsidian-Vault ein strukturiertes Wiki auf und hält es aktuell: Quellen liegen in **Zotero**, der Agent zieht sie per **MCP** heran und schreibt kuratierte Wiki-Seiten. Optimiert für Recht — mit Normknoten, Leitentscheidungen, Rechtshierarchie und ECLI/ELI-Identifikatoren.

Das Projekt beruht auf dem **LLM-Wiki-Muster von Andrej Karpathy** (2026) und ist an den **Open Knowledge Format (OKF)**-Standard von Google angepasst — siehe [Grundlagen & Standards](#grundlagen--standards).

## Für wen?

Jurist:innen, Forschende und alle, die ein befragbares Fach-Wiki mit sauberer Quellenanbindung wollen — **unabhängig vom KI-Agenten**.

## Features

- 📚 **Zotero ↔ Obsidian** über MCP (Ingest von Metadaten, Abstract, PDF-Volltext, Annotationen)
- ⚖️ **Juristisch optimiert:** Normknoten, Leitentscheidungen, 6-stufige Rechtshierarchie, `[!recht]`-Callouts, `ecli`/`resource` (ELI/ECLI)
- 🤖 **Multi-Agent:** funktioniert mit **Claude Code, OpenAI Codex, OpenCode und Gemini CLI** (kanonische `AGENTS.md`)
- 🔗 **Graph ohne Triplestore:** Backlinks der Norm-/Urteilsknoten als Abfragepfad
- 🔍 **Belegschicht:** Verifikations-Pass gegen die Quelle (`verify wiki`), `[!unbelegt]`-Markierung unbelegter Aussagen, `verifiziert:`-Feld, Gold-Benchmark der Antwortqualität (`bench wiki`)
- 🖥️ **Wiki-MCP-Server:** lokaler, read-only Zugriff auf das Wiki (Volltextsuche, Normknoten, Backlinks, Pflegeberichte) über stdio, ohne Netzwerk-Port und ohne Schreib-Tool
- 🔎 **Mechanische Prüfwerkzeuge** (`tools/`): struktureller Lint des ganzen Wikis (22 Checks), citekeys gegen Zotero, `resource:`-URIs, Abgleich der Normknoten gegen die amtliche konsolidierte Fassung, Wächter für gestaffelte Anwendbarkeit, Rangprüfung der `[!recht]`-Callouts
- 🧩 **5 Skills:** `wiki-query`, `wiki-verify`, `zotero-skill`, `quellencheck`, `defuddle`
- 📐 **An den OKF-Standard angepasstes Schema** ([Google Open Knowledge Format](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md))

## Quickstart

1. **Obsidian-Vault** anlegen, eigene Ordnerstruktur + Wiki-Ort wählen → [`docs/de/02-obsidian.md`](docs/de/02-obsidian.md)
2. **Framework-Dateien** aus `template/` einsetzen (`AGENTS.md`, `wiki-schema.md`, `index.md`, `log.md`)
3. **Zotero + MCP** verbinden → [`docs/de/03-zotero-mcp.md`](docs/de/03-zotero-mcp.md)
4. **Deinen Agenten** einrichten (Kontextdatei + MCP-Config + Skills) → [`docs/de/04-agenten-einrichtung.md`](docs/de/04-agenten-einrichtung.md)
5. **Loslegen:** `ingest @citekey`, `query wiki: …`, `lint wiki`, `verify wiki`, `bench wiki` → [`docs/de/05-workflows.md`](docs/de/05-workflows.md)

Juristische Besonderheiten: [`docs/de/06-recht-features.md`](docs/de/06-recht-features.md) · Verifikation & Benchmark: [`docs/de/07-verifikation.md`](docs/de/07-verifikation.md) · Wiki-MCP-Server: [`docs/de/08-mcp-server.md`](docs/de/08-mcp-server.md) · Konzept/Architektur: [`docs/de/01-konzept.md`](docs/de/01-konzept.md)

## Repo-Aufbau

```
docs/        Setup-Guide (01–08), je Sprache: docs/de/ + docs/en/
template/    je Sprache template/de/ + template/en/ (AGENTS.md, wiki-schema.md,
             index/log, examples/) · sprachneutral: agent-config/
skills/      5 Skills (je SKILL.md + SKILL.en.md) + Einbindungs-Guide (skills/README.md)
mcp/         Beispiel-MCP-Konfiguration + wiki-mcp/ (lokaler read-only Server)
tools/       Mechanische Prüfwerkzeuge (Wiki-Lint, citekeys, resource-URIs, Normtext-Abgleich, Staffelung, Callout-Ränge)
```

## Hinweise

- **Keine personenbezogenen Daten:** Das Repo enthält nur das generalisierte Framework + gemeinfreie Beispielinhalte. Eigene Inhalte/Zotero-Bibliothek bleiben lokal.
- **Abhängigkeiten:** Zotero 7, [`zotero-mcp`](https://github.com/cookjohn/zotero-mcp) (`npm i -g zotero-mcp`), Node.js (für `npx`-Filesystem-Server); für `defuddle`: `npm i -g defuddle`.

## Grundlagen & Standards

- **LLM-Wiki-Muster** — Das zugrunde liegende Konzept (ein KI-gepflegtes, „kompoundierendes" Markdown-Wissens-Wiki als Schicht zwischen Nutzer und Rohquellen) stammt von **Andrej Karpathy** ([Gist](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)), vorgestellt im April 2026. LegalLLMWiki ist eine für juristische Inhalte spezialisierte, agent-agnostische Umsetzung dieses Musters.
- **Second-Brain-Implementierung** — Die konkrete Wiki-Architektur (Taxonomie Konzepte/Entitäten/Synthese, `index.md`/`log.md`, die Ingest-/Query-/Lint-Skills, Obsidian- und Multi-Agent-Integration) baut auf Nicholas Spisaks Projekt [second-brain](https://github.com/NicholasSpisak/second-brain) auf, angepasst und erweitert für juristische Inhalte.
- **Open Knowledge Format (OKF)** — Das Schema ist an Googles offenen Wissens-Format-Standard angepasst: jede Nicht-Reserved-Seite trägt ein `type`-Feld, `resource` ist das OKF-Asset-URI-Feld (ELI/ECLI/DOI). Spezifikation: [GoogleCloudPlatform/knowledge-catalog · okf/SPEC.md](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md). Details + bewusste Abweichungen im Schema (`template/de/wiki-schema.md`, Abschnitt „OKF-Kompatibilität").
- **Verifikations-Pass (Paper2Agent)** — Die Belegschicht, der Verifikations-Pass und die Zerlegung des Ingests in Sub-Agenten sind dem *test verifier–improver* und der Orchestrator-Architektur aus **Miao, Davis, Zhang, Pritchard & Zou, „Reimagining research papers as interactive and reliable AI agents", Nature (2026), DOI [10.1038/s41586-026-11044-y](https://doi.org/10.1038/s41586-026-11044-y)** nachgebildet; Referenzimplementierung [jmiao24/Paper2Agent](https://github.com/jmiao24/Paper2Agent). Übernommen wurde das Prinzip, dass kein Artefakt ohne Prüfung gegen seine Quelle in den fertigen Bestand gelangt, bewusst nicht die ausführbare Tool-Schicht: juristische Inhalte haben keinen maschinell prüfbaren Wahrheitsmaßstab, geprüft wird deshalb Belegtheit, nicht Richtigkeit.
- **LKIF-Core (juristisches Vokabular)** — Die kontrollierten Vokabulare für die Normfunktion (`normtyp`, Hohfeld-granular: Deontik + Hohfeld'sche Rechtspositionen + Funktionsnormen), die Trennung von Inkrafttreten und Wirksamkeit (`in_kraft`/`wirksam_ab`), die Bindungswirkung von Leitentscheidungen (`bindungswirkung`) sowie die typisierten Modifikations-Relationen (`setzt aus`/`erklärt für nichtig`/`wirkt nach`/`wirkt zurück`) sind an die **LKIF-Core-Rechtsontologie** angelehnt (Module `norm` und `time-modification`). Übernommen wurde bewusst nur das Vokabular, nicht die formale OWL-/SPARQL-Architektur — der Ansatz bleibt Obsidian-nativ. Referenz: [RinkeHoekstra/lkif-core](https://github.com/RinkeHoekstra/lkif-core).

### Juristische Standards & Identifikatoren

Für stabile, dereferenzierbare Quellenangaben (`ecli`- und `resource`-Felder) nutzt das Schema etablierte Rechts-Identifikatoren:

> **Hinweis:** ECLI, ELI und CELEX sind **EU-Standards**; das Schema ist auf das EU- und deutsche Recht abgestimmt. Für andere Jurisdiktionen lassen sich Identifikatoren und Datenquellen entsprechend anpassen.

- **ECLI** — European Case Law Identifier; einheitliche Zitierung von Gerichtsentscheidungen (`ECLI:Land:Gericht:Jahr:Nummer`). Koordinator auf EU-Ebene: EuGH. Referenz: [e-Justice-Portal](https://e-justice.europa.eu/topics/legislation-and-case-law/european-case-law-identifier-ecli_en) · [EUR-Lex](https://eur-lex.europa.eu/EN/legal-content/summary/european-case-law-identifier.html)
- **ELI** — European Legislation Identifier; standardisierte URIs/Metadaten für Rechtsvorschriften. Referenz: [EUR-Lex ELI-Register](https://eur-lex.europa.eu/eli-register/index.html) · [ELI-Hilfe](https://eur-lex.europa.eu/content/help/eurlex-content/eli.html)
- **CELEX** — Dokumentennummern-System von EUR-Lex; in `resource`-URLs für EU-Rechtsprechung verwendet. Referenz: [EUR-Lex](https://eur-lex.europa.eu/)

Genutzte amtliche Datenquellen für `resource`-URIs:

- **EUR-Lex / data.europa.eu** — EU-Recht & -Rechtsprechung (ELI: `http://data.europa.eu/eli/…`, CELEX)
- **gesetze-im-internet.de** — deutsches Bundesrecht, paragraphengenau (z.B. `…/uwg_2004/__5a.html`)
- **recht.bund.de** — deutsches ELI (Bundesgesetzblatt)

## Lizenz

[MIT](LICENSE) © 2026 Markus Oermann
