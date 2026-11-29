# xml2json-cli

Zero-dependency Python 3.10+ library and CLI built on `xml.etree.ElementTree`.
Convert XML and JSON, format XML, and query XML using ElementTree XPath.

Install locally with `python3 -m pip install .`, then use `xml2json`.
Without installation, use `python3 -m xml2json_cli.cli`.

```sh
xml2json to-json input.xml --indent 2
cat input.xml | xml2json to-json - --strip-ns --attr-prefix '@'
xml2json to-xml input.json --root catalog --indent 4
xml2json pretty input.xml --indent 2
xml2json query input.xml './/item'
xml2json query input.xml './/item/text()' --json
xml2json query input.xml './/item/@id' --json
```

All commands accept `-` for UTF-8 stdin, write results to stdout, and report
errors to stderr with a nonzero exit status. Indentation defaults to 2; use 0
to disable added indentation. Query prints one match per line, or a JSON array
with `--json`.

```python
from xml2json_cli import xml_to_dict, dict_to_xml, pretty_xml, query_xpath

data = xml_to_dict('<items><item id="1">Hello</item><item>World</item></items>')
# {'items': {'item': [{'@id': '1', '#text': 'Hello'}, 'World']}}
xml = dict_to_xml(data)
assert xml_to_dict(xml) == data
print(query_xpath(xml, './item/text()'))  # ['Hello', 'World']
print(pretty_xml(xml, indent=4))
```

The mapping has one root key. Attributes use `@`, leading text uses `#text`,
repeated sibling tags become lists, and text-only or empty elements become
strings. Text is trimmed. `None` serializes as an empty element; other scalar
values become strings. Both conversion functions accept `attr_prefix` and
`text_key`. `dict_to_xml(..., root_name='name')` wraps the supplied value;
without it, the mapping must contain exactly one root key.

Namespace names retain `{uri}local` notation by default; serialization may
assign new prefixes. `strip_namespaces=True` (`--strip-ns`) removes namespace
URIs, merging same-name children; colliding attribute names raise `ValueError`.
XPath expressions are relative to the document root (`.` selects the root),
using the standard ElementTree subset, not full XPath. The query helper returns
serialized element strings, or direct text/attribute strings with trailing
`/text()` or `/@name`. Use `{uri}local` for namespaced query names.

This is a structural conversion: mixed-content tails, original sibling order
across different tag names, comments, processing instructions, declarations,
and original namespace prefixes are not preserved. Pretty-printing can add
whitespace. Element names supplied in JSON must be valid XML names. Library
parse failures raise `xml.etree.ElementTree.ParseError`; invalid mapping shapes
raise `ValueError`. No third-party runtime packages are required.

Run tests:

```sh
python3 -m unittest discover -s tests -v
```

MIT licensed.
