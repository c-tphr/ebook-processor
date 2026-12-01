# Roadmap

For the owner and for agents. It lists only what the owner chose to do later, one item each. Nothing here is being worked on. An idea that was considered and not chosen is not here: those are in the last area of [AUDIT.md](AUDIT.md), for the owner to mark.

| Item | What it means |
| --- | --- |
| Search over the full text of every book | From the Notes area, search the whole text of every book of the library, not only what was highlighted or noted, with results that open the passage. The reader searches inside one book only |
| Salvage of a file with one bad entry | When a file of the reader's work (`notes.json`, `reading.json`, `srs.json`, the settings) cannot be used, the app keeps a copy beside it and says so on the book's page. Salvage would skip the one wrong entry and keep the others. It has to be written for each kind of file |
| Books in scripts that are not Latin | Chinese, Japanese, Korean and other scripts: count words by characters where a script has no spaces, judge fill-in-the-blank answers by characters, tell the model to write in the book's language, and word the verdicts in that language. The tool only warns that its rules were written for English books.|
| Checking and revising questions, as a project of its own | A stricter, adjustable check: the checker labels its remarks, the criteria are split into small checks, and the user sets a passing threshold. The changes the reviews proposed (smaller second tries, more rules enforced by the script, a stricter checker sentence) wait for this project. A first step needs no model: read the owner's library for how lenient each pairing of models is |
