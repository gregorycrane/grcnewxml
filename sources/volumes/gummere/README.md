# Gummere's Seneca, *Moral Letters*, Volumes I–III

The active CTS translation is `data/phi1017/phi015/phi1017.phi015.gummere1917to1925-eng1.xml`. It contains letters 1–124 in 17 canonical books and 2,141 sections, matching `phi1017.phi015.perseus-lat2`. Volume transitions are marked with `<milestone unit="volume">`; printed page breaks use volume-qualified numbers such as `2.44`. The former Volume I and II CTS files are retained under `deprecated/data/phi1017/phi015/` and are no longer registered in `__cts__.xml`.

The source books are Richard Mott Gummere's English translations (1917, 1920, 1925). [HathiTrust's catalog record](https://catalog.hathitrust.org/Record/100114761) links scans of all three volumes. The combined TEI header identifies each volume and links its scan. The canonical Latin is the citation and alignment reference, not a claim about the historical Latin edition from which Gummere translated.

## Production

- **Volume I, letters 1–65:** converted from the [corrected Markdown transcription](https://github.com/vim-voom/Seneca/blob/master/en/Seneca-Epistulae_Morales-en-Gummere.md), based on Wikisource. Its 725 sections follow the canonical Latin hierarchy. The 229 English printed-page starts were matched to the local scan by exact four-word sequences in monotonic order. The text has not been independently proofread page by page in this project. No model calls were made for this conversion.
- **Volume II, letters 66–92:** DeepSeek and Qwen 4 independently transcribed 235 facing spreads. Review decisions corrected the English and its notes. Astra checked note-marker candidates on 116 pages. A separate pass aligned the corrected English to 715 Latin sections; the models agreed at 681 of 688 proposed boundaries, and Qwen was chosen at the seven reviewed differences. The installed text includes 424 explanatory notes, 427 alerts, and 256 printed page breaks.
- **Volume III, letters 93–124:** DeepSeek and Qwen 4 independently transcribed 224 facing spreads. Review decisions corrected the English before separate section alignment. The models agreed at 663 boundaries; the user chose Qwen at all six differences. The installed text includes 307 explanatory notes, 309 alerts, and 224 printed page breaks. Two verse quotations inside notes are tagged with `<quote><l>`.

The TEI header contains the recorded Qwen and Astra charges and estimated DeepSeek charges for saved successful calls. Failed or unsaved calls can add cost.

## Rebuild

`tools/install_seneca_letters_combined.py` rebuilds the active CTS file from the deprecated Volume I and II files and the reviewed Volume III source in this directory. It uses the saved Volume I page-start map and the compact Volume III note catalog and decisions under `review/`; rebuilding makes no API calls. The installer also updates `data/phi1017/phi015/__cts__.xml`. Validate with:

```sh
python3 tools/install_seneca_letters_combined.py
hooktest . --filter phi1017.phi015
```

The old Volume II working source remains at `gummere.seneca-letters-volume2.1920.xml`; its section decisions are in `review/seneca-letters02-section-full-decisions.csv`.
The six selected Volume III section decisions are preserved in `review/seneca-letters03-section-decisions.json`.
