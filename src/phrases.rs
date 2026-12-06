//! Ordered compound rules, retaining each rule's whitespace and boundary quirks.
use crate::{Kind, characters::Characters, is_word_at, matched_word_end};

fn whitespace_end(sql: &str, start: usize, characters: &Characters) -> usize {
    let mut end = start;
    for character in sql[start..].chars() {
        if !characters.whitespace(character) {
            break;
        }
        end += character.len_utf8();
    }
    end
}

fn required_gap(sql: &str, start: usize, characters: &Characters) -> Option<usize> {
    let end = whitespace_end(sql, start, characters);
    (end > start).then_some(end)
}

fn timezone_end(sql: &str, start: usize, prefix: &str, characters: &Characters) -> Option<usize> {
    let mut cursor = matched_word_end(sql, start, prefix)?;
    if is_word_at(sql, cursor, characters) {
        return None;
    }
    for word in ["TIME", "ZONE"] {
        cursor = required_gap(sql, cursor, characters)?;
        cursor = matched_word_end(sql, cursor, word)?;
        if is_word_at(sql, cursor, characters) {
            return None;
        }
    }
    cursor = required_gap(sql, cursor, characters)?;
    if sql.as_bytes().get(cursor) != Some(&b'\'') {
        return None;
    }
    let content_start = cursor + 1;
    let length = sql[content_start..].find('\'')?;
    (length > 0).then_some(content_start + length + 1)
}

fn timezone(sql: &str, start: usize, characters: &Characters) -> Option<(Kind, usize)> {
    ["AT", "WITH'"]
        .iter()
        .find_map(|prefix| timezone_end(sql, start, prefix, characters))
        .map(|end| (Kind::KeywordTzCast, end))
}

fn phrase_end(sql: &str, start: usize, words: &[&str], characters: &Characters) -> Option<usize> {
    let mut cursor = matched_word_end(sql, start, words[0])?;
    for word in &words[1..] {
        cursor = required_gap(sql, cursor, characters)?;
        cursor = matched_word_end(sql, cursor, word)?;
    }
    // Ordinary phrases check only the final boundary, unlike timezone casts.
    (!is_word_at(sql, cursor, characters)).then_some(cursor)
}

fn ordered_phrase(
    sql: &str,
    start: usize,
    characters: &Characters,
    phrases: &[(&[&str], Kind)],
) -> Option<(Kind, usize)> {
    // Optional suffixes precede their shorter fallback. Never use longest match.
    phrases
        .iter()
        .find_map(|(words, kind)| phrase_end(sql, start, words, characters).map(|end| (*kind, end)))
}

fn go_count(sql: &str, start: usize, characters: &Characters) -> Option<(Kind, usize)> {
    matched_word_end(sql, start, "GO")?;
    let mut cursor = start + 2;
    // This reference rule consumes exactly one whitespace character.
    let gap = sql[cursor..].chars().next()?;
    if !characters.whitespace(gap) {
        return None;
    }
    cursor += gap.len_utf8();
    let first = sql[cursor..].chars().next()?;
    if !first.is_ascii_digit() && !characters.digit(first) {
        return None;
    }
    for character in sql[cursor..].chars() {
        if !characters.digit(character) {
            break;
        }
        cursor += character.len_utf8();
    }
    (!is_word_at(sql, cursor, characters)).then_some((Kind::Keyword, cursor))
}

pub(super) fn recognize(
    sql: &str,
    start: usize,
    characters: &Characters,
    phrases: &[(&[&str], Kind)],
) -> Option<(Kind, usize)> {
    timezone(sql, start, characters)
        .or_else(|| ordered_phrase(sql, start, characters, phrases))
        .or_else(|| go_count(sql, start, characters))
}
