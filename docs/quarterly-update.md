# The quarterly update

Collect on your computer, run one command, open a pull request, read it, merge it. Merging publishes.

## 1. Collect (in clear-the-lot)

Refresh the city portals the usual way. Use the fetchers' `--refresh`, not only the newest months: a permit applied for in
spring can be issued in autumn, so old months change too.

**How long it takes.** Requests times the pause between them, from `cities.json` and the last pull. This is the least it can
take. Pages also need time to load: Huntington Beach's floor is 9.0 hours and it really took 9.8, and the EnerGov cities
measured 12 to 17 seconds a request.

| City | Requests | Pause | Least time |
|---|---|---|---|
| Anaheim (daytime only, its portal goes down around 12:19 am) | about 4,500 | 10 s | 12.5 h |
| Irvine | about 4,080 (estimate) | 10 s | 11.3 h |
| San Clemente | 3,525 | 10 s | 9.8 h |
| Garden Grove | 3,372 | 10 s | 9.4 h |
| Huntington Beach | 3,224 | 10 s | 9.0 h |
| Yorba Linda | about 1,207 | 8 s | 2.7 h |
| Orange | 546 | 10 s | 1.5 h |
| Brea | 486 | 10 s | 1.4 h |
| Fullerton | 339 | 10 s | 0.9 h |
| Costa Mesa | 303 | 10 s | 0.8 h |
| Laguna Niguel | 237 | 10 s | 0.7 h |
| Laguna Beach | about 270 | 8 s | 0.6 h |
| Tustin | 198 | 10 s | 0.6 h |
| Westminster | 188 | 10 s | 0.5 h |
| Aliso Viejo | 167 | 10 s | 0.5 h |
| Seal Beach | 176 | 8 s | 0.4 h |
| Lake Forest, La Habra, Laguna Hills | 152, 152, 129 | 10 s | 0.4 h each |
| Newport Beach | 126 searches | by hand | your time |
| Santa Ana | none, the city releases files | | |

About **64 hours** of waiting in all. Cities on different hosts can run side by side. Anaheim, Huntington Beach, Brea and Yorba
Linda share one host (Accela), so they run one after another, about 26 hours. Plan on **2 to 3 days** with the computer on.

**Do less most quarters.** Anaheim, Huntington Beach, Garden Grove, Orange and most of Brea are looked up from the state's yearly
file, so new permits there only appear after the state's yearly release. Refresh those once a year and the other three
quarters drop by about 34 hours.

## 2. Record the dates

Put each refreshed city's date in `data/sources.json`. The build stops if a city's portal figures moved and its date did not.

## 3. Build

    .venv\Scripts\python update.py

It takes about 15 seconds. It changes files in this folder only, and if anything is wrong it changes nothing and says why:

| It says | Do this |
|---|---|
| Large changes need a reason | Look at that city. If it is right: `--accept "Tustin=type list corrected"`. If not, fix it or keep the old figures |
| A city failed to collect | `--keep "Irvine=the portal timed out"`. Its last good portal figures stay, with their date |
| A sentence in the story is no longer true | Rewrite it in `site/index.html` and its rule in `story()` in `pipeline/build.py`. Irvine's "331 of 2,428" will need this after each Irvine refresh |
| The site holds something it should not | Do not work around it. Find out how it got in |

Then reread the notes in `data/notes.json` for the cities it lists, and update `checked` there.

## 4. Look, then open the pull request

    .venv\Scripts\python -m pytest
    git switch -c update-2027-q1
    git add site data history
    git commit -m "Update figures, 2027 Q1"
    git push -u origin update-2027-q1
    gh pr create --title "Update figures, 2027 Q1" --body-file changes.md

The pull request shows each city's figures before and after. GitHub runs the checks again. Merge when it reads right.

**To undo:** use Revert on the merged pull request and merge that. The old version is back in a few minutes.
