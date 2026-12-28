# Malayalam translation

The build guide has an English / മലയാളം switch at the top. The page itself stays in English; `page/ml.json` holds
the Malayalam, keyed by the English it replaces: a heading's or paragraph's inner HTML, a drawing label, a loose piece
of text, or an attribute such as `aria-label`. Text with no entry stays in English, so new text never breaks the
page; it just isn't translated yet.

Part numbers, pin names, units and file names stay in English (ESP-01, D5, GND, mm, `box.stl`), as they're printed on
the parts and in the shops. Home Assistant's own names (Water Level, Dry Run) and the text printed
on the circuit board stay in English too. `build-page.py` copies the file to `web/`.

In `build-page.py`, `data-u` marks the pieces of a part's row, so changing a price doesn't lose its translation.

## After changing the page

Run `python build-page.py`, serve `web/` and run the scripts from the repo's root:

```
python -m http.server 8795 --bind 127.0.0.1 --directory web
node translate/extract.js units.json
python translate/check.py units.json page/ml.json page/ml.json
```

`check.py` lists the text that has no Malayalam yet as `missing`, and drops entries the page no longer uses. Add
the new translations as a JSON object `{"English": "Malayalam"}` and pass it as a last source:

```
python translate/check.py units.json page/ml.json page/ml.json new.json
```

It also reports translations whose HTML tags, `<code>`, numbers or part names differ from the English. Some of
those are on purpose (a label split over several lines can move a number to the next line); read each one.

Then check that drawing labels still fit, in Malayalam, against the English:

```
node translate/overflow.js en
node translate/overflow.js ml
node translate/overlap.js en overlap-en.json
node translate/overlap.js ml overlap-ml.json
```

A label that spills out of its drawing or onto another label only in Malayalam needs a shorter translation. The
scripts use Microsoft Edge in headless mode.
