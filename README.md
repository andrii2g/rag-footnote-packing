# RAG Footnote Packing

When is a weekend camera loan due? The manual says members can borrow a camera
for seven days. A footnote says weekend loans must be returned on Monday.

This offline demo shows how **context packing** determines which of those facts
reaches the answer stage. Both strategies use the same retrieval order, word
budget and scripted answer rules. Only one carries footnotes into the context.

![The two contexts at 18 words, yielding Seven days and Monday](docs/comparison.png)

## Run the demo

Use Python 3.10 or newer and a modern browser with JavaScript enabled.
The demo uses only the Python standard library. No installation, API key,
model download or local server is needed.

```sh
python main.py
```

This writes `report.html` in the current directory and opens it in your default
browser. The report is self-contained. You can move it and open it offline.

To start with a different budget or generate a report without opening it, run

```sh
python main.py --budget 20 --no-open --output comparison.html
```

The budget accepts whole numbers starting at zero. Each run replaces the
selected output file.

## Try it

Start with **18 words** per context. Select each scenario and use **View manual**
to compare the packed text with the source.

| Scenario | What to look for |
| --- | --- |
| Exception | P1 costs 8 words. Its 7-word weekend note changes the answer from **Seven days** to **Monday**. |
| Shared note | P2, P3 and the inspection note cost 6 words each. The two paragraphs share the note, so all three pieces fit exactly. |
| Oversized group | P4 and its outdoor note need 20 words. The packer skips them and admits P5, which locates the indoor return box **beside reception**. |

Now keep **Oversized group** selected and increase the budget to **20**.
The first group fits and consumes every word. The footnote strategy loses
P5 and reports **Insufficient evidence**. At **27**, P5 fits again.
This happens because the packer follows the ranking greedily.

## How it works

1. [The manual](data/manual.md) contains eight fictional paragraphs and three
   footnotes. Blank lines separate paragraphs, numbered P1 through P8 in source
   order. The parser supports direct references such as `[^weekend]` and
   single-line definitions such as `[^weekend]: Return on Monday.`
2. [The questions](data/questions.json) supply fixed retrieval rankings. The
   packer counts whitespace-separated words after stripping reference markers.
   Paragraph IDs and footnote labels cost nothing.
3. [The packer](packing/packer.py) tries each candidate in order. **Paragraphs
   only** counts the paragraph text. **With footnotes** also counts each directly
   referenced note that has yet to enter that context. Either the entire group
   fits or the packer records the shortfall and continues without spending words.
4. [The answer rules](packing/answers.py) extract phrases from the admitted
   text. They are specific to these three questions and the manual's wording.
   The expected answers are used only for grading. The experiment measures
   evidence availability, so its results do not predict a particular LLM's accuracy.
5. [The report generator](packing/report.py) computes both strategies in Python
   for each budget up to the point where all ranked evidence fits. The browser
   selects among those results. Striped segments show the cost of notes.

For background on retrieval-augmented generation, see
[Lewis et al. (2020)](https://arxiv.org/abs/2005.11401). The footnote experiment
and equipment loan manual are specific to this demo.

## Run the tests

```sh
python -m unittest discover -s tests -v
```

The tests cover parsing, atomic admission, note reuse, answer extraction,
budget boundaries, report generation and the command line.
