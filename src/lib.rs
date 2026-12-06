use characters::Characters;
use pyo3::prelude::*;
use pyo3::types::PyString;

mod characters;
mod delimiters;
mod grouping_candidate;
mod grouping_kernel;
mod grouping_plan;
mod keyword_tables;
mod numbers;
mod phrases;
mod splitter;

use splitter::split_tokens;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Kind {
    Whitespace,
    Newline,
    CommentSingle,
    CommentSingleHint,
    CommentMultiline,
    CommentMultilineHint,
    StringSingle,
    StringSymbol,
    Literal,
    Placeholder,
    Command,
    Name,
    NameBuiltin,
    NumberInteger,
    NumberFloat,
    NumberHex,
    Punctuation,
    Assignment,
    Wildcard,
    Operator,
    Comparison,
    Keyword,
    KeywordDml,
    KeywordDdl,
    KeywordDcl,
    KeywordCte,
    KeywordOrder,
    KeywordTzCast,
    Error,
}

impl Kind {
    fn name(self) -> &'static str {
        match self {
            Self::Whitespace => "Whitespace",
            Self::Newline => "Newline",
            Self::CommentSingle => "CommentSingle",
            Self::CommentSingleHint => "CommentSingleHint",
            Self::CommentMultiline => "CommentMultiline",
            Self::CommentMultilineHint => "CommentMultilineHint",
            Self::StringSingle => "StringSingle",
            Self::StringSymbol => "StringSymbol",
            Self::Literal => "Literal",
            Self::Placeholder => "Placeholder",
            Self::Command => "Command",
            Self::Name => "Name",
            Self::NameBuiltin => "NameBuiltin",
            Self::NumberInteger => "NumberInteger",
            Self::NumberFloat => "NumberFloat",
            Self::NumberHex => "NumberHex",
            Self::Punctuation => "Punctuation",
            Self::Assignment => "Assignment",
            Self::Wildcard => "Wildcard",
            Self::Operator => "Operator",
            Self::Comparison => "Comparison",
            Self::Keyword => "Keyword",
            Self::KeywordDml => "KeywordDML",
            Self::KeywordDdl => "KeywordDDL",
            Self::KeywordDcl => "KeywordDCL",
            Self::KeywordCte => "KeywordCTE",
            Self::KeywordOrder => "KeywordOrder",
            Self::KeywordTzCast => "KeywordTzCast",
            Self::Error => "Error",
        }
    }
}

fn phrase_match(sql: &str, start: usize, characters: &Characters) -> Option<(Kind, usize)> {
    // These are the ordered multiword SQL_REGEX rules in sqlparse 0.6.0.
    // Alternatives are expanded explicitly so whitespace and matched spelling
    // are retained exactly as they are in the reference token value.
    const PHRASES: &[(&[&str], Kind)] = &[
        (&["LEFT", "INNER", "JOIN"], Kind::Keyword),
        (&["LEFT", "OUTER", "JOIN"], Kind::Keyword),
        (&["RIGHT", "INNER", "JOIN"], Kind::Keyword),
        (&["RIGHT", "OUTER", "JOIN"], Kind::Keyword),
        (&["FULL", "INNER", "JOIN"], Kind::Keyword),
        (&["FULL", "OUTER", "JOIN"], Kind::Keyword),
        (&["STRAIGHT", "JOIN"], Kind::Keyword),
        (&["LEFT", "STRAIGHT", "JOIN"], Kind::Keyword),
        (&["RIGHT", "STRAIGHT", "JOIN"], Kind::Keyword),
        (&["FULL", "STRAIGHT", "JOIN"], Kind::Keyword),
        (&["CROSS", "JOIN"], Kind::Keyword),
        (&["NATURAL", "JOIN"], Kind::Keyword),
        (&["LEFT", "JOIN"], Kind::Keyword),
        (&["RIGHT", "JOIN"], Kind::Keyword),
        (&["FULL", "JOIN"], Kind::Keyword),
        (&["INNER", "JOIN"], Kind::Keyword),
        (&["OUTER", "JOIN"], Kind::Keyword),
        (&["JOIN"], Kind::Keyword),
        (&["END", "IF"], Kind::Keyword),
        (&["END", "LOOP"], Kind::Keyword),
        (&["END", "WHILE"], Kind::Keyword),
        (&["END", "FOR"], Kind::Keyword),
        (&["END", "CASE"], Kind::Keyword),
        (&["END"], Kind::Keyword),
        (&["IF", "NOT", "EXISTS"], Kind::Keyword),
        (&["IF", "EXISTS"], Kind::Keyword),
        (&["NOT", "NULL"], Kind::Keyword),
        (&["ASC", "NULLS", "FIRST"], Kind::KeywordOrder),
        (&["ASC", "NULLS", "LAST"], Kind::KeywordOrder),
        (&["DESC", "NULLS", "FIRST"], Kind::KeywordOrder),
        (&["DESC", "NULLS", "LAST"], Kind::KeywordOrder),
        (&["ASC"], Kind::KeywordOrder),
        (&["DESC"], Kind::KeywordOrder),
        (&["NULLS", "FIRST"], Kind::KeywordOrder),
        (&["NULLS", "LAST"], Kind::KeywordOrder),
        (&["UNION", "ALL"], Kind::Keyword),
        (&["CREATE", "OR", "REPLACE"], Kind::KeywordDdl),
        (&["CREATE"], Kind::KeywordDdl),
        (&["DOUBLE", "PRECISION"], Kind::NameBuiltin),
        (&["GROUP", "BY"], Kind::Keyword),
        (&["ORDER", "BY"], Kind::Keyword),
        (&["PRIMARY", "KEY"], Kind::Keyword),
        (&["HANDLER", "FOR"], Kind::Keyword),
        (&["LATERAL", "VIEW", "EXPLODE"], Kind::Keyword),
        (&["LATERAL", "VIEW", "INLINE"], Kind::Keyword),
        (&["LATERAL", "VIEW", "PARSE_URL_TUPLE"], Kind::Keyword),
        (&["LATERAL", "VIEW", "POSEXPLODE"], Kind::Keyword),
        (&["LATERAL", "VIEW", "STACK"], Kind::Keyword),
        (&["NOT", "LIKE"], Kind::Comparison),
        (&["NOT", "ILIKE"], Kind::Comparison),
        (&["NOT", "RLIKE"], Kind::Comparison),
        (&["LIKE"], Kind::Comparison),
        (&["ILIKE"], Kind::Comparison),
        (&["RLIKE"], Kind::Comparison),
        (&["NOT", "REGEXP", "BINARY"], Kind::Comparison),
        (&["REGEXP", "BINARY"], Kind::Comparison),
        (&["NOT", "REGEXP"], Kind::Comparison),
        (&["REGEXP"], Kind::Comparison),
    ];
    phrases::recognize(sql, start, characters, PHRASES)
}

