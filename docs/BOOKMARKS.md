# Move and back up your bookmarks

Each reader saves bookmarks in the current browser on the current device. Your saved reading position and display preferences also stay in that browser.

Bookmarks are separated by website origin (the protocol, hostname, and port), as well as by reader. Moving from an original ChatGPT Site to GitHub Pages gives the readers a different storage location. A GitHub Pages reader cannot read bookmarks saved under the earlier ChatGPT Site address. The export/import controls let you carry a bookmark file between them.

## Export from the address that holds your bookmarks

1. Open the reader at the **same web address, in the same browser and device** where you saved the bookmarks.
2. On a phone, open **Books**. Then select **Bookmarks**.
3. Select **Export bookmarks**.
4. Save the downloaded JSON file somewhere you can find it again.

Export creates a backup of the bookmark list. It leaves the saved bookmarks in the reader.

The export must come from the reader at the old address. Opening the portable copy at a new address cannot access the old address's storage. The original reader links below help you return to the place where existing bookmarks were saved.

### Original reader addresses

| Reader | Original address |
| --- | --- |
| Miqra / Hebrew | <https://miqra-hebrew-reader-mt.mtrollens.chatgpt.site/> |
| Koine / New Testament | <https://koine-new-testament-mt.mtrollens.chatgpt.site/> |
| Septuaginta / LXX | <https://septuagint-reader-mt.mtrollens.chatgpt.site/> |

If you saved bookmarks on your phone, export them on that phone. Opening the same reader on a different computer does not give that computer the phone's browser storage.

## Import into the destination reader

1. Open the destination website and choose the matching reader.
2. Open **Books → Bookmarks** on a phone, or **Bookmarks** in the desktop sidebar.
3. Select **Import bookmarks**.
4. Choose the JSON backup exported from that reader.
5. Check the confirmation and open a saved passage.

The import merges the backup with the existing list and avoids duplicate references. Existing bookmarks remain in place. Use a Hebrew backup with Miqra, a New Testament backup with Koine, and an LXX backup with Septuaginta.

The importer checks the file format and every reference against that reader's catalog. A wrong-reader file, malformed file, or invalid reference is rejected as a whole; the existing list is left unchanged. Read the message and choose the matching exported backup.

The LXX reader preserves lettered verse identifiers and introduction references. Their original IDs are retained in backups, so an Esther addition or Sirach prologue bookmark returns to the same passage.

## What the backup contains

Exported files use names such as `bible-readers-miqra-bookmarks-YYYY-MM-DD.json`, with `koine` or `septuaginta` for the other readers. The date identifies the backup. Keep the file in JSON format.

The backup contains saved chapter and verse references. It does not transfer the reader's font size, theme, current reading position, or Bible text files. Those settings can be chosen separately on the destination reader.

Keep bookmark backups separate from the public repository's application files. The reader's export/import operation works with the file on your device; it does not synchronize bookmarks through a GitHub account.

If browser storage is unavailable, the reader explains that imported changes last only for the current visit. Keep the exported file until you have confirmed that the destination retains the bookmarks after reloading.

## When you keep the same address

Updating the application files at an existing address normally preserves that browser's saved bookmarks. Clearing browser data, using a different browser profile, or changing devices still changes which saved data is available. Exporting a backup gives you a way to restore the list when needed.
