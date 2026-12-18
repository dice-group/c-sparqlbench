#!/usr/bin/env python3
"""
SPARQL 1.1 feature extractor based on the rdflib SPARQL parse tree.

Each query/update is parsed with rdflib (parseQuery / parseUpdate) and the
resulting parse tree is walked to detect the 122 SPARQL 1.1 features defined
in categories/*.csv (BuiltInCall 58, Expression 17, Miscellaneous 15, Path 7,
QueryForm 4, Service 2, SolutionModifier 5, SubQuery 1, Update 13).

Using the parse tree instead of regular expressions avoids false positives
such as counting every '/' as a sequence path or every '?var' as a
zero-or-one path.
"""

import logging
import re
import warnings
from pathlib import Path
from typing import Any, List, Optional, Set, Tuple

from pyparsing import ParseResults
from rdflib import XSD
from rdflib.plugins.sparql.parser import parseQuery, parseUpdate
from rdflib.plugins.sparql.parserutils import CompValue

logging.getLogger('rdflib').setLevel(logging.CRITICAL)

# Feature names follow categories/*.csv. The order matches the CSV numbering.
CATEGORY_FEATURES = {
    'BuiltInCall': [
        'STR', 'LANG', 'LANGMATCHES', 'DATATYPE', 'BOUND', 'IRI', 'BNODE',
        'RAND', 'ABS', 'CEIL', 'FLOOR', 'ROUND', 'CONCAT', 'STRLEN', 'UCASE',
        'LCASE', 'ENCODE_FOR_URI', 'CONTAINS', 'STRSTARTS', 'STRENDS',
        'STRBEFORE', 'STRAFTER', 'YEAR', 'MONTH', 'DAY', 'HOURS', 'MINUTES',
        'SECONDS', 'TIMEZONE', 'TZ', 'NOW', 'UUID', 'STRUUID', 'MD5', 'SHA1',
        'SHA256', 'SHA384', 'SHA512', 'COALESCE', 'IF', 'STRLANG', 'STRDT',
        'sameTerm', 'isIRI', 'isBLANK', 'isLITERAL',
        'COUNT', 'SUM', 'MIN', 'MAX', 'AVG', 'SAMPLE', 'GROUP_CONCAT',
        'REPLACE', 'REGEX', 'EXISTS', 'NOT EXISTS', 'SUBSTR',
    ],
    'Expression': [
        'ConditionalAND', 'ConditionalOR',
        'Addition', 'Subtraction', 'Multiplication', 'Division',
        'Equal', 'GreaterThan', 'GreaterThanOrEqual', 'notEqual', 'lessThan',
        'lessThanOrEqual', 'IN', 'NOT IN',
        'unary_plus', 'unary_not', 'unary_minus',
    ],
    'Miscellaneous': [
        'Bind', 'Distinct', 'Filter', 'Named', 'Optional', 'Reduced', 'Union',
        'Values', 'Minus',
        'xsd_boolean', 'xsd_decimal', 'xsd_double', 'xsd_float',
        'xsd_integer', 'xsd_string',
    ],
    'Path': [
        'AltPath', 'InversePath', 'negated_path', 'oneOrMorePath', 'SeqPath',
        'ZeroOrMorePath', 'ZeroOrOnePath',
    ],
    'QueryForm': ['ASK', 'CONSTRUCT', 'DESCRIBE', 'SELECT'],
    'Service': ['service', 'service silent'],
    'SolutionModifier': ['GROUP BY', 'HAVING', 'ORDER BY', 'LIMIT', 'OFFSET'],
    'SubQuery': ['SubQuery'],
    'Update': [
        'LOAD', 'CLEAR', 'DROP', 'CREATE', 'ADD', 'MOVE', 'COPY',
        'InsertData', 'DeleteData', 'DeleteWhere',
        'delete using', 'insert using', 'insert with',
    ],
}

