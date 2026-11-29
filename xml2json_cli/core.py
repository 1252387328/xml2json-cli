"""ElementTree-based XML utilities.

The mapping preserves attributes, leading text, and repeated children. Mixed
content tails, comments, processing instructions, and namespace prefixes are not
preserved. Expanded namespace names (``{uri}tag``) are preserved by default.
"""
from collections.abc import Mapping
import xml.etree.ElementTree as ET


def _keys(attr_prefix, text_key):
    if not isinstance(attr_prefix, str) or not attr_prefix:
        raise ValueError("attr_prefix must be a nonempty string")
    if not isinstance(text_key, str) or not text_key or text_key.startswith(attr_prefix):
        raise ValueError("text_key must be nonempty and distinct from attribute keys")


def _indent(root, indent):
    if not isinstance(indent, int) or indent < 0:
        raise ValueError("indent must be a nonnegative integer")
    if indent:
        ET.indent(root, space=" " * indent)
    return ET.tostring(root, encoding="unicode")


def xml_to_dict(xml_text, attr_prefix="@", text_key="#text", strip_namespaces=False):
    """Convert XML to a dictionary with one root key; scalar values are strings."""
    _keys(attr_prefix, text_key)

    def name(tag):
        return tag.split("}", 1)[-1] if strip_namespaces else tag

    def convert(element):
        result = {}
        for key, value in element.attrib.items():
            key = attr_prefix + name(key)
            if key in result:
                raise ValueError("namespace stripping produces duplicate attributes")
            result[key] = value
        for child in element:
            key, value = name(child.tag), convert(child)
            if key in result:
                if not isinstance(result[key], list):
                    result[key] = [result[key]]
                result[key].append(value)
            else:
                result[key] = value
        text = (element.text or "").strip()
        if not result:
            return text
        if text:
            result[text_key] = text
        return result

    root = ET.fromstring(xml_text)
    return {name(root.tag): convert(root)}


def dict_to_xml(data, root_name=None, attr_prefix="@", text_key="#text", indent=2):
    """Serialize a root-wrapped mapping, or wrap any value with root_name.

    Lists denote repeated children; None denotes an empty element.
    """
    _keys(attr_prefix, text_key)
    if root_name is None:
        if not isinstance(data, Mapping) or len(data) != 1:
            raise ValueError("data must contain exactly one root key, or supply root_name")
        root_name, data = next(iter(data.items()))
    if isinstance(data, list):
        raise ValueError("the root value cannot be a list")

    def build(name, value):
        if not isinstance(name, str) or not name:
            raise ValueError("element names must be nonempty strings")
        element = ET.Element(name)
        if isinstance(value, Mapping):
            for key, item in value.items():
                if not isinstance(key, str):
                    raise ValueError("mapping keys must be strings")
                if key == text_key:
                    if isinstance(item, (Mapping, list)):
                        raise ValueError("text must be a scalar")
                    element.text = "" if item is None else str(item)
                elif key.startswith(attr_prefix):
                    if not key[len(attr_prefix):] or isinstance(item, (Mapping, list)):
                        raise ValueError("attributes require names and scalar values")
                    element.set(key[len(attr_prefix):], "" if item is None else str(item))
                else:
                    for child in item if isinstance(item, list) else [item]:
                        element.append(build(key, child))
        elif isinstance(value, list):
            raise ValueError("nested lists cannot be represented as XML")
        elif value is not None:
            element.text = str(value)
        return element

    return _indent(build(root_name, data), indent)


def query_xpath(xml_text, expr):
    """Return serialized elements using ElementTree's relative XPath subset.

    A trailing /text() returns direct text strings; /@name returns attributes.
    Namespace names can use ElementTree's {uri}local notation.
    """
    root = ET.fromstring(xml_text)
    mode, attribute = "element", None
    if expr.endswith("/text()"):
        expr, mode = expr[:-7] or ".", "text"
    elif "/@" in expr:
        expr, attribute = expr.rsplit("/@", 1)
        expr, mode = expr or ".", "attribute"
    elements = root.findall(expr)
    if mode == "text":
        return [element.text or "" for element in elements]
    if mode == "attribute":
        return [element.attrib[attribute] for element in elements if attribute in element.attrib]
    result = []
    for element in elements:
        # ElementTree includes tails in tostring, although they are outside matches.
        tail = element.tail
        try:
            element.tail = None
            result.append(ET.tostring(element, encoding="unicode"))
        finally:
            element.tail = tail
    return result


def pretty_xml(xml_text, indent=2):
    """Parse and indent XML, returning a Unicode string without a declaration."""
    return _indent(ET.fromstring(xml_text), indent)