fn matched_word_end(sql: &str, start: usize, expected: &str) -> Option<usize> {
    let candidate = sql.get(start..)?;
    let mut actual_chars = candidate.chars();
    let mut end = start;
    for expected in expected.chars() {
        let actual = actual_chars.next()?;
        let folded_special = match actual {
            'ſ' => Some('s'),
            'K' => Some('k'),
            'İ' | 'ı' => Some('i'),
            _ => None,
        };
        if !(actual.eq_ignore_ascii_case(&expected)
            || folded_special.is_some_and(|folded| folded.eq_ignore_ascii_case(&expected)))
        {
            return None;
        }
        end += actual.len_utf8();
    }
    Some(end)
}

fn contextual_name_end(sql: &str, start: usize, characters: &Characters) -> Option<usize> {
    let first = sql[start..].chars().next()?;
    if !characters.prefixed_initial(first) {
        return None;
    }
    let end = word_end(sql, start + first.len_utf8(), characters);
    let mut cursor = end;
    while let Some(ch) = sql.get(cursor..).and_then(|s| s.chars().next()) {
        if !characters.whitespace(ch) {
            break;
        }
        cursor += ch.len_utf8();
    }
    ((sql.as_bytes().get(start.wrapping_sub(1)) == Some(&b'.'))
        || (sql.as_bytes().get(cursor) == Some(&b'.')
            && !sql
                .get(cursor + 1..)
                .and_then(|rest| rest.chars().next())
                .is_some_and(|ch| characters.digit(ch)))
        || sql.as_bytes().get(end) == Some(&b'('))
    .then_some(end)
}

fn special_keyword_end(sql: &str, start: usize, characters: &Characters) -> Option<usize> {
    ["CASE", "IN", "VALUES", "USING", "FROM", "AS"]
        .iter()
        .filter_map(|word| matched_word_end(sql, start, word))
        .find(|&end| !is_word_at(sql, end, characters))
}

fn ordered_word(sql: &str, start: usize, characters: &Characters) -> Option<(Kind, usize)> {
    // SQL_REGEX special keywords precede contextual names, which precede
    // compound rules and generic keyword lookup, regardless of UTF-8 width.
    if let Some(end) = special_keyword_end(sql, start, characters) {
        return Some((Kind::Keyword, end));
    }
    if let Some(end) = contextual_name_end(sql, start, characters) {
        return Some((Kind::Name, end));
    }
    phrase_match(sql, start, characters)
}

fn is_keyword(kind: Kind) -> bool {
    matches!(
        kind,
        Kind::Keyword | Kind::KeywordDml | Kind::KeywordDdl | Kind::KeywordDcl | Kind::KeywordCte
    )
}

fn is_comment(kind: Kind) -> bool {
    matches!(
        kind,
        Kind::CommentSingle
            | Kind::CommentSingleHint
            | Kind::CommentMultiline
            | Kind::CommentMultilineHint
    )
}

#[derive(Clone, Copy)]
struct LexToken {
    kind: Kind,
    start: usize,
    end: usize,
}

fn is_word(byte: u8) -> bool {
    byte.is_ascii_alphanumeric() || byte == b'_' || byte >= 0x80
}

fn is_word_at(sql: &str, index: usize, characters: &Characters) -> bool {
    let Some(&byte) = sql.as_bytes().get(index) else {
        return false;
    };
    if byte < 0x80 {
        return is_word(byte);
    }
    sql[index..]
        .chars()
        .next()
        .is_some_and(|character| characters.word(character))
}

