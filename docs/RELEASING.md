# Releasing

A release is a tag. Pushing it runs `.github/workflows/release.yml`, which
builds the .deb, runs the capability launcher test, installs it, and publishes
a GitHub release with the .deb, `SHA256SUMS` and the notes file.

- A tag with a dash (`v0.3.0-rc1`) is a **pre-release**.
- A plain tag (`v0.3.0`) is a **full release**, marked latest.
- The tag must match `__version__` in `djr_a6_autotune/__init__.py`
  (`v0.3.0-rc1` = `0.3.0rc1`, `v0.3.0` = `0.3.0`), and
  `packaging/release-notes/<tag>.md` must exist. Otherwise nothing is published.

## A pre-release

```sh
git fetch origin mill-test
git tag v0.3.0-rc1 origin/mill-test
git push origin v0.3.0-rc1
```

## Making it the release

Once it has run on the machine:

1. On the branch: `__version__ = "0.3.0"`, copy
   `packaging/release-notes/v0.3.0-rc1.md` to `v0.3.0.md` and drop its
   "untested" warning, and date the CHANGELOG section. Commit and push.
2. `git tag v0.3.0 && git push origin v0.3.0`.

The .deb is built again with version `0.3.0`, which dpkg counts as newer
than `0.3.0~rc1`, so `apt install ./djr-a6-autotune_0.3.0_amd64.deb` upgrades
a PC that has the pre-release.

If you only want the pre-release shown as a full release, with no rebuild:
`gh release edit v0.3.0-rc1 --prerelease=false --latest`.

Merging into `main` is a separate step, and it is yours to decide.
