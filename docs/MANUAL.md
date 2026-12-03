# The manual

For a person who uses ebook-processor. It describes everything you can do with the commands and the local web app. For setting the tool up, see the [README](../README.md).

## Contents

- [What a book gives](#what-a-book-gives)
- [The library](#the-library)
- [Adding a book in the app](#adding-a-book-in-the-app)
- [Articles and documents](#articles-and-documents)
- [The command line](#the-command-line)
- [Settings](#settings)
- [Kinds of question](#kinds-of-question)
- [Quick checks, and questions that ask for reasoning](#quick-checks-and-questions-that-ask-for-reasoning)
- [What you want from a book](#what-you-want-from-a-book)
- [A book's questions](#a-books-questions)
- [The reader](#the-reader)
- [Highlights, notes and the notebook](#highlights-notes-and-the-notebook)
- [Questions from your highlights](#questions-from-your-highlights)
- [Practice](#practice)
- [The notes folder](#the-notes-folder)
- [The models](#the-models)
- [How a book is processed](#how-a-book-is-processed)
- [The log](#the-log)
- [Things to know](#things-to-know)

## What a book gives

For `Book.epub`, the book's folder in your library (or the folder you name with `-o`) holds:

| File | What it is |
| --- | --- |
| `Book.checkpoints.epub` | The book with visible checkpoints, for any reading app. After each section comes a page with one question; turn the page for its answer |
| `Book.prepared.epub` | The e-reader edition, for the custom CrossPoint fork firmware. The text is not changed: the file gains invisible markers and a data file, `rsvp/checkpoints.json`. An ordinary reading app shows the plain book |
| `Book.questions.json` | Every question with its answer, chapter, section, supporting passage and the checker's verdict. Its schema is `ebook_processor/schema/questions.schema.json` |
| `Book.anki.apkg` | An Anki deck, `Books::<Title>`. Front: the question, with the book and the chapter. Back: the answer, the section and the supporting passage |
| `Book.cards.tsv` | The same cards as tab-separated text with a header row (`id`, `question`, `answer`, `book`, `chapter`, `section`, `passage`, `tags`), for other spaced-repetition apps |
| `Book.report.md`, `Book.report.json` | What was made, which questions were left out and why, what the checker remarked on, and the model usage of the run |
| `work/` | The run's saved state. A stopped run goes on from it, and a rebuild reads it |

The original file is only read. The deck and the cards' text hold text of the book (the supporting passages): do not share a deck made from a book in copyright.

When you import `Book.cards.tsv` into Anki, switch HTML off: a passage may hold the signs of HTML. A spreadsheet may read a cell that starts with `=` as a formula.

## The library

The library is a folder: `~/ebook-processor-runs` unless you name another with `--data`. The app and the commands use the same library. Each book has a folder of its own in it.

Start the app with:

```bash
ebook-processor serve
```

It opens `http://localhost:8765/` in your browser. `--port` chooses another port, and `--no-open` does not open the browser. The app runs one book at a time.

The library page lists every book with how far you have read and how many questions you recalled on the first try. The book you read last is on top. With more than eight entries the list has a filter by title or author, and a choice of order (added, last read, title), which the browser keeps. When a title is in the library more than once, the day and time it was added is shown under it.

A book's page shows its progress while it runs. When the run is finished, you can download each file, read the book, practise it, and go through its questions.

### Several books at one time

Drop several EPUB files on the Add form, or choose several: they are a **batch**, one book after another with the same settings. Up to 50 files make one batch.

- The form looks at each file first. It lists the books with their length, gives one estimate for all of them, and names each file it leaves out with the reason. You can take a file out, add more, or start over. A batch left with one book becomes the form for one book, with the settings kept.
- A batch runs without waiting for you. It has no "What do you want from this book?", no reading of your wishes to confirm, and no trial chapter. What Settings says about you and how you like questions still applies to every book.
- A batch takes EPUB files only. Another kind of file, or a web address, is added by itself.
- Each book is in the library at once, as waiting, and they run in the order of the list.
- A fault of one book stops that book, and the next one starts. When the model cannot be used at all (the usage limit of your plan is reached, or Claude Code or Codex is not ready), the books that wait are held back: each is stopped without asking the model anything, and says why. The library then says how many books were held back, and **Continue all** starts them again in order. Books that were under way when the app was closed are held back too.

While books are processed, the computer is kept awake, also on battery; the screen may still turn off. On a Mac the tool asks `caffeinate`, on Windows the system itself, and on Linux `systemd-inhibit` where it is installed. Settings, General, **Keep the computer awake while books are processed** turns this off.

### One library on two computers

A library may lie in a folder that two computers see: a folder that a sync program keeps the same, or a network drive. Only one computer works in it at a time. While the app, or a command that works in the library by itself, runs on one computer, it keeps a file `open-on.json` in the library's folder that names that computer, and renews it every 15 seconds.

- The other computer refuses to start: "This library is open on the computer 'NAME'. Close the app there first." Before it says so, it watches the file for up to a minute.
- When the file is not renewed within that minute (a crash, a closed laptop), the library is taken over. When it goes away in that minute (the app there was closed), the start goes on at once.
- A sync program can bring the file late, so two computers started close together may both start. The check is made once, at the start: do not start the app on the second computer until the sync program has finished.
- Files that both computers changed are merged or doubled by the sync program, not by this tool. Let the sync program finish before you start the app on the second computer.

### Other programs on this computer

The app has no password. Every program and every account on this computer can use it while it runs. It listens on this computer only (`127.0.0.1`), unless you start it with `--host ADDRESS`: then everyone who can reach that address can use it, your books and notes included. Under `--host`, the app answers only a request that names it by an address in numbers, by this computer's own names, or by a name given with `--allow-host NAME`. A request by any other name is refused with a sentence that names the option.

## Adding a book in the app

**Add book or article** opens the Add form. Drop a file on it, choose a file, or type a web address or the path of a file on this computer. The form looks at the file first and shows what it found, with an estimate of how many sections and questions a run will give. **Process book** starts the run.

- **Advanced** holds the rest of the settings of a run, among them the models. The model fields list the models Claude Code reports, and Codex's models when Codex is installed and signed in.
- **Added before.** When the same file or address is already in the library, the form says when you added it. Adding it again makes a second entry. An EPUB is known by a fingerprint of its bytes.
- **Too large for the e-reader.** The e-reader's checkpoint file holds at most 256 chapter files, 512 sections, 1,024 questions, and 32 questions in one checkpoint. A book that will not fit is stopped before the first call to a model, and the form says why. When only the number of sections is too high, a longer section length gives fewer sections, and the form offers to change it. **Go on without the e-reader edition** still makes every other output. The app's own reader and Practice cannot open a book without the e-reader edition.
- **Try on a chapter.** See [What you want from a book](#what-you-want-from-a-book).

The form starts from the settings of the Add a book tab of Settings. A change on the form applies to that book only.

A `Book.prepared.epub` made elsewhere can be added as it is: it can be read and practised, but it has no run behind it, so its questions cannot be changed.

## Articles and documents

The app and the commands also take what is not an EPUB:

| What | How |
| --- | --- |
| An article on the web | Type or paste its address. The page is fetched once, and the article is found in it, without the menus and comments around it |
| A saved page | A `.mhtml` file (in Chrome or Edge: Save as, "Webpage, Single File"), which carries its pictures, or a saved `.html` file. This is the way in for a page behind a login |
| A document | Markdown (`.md`), plain text (`.txt`), HTML (`.html`), Word (`.docx`) |

Each is turned into a small EPUB when you add it. From there on it is handled like a book. What you gave is kept unchanged beside the run.

The form shows what it found before anything is run:

- **Title and author**, which you can change. They come from the page or the file: a page's head, the properties at the top of a Markdown file (`title`, `author`, `date`, `url`), the first line of a text file, or a Word file's Title paragraph and properties.
- **Book or article.** A web page is an article. A file with three chapters or more and 20,000 words or more is a book. You can change this here, on the entry's page, or with `ebook-processor type`.
- **The article or the whole page.** For a web page, the form says which was taken, and a tick switches between the two (`--whole-page` on the command line).
- **Chapters.** A piece of 5,000 words or more is cut into chapters at its headings, and the form lists them. In a text file the headings are found by their look: lines such as `Chapter 4` or `PART TWO`, a short line in capitals, a number on a line of its own. **Treat it as one piece, without chapters** keeps it whole (`--one-piece`).
- **Length.** A piece of fewer than 150 words is refused.
- **Pictures.** The pictures of a web page are fetched with it; those of a `.mhtml` page and of a Word file come inside the file. The pictures that a Markdown, HTML or Word file has on the web are fetched only when you tick **Fetch the N pictures from the web** (`--web-pictures`): fetching them would tell the author that the file was opened. Without them the book holds each picture's description. A picture beside a Markdown or HTML file is read only when you type the file's path, since a browser sends the one file and nothing around it.
- **Another language.** The questions are written for books in English. The form, `estimate` and `process` say when a book seems to be in another language. Nothing is refused.

Some sites refuse programs, want a login, or build their text with JavaScript; the form then says which, and that a saved page is the way in. The app fetches a page once, when you ask; it follows no links. An address on this computer or on your local network that you type yourself is fetched; a page on the web that leads there is not, and no picture is fetched from there. For a page on the web and for every picture, the app connects to the address itself and uses no proxy, so that it can check where they really come from. On a network that reaches the web only through a proxy, save the page in your browser and add the saved file.

PDF is not taken.

## The command line

```bash
ebook-processor path/to/Book.epub
```

This processes the book into your library and prints where its files are. It is short for `ebook-processor process path/to/Book.epub`. Any file or address the app takes, a command takes too. Every command has `--help`, which lists every option.

Whatever the app can do to prepare a book and to work on its questions, a command can do too. Reading, Practice, highlights and the notes folder are in the app only.

- **The library.** `--data FOLDER` names another library. With `-o FOLDER` the run goes into a folder of its own, which the library does not know; `ebook-processor add FOLDER` brings it in later.
- **With the app running, or without.** When the app is running for that library, the command hands the book to the app and follows its progress. Ctrl-C stops that book. `--detach` returns at once and leaves the work to the app. When the app is not running, the command does the work itself. An app started meanwhile shows that book as "In a terminal" and leaves it alone. A second command that wants to process books waits for the first, also when an app was started meanwhile, and then hands its books to that app. With `--detach` it does not wait: the app takes its books at once and processes them beside the first command's book.
- **Your settings.** A command starts from the settings the Add form starts from, and from what Settings says about you. An option on the command wins. `--no-settings` starts from the tool's own defaults. `ebook-processor defaults` shows them, and `ebook-processor defaults density=short forms=open,choice` sets them, for the commands and the Add form alike.

To see what a run would give before it uses your plan:

```bash
ebook-processor estimate path/to/Book.epub --density short --max-questions 5
```

It prints about how many sections and questions the options lead to, and the book's chapters with the numbers `--try-chapter` takes. No model is called.

`--try-chapter N` writes and checks the questions of one chapter only. For a book of the library, the command then asks at a terminal what follows: the whole book (the chapter is taken over as it is), another chapter, the same chapter with other wishes, or nothing for now. In a script, or with `--yes`, it prints the questions and ends; `ebook-processor continue BOOK` processes the whole book later. A run with `-o` only prints the questions; the same command without `--try-chapter` processes the whole book, and takes the chapter over as it is.

Several files in one command run one after another, in the order given. Nobody is asked anything between them, so `--purpose` needs `--yes` or `--no-reading` with it, and a chapter cannot be tried.

The library from a terminal:

| Command | What it does |
| --- | --- |
| `ebook-processor library` | The books, with their ids and states. `--json` prints them as data |
| `ebook-processor continue` | Go on with every book that was held back. With a book's name: go on with that one |
| `ebook-processor stop BOOK` | Stop a book that is being processed. What was done is saved |
| `ebook-processor remove BOOK` | Remove a book with its questions, your place in it and its cards. It asks first at a terminal; in a script it needs `--yes` |
| `ebook-processor type BOOK book` | Say whether an entry is a book or an article |
| `ebook-processor add FOLDER` | Make a full book of the library from a run in a folder of its own |
| `ebook-processor add Book.prepared.epub` | Add a prepared book as it is, to read and practise |
| `ebook-processor defaults NAME=VALUE` | Show or set what a command and the Add form start from. `NAME=` takes a setting away |

`BOOK` is a book's id, its title, the name of the file it was made from, or a part of its title or the end of its id. When a name fits two books, the command lists both and does nothing. For the commands of a book's questions, `BOOK` may also be the folder of a run made with `-o`.

If a run stops (the usage limit of your plan, a closed laptop, Ctrl-C), `ebook-processor continue BOOK` goes on where it stopped. A run in a folder of its own is continued by giving the same command again. `rebuild` on a folder whose run stopped while its questions were being written builds nothing: the book has no sections yet, and the command says so.

The exit status is 0 when the work is done, 1 for a problem with the input or the run, 2 for a usage error, and 3 when the run stopped before its end and can be continued.

## Settings

Every page has a **Settings** button. It opens one window with a tab for each part of the app:

| Tab | What it holds |
| --- | --- |
| General | The colours (as the system, light, dark), keeping the computer awake, the version with its commit, where your books are kept, and the button that copies the log (see [The log](#the-log)) |
| Add a book | What the Add form and the commands start from |
| Your questions | What the models are told about you and how you like questions; whether you are shown how your wishes were read; how a question you add yourself gets its passage |
| Reader | Typeface, size, line spacing, column width, the view a new book opens in, how many quick checks are asked, question previews, and what happens to a question you ask for on a highlight |
| Notebook | Where **Open** shows a passage (beside the notebook or in the full reader), which side, and whether it scrolls or turns pages |
| Practice | The numbers of the schedule, and a notice after each answer |
| Notes | Where your notes folder is |

A change applies at once, also in other open tabs of the app. The settings are kept in the library's folder, in `reader-settings.json` and `srs-settings.json`.

## Kinds of question

A question takes one of four forms:

| Kind | What you do | Graded by |
| --- | --- | --- |
| Open | Recall the answer (in your head, or typed), reveal the reference answer, and mark yourself | You |
| Multiple choice | Pick one of four choices, with the mouse, A to D, or 1 to 4 | The app |
| True or false | Say whether a statement is true, with the mouse, or T and F | The app |
| Fill in the blank | Type the words missing from a statement | The app |

You choose the kinds a book's practice questions may take on the Add form, under **Practice questions** (`--forms`). A new book starts with open questions only. For each idea the model picks a kind among those you ticked.

- A question the app grades is answered once. Then you see whether you were right, the right answer, and why. A wrong answer counts as a miss.
- A typed answer forgives capital letters, accents, punctuation, a leading article, spacing, and a slip of the keys in a longer word. An answer with a number in it must be exact. When the app judges a typed answer wrong and you know it is right, **I was right** counts it as right.
- Multiple choice has four choices, one of them right, shown in a new order each time. A blank is one gap in a statement written to stand alone.
- The check judges these questions on one more point: that the marked answer is the one right answer for a reader of the section.
- In the book with visible checkpoints, the choices are on the question page and the right one on the answer page. The deck and the cards' text put the choices on the front.
- In the e-reader edition every question is also there as plain text with its answer, beside the form itself. [question-forms.md](question-forms.md) describes this for the firmware.

## Quick checks, and questions that ask for reasoning

By default a book's questions come at the end of each section. The graduated pathway (the words are in [GLOSSARY.md](../GLOSSARY.md)) adds two things for the app's reader. You choose it on the Add form under **Quick checks**, or with `--quick-checks`:

| Choice | What the quick checks are for |
| --- | --- |
| None (`none`) | There are none |
| To sustain my attention (`attention`) | A brief check after a meaningful passage, to help you follow what comes next |
| To build toward practice (`linked`) | Each check rehearses what you will use to answer later practice questions, and names them |

- **A quick check** is brief, and is asked inside a section after the paragraph that holds what it needs, with the text hidden. Recall the answer, reveal it, and continue. It is never graded and is not a card. **Skip** leaves it out.
- **Its kinds** are chosen apart from those of the practice questions: a second row of ticks under **Quick checks**, or `--quick-check-forms`.
- **I lost the thread: show me the passage** takes you back to where the passage begins and lights it. **Try again with the text hidden** asks once more; **Continue reading** returns you to your place.
- **How many** you are asked is yours to change while you read: all, fewer (every second one) or none, on a quick check and in Settings.
- **Where.** In the page view, before the page its paragraph ends on is turned. In the scroll view the text stops at it. RSVP pauses at it.
- **A higher-order question** opens the checkpoint where the text rewards one: a question that asks you to explain, interpret, compare, apply or judge. It may draw on paragraphs before its section, which the drafter was shown; Practice shows them with the card.
- **Help me recall**, at the checkpoint, shows a short recall prompt and returns you to the same question. With links it is the quick check that supports the question; without links it is a cue written for it. A question with neither says so.
- **More than one defensible answer.** For such a question the reveal shows the evidence a well-supported answer accounts for, and one such answer.
- **Keep for Practice** makes a practice question of a quick check: as it is written, as you change it, or as the model rewrites it to what you want to remember. It is a new card in Practice at once. When its kind is not one of the book's practice kinds, it keeps its kind unless you press **Rewrite in a practice kind** (`--in-practice-kind` on the command line).
- **In the files.** Quick checks are for the app's reader only. The other outputs hold the practice questions.

Books you have already processed are not changed. To read a book with quick checks, add it again.

## What you want from a book

Left to itself, the model asks about each section's main ideas. You can tell it what matters to you:

| Where | What you write | Applies to |
| --- | --- | --- |
| **What do you want from this book?** on the Add form (`--purpose`) | Why you read the book and what you want to keep from it | That book |
| **About me and what I am working on**, in Settings, Your questions (`--about-me`) | What matters to you in general | Every book, unless you untick it for one (`--no-interests`) |
| **How I like questions**, in the same place (`--question-style`) | The manner of the questions | Every book |

Your wishes change which ideas are asked about and from which side, how many questions a section gets (up to your maximum), and the manner. They do not change the kinds of question, and they do not make a section go without questions. Every answer comes from its own section, so there are no questions about your own work.

**How your wishes were read.** Before anything is written, the model states what it will favour and how it will write, after a look at how each chapter opens. It may ask you up to three questions. You correct the reading, or tell the model what to change and have it read again. What you confirm is what the question writers are given. **Go on without them** processes the book with no wishes. This step can be switched off in Settings; your words then go to the writers as they are. On the command line, `--yes` takes the reading as it is, and `--no-reading` skips it. In a script, where nobody can confirm the reading, a command with `--purpose` needs one of the two.

**Try on a chapter.** The Add form can have one chapter written and checked. Then you process the whole book (the chapter is kept as it is), try another chapter, or change your wishes and try the same chapter again.

**Later.** A finished book's page has the box again. A change there guides the questions you ask for on highlights from then on. The book's own questions stay as they are.

What you write is kept in the library and in the run's work folder, and the report states what the question writers were told.

## A book's questions

The book's page lists every section with its questions and what the check found. To take questions out, untick them and press **Rebuild files**. A question the check left out is listed with the reason.

**Edit question** is on the book's page, at a checkpoint and in Practice after the answer is shown, and on a checkpoint answer in the notebook:

- You can change the question, its answer or explanation, the answer key of the kinds the app grades, and the passage the answer rests on. A question keeps its kind.
- A line such as "make it harder", and **Rewrite**: the model's rewrite fills the form for you to take or change. Nothing is kept until you save.
- An edited question is marked "Edited by you". **Save and check** runs the independent check and shows its verdict; nothing is removed because of it. **Put back the original** restores what the run wrote.
- Editing does not change your grades or the schedule. **Start this card over** makes the question count as never answered.
- **Add a question** is beside each section. Its passage is the whole section, unless Settings says otherwise: you pick the paragraphs, or the model picks them.
- A saved change is in the reader, Practice, the notebook and every file at once.
- A checkpoint holds at most 32 questions and a book 1,024; one more is refused.

The same from a terminal:

| Command | What it does |
| --- | --- |
| `ebook-processor questions BOOK` | Every section with its questions and ids, what the check found, and the quick checks. `--section`, `--left-out` and `--quick-checks` show a part; `--json` prints data |
| `ebook-processor question show BOOK ID` | One question in full, with the paragraphs of its section |
| `ebook-processor question edit BOOK ID` | Change the wording, the answer key or the passage, with options or in your editor |
| `ebook-processor question add BOOK SECTION` | A question of your own (`--kind`, `--passage`) |
| `ebook-processor question delete BOOK ID` | Delete a question you added or kept |
| `ebook-processor question restore BOOK ID` | Put back what the run wrote |
| `ebook-processor question restart BOOK ID` | Start a question over |
| `ebook-processor question check BOOK ID` | Have the checking model judge it |
| `ebook-processor question rewrite BOOK ID --wish TEXT` | The model's rewrite; `--keep` keeps it |
| `ebook-processor question keep BOOK ID` | Keep a quick check for Practice |
| `ebook-processor rebuild BOOK --remove ID` | Take questions out and write every file again; `--restore` puts them back. No model is called |

Without options, `question edit`, `add` and `keep` open the question in your editor (named by `VISUAL` or `EDITOR`; Notepad on Windows and vi elsewhere when neither is set): save and close to apply it.

## The reader

**Read** opens a book in the app's reader. It has three views over one place:

| View | How it works |
| --- | --- |
| Page | Whole pages, two side by side on a wide window. Turn with the arrow keys, the space bar, or a click near the edge |
| Scroll | One chapter as a long column. A checkpoint is a bar across the text, and what follows it stays hidden until you are through it |
| RSVP | One word at a time (or a few) at a pace you set, with longer holds at punctuation. It stops at pictures, tables and listings and shows them |

At the end of each section the reader stops for its **checkpoint**, one question at a time:

1. The question is shown with the answer hidden. You may type what you recall.
2. **Reveal answer**, then mark yourself **Correct** (key c or 2) or **Incorrect** (key x or 1). For a moment after the checkpoint closes, 1, 2, 3 and c do nothing, so that a second press does no harm.
3. After Incorrect you can reread the section and come back to the question, or continue.
4. **Skip question** and **Skip checkpoint** grade nothing.

Your first grade for a question is the one kept; going through a checkpoint again never changes it. Two things do: **I was right** on a typed answer, and starting the question over. **Again** beside a section in the contents goes through its checkpoint again. Going elsewhere while a checkpoint is open, from the strip at the bottom, the contents or a search, leaves the checkpoint; it asks again when you read to the end of its section.

The reader also has contents, search, and footnotes that open in place. The strip at the bottom is the book: one block per section, with a square for each question. The book's page shows the same map, your time and pace, and lets you choose which cards go into the deck and the cards' text: all, those missed on the first try, or those met while reading (`--cards` of `rebuild`).

**Previews.** Settings, Reader, **Preview questions**: a section then begins with the questions of its checkpoint that you have not answered yet. An answer after a preview is marked "Previewed before reading" in the notebook. The book with visible checkpoints can also begin each section with a page that lists its questions: `--preview-questions`, or **Question previews in the exported book** in the app.

## Highlights, notes and the notebook

In the page and scroll views, select text and press **h** to highlight it, or **n** to highlight it and write a note. With nothing selected, **n** writes a note on the paragraph under the pointer. Click a highlight to edit its note or remove it. In RSVP, **h** highlights the sentence on show and **n** also opens a note.

Notes are Markdown. Besides notes on a highlight or a paragraph, there is one note per section, per chapter and for the book. A highlight stays in place when the book is processed again.

Each book has a **notebook**, opened from its page: the book's outline, and under each section your note on it, your highlights and notes, and the answers you gave at its checkpoint. **Export Markdown** downloads the notebook as one file. **Open** shows a passage in the reader beside the notebook, or in the full reader, as Settings says.

## Questions from your highlights

A highlight can become a practice question. In the reader, select text and press **q**; in RSVP, **q** takes the sentence on show. In the notebook, each highlight has **Make a question** and **Write my own**, and one action proposes a question for every highlight of the book or of a chapter.

- The model reads the highlight in its section, with your note on it, and proposes a question and its answer. You accept it, reword it, ask for another (with what should be different), or discard it.
- A setting on the Reader tab decides what happens after you ask while reading: the proposal waits in the notebook, a panel shows it, a notice offers it, or it is accepted without asking. Accepted without asking, it first gets the independent check, and one that fails is held back with the reason.
- An accepted question is asked at the end of its section if you have not finished that section, and otherwise is a new card in Practice. In the deck, the cards' text and the questions file it is tagged `from::highlight`.
- The models are those of the Add a book tab of Settings.

## Practice

A question becomes a **card** when you meet it at its checkpoint. From then on it comes back in **Practice**, for every book together from the library, or for one book from its page, on a schedule after the default scheduler of Mochi:

- There are two answers, **Remembered** (key 2 or c) and **Forgot** (key 1 or x). Each button says when the card would come back.
- Remembered multiplies the interval. An overdue card is credited with the time it waited.
- Forgot shortens the interval and sends the card to the re-review queue. Forgotten there again, it drops to one day.
- A card joins the schedule the first time you remember it, and is due for its first review the same day. Until then it is a new card.
- Due dates are varied slightly, by about 5% of the interval.
- A card you just forgot does not come back at once while another card waits.
- **Undo last answer** (key u) takes the last answer of the day back. A notice after each answer, with Undo in it, can be turned on in Settings.
- What you type is kept for three answers of a question; the day and the result of every answer are kept.

A session shows the most overdue cards first, then re-reviews, then new cards, then the first reviews of cards learned that day. Questions of sections you have not read never appear.

The schedule's numbers are on the Practice tab of Settings. A value outside its range is refused with the range:

| Setting | Default | Range |
| --- | --- | --- |
| Remembered multiplies by | 1.8 | 1.1 to 5 |
| Forgot multiplies by | 0.5 | 0 to 1 |
| Starting interval | 1 day | 1 to 30 days |
| Longest interval | none | 7 to 3,650 days |
| New cards per day | no limit | 0 to 500 |
| First review the same day | on | |
| Vary due dates slightly | on | |

The defaults of the two multipliers and of the starting interval are this tool's own: Mochi does not publish its numbers. Mochi's other scheduler, FSRS, is not included. The Anki deck does not share this schedule.

## The notes folder

**Notes**, at the top of the library's pages, holds notes that stand apart from any one book: one idea each, in your own words, linked to each other and to the passages they came from.

Your notes are Markdown files in one folder. The app reads and writes them, and any other program can too. The folder is `ebook-processor-notes` beside the library's folder, made the first time you open Notes. Settings, Notes shows where it is and lets you name another folder, as does `ebook-processor serve --notes FOLDER`. The app never moves files.

```
ebook-processor-notes/
  Books/The Lighthouse Keeper's Almanac.md     one file per book, kept by the app
  Articles/On Keeping Lamps.md                 and one per article
  Inbox/2026-11-18 1530 a thought.md           quick notes, and notes with no title yet
  Prices carry information.md                  a note: its title is its file name
  .trash/                                      deleted notes, which can be put back
```

The kinds of note: an **idea note** (one idea in your own words), a **quick note** (a thought caught before it goes; it waits in the inbox), an **index note** (a way into your notes on one subject), a **project** (something you are making) and a **project note** (a draft or a list of one project).

- **Writing.** A note's title is its file's name. The text formats as you type. Type `[[` to link to another note; a link can be `[[Title]]`, `[[Title|other words]]`, `[[Title#Heading]]` or `[[Title#^passage]]`. `#tag` is a tag. A table is drawn as a table, `![[Note]]` shows another note's text, `> [!note] Title` is a labelled box, and a task's box (`- [ ]`) can be ticked. A note is saved a moment after you stop typing, when you leave it, and with Ctrl or Cmd + S.
- **Beside the text:** the note's sources, and **Linked from**: every note that links to it. When you change a property, the others, those the app does not know, and comment lines among the properties are kept as they are written and where they are; a new property goes at the end. When a note's properties hold one name twice, the app changes none of them and says how to mend that; what you type in the note is saved all the same.
- **Renaming** a note renames its file and rewrites the links to it. Two notes cannot have one title in any letter case, and a title cannot hold `\ / : * ? " < > | # ^ [ ]`. **Delete** moves the file to `.trash`; **Trash** puts it back.
- **An idea note from a book.** Select words in the reader and choose **Idea note** (or press **i**): the words are highlighted, and the note opens beside the text with its source filled in.
- **Quick note**, at the top of every page, or Ctrl + . (Cmd + . on a Mac): what you write goes to the inbox. Words left in the box when you close it are there the next time you open it in the same tab, on any page. A Markdown file dropped into `Inbox` shows there too. **Make this an idea note** moves it out of the inbox.
- **A file per book.** Every book has a file in `Books`, and every article one in `Articles`, written by the app when your highlights and notes in it change. Each entry ends with a block id (`^h3f9a`), which a citation points to. These files are the app's: a change you make in them is written over. A book removed from the library keeps its file, marked at the top.
- **The front page** shows the inbox, the notes you worked on last, your tags and your books, and a search through notes and the highlights of every book.
- **Process**, on the front page (and on a book's page for that book), lists what nothing has been made of yet: quick notes, and each book's highlights and notes. Finish an item as an **Idea note**, add it to a note you have (**Add as a source**, **Open and write**), or **Set aside**. An item counts as processed as soon as one of your notes cites it, however the citation was made.
- **Related.** Beside a note, other notes and passages that share uncommon words or tags with it. It is found on this computer; no model is asked.
- **Projects.** A project's page works on two sections of its file, **Gathered** and **Outline**. **Add to a project** on a note gathers it. **Export the outline** downloads one Markdown file. **Mark as finished** puts the project away, and **Reopen** brings it back.
- **Seeing the whole.** **Graph** (every note a point, every book a square), **Timeline** (day by day, the newest first) and **Revisit** (notes joined to no other note, and notes not changed for 30 days or more). On any note, **Neighbourhood** shows where it sits.
- **Edits made in another program** are seen. When a note you changed in the app also changed on disk, the app does not write over the file: it asks which version to keep.
- **Text that could not be saved** (the app did not answer, the note was moved to the trash, or you left while asked which version to keep) stays in your browser, with a new title you gave the note and the properties you changed (unless the app refused them and said why). When you open the note again, **Put it back** or **Discard** it; until you do, the note's text, title and properties cannot be changed, and the note says so. A note in the trash keeps its text: it is offered when the note is put back. The text of a new note that could not be saved is offered when you next begin a new note of the same kind, in the same project or from the same passage.

**Help from a model.** Three things ask a model, each only when you press its button, and each says first what it sends. The model never writes into a note.

- **Find connections**, beside a note: at most six notes that belong with it, each with a reason. It sends the note, the title and first line of your newest 400 other notes, 16 notes in full and up to 10 highlighted passages.
- **Ask**, on the front page: a question answered from your notes and highlights only, with a link to the source of each statement. When your notes do not hold the answer, it says so. **Keep as a quick note** keeps the answer in the inbox, marked as written by a model.
- **Make a question**, beside a note: a question about the note's idea, checked against the note. An accepted question is a card in Practice with the note as its source. When the note changes, **Check it again** asks whether the question still holds.

## The models

A model setting names a tool and a model:

| Setting | Meaning |
| --- | --- |
| (none) or `claude` | Claude Code's own default model |
| A model's name as Claude Code gives it | That model, through Claude Code |
| `codex` | Codex's own default model |
| `codex:NAME` | That model, through Codex. A name that starts with `gpt-` goes to Codex without the prefix too |

`--model` drafts and revises; `--checker-model` checks, and is the drafting model unless you name another. `--effort` is one setting for both. `ebook-processor models` lists the models your logins can use, each with the value to give; the app's model fields list the same models. **Another Codex model**, in the app, takes a name that is not listed.

A tool is needed only when a setting names it. A call to Codex is kept close to a plain question: this tool's instructions replace Codex's own, its sandbox is read-only, the working folder is an empty temporary one, and the session is not kept. Codex reports no price, so the report's price covers the Claude Code calls only.

`--content` decides what a model sees of tables, code, formulas and pictures:

| Value | What the model sees |
| --- | --- |
| `prose` | A one-line placeholder for each; questions never rest on them |
| `text` | The cells of a table, the lines of a listing, the text of a formula; pictures by caption only (the default) |
| `figures` | As `text`, and the model also looks at each picture |

In `figures` mode Claude Code may read files under the folder of the book's pictures only. Codex cannot be held to a folder in this way: with a Codex model, the model can read the files your account can read.

## How a book is processed

1. **Read.** The book is read into numbered paragraphs. Nothing is sent anywhere but to the models you chose.
2. **Draft.** The book goes to the model in parts of about 10,000 words (`--part-words`), several parts at a time (`--jobs`). The model returns the sections, what it left out as front or back matter, and the questions with reference answers and supporting paragraphs. A script checks every reply and sends it back with the problems when it fails.
3. **Check.** A separate model call, which sees only the section and its questions, judges each question on five points: the answer says nothing its section does not say; it is clear enough to grade yourself against; the question can be answered from its section alone; it does not give its answer away; it can be understood weeks later without the page.
4. **Revise.** A question that fails goes back to the drafter with the finding, and then to the checker again, up to `--rounds` checks (3 by default). A question that still fails is left out and listed in the report with the reason.
5. **Build.** The outputs are written, and the e-reader edition is checked against the original. `--epubcheck` also runs EPUBCheck (it needs Java, and downloads EPUBCheck once).

The rules the models follow are in `ebook_processor/instructions/`: `drafter.md` and `checker.md` for the questions, `reading.md` for reading your wishes, `highlight.md` for a question on a highlight, and the `pathway_*.md` files for quick checks.

Every question is written to make sense on a card weeks later, with only the book's title and chapter beside it. The kind of book (`--kind`: expository, narrative, technical, or `auto`) changes what is asked; for a narrative, an answer never reveals what happens later.

## The log

The app keeps a small log of what it does: `ebook-processor.log` in the tool's own folder on this computer, `~/.ebook-processor`. It is always written, by the app and by a command that works in a library by itself. There is nothing to switch on. It is not in the library's folder, so a library that two computers share is not changed by it, and each computer has its own log.

When something goes wrong, open Settings, General, and press **Copy the log of the last 10 minutes**. Paste what it copies into your message to whoever helps you. When the browser gives the app no clipboard (at another address than this computer's, over plain http), the log is shown in a box, selected, for you to copy.

What the log holds:

- each start of the app or of a command: the library's folder, the exact version (the commit of the git checkout the tool is installed from, its branch, and whether its files were changed), Python, the system, and the versions of Claude Code and Codex;
- each request of the pages and of the commands: its address, its answer, the app's sentence when the answer is an error, and how long it took;
- each run: when it started, each of its steps with how long it took, and how it ended;
- each call of a model: the tool, the step, how long it took, how it ended (answered, stopped, the usage limit, an error of the tool), and the tokens where the tool counts them;
- each unexpected error, with where in the code it happened;
- the errors of the pages: a script error, a promise that no code waits for, and a request that got no answer or one that cannot be read.

What it never holds: the text of your books, notes, highlights, questions or answers; what you write about yourself or want from a book; what you search for; and anything sent to a model or received from one. Of an address it keeps the ids, numbers and fixed words; any other value is written as `…`. Names can appear: the app's own error sentences name the book, the file, the note or the property of a note they are about, and a book's id holds the first words of its title or of its file's name.

When the file reaches 2 MB it is cut back to its newest megabyte, which is some hours of use. The copy covers the last 10 minutes. It folds what is older than one minute: the same request, call of a model or error, made again and again, is one line with how many times and the time of the last. No error is left out, and the last minute is shown line by line. A log that cannot be written (a full disk, a folder that cannot be written) stops nothing, and the copy says how many lines were lost.

## Things to know

- **A lost connection.** While a book is processed, the tool looks every ten seconds whether the model's service can be reached. When the connection goes, the run says so and waits; it goes on by itself when the connection is back. A call under way is given up after 45 seconds without a connection and made again later. **Stop** ends a run at once, and **Continue** takes it up again.
- **Usage.** The report gives the number of calls and tokens, and what they would cost at list prices, as a measure of size. Calls outside a run (a rewrite, one check, a question on a highlight, the notes folder's help, and the failed tries of a reading of your wishes that ended in an error, among them an answer with no reading in it) are counted by day in `usage.json` in the library's folder.
- **Card identities.** A question keeps its card's identity in the deck when the deck of the same run is built again, so that an import into Anki updates the card. Processing the same book again from the start writes new questions, so it makes new cards.
- **Page breaks.** The visible checkpoints use CSS page breaks in the chapter files. The book's title gets the suffix " (checkpoints)" (`--title-suffix ''` leaves it out).
- **DRM.** A book with DRM is refused.
- **Your files are yours.** Everything the tool writes can be read only by your own account (on macOS and Linux; on Windows a file has the rights of its folder). A note already in the notes folder gets these rights when the app next writes it. To share an output with another account, change its rights after each rebuild.
- **A book of an older version.** A book processed by a version of before 30 November 2026 can still be read and practised, with its highlights and notes. Its quick checks are not shown, and **Help me recall** has no prompt for its questions. Its questions cannot be edited, added, checked or started over, and **Rebuild files** is refused. A stopped run of it ends at once when it is continued. Its deck, cards file and questions file cannot be downloaded while they wait to be built again. The book's page says that its run was not written by this version: process the book again to have all of it.
- **Updating.** `ebook-processor update` stops the app, takes the latest version of `main` into the git checkout the tool was installed from, installs it, and starts the app again. The checkout must have no uncommitted changes. The app is not stopped while it processes a book, unless you give `--force`. `ebook-processor beta` does the same with the development branch, and `update` goes back to `main`.