fn is_word_before(sql: &str, index: usize, characters: &Characters) -> bool {
    sql[..index]
        .chars()
        .next_back()
        .is_some_and(|character| characters.word(character))
}

fn word_end(sql: &str, mut index: usize, characters: &Characters) -> usize {
    while index < sql.len() && is_word_at(sql, index, characters) {
        index += sql[index..].chars().next().unwrap().len_utf8();
    }
    index
}

fn placeholder_end(sql: &str, start: usize, characters: &Characters) -> Option<usize> {
    let bytes = sql.as_bytes();
    match bytes[start] {
        b'?' => Some(start + 1),
        b'%' if bytes.get(start + 1) == Some(&b'(') => {
            let end = word_end(sql, start + 2, characters);
            if end > start + 2 && bytes.get(end) == Some(&b')') {
                matched_word_end(sql, end + 1, "s")
            } else {
                None
            }
        }
        b'%' => matched_word_end(sql, start + 1, "s"),
        b':' | b'$' if !is_word_before(sql, start, characters) => {
            let end = word_end(sql, start + 1, characters);
            (end > start + 1).then_some(end)
        }
        _ => None,
    }
}

fn prefixed_name_end(sql: &str, start: usize, characters: &Characters) -> Option<usize> {
    let prefix_len = if sql[start..].starts_with("##") {
        2
    } else if matches!(sql.as_bytes()[start], b'@' | b'#') {
        1
    } else {
        return None;
    };
    let initial = sql[start + prefix_len..].chars().next()?;
    if !characters.prefixed_initial(initial) {
        return None;
    }
    let suffix = start + prefix_len + initial.len_utf8();
    let end = word_end(sql, suffix, characters);
    // The pinned rule requires a word character after the initial, even when
    // the initial itself is a word character: (@|##|#)[A-ZÀ-Ü]\w+.
    (end > suffix).then_some(end)
}

fn keyword_kind(word: &str) -> Option<Kind> {
    Some(match keyword_tables::classify(word)? {
        keyword_tables::Classification::Keyword => Kind::Keyword,
        keyword_tables::Classification::KeywordDml => Kind::KeywordDml,
        keyword_tables::Classification::KeywordDdl => Kind::KeywordDdl,
        keyword_tables::Classification::KeywordDcl => Kind::KeywordDcl,
        keyword_tables::Classification::KeywordCte => Kind::KeywordCte,
        keyword_tables::Classification::Name => Kind::Name,
        keyword_tables::Classification::NameBuiltin => Kind::NameBuiltin,
        keyword_tables::Classification::Operator => Kind::Operator,
    })
}

// Called only at a UTF-8 character boundary with a non-ASCII leading byte.
fn scan_unicode(sql: &str, start: usize, characters: &Characters) -> (Kind, usize) {
    let bytes = sql.as_bytes();
    let character = sql[start..].chars().next().unwrap();
    if characters.whitespace(character) {
        return (Kind::Whitespace, start + character.len_utf8());
    }
    if let Some(token) = numbers::recognize(sql, start, characters) {
        return token;
    }
    if !characters.word(character) {
        return (Kind::Error, start + character.len_utf8());
    }

    let mut end = start + character.len_utf8();
    while end < bytes.len() {
        if bytes[end].is_ascii() && matches!(bytes[end], b'$' | b'#') {
            end += 1;
        } else if is_word_at(sql, end, characters) {
            end += sql[end..].chars().next().unwrap().len_utf8();
        } else {
            break;
        }
    }
    (keyword_kind(&sql[start..end]).unwrap_or(Kind::Name), end)
}

// The caller has already recognized -- or # followed by a space.
fn scan_single_comment(sql: &str, start: usize) -> (Kind, usize) {
    let bytes = sql.as_bytes();
    let hint =
        (bytes[start] == b'-' || bytes[start] == b'#') && bytes.get(start + 2) == Some(&b'+');
    let mut end = start + 2;
    while end < bytes.len() && bytes[end] != b'\n' && bytes[end] != b'\r' {
        end += 1;
    }
    if end < bytes.len() {
        if bytes[end] == b'\r' {
            end += 1;
            if bytes.get(end) == Some(&b'\n') {
                end += 1;
            }
        } else {
            end += 1;
        }
    }
    let kind = if hint {
        Kind::CommentSingleHint
    } else {
        Kind::CommentSingle
    };
    (kind, end)
}

fn scan_ascii_word(sql: &str, start: usize, characters: &Characters) -> (Kind, usize) {
    let bytes = sql.as_bytes();
    let mut end = start + 1;
    while end < bytes.len()
        && (is_word_at(sql, end, characters) || matches!(bytes[end], b'$' | b'#'))
    {
        end += if bytes[end] < 0x80 {
            1
        } else {
            sql[end..].chars().next().unwrap().len_utf8()
        };
    }
    let word = &sql[start..end];
    let upper = word.to_ascii_uppercase();
    let kind = if let Some(kind) = keyword_kind(word) {
        kind
    } else if matches!(
        upper.as_str(),
        "TRANSACTION" | "WORK" | "DEFERRED" | "IMMEDIATE" | "EXCLUSIVE" | "WHILE" | "DO" | "GOTO"
    ) {
        Kind::Keyword
    } else {
        Kind::Name
    };
    (kind, end)
}

