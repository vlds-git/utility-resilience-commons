# Release process

Only the maintainer creates releases.

## Checklist

1. All pull requests for the release are merged into `main`, and the `verify` workflow is green.
2. Each changed package has a bumped version in its `README.md`, its architecture document file name and `catalog.json`.
3. `review/REVIEW.md` in each changed package and [`docs/review-record.md`](review-record.md) state the IT and OT review status for this version.
4. `CHANGELOG.md` has a dated section for the release.
5. Edition records go in `releases/vX.Y.Z/` (validation report, scope, executive summary, as Markdown).
6. Regenerate the tree manifest, then commit:
   ```bash
   git ls-files -z | grep -zv '^SHA256SUMS.txt$' | sort -z | xargs -0 sha256sum > SHA256SUMS.txt
   ```
7. Tag and push:
   ```bash
   git tag -a vX.Y.Z -m "Utility Resilience Commons vX.Y.Z"
   git push origin main vX.Y.Z
   ```
8. Create the GitHub Release from the tag. Attach the PDF editions and a `SHA256SUMS-assets.txt` for them:
   ```bash
   gh release create vX.Y.Z dist/*.pdf dist/SHA256SUMS-assets.txt \
     --title "vX.Y.Z" --notes-file releases/vX.Y.Z/RELEASE_NOTES.md
   ```

## Why the PDFs are release assets

Binary PDFs change completely on every edition, so they bloat Git history. Attaching them to the GitHub Release keeps them downloadable, tied to the tag and verifiable by checksum, while the Markdown sources stay versioned in the tree.

## Fixing a mistake after release

Never move or delete a published tag. Publish a patch release (`vX.Y.Z+1`) with the correction recorded in `CHANGELOG.md`. The only exception is sensitive content: see [SECURITY.md](../SECURITY.md).
