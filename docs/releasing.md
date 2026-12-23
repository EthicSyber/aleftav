# Releasing Aleftav to PyPI

Aleftav is four packages on PyPI:

| Package | How it's published | How often |
|---|---|---|
| `aleftav-bible`, `aleftav-parsha`, `aleftav-extra` | From your computer, with `twine` | Only when the data changes (rarely) |
| `aleftav` (the program) | Automatically by GitHub Actions (`.github/workflows/release.yml`) when you push a version tag | Every release |

The data packages can't be built on GitHub, because the data (about 160 MB) is built locally and isn't
in git.

**Order matters:** `aleftav` depends on the three data packages, so they must be on PyPI first.
Otherwise `pip install aleftav` fails.

---

## One-time setup

### 1. PyPI account

1. Create an account at <https://pypi.org/account/register/> and verify your email.
2. Turn on two-factor authentication. PyPI requires it before you can upload.

### 2. Let GitHub publish `aleftav` (trusted publishing)

1. Go to **<https://pypi.org/manage/account/publishing/>**.
2. Under **Add a new pending publisher**, choose **GitHub**, fill in the form below, and click **Add**.

| Field | Value |
|---|---|
| PyPI Project Name | `aleftav` |
| Owner | `EthicSyber` |
| Repository name | `aleftav` |
| Workflow name | `release.yml` |
| Environment name | `pypi` |

A pending publisher doesn't reserve the name. The first successful upload does. Do the steps below
soon after.

### 3. The `pypi` environment on GitHub

1. Open the repository's **Settings → Environments → New environment**.
2. Name it `pypi` and save.
3. Optional but recommended: under **Deployment protection rules**, tick **Required reviewers** and add
   yourself. Each release then waits for you to click **Approve** before it goes to PyPI.

### 4. An API token for the data packages

1. Go to **<https://pypi.org/manage/account/token/>** and create a token with scope **Entire account**.
   It has to be account-wide the first time, because the projects don't exist yet.
2. Copy it now; PyPI shows it only once. It starts with `pypi-`.

After the first upload you can delete it and create tokens limited to each data project.

---

## First release

### Step 1: upload the data packages, from your Mac

The built files are in `aleftav-pypi-release.zip`, or you can rebuild them:

```bash
cd ~/Developer/aleftav
python3 scripts/stage_data.py
for p in packages/aleftav-bible packages/aleftav-parsha packages/aleftav-extra; do
  python3 -m build --outdir dist "$p"
done
```

Upload only the data packages:

```bash
python3 -m pip install --upgrade twine
python3 -m twine check dist/aleftav_bible-* dist/aleftav_parsha-* dist/aleftav_extra-*
python3 -m twine upload dist/aleftav_bible-* dist/aleftav_parsha-* dist/aleftav_extra-*
```

When twine asks for your API token, paste the `pypi-...` token. (Older twine versions ask for a username
first: type `__token__`, then paste the token as the password.) The 32 MB Bible package takes a minute.

Check that they're there: <https://pypi.org/project/aleftav-bible/>

### Step 2: publish `aleftav` by tagging

Make sure the version in `pyproject.toml` and `src/aleftav/__init__.py` is `0.1.0` (it is) and that
`CHANGELOG.md` is up to date. Then:

```bash
git tag v0.1.0
git push origin v0.1.0
```

Watch the **Actions** tab. The **release** workflow:

1. checks that the tag matches the version in the code;
2. builds and checks the package;
3. publishes it to PyPI (waiting for your approval if you set a reviewer);
4. creates a GitHub release with the files attached.

### Step 3: try it

```bash
pipx install aleftav        # or: python3 -m pip install aleftav
aleftav serve
```

---

## Later releases of the program

1. Bump the version in **both** `pyproject.toml` and `src/aleftav/__init__.py`, for example to `0.1.1`.
2. Add a section to `CHANGELOG.md`.
3. Commit, then tag and push:

```bash
git commit -am "Release 0.1.1"
git push
git tag v0.1.1
git push origin v0.1.1
```

A version can be uploaded to PyPI only once. If something goes wrong after it's published, release a
new version; don't reuse the number.

## Updating the data

When you rebuild the data (for example after STEPBible publishes corrections):

1. Bump the version in that data package's `pyproject.toml`, for example `2026.12.0` → `2027.3.0`.
2. Run `scripts/stage_data.py`, build that package, and `twine upload` it as in Step 1.
3. If the program needs the new data, raise the minimum in the main `pyproject.toml`
   (`"aleftav-bible>=2027.3"`) and release the program as above.

## The website (GitHub Pages)

The website is published at **https://ethicsyber.github.io/aleftav/** by `.github/workflows/pages.yml`.
It copies the web app from `src/aleftav/web` and takes the data from the data packages on PyPI, so the
data never needs to be in git.

**One-time setup:**

1. Open the repository's **Settings → Pages**.
2. Under **Build and deployment → Source**, choose **GitHub Actions**. Don't use "Deploy from a branch":
   the repository's top level isn't a website, and the data isn't in git.
3. Open **Actions → pages → Run workflow**.

After that it updates by itself whenever a push to `main` changes the website. After uploading new data
packages, run it again by hand to pick up the new data.

**The documentation website** is built by the same workflow from the files in `docs/` (with
`mkdocs.yml` and the Sanctuary styling in `docs/stylesheets/sanctuary.css`) and published at
**https://ethicsyber.github.io/aleftav/docs/**. To preview it on your computer:

```bash
python3 -m pip install -r docs/requirements.txt
mkdocs serve          # http://127.0.0.1:8000/aleftav/docs/
```

**Your own domain** (later): in Settings → Pages, enter it under **Custom domain**, and add the DNS
record GitHub shows you at your domain registrar.

## Releasing new parsha data

Example: version 2026.12.1, which added the triennial cycle and special Sabbaths.

```bash
cd scripts && npm install && cd ..                       # once: Hebcal (core, leyning, triennial)
node scripts/gen_parsha.mjs sources/hebcal/parsha_raw.json
python3 scripts/build_extra.py --parsha-only             # -> data/parsha.json
python3 scripts/stage_data.py
python3 -m build --outdir dist packages/aleftav-parsha
python3 -m twine upload dist/aleftav_parsha-2026.12.1*
```

Upload the data **before** tagging a program release that requires it (`aleftav-parsha>=2026.12.1` in
`pyproject.toml`). Otherwise `pip install aleftav` can't find it. Then run the pages workflow again, so the
website picks up the new data.

## If something goes wrong

| Message | Cause |
|---|---|
| `Tag v… does not match pyproject.toml` | The tag and the version in the code differ. Delete the tag (`git tag -d v0.1.0 && git push origin :v0.1.0`), fix the version, tag again |
| `invalid-publisher` or `Trusted publishing exchange failure` | The pending publisher on PyPI doesn't match exactly: check the owner, repository, `release.yml` and `pypi` |
| `File already exists` | That version is already on PyPI. Bump the version |
| `pip install aleftav` can't find `aleftav-bible` | The data packages weren't uploaded first (Step 1) |
| `403 Forbidden` from twine | The token is wrong or expired, or it's limited to a different project |
