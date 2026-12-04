# How to make this citable (delete this file before the first release)

Nature Communications requires custom code central to the conclusions to be deposited in a
repository that issues a DOI, and cited in the Code Availability statement. GitHub alone is not
enough — a GitHub URL is not archival. Zenodo mints the DOI.

## 1. Push to GitHub

    git init
    git add .
    git commit -m "ARCADE instrument control and analysis code"
    git branch -M main
    git remote add origin https://github.com/<org>/arcade-platform.git
    git push -u origin main

## 2. Connect Zenodo

Sign in to zenodo.org with GitHub, open Settings -> GitHub, and switch the toggle ON for this
repository. Do this **before** creating the release — Zenodo only captures releases made after
the toggle is enabled.

## 3. Create a release

On GitHub: Releases -> Draft a new release -> tag `v1.0.0` -> Publish. Zenodo archives the
repository and issues a DOI within a few minutes.

Zenodo gives two DOIs: a version DOI for `v1.0.0` and a concept DOI that always resolves to the
latest version. **Cite the version DOI in the paper** so the reference is immutable.

## 4. Before you release

- [ ] Complete the author list in `CITATION.cff` so it matches the paper
- [ ] Confirm the licence with Concordia's technology transfer office. MIT is a placeholder;
      the Drop Genie affiliation and the device invention disclosure may constrain what can be
      released and under what terms.
- [ ] Decide whether `data/crosscon-data-raw.csv` ships with the repository. Including it makes
      the carryover analysis runnable end to end, which is the strongest form of reproducibility.
- [ ] Check that no internal IP addresses, hostnames or network paths remain that you would
      rather not publish. The link-local address 169.254.211.193 is harmless but is yours.
- [ ] Run each script once from a clean clone to confirm nothing depends on a file outside it.

## 5. Code availability statement

Replace the placeholders once the DOI exists:

> The instrument-control and analysis code supporting this study is available at
> https://github.com/<org>/arcade-platform and is archived at Zenodo under DOI
> 10.5281/zenodo.XXXXXXX. Opentrons protocols, ESP32 pulse-generator firmware, the CETONI pump
> control server and the droplet carryover analysis pipeline are included.

If you use Bitbucket instead, the same applies except that Bitbucket has no direct Zenodo
integration: export the repository as an archive and upload it to Zenodo manually, then cite
that DOI. GitHub is the lower-friction route.