fn scan_next(
    sql: &str,
    start: usize,
    delimiters: &delimiters::Delimiters,
    characters: &Characters,
) -> Option<LexToken> {
    if start >= sql.len() {
        return None;
    }
    // Keep first-match order: these recognizers overlap on prefixes and the
    // reference lexer does not choose a global longest match.
    let (kind, end) = delimiters
        .recognize(sql, start, characters)
        .or_else(|| scan_word_or_space(sql, start, characters))
        .or_else(|| scan_prefixed(sql, start, characters))
        .or_else(|| numbers::recognize(sql, start, characters))
        .unwrap_or_else(|| scan_word_or_symbol(sql, start, characters));
    Some(LexToken { kind, start, end })
}

fn scan(sql: &str, characters: &Characters) -> Vec<LexToken> {
    let delimiters = delimiters::Delimiters::new(sql, characters);
    let mut tokens = Vec::new();
    let mut index = 0;
    while let Some(token) = scan_next(sql, index, &delimiters, characters) {
        index = token.end;
        tokens.push(token);
    }
    tokens
}

#[pyclass]
struct TokenCursor {
    input: Py<PyString>,
    delimiters: delimiters::Delimiters,
    characters: Characters,
    position: usize,
    lookahead: Option<LexToken>,
}

#[pymethods]
impl TokenCursor {
    #[new]
    fn new(input: Bound<'_, PyString>, characters: PyRef<'_, Characters>) -> PyResult<Self> {
        let delimiters = delimiters::Delimiters::new(input.to_str()?, &characters);
        Ok(Self {
            input: input.unbind(),
            delimiters,
            characters: (*characters).clone(),
            position: 0,
            lookahead: None,
        })
    }

    fn next_token(&mut self, py: Python<'_>) -> PyResult<Option<(String, String)>> {
        let next = {
            let sql = self.input.bind(py).to_str()?;
            self.lookahead
                .take()
                .or_else(|| scan_next(sql, self.position, &self.delimiters, &self.characters))
                .map(|token| {
                    (
                        token.kind.name().to_owned(),
                        sql[token.start..token.end].to_owned(),
                        token.end,
                    )
                })
        };
        let Some((kind, value, position)) = next else {
            return Ok(None);
        };
        self.position = position;
        Ok(Some((kind, value)))
    }

    /// Private investigation API: retain the reference's consumed lookahead,
    /// but never scan another token beyond the statement-yield boundary.
    fn next_statement(&mut self, py: Python<'_>) -> PyResult<Option<Vec<(String, String)>>> {
        let sql = self.input.bind(py).to_str()?;
        let mut state = splitter::SplitState::default();
        let mut result = Vec::new();
        let mut significant = false;
        loop {
            let next = self
                .lookahead
                .take()
                .or_else(|| scan_next(sql, self.position, &self.delimiters, &self.characters));
            let Some(token) = next else {
                return Ok(significant.then_some(result));
            };
            self.position = token.end;
            if state.emits_before(token.kind) {
                self.lookahead = Some(token);
                return Ok(Some(result));
            }
            let value = &sql[token.start..token.end];
            state.accept(token.kind, value, &self.characters);
            significant |= !matches!(token.kind, Kind::Whitespace | Kind::Newline);
            result.push((token.kind.name().to_owned(), value.to_owned()));
        }
    }

    #[getter]
    fn position(&self) -> usize {
        self.position
    }
}

fn scan_word_or_space(sql: &str, start: usize, characters: &Characters) -> Option<(Kind, usize)> {
    let bytes = sql.as_bytes();
    if bytes[start] < 0x80 && characters.whitespace(bytes[start] as char) {
        let mut end = start + 1;
        if matches!(bytes[start], b'\r' | b'\n') {
            if bytes[start] == b'\r' && bytes.get(end) == Some(&b'\n') {
                end += 1;
            }
            return Some((Kind::Newline, end));
        }
        // The reference lexer emits one whitespace token per match.
        return Some((Kind::Whitespace, end));
    }
    if let Some(token) = ordered_word(sql, start, characters) {
        return Some(token);
    }
    if bytes[start] >= 0x80 {
        return Some(scan_unicode(sql, start, characters));
    }
    None
}

fn scan_prefixed(sql: &str, start: usize, characters: &Characters) -> Option<(Kind, usize)> {
    let bytes = sql.as_bytes();
    if (bytes[start] == b'-' && bytes.get(start + 1) == Some(&b'-'))
        || (bytes[start] == b'#' && bytes.get(start + 1) == Some(&b' '))
    {
        return Some(scan_single_comment(sql, start));
    }
    if let Some(end) = placeholder_end(sql, start, characters) {
        return Some((Kind::Placeholder, end));
    }
    if bytes[start] == b'\\' && is_word_at(sql, start + 1, characters) {
        return Some((Kind::Command, word_end(sql, start + 1, characters)));
    }
    if let Some(end) = prefixed_name_end(sql, start, characters) {
        return Some((Kind::Name, end));
    }
    match bytes.get(start..start + 2) {
        Some(b":=") => Some((Kind::Assignment, start + 2)),
        Some(b"::") => Some((Kind::Punctuation, start + 2)),
        _ => None,
    }
}

