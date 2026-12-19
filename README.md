# TMX Inspector

A small Python tool that reads TMX translation memories (the standard exchange
format of CAT tools) and flags potentially problematic segments, so that they
can be reviewed before the memory is reused.

## Checks
- Empty source or target segments
- Duplicate segment pairs
- Anomalous source/target length ratio (< 0.5 or > 2), for segments of at least 20 characters
- Numbers that differ between source and target (codes at the start of a segment, such as CELEX numbers, are ignored)
- Garbled characters (CJK characters inside English or Italian text), a sign of encoding problems

## Usage
```
pip install -r requirements.txt
python tmx_inspector.py sample.tmx --src en --tgt it
python tmx_inspector.py file.tmx.gz --src en --tgt it --max-segments 50000
```

Options: `--src` and `--tgt` set the language codes, `--out` sets the output CSV
(default: `suspicious_segments.csv`), `--max-segments` reads only the first N
segments. Gzipped files are supported. The CSV lists, for each flagged segment,
the numbers found only in the source (`only_src`) and only in the target (`only_tgt`).

## Example output
```
Total segments: 5
empty: 1
duplicate: 1
odd_ratio: 1
number_mismatch: 1
garbled_chars: 0
Saved 4 suspicious segments to suspicious_segments.csv
```

## Test on real data
The tool was tested on the first 50,000 segments of the English-Italian DGT
Translation Memory (European Commission, JRC), downloaded from OPUS. The corpus
is already filtered, so there were no empty or duplicate segments.

| Version | Change | number_mismatch | odd_ratio | garbled_chars | Total flagged |
|---|---|---|---|---|---|
| 0.1 | first version | 4,121 (8.2%) | 750 (1.5%) | not checked | 4,737 |
| 0.2 | CELEX codes ignored, short segments skipped in the length check | 1,726 (3.5%) | 439 (0.9%) | not checked | 2,067 |
| 0.3 | more code prefixes, garbled-characters check added | 1,712 (3.4%) | 439 (0.9%) | 2,020 (4.0%) | 3,875 |
| 0.4 | prefix pattern extended to codes such as "12003 T:" | 1,700 (3.4%) | 439 (0.9%) | 2,020 (4.0%) | 3,863 |

**Manual review of v0.1.** In a random sample of 30 flagged number mismatches,
17 were CELEX codes that appear only in the Italian text, and most of the rest
were numbers written differently in the two languages.

**Manual review of v0.2.** In a new random sample of 30 flagged number mismatches:
- 18 (60%) were false positives: 7 were other code prefixes not yet handled
  (e.g. "395 R 0060:", "4.72:") and 11 were numbers written in words or in a
  different format (e.g. "ten" vs "10", "10th EDF" vs "decimo FES", "1-3" vs "1, 2, 3").
- 12 (40%) were real differences between the two texts. Four were clear errors
  or misalignments, for instance "Directive 2000/69/EC" translated as
  "2008/69/CE", and an Italian segment containing English text. Eight were
  omissions or additions between the English and Italian versions.
- Three segments also contained garbled characters (encoding problems).

Versions 0.3 and 0.4 were not manually reviewed.

**Unexplained results**
- The prefix cases in the v0.2 sample (7 out of 30) suggested that handling more
  code formats would remove a few hundred flags. In practice v0.3 removed 14 and
  v0.4 a further 12. A check on the v0.3 output showed that 252 of the 1,712
  flagged segments still began with a code-like prefix, and 9 of the first 10 were
  codes of accession acts and treaties (e.g. "12003 T:"). Extending the pattern to
  these codes in v0.4 removed only 12 flags, so this was not the main cause.
  The reason for the gap has not been found.
- The 2,020 segments flagged for garbled characters were not inspected. In the few
  examples seen during the v0.2 review, the problem looked like a corrupted "<"
  character, but this has not been checked on the whole set.

## Limitations
- The length-ratio thresholds vary across language pairs and are a first approximation.
- Number comparison is digit-based: it does not recognise numbers written in words
  ("ten" vs "10"), ranges ("1-3" vs "1, 2, 3"), different date formats
  ("18.12.1989" vs "18 dicembre 1989") or abbreviated years ("1999" vs "99").
- Skipping short segments in the length check may hide a few real misalignments.
- The manual reviews cover only 30 segments each, so the percentages are rough
  estimates (about 25-58% for the share of real differences in v0.2).

## Next steps
- Find out why the prefix fixes had so little effect on the full data
- Review a sample of the garbled-character flags
- Convert numbers written in words for the main language pairs
- Handle date formats and abbreviated years
- Tag consistency check
