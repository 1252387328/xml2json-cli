import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from xml2json_cli import dict_to_xml, pretty_xml, query_xpath, xml_to_dict


class ConversionTests(unittest.TestCase):
    def test_attributes_and_text(self):
        self.assertEqual(xml_to_dict('<item id="1"> hello </item>'),
                         {'item': {'@id': '1', '#text': 'hello'}})

    def test_repeated_siblings(self):
        self.assertEqual(xml_to_dict('<r><a>1</a><b/><a>2</a><a>3</a></r>'),
                         {'r': {'a': ['1', '2', '3'], 'b': ''}})

    def test_round_trip(self):
        data = {'catalog': {'@version': '1', 'item': [
            {'@id': '1', '#text': 'A & B'}, {'@id': '2', '#text': '<C>'}], 'empty': ''}}
        self.assertEqual(xml_to_dict(dict_to_xml(data)), data)

    def test_custom_keys(self):
        data = {'r': {'$id': '1', 'value': 'hello'}}
        self.assertEqual(xml_to_dict(dict_to_xml(data, attr_prefix='$', text_key='value'),
                                     attr_prefix='$', text_key='value'), data)

    def test_explicit_root_and_scalars(self):
        self.assertEqual(xml_to_dict(dict_to_xml({'n': 3, 'empty': None}, root_name='r')),
                         {'r': {'n': '3', 'empty': ''}})
        self.assertEqual(dict_to_xml('hello', root_name='r'), '<r>hello</r>')

    def test_namespaces(self):
        source = '<r xmlns="urn:test" xmlns:x="urn:attr" x:id="1"><a>v</a></r>'
        data = xml_to_dict(source)
        self.assertEqual(data, {'{urn:test}r': {'@{urn:attr}id': '1', '{urn:test}a': 'v'}})
        self.assertEqual(xml_to_dict(dict_to_xml(data)), data)
        self.assertEqual(xml_to_dict(source, strip_namespaces=True),
                         {'r': {'@id': '1', 'a': 'v'}})

    def test_namespace_collision(self):
        with self.assertRaises(ValueError):
            xml_to_dict('<r xmlns:x="x" xmlns:y="y" x:a="1" y:a="2"/>', strip_namespaces=True)

    def test_invalid_xml(self):
        for operation in (xml_to_dict, pretty_xml, lambda s: query_xpath(s, '.')):
            with self.subTest(operation=operation), self.assertRaises(ET.ParseError):
                operation('<r>')

    def test_invalid_mapping(self):
        for data in ({}, {'a': '', 'b': ''}, {'a': []}, {'a': {'@': 'x'}}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                dict_to_xml(data)
        with self.assertRaises(ValueError):
            xml_to_dict('<r/>', attr_prefix='')
        with self.assertRaises(ValueError):
            pretty_xml('<r/>', -1)

    def test_pretty(self):
        self.assertEqual(pretty_xml('<r><a>1</a><b/></r>', 4),
                         '<r>\n    <a>1</a>\n    <b />\n</r>')
        self.assertEqual(pretty_xml('<r><a/></r>', 0), '<r><a /></r>')

    def test_xpath(self):
        source = '<r><item id="1">A</item>tail<item id="2">B</item><empty/></r>'
        self.assertEqual(query_xpath(source, './/item'),
                         ['<item id="1">A</item>', '<item id="2">B</item>'])
        self.assertEqual(query_xpath(source, "./item[@id='2']/text()"), ['B'])
        self.assertEqual(query_xpath(source, './item/@id'), ['1', '2'])
        self.assertEqual(query_xpath(source, './empty/text()'), [''])
        self.assertEqual(query_xpath(source, './missing'), [])
        self.assertEqual(query_xpath('<r xmlns="u"><a/></r>', './{u}a'),
                         ['<ns0:a xmlns:ns0="u" />'])


class CLITests(unittest.TestCase):
    def run_cli(self, *args, source=None):
        return subprocess.run([sys.executable, '-m', 'xml2json_cli.cli', *args],
                              input=source, text=True, capture_output=True)

    def test_to_json_stdin(self):
        result = self.run_cli('to-json', '-', '--strip-ns', '--attr-prefix', '$',
                              '--indent', '0', source='<r xmlns="u" id="1"/>')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {'r': {'$id': '1'}})

    def test_to_xml_stdin(self):
        result = self.run_cli('to-xml', '-', '--root', 'r', '--indent', '4',
                              source='{"a": ["1", "2"]}')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(xml_to_dict(result.stdout), {'r': {'a': ['1', '2']}})
        self.assertIn('\n    <a>', result.stdout)

    def test_file_commands(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'input.xml'
            path.write_text('<r><a>one</a><a>two</a></r>', encoding='utf-8')
            for args in [('to-json', str(path)), ('pretty', str(path), '--indent', '3'),
                         ('query', str(path), './a/text()'),
                         ('query', str(path), './a/text()', '--json')]:
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                if args[0] == 'pretty':
                    self.assertIn('\n   <a>', result.stdout)
                elif '--json' in args:
                    self.assertEqual(json.loads(result.stdout), ['one', 'two'])
                elif args[0] == 'query':
                    self.assertEqual(result.stdout, 'one\ntwo\n')
            path.write_text('{"r": "ok"}', encoding='utf-8')
            result = self.run_cli('to-xml', str(path))
            self.assertEqual(result.stdout, '<r>ok</r>\n')

    def test_errors(self):
        cases = [(('to-json', '-'), '<bad>'), (('to-xml', '-'), '{bad'),
                 (('pretty', '-'), '<bad>'), (('query', '-', './/['), '<r/>'),
                 (('to-json', '/nonexistent/xml2json-input'), None),
                 (('pretty', '-', '--indent', '-1'), '<r/>')]
        for args, source in cases:
            with self.subTest(args=args):
                result = self.run_cli(*args, source=source)
                self.assertNotEqual(result.returncode, 0)
                self.assertTrue(result.stderr)
                self.assertNotIn('Traceback', result.stderr)


if __name__ == '__main__':
    unittest.main()
