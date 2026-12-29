# Vault Context

This vault is the Second Brain of **[YOUR NAME]** ([YOUR FIELD, e.g. "lawyer specializing in media and data protection law"]).

> **Note for adopters:** This file is the agnostic context/instruction file for your AI agent. Codex and OpenCode read it natively as `AGENTS.md`; for Claude Code and Gemini CLI, wire it in via the symlinks `CLAUDE.md`/`GEMINI.md → AGENTS.md` (see `template/agent-config/symlinks.sh`). Replace all `[…]` placeholders with your own details — in particular `[WIKI-FOLDER]` (see below).

## About me

[Short profile: who you are, your field, your focus areas, how you work. The agent reads this section for substantive tasks (texts, proposals, teaching). A detailed profile can optionally live in its own note.]

## Folder structure

You define your folder structure **yourself** — no particular method is prescribed. The LLMWiki needs only **one wiki folder**, whose location you are free to choose. Enter it here and replace every occurrence of `[WIKI-FOLDER]` below with this path:

- **`[WIKI-FOLDER]/`** — contains `wiki-schema.md`, `index.md`, `log.md` as well as all wiki pages (see "LLMWiki" below). Freely chosen, e.g. `Wiki/`, `Resources/`, or `.` (vault root).

All other folders are optional and entirely up to you (e.g. for an inbox, projects, daily notes, archive, attachments). The routines and rules below only apply to the extent that you maintain such folders. One common (but not required) convention is [PARA](https://fortelabs.com/blog/para/).

## Rules for this vault

- Use [[Wikilinks]] to connect notes
- Keep notes atomic: one idea per note where possible (exception: daily summaries)
- Use YAML frontmatter: tags, status (active/completed/paused), date
- File names in normal writing with spaces and capital letters: `Descriptive Name.md`
- Daily notes (if used) in the format `YYYY-MM-DD.md`
- When you create or move files, briefly explain why
- Before you delete or overwrite files, ask first
- Move/archive files only on the user's instruction, not on your own initiative
- When the user says "remember this"/"save this": substantive findings go into the wiki (`[WIKI-FOLDER]/`), vault rules into this `AGENTS.md`, everything else where it fits thematically. When in doubt, ask briefly.

## Session routines

### At session start
If you maintain a folder for unsorted notes (inbox or similar): check it for new entries, show what's there, and offer to file them.

### Context on demand
For questions like "What's current right now?" / "Where did I leave off?": read — to the extent they exist — the most recent daily notes and the active project files to give a briefing.

### At session end
Offer to: (1) note a daily summary (if you keep daily notes), (2) save new findings as wiki/note pages, (3) tidy up anything unsorted.

## LLMWiki

The folder `[WIKI-FOLDER]/` contains an LLM-maintained wiki following the Karpathy LLMWiki pattern. Zotero serves as an immutable raw-data store. The agent writes and maintains all wiki pages autonomously. Technical details in `[WIKI-FOLDER]/wiki-schema.md` — read this file on every ingest.

**Single point of truth:** The LLM wiki is the authoritative knowledge reference of this vault. Other (content-generating) skills consult it before working, use its content with priority, cite it with [[wikilinks]], and propose additions via `ingest`.

### Wiki topic folders
Create your own topic folders under `[WIKI-FOLDER]/` — one folder per field — and enter them here:
`[Topic 1]` · `[Topic 2]` · `[Topic 3]` · …

Your own non-wiki folders are **not** part of the wiki. `Workflows/` is an **infrastructure folder**, not a topic folder: it holds callable procedure pages (`type: wiki-workflow`) that are not covered by thematic evaluations or by the depth standard.

### Ingest triggers

| Command | Behavior |
|---|---|
| `ingest @citekey` | Fetches exactly this Zotero source (metadata, abstract, annotations) and processes it |
| `update wiki` | Bulk ingest: lists all Zotero sources that appear neither on a wiki page nor in `[WIKI-FOLDER]/log.md` and lets the user choose (see *Bulk comparison*) |
| `update wiki: [topic]` | Searches Zotero for this topic/tag, processes all hits |
| `lint wiki` | Checks wiki integrity with severity classification — details in `wiki-schema.md` |
| `query wiki: [question]` | Searches `[WIKI-FOLDER]/` (index + grep), synthesizes an answer with [[Wikilinks]], offers a synthesis page |
| `verify wiki [page\|topic\|last ingest]` | Verification pass: a fresh subagent checks every statement against its source passage, flags unsubstantiated ones, removes hard fails |
| `bench wiki` | Runs the gold benchmark from `[BENCHMARK-LOCATION]/benchmark.md` (knowledge questions and out-of-scope questions) |
| `workflow: [name]` | Reads the workflow page `[WIKI-FOLDER]/Workflows/Workflow - [name].md` and works through it step by step |

### Bulk comparison (`update wiki`)

What counts is the **comparison of citekeys, not a cut-off date**. A date taken from `log.md` also moves forward with lint and verification entries; sources that reached Zotero earlier and had not yet been processed then go unnoticed.

1. Fetch all Zotero entries via the local API (`http://localhost:23119/api/users/0/items`, in pages of 100) and read the `citationKey` field. Skip attachments, notes, and annotations.
2. Subtract every entry whose citekey appears as a **whole word** on a wiki page or in `log.md`. Partial matches do not count (`doePlatform` is not `doePlatform2024`).
3. List the remainder, newest first: title, type, full text yes/no. With a large legacy library, name only the additions since the wiki was started and give the rest as a count.
4. The user chooses. **No ingest without a selection.** Record deselected sources in `log.md` as `[skipped] @citekey` so that they do not come up again.

Sources that `log.md` does not record by citekey (newsletters by calendar week, for instance) are not covered by this comparison. Define a separate criterion for them.

### Ingest workflow (always the same, regardless of the trigger)
1. Read `[WIKI-FOLDER]/wiki-schema.md`
2. Zotero MCP server (native endpoint `http://127.0.0.1:23120/mcp`): metadata + abstract via `get_item_details` (or `get_item_abstract`); full text via `get_content` (`mode: "complete"` = entire document, no `page` parameter); annotations via `get_annotations`. For `ingest @citekey`: first `search_library` with q=citekey → `itemKey`, then `get_item_details`.
3. **Check the full-text precondition (abort criterion).** Does `get_content` actually return text? **An existing PDF attachment is not enough** — a scan without an OCR layer returns zero characters yet looks provided in the attachment list. The same goes for an HTML snapshot that merely holds a catalogue, publisher, or shop page. Counter-check: `pdftotext -q <file> -`. If it is a scan: **halt the ingest** and offer OCR. If no full text is obtainable: **warn explicitly and obtain a decision**; do not quietly write from metadata (details in `wiki-schema.md`, section *Full-Text Precondition for Ingest*)
4. Read `[WIKI-FOLDER]/index.md` — check existing wiki pages
5. Identify affected concepts/entities, determine topic folders
6. Write/update wiki pages (max. ~15 per ingest), set [[Wikilinks]] and **set locators**: a `Beleg:` line inside the `[!recht]` callout for legal statements, otherwise an inline locator `(@citekey, S. N)`
7. **Verification pass:** a fresh subagent checks every statement against its source passage, flags unsubstantiated statements with `[!unbelegt]`, removes hard fails, and sets `verifiziert:` when the finding is clean (details in `wiki-schema.md`)
8. Update `[WIKI-FOLDER]/index.md`: descriptions of at most 160 characters, **replace existing entries rather than extending them**
9. Append an entry to `[WIKI-FOLDER]/log.md`

For large ingests (more than 3 sources, or a single source with more than ~50 pages of full text), decompose the workflow into sub-agents with a JSON handoff instead of loading everything into one context window (section *Ingest Decomposition* in `wiki-schema.md`).

### Evidence discipline
Every core statement carries its own locator: a `Beleg:` line inside the `[!recht]` callout for legal statements (`Beleg: @citekey S. 142 Rn. 18`), otherwise an inline locator at the end of the sentence (`(@citekey, S. 14)`). If a statement rests directly on the norm text, the norm reference in the callout suffices. The verification pass then checks every statement against its source passage. **What is checked is supportedness, not correctness.** Statements that fail the check and cannot be corrected are flagged with `[!unbelegt]` rather than silently kept; invented ECLIs, norm designations, citations, or citekeys are removed. Details in `wiki-schema.md`.

### New topic folders
Create a new folder when a source cannot be sensibly assigned to any existing folder (at least 2–3 concepts). Then: create the hub file `[topic].md`, add the folder to the topic list in `wiki-schema.md`, to `index.md`, and to this `AGENTS.md` list, and document it in `log.md`. For borderline cases, check briefly with the user.

### Token budget
If the context limit is foreseeably about to be reached: document the state in `log.md` with `[interrupted after N sources, N pending]` and inform the user. Unprocessed sources reappear by themselves in the *bulk comparison* of the next session.

### Wiki page marker
All wiki pages have `type: wiki-page` in the frontmatter. Source-overview pages from the Zotero import template (`tags: [literatur]`) are **not** wiki pages.

### Norm nodes and landmark decisions
Leading norms (articles/sections) and landmark decisions get their own anchor pages (`wiki-category: entitaet`, with `rang:`; for judgments additionally `ecli:`). Concept pages link to these nodes instead of merely naming norms in the running text — the backlinks replace the SPARQL query of a classic knowledge graph. When ingesting legal sources: list the affected norms/judgments in the frontmatter fields `normen:`/`urteile:`/`rechtsgebiet:` and link to existing norm nodes. If the node is missing and the norm is cited in ≥3 pages → create the node. Relationships use a typed relation vocabulary (transposes / supersedes / specifies / applies — details in `wiki-schema.md`). **Never invent an ECLI.** Anchor pages additionally carry `behandelt:` (what the page *is about* — exactly one value, separating node from citation), `relationen:` (the typed edges as a machine-readable projection of the prose; negations produce no edge) and `resource_element:` (element anchor inside the act — element-precise, **not** amendment-proof).

**Law entities are anchor pages too**. Not only individual norms but also the page for the act as a whole (DSGVO, MStV, NetzDG …) carries `rang:` and `behandelt:`; the rank follows the act (EU regulation 2 · EU directive 3 · federal act and inter-state treaty 5), and `resource_element:` stays empty. **No rank** despite `wiki-category: entitaet`: persons, institutions (including courts and authorities), technical specifications and above all **non-binding instruments** (guidelines, codes of practice, position papers, press codes, UN GA resolutions) as well as foreign law.

### Legal hierarchy annotation
Legally grounded statements are annotated with a `[!recht]` callout (placed *below* the statement). Format: `⚖️ Rank [N] ([norm category]) · [court/norm] → [reference]`. The rank follows the norm, not the court (6-level hierarchy table in `wiki-schema.md`). Set this only for concrete norms/decisions — not for general scholarly opinions.

**Three rules that corpora most often get wrong in practice:**
- **Never put the court in the parentheses.** The norm category goes there. This holds even where a national court applies Union law: a Federal Court of Justice judgment on Art. 82 GDPR is **rank 2**, not rank 5 — and so is an Austrian Supreme Court judgment on the GDPR.
- **International law is ranked by its domestic rank.** Treaty with an act of approval (Art. 59(2) Basic Law) → **rank 5**; general rules (Art. 25 Basic Law) → rank 5 with a note on the intermediate rank. For the **ECHR** the Görgülü note (BVerfGE 111, 307: interpretive guideline for fundamental rights) is **mandatory**.
- **Non-binding instruments get no rank** (UN General Assembly resolutions, OECD recommendations, policy papers) — and as a rule no `[!recht]` callout either; support them with an ordinary inline locator.

Canonical norm category per rank: 1 `EU-Primärrecht` · 2 `EU-Sekundärrecht — Verordnung` · 3 `EU-Richtlinie` · 4 `Verfassungsrecht` · 5 `Bundesgesetz` / `Staatsvertrag der Länder` / `Völkerrechtlicher Vertrag` · 6 `Landesgesetz` / `Landesrecht`.

### Wiki MCP server
The wiki can additionally be exposed as a local MCP server: read-only, communication over stdio, no network port and no outside access. Eight tools:

| Tool | Purpose |
|---|---|
| `wiki_info` | Key figures and configuration of the wiki |
| `search_wiki` | Full-text search across all wiki pages, sorted by relevance; `total` gives the number of all hits |
| `get_page` | A single page with frontmatter and content |
| `get_norm` | Norm node for a norm reference |
| `get_relations` | Typed relations of a page from `relationen:`, in both directions |
| `get_backlinks` | Incoming wikilinks of a page |
| `list_unverified` | Pages without a `verifiziert:` field |
| `list_stale` | Pages with an outdated `rechtsstand:` |

Setup and details in `docs/en/08-mcp-server.md`.
