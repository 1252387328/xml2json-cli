"""Command-line interface for xml2json."""
import argparse
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from .core import dict_to_xml, pretty_xml, query_xpath, xml_to_dict


def _nonnegative(value):
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("indent must be nonnegative")
    return number


def main(argv=None):
    """Run the CLI, returning an exit status (zero on success)."""
    parser = argparse.ArgumentParser(description="Convert, format, and query XML")
    commands = parser.add_subparsers(dest="command", required=True)
    to_json = commands.add_parser("to-json", help="convert XML to JSON")
    to_json.add_argument("file", help="UTF-8 input file, or - for stdin")
    to_json.add_argument("--indent", type=_nonnegative, default=2)
    to_json.add_argument("--strip-ns", action="store_true")
    to_json.add_argument("--attr-prefix", default="@")
    to_xml = commands.add_parser("to-xml", help="convert JSON to XML")
    to_xml.add_argument("file")
    to_xml.add_argument("--root")
    to_xml.add_argument("--indent", type=_nonnegative, default=2)
    query = commands.add_parser("query", help="evaluate an ElementTree XPath")
    query.add_argument("file")
    query.add_argument("xpath")
    query.add_argument("--json", action="store_true")
    pretty = commands.add_parser("pretty", help="pretty-print XML")
    pretty.add_argument("file")
    pretty.add_argument("--indent", type=_nonnegative, default=2)
    args = parser.parse_args(argv)
    try:
        source = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        if args.command == "to-json":
            output = json.dumps(xml_to_dict(source, attr_prefix=args.attr_prefix,
                                           strip_namespaces=args.strip_ns),
                                ensure_ascii=False, indent=args.indent)
        elif args.command == "to-xml":
            output = dict_to_xml(json.loads(source), root_name=args.root, indent=args.indent)
        elif args.command == "pretty":
            output = pretty_xml(source, args.indent)
        else:
            matches = query_xpath(source, args.xpath)
            output = json.dumps(matches, ensure_ascii=False) if args.json else "\n".join(matches)
        print(output)
    except (OSError, ValueError, ET.ParseError, SyntaxError, TypeError, LookupError) as exc:
        print(f"xml2json: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
