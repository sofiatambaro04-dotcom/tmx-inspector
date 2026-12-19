import argparse
import gzip
import re
import xml.etree.ElementTree as ET

import pandas as pd

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def read_tmx(path, max_segments=None):
    """Read a TMX file (plain or .gz) and return a DataFrame with one column per language.

    Uses incremental parsing, so large files do not need to fit in memory at once.
    """
    opener = gzip.open if str(path).endswith(".gz") else open
    rows = []
    with opener(path, "rb") as f:
        for _, tu in ET.iterparse(f, events=("end",)):
            if tu.tag != "tu":
                continue
            segments = {}
            for tuv in tu.iter("tuv"):
                lang = tuv.get(XML_LANG) or tuv.get("lang")
                seg = tuv.find("seg")
                if lang is None or seg is None:
                    continue
                segments[lang[:2].lower()] = "".join(seg.itertext()).strip()
            rows.append(segments)
            tu.clear()
            if max_segments and len(rows) >= max_segments:
                break
    return pd.DataFrame(rows).fillna("")


def extract_numbers(text):
    return sorted(re.findall(r"\d+", text))


def qa_checks(df, src, tgt):
    """Add QA flag columns to the DataFrame."""
    df = df.copy()
    df["empty"] = (df[src] == "") | (df[tgt] == "")
    df["duplicate"] = df.duplicated(subset=[src, tgt])
    df["len_ratio"] = df[tgt].str.len() / df[src].str.len().clip(lower=1)
    df["odd_ratio"] = ~df["empty"] & ((df["len_ratio"] < 0.5) | (df["len_ratio"] > 2))
    df["number_mismatch"] = df[src].map(extract_numbers) != df[tgt].map(extract_numbers)
    return df


def main():
    parser = argparse.ArgumentParser(description="Quality checks for TMX files")
    parser.add_argument("tmx", help="path to the TMX file")
    parser.add_argument("--src", default="en", help="source language code")
    parser.add_argument("--tgt", default="it", help="target language code")
    parser.add_argument("--out", default="suspicious_segments.csv", help="output CSV")
    parser.add_argument("--max-segments", type=int, default=None, help="read only the first N segments")
    args = parser.parse_args()

    df = read_tmx(args.tmx, args.max_segments)
    if args.src not in df.columns or args.tgt not in df.columns:
        print(f"Languages found in file: {list(df.columns)}")
        print("Use --src and --tgt to choose the right ones.")
        return

    df = qa_checks(df, args.src, args.tgt)
    flags = ["empty", "duplicate", "odd_ratio", "number_mismatch"]

    print(f"Total segments: {len(df)}")
    for flag in flags:
        print(f"{flag}: {int(df[flag].sum())}")

    suspicious = df[df[flags].any(axis=1)]
    suspicious.to_csv(args.out, index=False)
    print(f"Saved {len(suspicious)} suspicious segments to {args.out}")


if __name__ == "__main__":
    main()
