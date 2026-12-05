# doi-card

Give it a DOI, get a citation card.

One command turns a DOI into the block of source information you need when you
write about a paper: authors, journal, year, volume and pages, the licence, the
Crossref citation count, a ready-made APA reference, a Vancouver reference, and
a one-line credit you can drop under a video or a slide.

```
$ python3 doi_card.py 10.1126/science.1225829
### A Programmable Dual-RNA–Guided DNA Endonuclease in Adaptive Bacterial Immunity

- **Authors:** Jinek, M., Chylinski, K., Fonfara, I., Hauer, M., Doudna, J. A., & Charpentier, E.
- **Journal:** Science
- **Year:** 2012
- **Volume / issue / pages:** 337 / 6096 / 816-821
- **Type:** journal-article
- **Publisher:** American Association for the Advancement of Science (AAAS)
- **Cited by (Crossref):** 16537
- **DOI:** https://doi.org/10.1126/science.1225829

**APA:** Jinek, M., Chylinski, K., Fonfara, I., Hauer, M., Doudna, J. A., & Charpentier, E. (2012). A Programmable Dual-RNA–Guided DNA Endonuclease in Adaptive Bacterial Immunity. Science, 337(6096), 816-821. https://doi.org/10.1126/science.1225829

**Vancouver:** Jinek M, Chylinski K, Fonfara I, Hauer M, Doudna JA, Charpentier E. A Programmable Dual-RNA–Guided DNA Endonuclease in Adaptive Bacterial Immunity. Science. 2012;337(6096):816-821. doi:10.1126/science.1225829

**Source line:** Source: Jinek et al. (2012), Science. https://doi.org/10.1126/science.1225829
```

## Why

Every video, lecture slide or reading-list entry that cites a paper needs the
same eight facts, and retyping them is where mistakes and broken DOIs come
from. This does that one job with no account, no key and no dependencies.

## Requirements

Python 3.8 or newer. Nothing to install.

## Quick start

```bash
git clone https://github.com/chatgptbyreda-reda/doi-card.git
cd doi-card
python3 doi_card.py 10.1126/science.1225829
```

Several DOIs at once:

```bash
python3 doi_card.py 10.1126/science.1225829 10.1371/journal.pone.0000217
```

## Options

| Option | What it does |
| --- | --- |
| `--short` | Print only the one-line source credit |
| `--json` | Print the card as JSON, for scripts and templates |
| `--no-abstract` | Leave the abstract out |
| `--out-dir DIR` | Also write each card to `DIR/<doi>.md` |

Examples:

```bash
python3 doi_card.py --short 10.1126/science.1225829
python3 doi_card.py --json 10.1126/science.1225829 | jq .apa
python3 doi_card.py --out-dir cards 10.1126/science.1225829
```

A DOI that is not registered, or a network problem, prints an error on stderr
and exits with status 1, so you can use it in a loop or a script.

## Where the data comes from

[Crossref](https://www.crossref.org), the public metadata registry for DOIs,
through `https://api.crossref.org/works/<doi>`. It sends a User-Agent that
names the tool. No personal data and no API key are involved.

## What it does not do

- Crossref only. Some publishers deposit no abstract, so the abstract line is
  simply absent; Crossref citation counts are usually lower than Google
  Scholar's.
- No PDF, no full text, no figures.
- The APA 7 and Vancouver strings are close, not a full style-manager
  implementation. Check them before submitting anywhere strict.

## Tests

```bash
python3 -m unittest discover -v
```

The tests in `test_doi_card.py` use a fixed metadata record, so they run offline.

## Licence

MIT. See [LICENSE](LICENSE).
