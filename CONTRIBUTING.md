# Contributing to Aleftav

Thank you for helping. Aleftav exists to help people read and study God's Word in the languages it was
written in. Contributions that serve that purpose carefully are welcome.

## Before you start

Read [CLAUDE.md](CLAUDE.md). It has the project layout, the data formats and the **scope rules**:

- English, Hebrew, Aramaic and Greek only.
- Public-domain or openly licensed sources only.
- Extra-biblical books stay separate from Scripture.
- No new books without the maintainer's approval.

Please open an issue to discuss anything larger than a fix before you write it.

## Setting up

```bash
git clone https://github.com/EthicSyber/aleftav && cd aleftav
python3 -m venv .venv && . .venv/bin/activate
pip install -e . build twine pytest       # also installs the published data packages
./start.sh                                # the website, from your checkout
```

To change the data itself, build it locally into `./data` (see the README's Development section). A
local `./data` takes priority over the installed packages.

## Checks before a pull request

```bash
PYTHONPATH=src python3 -m pytest tests
node --check src/aleftav/web/app.js && node --check src/aleftav/web/spell.js
python3 -m build --outdir /tmp/dist .
```

For website changes, also check in a browser:

- desktop and phone widths
- light and dark themes
- the browser console shows no errors

Add a screenshot to the pull request.

To preview the documentation website: `pip install -r docs/requirements.txt && mkdocs serve`.

If you change the Python API or a command, update [docs/python-reference.md](docs/python-reference.md) or
[docs/command-line.md](docs/command-line.md), and re-run the examples you touched.

## Reporting text problems

If a verse, word, gloss or transliteration looks wrong, please include:

- the reference (`Gen 1:1`)
- the word or phrase
- what you expected, and your source for it

Much of the data comes from upstream projects. Some errors are best fixed there, such as
[STEPBible-Data](https://github.com/STEPBible/STEPBible-Data). We'll help find the right place.

## Tone

Be kind and patient with each other. Discuss differences of interpretation or tradition respectfully;
the project describes traditions neutrally and doesn't take sides on them.

## License

By contributing you agree that your code is released under the MIT License. Data contributions must be
public domain or under a license compatible with the package they go into (see [NOTICE.md](NOTICE.md)).
