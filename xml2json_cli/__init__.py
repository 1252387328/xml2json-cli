"""Zero-dependency XML conversion and querying utilities."""
from .core import dict_to_xml, pretty_xml, query_xpath, xml_to_dict

__all__ = ["xml_to_dict", "dict_to_xml", "query_xpath", "pretty_xml"]
__version__ = "1.0.0"
