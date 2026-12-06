//! Experimental no-op pass planning for flat, default-native parse statements.
//!
//! Bits identify Python grouping passes that cannot match any source token.
//! Mutation remains Python-owned. The last identifier-list pass always runs so
//! its normal recursive limit checks still precede final grouping.

use crate::{Kind, characters::Characters, is_comment, is_keyword, scan};
use pyo3::prelude::*;

const MATCHING: u32 = (1 << 1) | (1 << 2) | (1 << 3) | (1 << 4) | (1 << 5) | (1 << 6);
const ALWAYS_OWNED: u32 = (1 << 12) | (1 << 20) | (1 << 23);

fn punctuation_passes(value: &str) -> u32 {
    match value {
        "." => 1 << 10,
        "::" => 1 << 14,
        _ => 0,
    }
}

fn keyword_passes(value: &str) -> u32 {
    const RULES: &[(&str, u32)] = &[
        ("OVER", 1 << 7),
        ("WHERE", 1 << 9),
        ("AS", 1 << 19),
        ("VALUES", 1 << 24),
        ("TIMESTAMP", 1 << 16),
    ];
    RULES
        .iter()
        .filter(|(word, _)| value.eq_ignore_ascii_case(word))
        .fold(0, |mask, (_, pass)| mask | pass)
}

fn required_passes(kind: Kind, value: &str) -> u32 {
    if is_comment(kind) {
        return (1 << 0) | (1 << 22);
    }
    if is_keyword(kind) {
        return keyword_passes(value);
    }
    match kind {
        Kind::Punctuation => punctuation_passes(value),
        Kind::NameBuiltin => 1 << 16,
        Kind::KeywordOrder => 1 << 13,
        Kind::KeywordTzCast => 1 << 15,
        Kind::Assignment => 1 << 21,
        Kind::Comparison => 1 << 18,
        Kind::Operator | Kind::Wildcard => (1 << 17) | (1 << 10),
        _ => 0,
    }
}

fn structural(kind: Kind, value: &str) -> bool {
    if kind == Kind::Punctuation && matches!(value, "(" | ")" | "[" | "]") {
        return true;
    }
    is_keyword(kind)
        && ["CASE", "IF", "FOR", "FOREACH", "BEGIN"]
            .iter()
            .any(|word| value.eq_ignore_ascii_case(word))
}

fn plan(sql: &str, characters: &Characters) -> Option<u32> {
    let tokens = scan(sql, characters);
    if tokens.len() > 10_000 {
        return None;
    }
    let mut required = ALWAYS_OWNED;
    for token in tokens {
        let value = &sql[token.start..token.end];
        if structural(token.kind, value) {
            return None;
        }
        required |= required_passes(token.kind, value);
    }
    // Functions and array groups also require the excluded delimiters.
    Some(((1 << 25) - 1) & !required | MATCHING)
}

#[pyfunction(pass_module)]
pub(super) fn grouping_plan(module: &Bound<'_, PyModule>, sql: &str) -> PyResult<Option<u32>> {
    let characters = module
        .getattr("_characters")?
        .extract::<PyRef<'_, Characters>>()?;
    Ok(plan(sql, &characters))
}
