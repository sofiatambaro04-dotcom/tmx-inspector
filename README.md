# TMX Inspector

A small Python tool that reads TMX translation memories (the standard exchange
format of CAT tools) and flags potentially problematic segments, so that they
can be reviewed before the memory is reused.

## Checks
- Empty source or target segments
- Duplicate segment pairs
- Anomalous source/target length ratio (< 0.5 or > 2)
- Numbers that differ between source and target

## Usage
```
pip install -r requirements.txt
python tmx_inspector.py sample.tmx --src en --tgt it
```

Options: `--src` and `--tgt` set the language codes, `--out` sets the output CSV
(default: `suspicious_segments.csv`).

## Example output
```
Total segments: 5
empty: 1
duplicate: 1
odd_ratio: 1
number_mismatch: 1
Saved 4 suspicious segments to suspicious_segments.csv
```

## Limitations
- The length-ratio thresholds vary across language pairs and are a first approximation.
- Number comparison is purely digit-based (it does not handle spelled-out numbers or different decimal formats).

## Next steps
- Tag consistency check
- Test on a real DGT-TM sample and report the results
