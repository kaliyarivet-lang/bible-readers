# Changes in the portable GitHub edition

This package starts from the three published reader commits recorded in [source-versions.json](source-versions.json). It combines their complete source projects into one repository and prepares a shared website.

## Collection homepage and publishing

- Added a Bible Readers homepage with links to Miqra, Koine, and Septuaginta.
- Arranged complete reader projects under `apps/hebrew/`, `apps/new-testament/`, and `apps/lxx/`.
- Added a Python standard-library build that assembles the homepage and three readers into `dist/`.
- Added a GitHub Pages workflow for pushes to `main` and manual runs.
- Included source versions, upload instructions, and bookmark migration instructions.

These are downloadable source files. A repository upload and successful Pages workflow are required to publish them on GitHub.

## Reader portability

Data, font, stylesheet, script, manifest, icon, and internal credit links are relative to each reader's own directory. The same reader can therefore work under a collection path such as `/bible-readers/hebrew/` or directly under `/hebrew/`.

Each reader has an **All readers** link to the collection homepage.

The manifests use `start_url: "./"` and `scope: "./"`. The `id` member is deliberately omitted, so the resolved start URL supplies a distinct identity for each reader. A relative `id` would instead be resolved against the start URL's origin; setting all three IDs to `"./"` would give them the same identifier. See [MDN's manifest ID reference](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Manifest/Reference/id).

## Bookmarks

Added bookmark export/import controls to the Bookmarks view. They use a shared module while retaining separate reader identities and the existing storage prefixes. Imports add valid references without removing existing saved passages.

Lettered LXX verse keys remain strings throughout routing and backups. Moving bookmarks from an older address requires exporting from the browser and address where they are stored; see [BOOKMARKS.md](BOOKMARKS.md).

## Navigation correction

Corrected the previous-chapter boundary logic where needed. For example, going backward from Exodus 1 now opens Genesis 50. The previous-book selection no longer falls through into the next-book check.

## Text and study content

Bible wording, translations, reading data, dictionary entries, morphology records, fonts, and their attribution files remain the source material of the original readers. The Hebrew reader retains the modified Miqra Frank color and plain fonts, enlarged colored qamatz qatan, and colored ḥataf qamatz. The font's modification source archive remains included.

The original study limitations remain applicable. In particular, the LXX grammatical panel supplies form-based candidate analyses, preserves alternatives and limited hints, and labels missing analyses. Portability changes do not add contextual disambiguation or infer missing lexical information.