fn symbol_run_end(bytes: &[u8], start: usize, alphabet: &[u8]) -> usize {
    let mut end = start + 1;
    while end < bytes.len() && alphabet.contains(&bytes[end]) {
        end += 1;
    }
    end
}

fn scan_word_or_symbol(sql: &str, start: usize, characters: &Characters) -> (Kind, usize) {
    let bytes = sql.as_bytes();
    if is_word(bytes[start]) {
        return scan_ascii_word(sql, start, characters);
    }
    if bytes[start] == b'*' {
        return (Kind::Wildcard, start + 1);
    }
    if b"(),;:.[]".contains(&bytes[start]) {
        return (Kind::Punctuation, start + 1);
    }
    if let Some(operator) = [
        "->>", "->", "#>>", "#>", "@>", "<@", "?|", "?&", "?", "-", "#-",
    ]
    .iter()
    .find(|operator| sql[start..].starts_with(**operator))
    {
        return (Kind::Operator, start + operator.len());
    }
    if b"<>=~!".contains(&bytes[start]) {
        return (Kind::Comparison, symbol_run_end(bytes, start, b"<>=~!"));
    }
    if b"+/@#%^&|^-".contains(&bytes[start]) {
        return (Kind::Operator, symbol_run_end(bytes, start, b"+/@#%^&|^-"));
    }
    (Kind::Error, start + 1)
}

#[cfg(test)]
fn split_with_characters(sql: &str, strip_semicolon: bool, characters: &Characters) -> Vec<String> {
    let tokens = scan(sql, characters);
    split_tokens(sql, &tokens, strip_semicolon, characters)
}

fn first_whitespace_word<'a>(value: &'a str, characters: &Characters) -> &'a str {
    let end = value
        .char_indices()
        .find_map(|(index, character)| characters.whitespace(character).then_some(index))
        .unwrap_or(value.len());
    &value[..end]
}

fn split_if_supported_with_characters(
    sql: &str,
    strip_semicolon: bool,
    characters: &Characters,
) -> Option<Vec<String>> {
    let tokens = scan(sql, characters);
    Some(split_tokens(sql, &tokens, strip_semicolon, characters))
}

fn emit_statement(
    sql: &str,
    tokens: &[LexToken],
    strip_semicolon: bool,
    characters: &Characters,
    result: &mut Vec<String>,
) {
    let Some(first) = tokens.first() else {
        result.push(String::new());
        return;
    };
    let mut end = tokens.last().unwrap().end;
    if strip_semicolon {
        for token in tokens.iter().rev() {
            if matches!(token.kind, Kind::Whitespace | Kind::Newline)
                || (token.kind == Kind::Punctuation && &sql[token.start..token.end] == ";")
            {
                end = token.start;
            } else {
                break;
            }
        }
    }
    let piece = sql[first.start..end].trim_matches(|ch| characters.whitespace(ch));
    result.push(piece.to_owned());
}

fn is_format_whitespace(kind: Kind) -> bool {
    matches!(kind, Kind::Whitespace | Kind::Newline)
}

fn skip_format_whitespace(tokens: &[LexToken], cursor: &mut usize) {
    while tokens
        .get(*cursor)
        .is_some_and(|token| is_format_whitespace(token.kind))
    {
        *cursor += 1;
    }
}

fn take_format_token(tokens: &[LexToken], cursor: &mut usize) -> Option<LexToken> {
    skip_format_whitespace(tokens, cursor);
    let token = *tokens.get(*cursor)?;
    *cursor += 1;
    Some(token)
}

fn peek_format_token(tokens: &[LexToken], cursor: usize) -> Option<LexToken> {
    let mut next = cursor;
    take_format_token(tokens, &mut next)
}

fn token_is_word(sql: &str, token: LexToken, kind: Kind, expected: &str) -> bool {
    token.kind == kind && sql[token.start..token.end].eq_ignore_ascii_case(expected)
}

fn parse_simple_identifier(
    sql: &str,
    tokens: &[LexToken],
    cursor: &mut usize,
) -> Option<(usize, usize)> {
    let first = take_format_token(tokens, cursor)?;
    if first.kind != Kind::Name {
        return None;
    }
    let start = first.start;
    let mut end = first.end;
    while let Some(dot) = peek_format_token(tokens, *cursor) {
        if dot.kind != Kind::Punctuation || &sql[dot.start..dot.end] != "." {
            break;
        }
        if dot.start != end {
            return None;
        }
        let dot = take_format_token(tokens, cursor)?;
        let name = take_format_token(tokens, cursor)?;
        if name.kind != Kind::Name || name.start != dot.end {
            return None;
        }
        end = name.end;
    }
    Some((start, end))
}

