import argparse
import gzip
import re
import xml.etree.ElementTree as ET
from collections import Counter

import pandas as pd

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

# Codes that sometimes precede a segment and are not part of the translation
PREFIX_PATTERNS = [
    re.compile(r"^[«»\"']?\d{3,5}\s?[A-Z]\s?(\d{4})?\s?:\s*"),  # CELEX, e.g. "32004 D 0332:", "395 R 0060:", "12003 T:"
    re.compile(r"^\d{1,2}\.\d{1,2}:\s*"),                      # list codes, e.g. "4.72:"
    re.compile(r"^\d\s\d{2}\s[A-Z]\s?:\s*"),                    # codes such as "1 94 N:"
]

# Garbled text: CJK characters inside an English or Italian segment
GARBLED = re.compile(r"[\u4e00-\u9fff]")

# Very short segments are skipped by the length-ratio check
MIN_LENGTH = 20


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


def strip_prefix(text):
    for pattern in PREFIX_PATTERNS:
        text = pattern.sub("", text)
    return text


def number_diff(src_text, tgt_text):
    """Return the numbers found only in the source and only in the target."""
    src_nums = Counter(re.findall(r"\d+", strip_prefix(src_text)))
    tgt_nums = Counter(re.findall(r"\d+", strip_prefix(tgt_text)))
    only_src = list((src_nums - tgt_nums).elements())
    only_tgt = list((tgt_nums - src_nums).elements())
    return " ".join(only_src), " ".join(only_tgt)


def qa_checks(df, src, tgt):
    """Add QA flag columns to the DataFrame."""
    df = df.copy()
    df["empty"] = (df[src] == "") | (df[tgt] == "")
    df["duplicate"] = df.duplicated(subset=[src, tgt])
    df["len_ratio"] = df[tgt].str.len() / df[src].str.len().clip(lower=1)
    long_enough = df[src].str.len() >= MIN_LENGTH
    df["odd_ratio"] = (
        ~df["empty"] & long_enough & ((df["len_ratio"] < 0.5) | (df["len_ratio"] > 2))
    )
    diffs = [number_diff(s, t) for s, t in zip(df[src], df[tgt])]
    df["only_src"] = [d[0] for d in diffs]
    df["only_tgt"] = [d[1] for d in diffs]
    df["number_mismatch"] = (df["only_src"] != "") | (df["only_tgt"] != "")
    df["garbled_chars"] = df[src].str.contains(GARBLED) | df[tgt].str.contains(GARBLED)
    return df


def main():
    parser = argparse.ArgumentParser(description="Quality checks for TMX files")
    parser.add_argument("tmx", help="path to the TMX file (.tmx or .tmx.gz)")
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
    flags = ["empty", "duplicate", "odd_ratio", "number_mismatch", "garbled_chars"]

    print(f"Total segments: {len(df)}")
    for flag in flags:
        print(f"{flag}: {int(df[flag].sum())}")

    suspicious = df[df[flags].any(axis=1)]
    suspicious.to_csv(args.out, index=False)
    print(f"Saved {len(suspicious)} suspicious segments to {args.out}")


if __name__ == "__main__":
    main()
