"""Command line entry point."""
from __future__ import annotations

import argparse
import json
import os
import sys

from .aligner import DEFAULT_MODEL, align_file
from .corpus import build_lines, read_lines
from .output import write_outputs
from .quality import enforce_order, low_confidence, summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="karaoke-align",
        description="Align plain lyric lines to a song with a Japanese karaoke "
                    "CTC model. No timestamps are needed or trusted.")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("align", help="align lyrics to an audio file")
    run.add_argument("--audio", required=True, help="wav/flac/ogg audio file")
    run.add_argument("--lyrics", required=True, help="one lyric line per text line")
    run.add_argument("--romaji", help="optional romaji per line; generated when omitted")
    run.add_argument("--out", default="out", help="output directory (default: out)")
    run.add_argument("--title", default="", help="title used in the review report")
    run.add_argument("--model", default=DEFAULT_MODEL)
    run.add_argument("--device", default="auto", choices=("auto", "cuda", "cpu"))
    run.add_argument("--chunk-seconds", type=float, default=30.0)
    run.add_argument("--context-seconds", type=float, default=1.0)
    run.add_argument("--json", action="store_true", help="print a JSON summary")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command != "align":
        parser.error("unknown command")
    try:
        texts = read_lines(args.lyrics)
        romaji = read_lines(args.romaji) if args.romaji else None
        lines = build_lines(texts, romaji)
        alignment = align_file(
            args.audio, lines, model_id=args.model, device=args.device,
            chunk_seconds=args.chunk_seconds, context_seconds=args.context_seconds)
        starts = enforce_order([line.start for line in alignment.lines])
        title = args.title or os.path.splitext(os.path.basename(args.lyrics))[0]
        paths = write_outputs(args.out, alignment, starts, title)
        info = summary(alignment.lines)
        report = {
            "lines": info["lines"],
            "lowConfidence": info["lowConfidence"],
            "medianScore": info["medianScore"],
            "duration": alignment.duration,
            "elapsedSeconds": alignment.elapsed_seconds,
            "model": alignment.model,
            "outputs": paths,
            "lowLines": [
                {"line": line.line.index, "start": starts[line.line.index - 1],
                 "score": line.score, "text": line.line.text}
                for line in low_confidence(alignment.lines)
            ],
        }
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print("aligned %d lines in %ss with %s"
                  % (info["lines"], alignment.elapsed_seconds, alignment.model))
            print("median score %.3f, low confidence %d line(s)"
                  % (info["medianScore"], info["lowConfidence"]))
            for name, path in paths.items():
                print("  %-7s %s" % (name, path))
            for item in report["lowLines"]:
                print("  review L%d %.2fs %s (score %.3f)"
                      % (item["line"], item["start"], item["text"], item["score"]))
        return 0
    except (OSError, ValueError, RuntimeError) as error:
        print("karaoke-align: %s: %s" % (type(error).__name__, error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