fn parse_simple_column(sql: &str, tokens: &[LexToken], cursor: &mut usize) -> Option<String> {
    let (start, mut end) = parse_simple_identifier(sql, tokens, cursor)?;
    if let Some(operator) = peek_format_token(tokens, *cursor)
        && operator.kind == Kind::Operator
        && &sql[operator.start..operator.end] == "+"
    {
        if operator.start != end {
            return None;
        }
        let operator = take_format_token(tokens, cursor)?;
        let number = take_format_token(tokens, cursor)?;
        if number.kind != Kind::NumberInteger || number.start != operator.end {
            return None;
        }
        end = number.end;
    }

    let mut column = sql[start..end].to_owned();
    if let Some(as_token) = peek_format_token(tokens, *cursor)
        && token_is_word(sql, as_token, Kind::Keyword, "AS")
    {
        if as_token.start <= end {
            return None;
        }
        let _ = take_format_token(tokens, cursor)?;
        let alias = take_format_token(tokens, cursor)?;
        if alias.kind != Kind::Name || alias.start <= as_token.end {
            return None;
        }
        column.push_str(" AS ");
        column.push_str(&sql[alias.start..alias.end]);
    }
    Some(column)
}

fn parse_simple_columns(sql: &str, tokens: &[LexToken], cursor: &mut usize) -> Option<Vec<String>> {
    let mut columns = Vec::with_capacity(4);
    loop {
        columns.push(parse_simple_column(sql, tokens, cursor)?);
        let next = peek_format_token(tokens, *cursor)?;
        if next.kind == Kind::Punctuation && &sql[next.start..next.end] == "," {
            let _ = take_format_token(tokens, cursor)?;
            continue;
        }
        if token_is_word(sql, next, Kind::Keyword, "FROM") {
            let _ = take_format_token(tokens, cursor)?;
            return Some(columns);
        }
        return None;
    }
}

fn parse_simple_table(sql: &str, tokens: &[LexToken], cursor: &mut usize) -> Option<String> {
    let (table_start, table_end) = parse_simple_identifier(sql, tokens, cursor)?;
    let alias = peek_format_token(tokens, *cursor).filter(|token| token.kind == Kind::Name);
    let mut table = String::with_capacity(
        table_end - table_start + alias.map_or(0, |token| token.end - token.start + 1),
    );
    table.push_str(&sql[table_start..table_end]);
    if let Some(alias) = alias {
        if alias.start <= table_end {
            return None;
        }
        let _ = take_format_token(tokens, cursor)?;
        table.push(' ');
        table.push_str(&sql[alias.start..alias.end]);
    }
    Some(table)
}

fn parse_simple_where_clause(
    sql: &str,
    tokens: &[LexToken],
    cursor: &mut usize,
) -> Option<(usize, usize)> {
    let where_token = take_format_token(tokens, cursor)?;
    if !token_is_word(sql, where_token, Kind::Keyword, "WHERE") {
        return None;
    }
    let (where_start, where_end) = parse_simple_identifier(sql, tokens, cursor)?;
    let comparison = take_format_token(tokens, cursor)?;
    if comparison.kind != Kind::Comparison
        || &sql[comparison.start..comparison.end] != "="
        || comparison.start != where_end
    {
        return None;
    }
    let number = take_format_token(tokens, cursor)?;
    if number.kind != Kind::NumberInteger || number.start != comparison.end {
        return None;
    }
    Some((where_start, number.end))
}

fn take_simple_semicolon(sql: &str, tokens: &[LexToken], cursor: &mut usize) -> Option<bool> {
    let Some(semicolon) = peek_format_token(tokens, *cursor) else {
        return Some(false);
    };
    if semicolon.kind != Kind::Punctuation || &sql[semicolon.start..semicolon.end] != ";" {
        return Some(false);
    }
    take_format_token(tokens, cursor)?;
    Some(true)
}

fn render_simple_select(
    sql: &str,
    columns: &[String],
    table: &str,
    where_span: (usize, usize),
    has_semicolon: bool,
) -> String {
    let column_bytes = columns
        .iter()
        .fold(0usize, |total, column| total.saturating_add(column.len()));
    let separator_bytes = columns
        .len()
        .saturating_sub(1)
        .saturating_mul(",\n       ".len());
    let capacity = 7usize
        .saturating_add(column_bytes)
        .saturating_add(separator_bytes)
        .saturating_add("\nFROM ".len())
        .saturating_add(table.len())
        .saturating_add("\nWHERE ".len())
        .saturating_add(where_span.1.saturating_sub(where_span.0))
        .saturating_add(usize::from(has_semicolon));
    let mut output = String::with_capacity(capacity);
    output.push_str("SELECT ");
    for (index, column) in columns.iter().enumerate() {
        if index > 0 {
            output.push_str(",\n       ");
        }
        output.push_str(column);
    }
    output.push_str("\nFROM ");
    output.push_str(table);
    output.push_str("\nWHERE ");
    output.push_str(&sql[where_span.0..where_span.1]);
    if has_semicolon {
        output.push(';');
    }
    output
}

fn parse_simple_select_statement(
    sql: &str,
    tokens: &[LexToken],
    cursor: &mut usize,
) -> Option<(String, bool)> {
    let select = take_format_token(tokens, cursor)?;
    if !token_is_word(sql, select, Kind::KeywordDml, "SELECT") {
        return None;
    }

    let columns = parse_simple_columns(sql, tokens, cursor)?;
    let table = parse_simple_table(sql, tokens, cursor)?;
    let where_span = parse_simple_where_clause(sql, tokens, cursor)?;
    let has_semicolon = take_simple_semicolon(sql, tokens, cursor)?;
    let output = render_simple_select(sql, &columns, &table, where_span, has_semicolon);
    Some((output, has_semicolon))
}