# rdflib Builtin_<NAME> -> feature name
_BUILTIN_MAP = {
    'STR': 'STR', 'LANG': 'LANG', 'LANGMATCHES': 'LANGMATCHES',
    'DATATYPE': 'DATATYPE', 'BOUND': 'BOUND', 'IRI': 'IRI', 'BNODE': 'BNODE',
    'RAND': 'RAND', 'ABS': 'ABS', 'CEIL': 'CEIL', 'FLOOR': 'FLOOR',
    'ROUND': 'ROUND', 'CONCAT': 'CONCAT', 'STRLEN': 'STRLEN', 'UCASE': 'UCASE',
    'LCASE': 'LCASE', 'ENCODE_FOR_URI': 'ENCODE_FOR_URI',
    'CONTAINS': 'CONTAINS', 'STRSTARTS': 'STRSTARTS', 'STRENDS': 'STRENDS',
    'STRBEFORE': 'STRBEFORE', 'STRAFTER': 'STRAFTER', 'YEAR': 'YEAR',
    'MONTH': 'MONTH', 'DAY': 'DAY', 'HOURS': 'HOURS', 'MINUTES': 'MINUTES',
    'SECONDS': 'SECONDS', 'TIMEZONE': 'TIMEZONE', 'TZ': 'TZ', 'NOW': 'NOW',
    'UUID': 'UUID', 'STRUUID': 'STRUUID', 'MD5': 'MD5', 'SHA1': 'SHA1',
    'SHA256': 'SHA256', 'SHA384': 'SHA384', 'SHA512': 'SHA512',
    'COALESCE': 'COALESCE', 'IF': 'IF', 'STRLANG': 'STRLANG', 'STRDT': 'STRDT',
    'sameTerm': 'sameTerm', 'isIRI': 'isIRI', 'isBLANK': 'isBLANK',
    'isLITERAL': 'isLITERAL', 'REPLACE': 'REPLACE', 'REGEX': 'REGEX',
    'EXISTS': 'EXISTS', 'NOTEXISTS': 'NOT EXISTS', 'SUBSTR': 'SUBSTR',
    'URI': 'IRI',  # URI() is a synonym of IRI()
}

_AGGREGATE_MAP = {
    'Aggregate_Count': 'COUNT', 'Aggregate_Sum': 'SUM', 'Aggregate_Min': 'MIN',
    'Aggregate_Max': 'MAX', 'Aggregate_Avg': 'AVG',
    'Aggregate_Sample': 'SAMPLE', 'Aggregate_GroupConcat': 'GROUP_CONCAT',
}

_RELATIONAL_MAP = {
    '=': 'Equal', '!=': 'notEqual', '<': 'lessThan', '>': 'GreaterThan',
    '<=': 'lessThanOrEqual', '>=': 'GreaterThanOrEqual',
    'IN': 'IN', 'NOT IN': 'NOT IN',
}

_CAST_MAP = {
    str(XSD.boolean): 'xsd_boolean', str(XSD.decimal): 'xsd_decimal',
    str(XSD.double): 'xsd_double', str(XSD.float): 'xsd_float',
    str(XSD.integer): 'xsd_integer', str(XSD.string): 'xsd_string',
}

_QUERY_FORMS = {
    'SelectQuery': 'SELECT', 'ConstructQuery': 'CONSTRUCT',
    'AskQuery': 'ASK', 'DescribeQuery': 'DESCRIBE',
}

_UPDATE_OPS = {
    'Load': 'LOAD', 'Clear': 'CLEAR', 'Drop': 'DROP', 'Create': 'CREATE',
    'Add': 'ADD', 'Move': 'MOVE', 'Copy': 'COPY',
    'InsertData': 'InsertData', 'DeleteData': 'DeleteData',
    'DeleteWhere': 'DeleteWhere',
}

_UPDATE_KEYWORDS = re.compile(
    r'\b(INSERT|DELETE|LOAD|CLEAR|DROP|CREATE|ADD|MOVE|COPY)\b', re.I)
