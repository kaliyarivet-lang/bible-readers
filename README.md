# Bible Readers

Three complete Bible readers, prepared for the repository [kaliyarivet-lang/bible-readers](https://github.com/kaliyarivet-lang/bible-readers) and a shared GitHub Pages website.

| Reader | Text and translation | Source folder |
| --- | --- | --- |
| **Miqra** | Sefaria Hebrew Bible with King James English | `apps/hebrew/` |
| **Koine** | Greek New Testament with Catholic Douay–Rheims English | `apps/new-testament/` |
| **Septuaginta** | Brenton Greek Septuagint with Brenton English | `apps/lxx/` |

Each reader includes its complete reading data, dictionaries, fonts, source credits, and original application documentation. Word study stays on the reading screen. Verse and chapter bookmarks, reading position, text size, and theme preferences are stored in the current browser.

## Put this package on GitHub

**Start with [Upload to GitHub](docs/UPLOAD-TO-GITHUB.md).** GitHub Desktop on a computer is recommended for this collection: its published website contains 2,595 files totaling roughly 366 MB before compression, plus the source package's documentation and build scripts. No terminal commands are required:

1. Download and extract the ZIP, then open its enclosing `bible-readers` folder.
2. Clone `https://github.com/kaliyarivet-lang/bible-readers.git` in GitHub Desktop.
3. Copy the extracted `bible-readers` folder's **contents** into the cloned repository folder, including `.github`. `README.md` and `apps` should be directly inside the clone.
4. Commit the files and push to GitHub.
5. In the repository, set **Settings → Pages → Source → GitHub Actions**.
6. If the initial run failed or no deployment appears, open **Actions → Publish Bible Readers → Run workflow**, choose **main**, and start the run after Pages is configured.

This is a source package ready for you to upload. Uploading the ZIP file by itself does not create the readers: the repository needs the extracted folders, including their Bible text, dictionary, and font files.

Once publishing succeeds, GitHub's Pages settings show the live address. The expected project address is `https://kaliyarivet-lang.github.io/bible-readers/`; it becomes available only after deployment. The homepage opens the Hebrew, New Testament, and LXX readers in their own folders. GitHub Pages publishing for this public repository creates a publicly accessible website. See [GitHub's Pages instructions](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).

## What changed for the shared website

The readers load data, fonts, scripts, and styles relative to their own directories, so they work beneath `/bible-readers/` and other base paths. Each has an **All readers** link to the shared homepage.

Their web manifests have relative `start_url` and `scope` values. The `id` member is omitted so each browser uses that reader's distinct resolved start URL as its identity. This prevents the three phone shortcuts from sharing the same origin-root identifier.

Bookmark export and import controls are available in the Bookmarks view. Imports add bookmarks to the existing collection. See [Moving your bookmarks](docs/BOOKMARKS.md), especially when moving from one of the original ChatGPT Site addresses.

The Hebrew reader retains the Sefaria-style Miqra Frank fonts and colored enlarged qamatz qatan and ḥataf qamatz. Bible wording, lexical data, morphology, and source attribution remain those of the original readers. The LXX panel still distinguishes possible grammatical analyses, limited hints, and missing analyses. [Changes](docs/CHANGES.md) describes the portability work; [source versions](docs/source-versions.json) records the starting commits.

## Repository layout

| Path | Purpose |
| --- | --- |
| `apps/hebrew/`, `apps/new-testament/`, `apps/lxx/` | Complete reader projects; each `dist/` contains its ready-to-serve application |
| `landing/` | The shared Bible Readers homepage |
| `shared/bookmark-transfer.mjs` | Canonical bookmark backup/import module |
| `scripts/build_site.py` | Assembles the homepage and all three readers |
| `scripts/validate_portable.py` | Checks the portable output and JavaScript |
| `.github/workflows/pages.yml` | Publishes the assembled website on a push to `main`, or a manual run |
| `docs/` | Upload instructions, bookmark migration, and source versions |
| `dist/` | Generated website output; recreated by the build |

The build copies the shared bookmark module into each published reader. Included per-reader copies also allow an individual application's `dist/` folder to be served independently. Preserve the text data, fonts, source notices, and reconstruction scripts when moving a reader.

## Local development

Building uses Python 3's standard library. No npm installation is required. From the repository root:

```sh
python3 scripts/build_site.py
python3 -m http.server 8000 --directory dist
```

Open `http://localhost:8000/`. Serve through HTTP so the browser can fetch chapter and dictionary files. The readers do not promise offline reading.

For the validation checks, install Node.js as well, then run:

```sh
python3 scripts/validate_portable.py
```

For a local check under the same kind of prefix used by GitHub Pages:

```sh
python3 scripts/build_site.py --output dist/bible-readers
python3 scripts/validate_portable.py --output dist/bible-readers
python3 -m http.server 8000 --directory dist
```

Then open `http://localhost:8000/bible-readers/`. The regular GitHub workflow uses the default build output.

## Sources and licenses

The application code and shared homepage are MIT licensed; see [LICENSE](LICENSE). Bible texts, dictionaries, morphological data, fonts, and their source packages retain their own licenses. The Hebrew font derivative includes its original font license and modification source.

Full source details remain with each reader:

- [Hebrew credits](apps/hebrew/dist/data/credits.json) and [license notices](apps/hebrew/dist/licenses/).
- [New Testament credits](apps/new-testament/dist/data/credits.json) and [license notices](apps/new-testament/dist/licenses/).
- [LXX credits](apps/lxx/dist/data/credits.json) and [license notices](apps/lxx/dist/licenses/).