fn contains_ascii_keyword(sql: &str, expected: &[u8]) -> bool {
    let bytes = sql.as_bytes();
    bytes
        .windows(expected.len())
        .enumerate()
        .any(|(start, window)| {
            if !window.eq_ignore_ascii_case(expected) {
                return false;
            }
            let is_word = |byte: Option<&u8>| {
                byte.is_some_and(|value| value.is_ascii_alphanumeric() || *value == b'_')
            };
            !is_word(start.checked_sub(1).and_then(|index| bytes.get(index)))
                && !is_word(bytes.get(start + expected.len()))
        })
}

fn simple_select_prefilter(sql: &str) -> bool {
    let bytes = sql.as_bytes();
    if !sql.is_ascii()
        || bytes.len() < 7
        || !bytes[..6].eq_ignore_ascii_case(b"select")
        || !bytes[6].is_ascii_whitespace()
    {
        return false;
    }
    if bytes
        .iter()
        .any(|byte| matches!(byte, b'\'' | b'"' | b'`' | b'(' | b')'))
        || sql.contains("--")
        || sql.contains("/*")
    {
        return false;
    }
    ![
        b"case".as_slice(),
        b"union",
        b"begin",
        b"create",
        b"join",
        b"group",
        b"order",
        b"having",
        b"limit",
    ]
    .iter()
    .any(|word| contains_ascii_keyword(sql, word))
}

fn format_simple_select_with_characters(
    sql: &str,
    characters: &Characters,
) -> (Option<String>, bool) {
    if !simple_select_prefilter(sql) {
        return (None, false);
    }

    let tokens = scan(sql, characters);
    let mut cursor = 0;
    let mut output = String::with_capacity(sql.len());
    let mut statement_count = 0;
    loop {
        let statement_start = cursor;
        let Some((statement, has_semicolon)) =
            parse_simple_select_statement(sql, &tokens, &mut cursor)
        else {
            return (None, true);
        };
        if cursor - statement_start > 10_000 {
            return (None, true);
        }
        if statement_count > 0 {
            output.push_str("\n\n\n");
        }
        output.push_str(&statement);
        statement_count += 1;

        let separator_start = cursor;
        skip_format_whitespace(&tokens, &mut cursor);
        if cursor == tokens.len() {
            if separator_start != cursor || statement_count == 0 {
                return (None, true);
            }
            return (Some(output), true);
        }
        if !has_semicolon || cursor - separator_start != 1 {
            return (None, true);
        }
        let separator = tokens[separator_start];
        if separator.kind != Kind::Newline || &sql[separator.start..separator.end] != "\n" {
            return (None, true);
        }
    }
}

#[pyfunction(pass_module)]
fn split_if_supported(
    module: &Bound<'_, PyModule>,
    sql: &str,
    strip_semicolon: bool,
) -> PyResult<Option<Vec<String>>> {
    let characters = module
        .getattr("_characters")?
        .extract::<PyRef<'_, Characters>>()?;
    Ok(split_if_supported_with_characters(
        sql,
        strip_semicolon,
        &characters,
    ))
}

#[pyfunction(pass_module)]
fn tokenize(module: &Bound<'_, PyModule>, sql: &str) -> PyResult<Vec<(String, String)>> {
    let characters = module
        .getattr("_characters")?
        .extract::<PyRef<'_, Characters>>()?;
    let tokens = scan(sql, &characters);
    Ok(tokens
        .into_iter()
        .map(|token| {
            (
                token.kind.name().to_owned(),
                sql[token.start..token.end].to_owned(),
            )
        })
        .collect())
}

#[pyfunction(pass_module)]
fn format_simple_select(
    module: &Bound<'_, PyModule>,
    sql: &str,
) -> PyResult<(Option<String>, bool)> {
    let characters = module
        .getattr("_characters")?
        .extract::<PyRef<'_, Characters>>()?;
    Ok(format_simple_select_with_characters(sql, &characters))
}

