"""Small SQL lexer shared by the schema reader and semantic comparison.

This is deliberately not a general MySQL parser. Keep quoted values intact;
unsupported grammar is rejected by the schema reader rather than discarded.
"""
import re
from functools import lru_cache
from typing import NamedTuple


class Token(NamedTuple):
    kind: str
    text: str
    start: int
    end: int


_TOKEN = re.compile(
    r'(?P<space>\s+)|(?P<comment>--(?=\s|$)[^\n]*|\#[^\n]*|/\*.*?\*/)'
    r"|(?P<string>'(?:[^'\\]|\\.|'')*'|\"(?:[^\"\\]|\\.|\"\")*\")"
    r'|(?P<quoted>`(?:[^`]|``)*`)|(?P<word>[A-Za-z_]\w*)'
    r'|(?P<number>\d+(?:\.\d+)?)|(?P<symbol><=>|<=|>=|<>|!=|:=|.)', re.S)


def tokens(text, *, comments=False):
    for match in _TOKEN.finditer(text):
        kind, value = match.lastgroup, match.group()
        if kind == 'symbol' and (value in "'\"`" or text.startswith('/*', match.start())):
            raise ValueError('Unterminated SQL quote or block comment')
        if kind == 'comment' and value.startswith('/*!'):
            raise ValueError('Executable SQL comments are not supported')
        if kind != 'space' and (kind != 'comment' or comments):
            yield Token(kind, value, match.start(), match.end())


@lru_cache(maxsize=512)
def canonical_sql(text):
    """Ignore layout/keyword case without erasing literal values or token edges."""
    return tuple(('word', t.text[1:-1].replace('``', '`').lower()) if t.kind == 'quoted'
                 else (t.kind, t.text.lower() if t.kind == 'word' else t.text)
                 for t in tokens(text))


def sql_space(text):
    """Collapse outside whitespace, preserving spaces and case inside literals."""
    result, end = [], 0
    for t in tokens(text):
        if result and t.start > end:
            result.append(' ')
        result.append(t.text)
        end = t.end
    return ''.join(result)


def parts(text):
    result, start, level = [], 0, 0
    for t in tokens(text):
        if t.kind != 'symbol':
            continue
        if t.text == '(':
            level += 1
        elif t.text == ')':
            level -= 1
            if level < 0:
                raise ValueError('Unbalanced SQL parentheses')
        elif t.text == ',' and level == 0:
            result.append(text[start:t.start].strip())
            start = t.end
    if level:
        raise ValueError('Unbalanced SQL parentheses')
    result.append(text[start:].strip())
    if not all(result):
        raise ValueError('Empty SQL list item')
    return result


def statements(text):
    """Split at client delimiters outside quotes; stop at the fixture marker."""
    items, comments = [], []
    for t in tokens(text, comments=True):
        if t.kind == 'comment':
            if t.text.upper().startswith('-- DEMO DATA ONLY:'):
                break
            comments.append(t)
        else:
            items.append(t)
    result, start, delimiter, i, comment_index = [], None, ';', 0, 0
    while i < len(items):
        t = items[i]
        if start is None and t.kind == 'word' and t.text.upper() == 'DELIMITER':
            end = text.find('\n', t.start)
            end = len(text) if end < 0 else end
            match = re.fullmatch(r'DELIMITER\s+(;|//)\s*', text[t.start:end], re.I)
            if not match:
                raise ValueError('Unsupported DELIMITER directive')
            delimiter = match[1]
            while i < len(items) and items[i].start < end:
                i += 1
            continue
        terminal = t.kind == 'symbol' and (t.text == ';' if delimiter == ';' else
            t.text == '/' and i + 1 < len(items) and items[i+1].text == '/' and items[i+1].start == t.end)
        if terminal:
            if start is None:
                raise ValueError('Empty SQL statement')
            raw = text[start:t.start]
            # Remove comments without altering trigger/view layout or literals.
            while comment_index<len(comments) and comments[comment_index].start<start:comment_index+=1
            inside=[]
            while comment_index<len(comments) and comments[comment_index].start<t.start:
                inside.append(comments[comment_index]);comment_index+=1
            for comment in reversed(inside):
                left,right=comment.start-start,comment.end-start
                raw=raw[:left]+''.join('\n' if ch=='\n' else ' ' for ch in comment.text)+raw[right:]
            result.append(raw.strip())
            start = None
            i += 1 if delimiter == ';' else 2
        else:
            if start is None:
                start = t.start
            i += 1
    if start is not None or delimiter != ';':
        raise ValueError('Unterminated SQL statement or delimiter block')
    return result


def rebind_database(text, old, new):
    """Rename schema declarations/qualifiers, leaving fixture string values alone."""
    if not re.fullmatch(r'[a-z][a-z0-9_]{0,63}', new):
        raise ValueError('Invalid scratch database name')
    items, replacements = list(tokens(text)), []
    for i, t in enumerate(items):
        if t.kind not in {'word', 'quoted'} or t.text.strip('`') != old:
            continue
        previous = items[i-1].text.upper() if i else ''
        qualifier = i + 1 < len(items) and items[i+1].text == '.'
        declaration = previous in {'USE', 'DATABASE'} or (i >= 4 and [x.text.upper() for x in items[i-4:i]] == ['DATABASE','IF','NOT','EXISTS'])
        if declaration or qualifier:
            replacements.append((t.start, t.end, '`'+new+'`' if t.kind == 'quoted' else new))
    if not replacements:
        raise ValueError('No schema declaration found to rebind')
    for start, end, value in reversed(replacements):
        text = text[:start] + value + text[end:]
    return text


def fixture_columns(text):
    """Read actual INSERT column lists, ignoring INSERT text inside literals."""
    items, result = list(tokens(text)), {}
    for i,t in enumerate(items):
        if t.kind!='word' or t.text.upper()!='INSERT':continue
        if i+3>=len(items) or items[i+1].text.upper()!='INTO' or items[i+3].text!='(':
            raise ValueError('Expected an explicit fixture INSERT column list')
        name=items[i+2].text.strip('`');j=i+4;columns=[]
        while j<len(items) and items[j].text!=')':
            field=items[j]
            if field.kind not in {'word','quoted'}:raise ValueError('Invalid fixture column')
            columns.append(field.text.strip('`'));j+=1
            if j<len(items) and items[j].text==',':
                j+=1
                if j>=len(items) or items[j].text==')':raise ValueError('Trailing fixture column comma')
            elif j>=len(items) or items[j].text!=')':raise ValueError('Invalid fixture column list')
        if j>=len(items) or not columns or len(columns)!=len(set(columns)):
            raise ValueError('Incomplete or duplicate fixture column list')
        if name in result and result[name]!=set(columns):
            raise ValueError('Inconsistent fixture column lists: '+name)
        result[name]=set(columns)
    return result