_MULTI_SPACE = re.compile(r' {3,}')
_COMMENTS = re.compile(r'(?m)(^|\s)#[^\n]*')
_IRIS_AND_STRINGS = re.compile(r'<[^<>\s]*>|"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'')


def total_feature_count() -> int:
    return sum(len(f) for f in CATEGORY_FEATURES.values())


def _children(node: Any):
    if isinstance(node, CompValue):
        return list(node.values())
    if isinstance(node, ParseResults):
        return list(node)
    if isinstance(node, (list, tuple)):
        return list(node)
    if isinstance(node, dict):
        return list(node.values())
    return []


def _get(node: Any, key: str) -> Any:
    # CompValue.get() does not return None for missing keys, so use dict.get.
    return dict.get(node, key) if isinstance(node, dict) else None


def _has(node: CompValue, key: str) -> bool:
    value = _get(node, key)
    if value is None:
        return False
    if isinstance(value, (list, ParseResults)):
        return len(value) > 0
    return True


def _as_list(value: Any) -> list:
    if value is None:
        return []
    if isinstance(value, (list, ParseResults)):
        return list(value)
    return [value]


def _collect_prefixes(node: Any, prefixes: dict):
    if isinstance(node, CompValue) and node.name == 'PrefixDecl':
        prefixes[str(_get(node, 'prefix') or '')] = str(_get(node, 'iri'))
    for child in _children(node):
        if isinstance(child, (CompValue, ParseResults, list, tuple, dict)):
            _collect_prefixes(child, prefixes)


def _resolve_iri(iri: Any, prefixes: dict) -> Optional[str]:
    if isinstance(iri, CompValue) and iri.name == 'pname':
        prefix = str(_get(iri, 'prefix') or '')
        namespace = prefixes.get(prefix)
        if namespace is None and prefix == 'xsd':
            namespace = str(XSD)
        if namespace is None:
            return None
        return namespace + str(_get(iri, 'localname') or '')
    return str(iri) if iri is not None else None


def _visit(node: Any, features: Set[str], prefixes: dict):
    if isinstance(node, CompValue):
        name = node.name

        if name.startswith('Builtin_'):
            feat = _BUILTIN_MAP.get(name[len('Builtin_'):])
            if feat:
                features.add(feat)
        elif name in _AGGREGATE_MAP:
            features.add(_AGGREGATE_MAP[name])
        elif name in _QUERY_FORMS:
            features.add(_QUERY_FORMS[name])
            modifier = _get(node, 'modifier')
            if modifier == 'DISTINCT':
                features.add('Distinct')
            elif modifier == 'REDUCED':
                features.add('Reduced')
        elif name == 'SubSelect':
            features.add('SubQuery')
            modifier = _get(node, 'modifier')
            if modifier == 'DISTINCT':
                features.add('Distinct')
            elif modifier == 'REDUCED':
                features.add('Reduced')
        elif name == 'ConditionalAndExpression' and _has(node, 'other'):
            features.add('ConditionalAND')
        elif name == 'ConditionalOrExpression' and _has(node, 'other'):
            features.add('ConditionalOR')
        elif name == 'AdditiveExpression':
            for op in _as_list(_get(node, 'op')):
                features.add('Addition' if op == '+' else 'Subtraction')
        elif name == 'MultiplicativeExpression':
            for op in _as_list(_get(node, 'op')):
                features.add('Multiplication' if op == '*' else 'Division')
        elif name == 'RelationalExpression':
            op = _get(node, 'op')
            if op is not None:
                feat = _RELATIONAL_MAP.get(' '.join(str(op).upper().split()))
                if feat:
                    features.add(feat)
        elif name == 'UnaryNot':
            features.add('unary_not')
        elif name == 'UnaryMinus':
            features.add('unary_minus')
        elif name == 'UnaryPlus':
            features.add('unary_plus')
        elif name == 'Function':
            feat = _CAST_MAP.get(_resolve_iri(_get(node, 'iri'), prefixes))
            if feat:
                features.add(feat)
        elif name == 'PathAlternative' and len(_as_list(_get(node, 'part'))) > 1:
            features.add('AltPath')
        elif name == 'PathSequence' and len(_as_list(_get(node, 'part'))) > 1:
            features.add('SeqPath')
        elif name == 'PathEltOrInverse':
            features.add('InversePath')
        elif name == 'PathElt':
            mod = _get(node, 'mod')
            if mod == '*':
                features.add('ZeroOrMorePath')
            elif mod == '+':
                features.add('oneOrMorePath')
            elif mod == '?':
                features.add('ZeroOrOnePath')
        elif name == 'PathNegatedPropertySet':
            features.add('negated_path')
        elif name == 'Bind':
            features.add('Bind')
        elif name == 'Filter':
            features.add('Filter')
        elif name == 'OptionalGraphPattern':
            features.add('Optional')
        elif name == 'MinusGraphPattern':
            features.add('Minus')
        elif name == 'GroupOrUnionGraphPattern' and len(_as_list(_get(node, 'graph'))) > 1:
            features.add('Union')
        elif name == 'InlineData':
            features.add('Values')
        elif name == 'GraphGraphPattern':
            features.add('Named')
        elif name == 'ServiceGraphPattern':
            features.add('service silent' if _get(node, 'silent') else 'service')
        elif name == 'GroupClause':
            features.add('GROUP BY')
        elif name == 'HavingClause':
            features.add('HAVING')
        elif name == 'OrderClause':
            features.add('ORDER BY')
        elif name == 'LimitOffsetClauses':
            if _get(node, 'limit') is not None:
                features.add('LIMIT')
            if _get(node, 'offset') is not None:
                features.add('OFFSET')
        elif name in _UPDATE_OPS:
            features.add(_UPDATE_OPS[name])
        elif name == 'Modify':
            has_using = _has(node, 'using')
            if has_using and _has(node, 'delete'):
                features.add('delete using')
            if has_using and _has(node, 'insert'):
                features.add('insert using')
            if _has(node, 'withClause') and _has(node, 'insert'):
                features.add('insert with')

    for child in _children(node):
        if isinstance(child, (CompValue, ParseResults, list, tuple, dict)):
            _visit(child, features, prefixes)


def parse_sparql(query_text: str) -> Tuple[Optional[Any], Optional[str]]:
    """Parse text as a query, or as an update if query parsing fails.

    Some benchmarks store queries flattened to a single line, so a '#'
    comment swallows the rest of the query. If parsing fails for such a
    query, the original line breaks (now runs of spaces) are restored and
    parsing is retried.

    Returns (parse_tree, error_message).
    """
    tree, error = _parse(query_text)
    if tree is None and '#' in query_text and '\n' not in query_text.strip():
        tree, _ = _parse(_MULTI_SPACE.sub('\n', query_text))
    return tree, (None if tree is not None else error)


def _parse(query_text: str) -> Tuple[Optional[Any], Optional[str]]:
    stripped = _IRIS_AND_STRINGS.sub(' ', _COMMENTS.sub(' ', query_text))
    looks_like_update = bool(_UPDATE_KEYWORDS.search(stripped))
    parsers = [parseUpdate, parseQuery] if looks_like_update else [parseQuery, parseUpdate]
    error = None
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        for parser in parsers:
            try:
                return parser(query_text), None
            except Exception as exc:  # pyparsing / rdflib errors
                if error is None:
                    error = f'{type(exc).__name__}: {str(exc).splitlines()[0][:200]}'
    return None, error


class SPARQLQueryParser:
    """Parse one SPARQL query/update and extract its SPARQL 1.1 features."""

    def __init__(self, query_text: str):
        self.query_text = query_text
        self.features: Set[str] = set()
        self.error: Optional[str] = None
        tree, self.error = parse_sparql(query_text)
        if tree is not None:
            prefixes: dict = {}
            _collect_prefixes(tree, prefixes)
            _visit(tree, self.features, prefixes)

    @property
    def parsed(self) -> bool:
        return self.error is None

    def get_features(self) -> Set[str]:
        return self.features

    def get_features_by_category(self) -> dict:
        return {cat: sorted(self.features & set(feats))
                for cat, feats in CATEGORY_FEATURES.items()}


QUERY_EXTENSIONS = ('.rq', '.ru', '.sparql')


def find_query_files(path: Path) -> List[Path]:
    """All SPARQL query/update files below path (.rq, .ru, .sparql)."""
    return sorted(p for p in path.rglob('*')
                  if p.is_file() and p.suffix.lower() in QUERY_EXTENSIONS)


def analyze_category(category_path: Path) -> Tuple[Set[str], List[Path]]:
    """Return the union of features over all query files below category_path
    together with the files that could not be parsed."""
    features: Set[str] = set()
    failed: List[Path] = []
    for query_file in find_query_files(category_path):
        text = query_file.read_text(encoding='utf-8', errors='ignore')
        if not text.strip():
            continue
        parser = SPARQLQueryParser(text)
        if parser.parsed:
            features |= parser.get_features()
        else:
            failed.append(query_file)
    return features, failed


if __name__ == '__main__':
    import sys
    for arg in sys.argv[1:]:
        p = Path(arg)
        if p.is_dir():
            feats, failed = analyze_category(p)
            print(f'{p}: {len(feats)} features, {len(failed)} unparsable files')
            for cat, names in CATEGORY_FEATURES.items():
                print(f'  {cat}: {sorted(feats & set(names))}')
        else:
            parser = SPARQLQueryParser(p.read_text(encoding='utf-8', errors='ignore'))
            print(p, parser.error or '', sorted(parser.get_features()))