#[pymodule]
fn _native(py: Python<'_>, module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add("_characters", Characters::from_python(py)?)?;
    // Expose the actual PyO3 panic type for private error-propagation diagnostics.
    module.add(
        "_PanicException",
        py.get_type::<pyo3::panic::PanicException>(),
    )?;
    module.add_function(wrap_pyfunction!(split_if_supported, module)?)?;
    module.add_function(wrap_pyfunction!(tokenize, module)?)?;
    module.add_function(wrap_pyfunction!(format_simple_select, module)?)?;
    module.add_function(wrap_pyfunction!(grouping_plan::grouping_plan, module)?)?;
    module.add_function(wrap_pyfunction!(
        grouping_kernel::group_cluster_candidate,
        module
    )?)?;
    module.add_function(wrap_pyfunction!(
        grouping_candidate::group_identifier_list_candidate,
        module
    )?)?;
    module.add_class::<TokenCursor>()?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::{Kind, scan, split_with_characters};
    use crate::characters::Characters;

    fn token_pairs(sql: &str) -> Vec<(Kind, &str)> {
        scan(sql, &Characters::default())
            .into_iter()
            .map(|token| (token.kind, &sql[token.start..token.end]))
            .collect()
    }

    #[test]
    fn scanner_keeps_semicolons_inside_strings_and_comments() {
        // Arrange
        let sql = "SELECT 'a;b' /* ; */;";
        let expected = vec![
            (Kind::KeywordDml, "SELECT"),
            (Kind::Whitespace, " "),
            (Kind::StringSingle, "'a;b'"),
            (Kind::Whitespace, " "),
            (Kind::CommentMultiline, "/* ; */"),
            (Kind::Punctuation, ";"),
        ];

        // Act
        let tokens = token_pairs(sql);

        // Assert
        assert_eq!(tokens, expected);
    }

    #[test]
    fn scanner_keeps_line_comment_semicolons_in_the_comment_token() {
        // Arrange
        let sql = "-- ;\nSELECT 2";
        let expected = vec![
            (Kind::CommentSingle, "-- ;\n"),
            (Kind::KeywordDml, "SELECT"),
            (Kind::Whitespace, " "),
            (Kind::NumberInteger, "2"),
        ];

        // Act
        let tokens = token_pairs(sql);

        // Assert
        assert_eq!(tokens, expected);
    }

    #[test]
    fn scanner_preserves_overlapping_operator_and_punctuation_rules() {
        // Arrange
        let sql = "a->>b := c::int";
        let expected = vec![
            (Kind::Name, "a"),
            (Kind::Operator, "->>"),
            (Kind::Name, "b"),
            (Kind::Whitespace, " "),
            (Kind::Assignment, ":="),
            (Kind::Whitespace, " "),
            (Kind::Name, "c"),
            (Kind::Punctuation, "::"),
            (Kind::NameBuiltin, "int"),
        ];

        // Act
        let tokens = token_pairs(sql);

        // Assert
        assert_eq!(tokens, expected);
    }

    #[test]
    fn scanner_distinguishes_keywords_from_similar_names() {
        // Arrange
        let sql = "SELECT selectx FROM from_table";
        let expected = vec![
            (Kind::KeywordDml, "SELECT"),
            (Kind::Whitespace, " "),
            (Kind::Name, "selectx"),
            (Kind::Whitespace, " "),
            (Kind::Keyword, "FROM"),
            (Kind::Whitespace, " "),
            (Kind::Name, "from_table"),
        ];

        // Act
        let tokens = token_pairs(sql);

        // Assert
        assert_eq!(tokens, expected);
    }

    #[test]
    fn scanner_keeps_delimiter_markers_inside_a_string() {
        // Arrange
        let sql = "'/* ; */'";
        let expected = vec![(Kind::StringSingle, "'/* ; */'")];

        // Act
        let tokens = token_pairs(sql);

        // Assert
        assert_eq!(tokens, expected);
    }

    #[test]
    fn splitter_only_splits_semicolons_at_top_level() {
        // Arrange
        let sql = "SELECT (1; 2); SELECT 3;";
        let characters = Characters::default();

        // Act
        let statements = split_with_characters(sql, false, &characters);

        // Assert
        assert_eq!(statements, ["SELECT (1; 2);", "SELECT 3;"]);
    }

    #[test]
    fn splitter_keeps_procedural_blocks_together_and_strips_trailing_semicolons() {
        // Arrange
        let characters = Characters::default();
        let block_sql = "BEGIN SELECT 1; END; SELECT 2;";
        let strip_sql = "SELECT 1;  ";

        // Act
        let block_statements = split_with_characters(block_sql, false, &characters);
        let stripped_statements = split_with_characters(strip_sql, true, &characters);

        // Assert
        assert_eq!(block_statements, ["BEGIN SELECT 1; END;", "SELECT 2;"]);
        assert_eq!(stripped_statements, ["SELECT 1"]);
    }

    #[test]
    fn splitter_recognizes_go_batch_separators() {
        // Arrange
        let sql = "SELECT 1\nGO 2\nSELECT 2";
        let characters = Characters::default();

        // Act
        let statements = split_with_characters(sql, false, &characters);

        // Assert
        assert_eq!(statements, ["SELECT 1\nGO 2", "SELECT 2"]);
    }

    #[test]
    fn splitter_preserves_malformed_blocks_and_transaction_boundaries() {
        // Arrange
        let characters = Characters::default();
        let malformed_block = "BEGIN SELECT 1; END IF; SELECT 2;";
        let nested_case = "BEGIN SELECT CASE WHEN 1=1 THEN 1 END; END; SELECT 2;";
        let transaction = "BEGIN TRANSACTION; SELECT 1;";

        // Act
        let malformed_statements = split_with_characters(malformed_block, false, &characters);
        let nested_statements = split_with_characters(nested_case, false, &characters);
        let transaction_statements = split_with_characters(transaction, false, &characters);

        // Assert
        assert_eq!(malformed_statements, ["BEGIN SELECT 1; END IF; SELECT 2;"]);
        assert_eq!(
            nested_statements,
            ["BEGIN SELECT CASE WHEN 1=1 THEN 1 END; END;", "SELECT 2;"]
        );
        assert_eq!(transaction_statements, ["BEGIN TRANSACTION;", "SELECT 1;"]);
    }
}
