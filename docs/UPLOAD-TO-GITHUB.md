# Upload the readers to your GitHub repository

Destination: [kaliyarivet-lang/bible-readers](https://github.com/kaliyarivet-lang/bible-readers).

These instructions use GitHub Desktop on a computer. It is the recommended way to transfer this collection: the published website contains 2,595 files totaling roughly 366 MB before compression, and the source package also contains documentation and build scripts. The steps transfer the complete readers and set up a shared website without terminal commands.

## 1. Extract the download

Download the supplied ZIP, then use **Extract All** on Windows or open the ZIP in Finder on macOS.

Open the extracted enclosing folder named `bible-readers`. Inside it, you should see `README.md`, `apps`, `landing`, `shared`, `scripts`, `docs`, and `.github` at the same level. These are the contents you will copy into your repository.

The ZIP is a delivery container. Extract it before copying files into GitHub. The readers need the complete text, dictionary, and font folders; three HTML files alone cannot supply the reading library.

## 2. Clone your existing repository

Install [GitHub Desktop](https://desktop.github.com/) and sign in to the GitHub account that owns the repository.

1. In GitHub Desktop, open **File → Clone Repository**.
2. Select the **URL** tab.
3. Paste `https://github.com/kaliyarivet-lang/bible-readers.git`.
4. Choose a convenient local folder and click **Clone**.
5. Open the resulting `bible-readers` folder in Explorer or Finder.

This uses the repository you already created. GitHub's [cloning instructions](https://docs.github.com/en/desktop/adding-and-cloning-repositories/cloning-and-forking-repositories-from-github-desktop) describe the same workflow.

## 3. Copy the extracted contents into the clone

Copy everything **inside the extracted `bible-readers` folder** into the cloned repository's `bible-readers` folder. The two folders share a name, but serve different purposes: one holds the download, and the other is connected to GitHub. `README.md` and `apps` should appear directly inside the clone, without another `bible-readers` folder between them and the repository root.

Include **`.github/workflows/pages.yml`**. It is the file that tells GitHub how to publish the website. A folder beginning with a dot may be hidden in your file manager. On macOS, **Command–Shift–Period** shows hidden files; Windows Explorer offers **View → Show → Hidden items**.

Keep the clone's existing `.git` directory in place. It records the repository's history and connection to GitHub. The supplied package does not include a `.git` directory.

If the repository already contains your own files, review replacements as you copy. All three readers belong together under `apps/`:

| Folder to see in the clone | Reader |
| --- | --- |
| `apps/hebrew/dist/` | Hebrew Bible |
| `apps/new-testament/dist/` | New Testament |
| `apps/lxx/dist/` | Septuagint |

Keep the bundled data, font source archive, license notices, and source documentation. The generated top-level `dist/` website is produced by the workflow; you do not need to create it yourself.

## 4. Commit and push

Return to GitHub Desktop. The **Changes** view should show the new files.

1. Enter a summary such as **Add portable Bible readers**.
2. Commit the changes to **main**.
3. Select **Push origin**, or **Publish branch** if Desktop offers that for the first push.
4. Open the repository on GitHub and check that `apps`, `landing`, `shared`, `scripts`, and `.github/workflows/pages.yml` are present.

A normal commit and push preserves the repository's history. The source files are now stored in your repository, even before the reading website is enabled.

## 5. Enable GitHub Pages

In the GitHub repository:

1. Open **Settings**.
2. Open **Pages** in the sidebar.
3. Under **Build and deployment**, set **Source** to **GitHub Actions**.

The included workflow assembles the homepage and copies all three readers into their published folders. GitHub's [publishing-source documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) explains this setting.

The Pages website for this public repository will be public. The GitHub edition reads bundled files and does not require ChatGPT sign-in.

## 6. Run the first publication

A push to `main` starts the workflow automatically. If the first push occurred before you enabled Pages, the initial run may fail. After setting Pages Source to GitHub Actions, follow these steps if that run failed or no deployment appears:

1. Open the repository's **Actions** tab.
2. Select **Publish Bible Readers**, the workflow defined in `.github/workflows/pages.yml`.
3. Select **Run workflow**.
4. Choose **main** and start the run.
5. Wait for the build and deployment to succeed.
6. Return to **Settings → Pages** and use the displayed website link.

The workflow supports manual runs through `workflow_dispatch`, as described in [GitHub's manual-run instructions](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow).

For this repository, the expected homepage is `https://kaliyarivet-lang.github.io/bible-readers/`. This is the expected destination after publication; downloading or extracting this package alone does not publish it.

## 7. Open the readers and move bookmarks

The homepage has a button for each reader. Each reader's **All readers** link returns to that homepage.

Open a reader, select a passage, and tap a word to confirm that the text and dictionary load. Then follow [Moving your bookmarks](BOOKMARKS.md) to bring saved passages from another address or device.

Future edits can be committed and pushed through GitHub Desktop. The workflow publishes changes pushed to `main`.

## Optional command-line transfer

If you prefer Git, clone the existing repository:

```sh
git clone https://github.com/kaliyarivet-lang/bible-readers.git
cd bible-readers
```

Copy the extracted package contents into this folder, including `.github`, while preserving the clone's `.git` directory. Then:

```sh
git add .
git commit -m "Add portable Bible readers"
git push -u origin HEAD:main
```

If the repository has changed since your clone, synchronize and review those changes before pushing. The instructions use an ordinary push so existing remote history is preserved. Complete the **Settings → Pages → GitHub Actions** step in the browser as above.

## If the site does not open correctly

| Symptom | Check |
| --- | --- |
| No workflow appears in Actions | `.github/workflows/pages.yml` must be in the repository's default branch. |
| The first workflow fails during Pages configuration | Set Pages Source to GitHub Actions, then run the workflow again. |
| The homepage is missing | Check that the workflow completed and that the package was copied into the repository root. |
| A chapter or dictionary does not load | Check that the reader's complete `dist/data/` folder was committed. |
| Fonts or colored Hebrew vowels are missing | Check the reader's `dist/assets/` folder and preserve its font files. |
| Your old bookmarks are not listed | Open the old address in the browser where they were saved, then follow the export/import instructions. |
