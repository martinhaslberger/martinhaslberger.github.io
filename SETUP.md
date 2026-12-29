# Website – Pflege & Einrichtung

## Was du bearbeitest

| Datei | Inhalt |
|---|---|
| `content/index.md` | Startseite: Foto, Name, Kernsatz (`tagline`), About-Text |
| `content/projects.md` | Projekte und Forschungsthemen |
| `content/cv.md` | Lebenslauf (Tabellen: Jahr \| Eintrag) |
| `content/publications.md` | Vorträge & Poster; die Publikationsliste fügt `{{ publications }}` automatisch ein |
| `content/imprint.md` | Legal notice & privacy |
| `content/blog/*.md` | Blogbeiträge |
| `config.toml` | Name, Profil-Links (runde Icons), Menü, ORCID, Publikations-Einstellungen |
| `assets/` | Bilder, Schriften, `style.css` (Farben und Schriftgrößen oben unter `:root`) |

Alles andere (`build.py`, `template.html`, `.github/`) musst du normalerweise nicht anfassen.
Der Ordner `site/` wird automatisch erzeugt – dort nichts von Hand ändern.

Jede Markdown-Datei beginnt mit einem kurzen Kopf:

```
---
title: Seitentitel
description: Ein Satz für Suchmaschinen (optional)
---
```

Ein grauer Einleitungssatz: Absatz schreiben und in die nächste Zeile `{: .lede }` setzen.

## Vorschau auf dem eigenen Rechner

Einmalig: `python3 -m pip install markdown`

Danach nach jeder Änderung:

```bash
python3 build.py
```

und `site/index.html` im Browser öffnen. (`python3 build.py --offline` nutzt die zuletzt geladenen Publikationen.)

## Blogbeitrag schreiben

1. `content/blog/_example-post.md` kopieren, z. B. als `content/blog/outcome-switching.md`
   (Dateien mit `_` am Anfang werden ignoriert).
2. `title`, `date` (JJJJ-MM-TT), `description` und Text ausfüllen.
3. `python3 build.py` – der Beitrag erscheint in der Übersicht.

Der Menüpunkt „Blog“ erscheint automatisch, sobald es mindestens einen Beitrag gibt.

## Publikationen

Nur Zeitschriftenartikel (keine Preprints). Werden bei jedem Build aus OpenAlex geholt (über die ORCID in `config.toml`) und in
`publications_cache.json` zwischengespeichert. Ist OpenAlex nicht erreichbar, wird dieser Stand verwendet.

In `config.toml` unter `[publications]`:
- `exclude` – falsch zugeordnete Arbeiten ausblenden (OpenAlex-ID)
- `show_filters` – Themen-Filter über der Liste ein-/ausblenden (`true`/`false`)
- `tags` – Themen für den Filter
- `tagged` – Tags fest per DOI; neue Publikationen bekommen Tags über die Stichwörter in `rules`
- `notes` – Zusätze wie „shared first authorship“

## Änderungen veröffentlichen

Die Seite ist live unter https://martinhaslberger.github.io (Repository `martinhaslberger/martinhaslberger.github.io`).
Für jede Änderung: Datei bearbeiten → committen → pushen:

```bash
git add -A && git commit -m "Update CV" && git push
```

GitHub baut die Seite selbst (bei jedem Push und jeden Montag, dann mit aktuellen Publikationen).
Manuell anstoßen: Actions → „Deploy“ → „Run workflow“.

Optional: Settings → Secrets → Actions: `OPENALEX_MAILTO`, `OPENALEX_API_KEY`.

Hinweis: Das Repository nutzt das SHA-256-Format; deshalb holt der Workflow den Code mit `git` statt mit `actions/checkout`.

## Services-Seite (vorerst offline)

Der Entwurf liegt in `drafts/services.md` und wird weder gebaut noch hochgeladen (`drafts/` steht in `.gitignore`).
Zum Aktivieren: Datei nach `content/` verschieben und in `config.toml` unter `[menu]` die Zeile
`Services = "services"` ergänzen. Mit Services ist ein vollständiges Impressum mit ladungsfähiger Anschrift nötig.
