//! Reference-derived delimiter recognition. Index candidates once, but resolve
//! only when the ordered scanner reaches an opener (never inside a consumed token).
use crate::{Kind, characters::Characters, is_word_before, word_end};
use std::collections::HashMap;

pub(crate) struct Delimiters {
    dollar_closers: HashMap<String, Vec<usize>>,
    dollar_openers: HashMap<usize, String>,
    comment_closers: Vec<usize>,
    brackets: Vec<usize>,
    quotes: Vec<(usize, usize)>,
}

impl Delimiters {
    pub(crate) fn new(sql: &str, characters: &Characters) -> Self {
        let mut result = Self {
            dollar_closers: HashMap::new(),
            dollar_openers: HashMap::new(),
            comment_closers: Vec::new(),
            brackets: Vec::new(),
            quotes: Vec::new(),
        };
        for (start, character) in sql.char_indices() {
            match character {
                '$' => {
                    result.index_dollar(sql, start, characters);
                }
                '*' if sql.as_bytes().get(start + 1) == Some(&b'/') => {
                    result.comment_closers.push(start);
                }
                '[' | ']' => result.brackets.push(start),
                _ => {}
            }
        }
        for quote in ['\'', '"', '`', '´'] {
            if sql.contains(quote) {
                result.index_quotes(sql, quote);
            }
        }
        result.quotes.sort_unstable_by_key(|&(start, _)| start);
        result
    }

    fn index_dollar(&mut self, sql: &str, start: usize, characters: &Characters) {
        let mut end = start + 1;
        if let Some(first) = sql[end..].chars().next()
            && (first == '_' || characters.prefixed_initial(first))
        {
            end = word_end(sql, end + first.len_utf8(), characters);
        }
        if sql.as_bytes().get(end) != Some(&b'$') {
            return;
        }
        let tag = &sql[start..end + 1];
        self.dollar_closers
            .entry(tag.to_owned())
            .or_default()
            .push(start);
        if !is_word_before(sql, start, characters)
            && !matches!(sql.as_bytes().get(start.wrapping_sub(1)), Some(b'"' | b'$'))
        {
            self.dollar_openers.insert(start, tag.to_owned());
        }
    }

    fn index_quotes(&mut self, sql: &str, quote: char) {
        // F(i) is the first successful end of (doubled|escaped|nonquote)*quote
        // starting at i. Work backwards, preferring the reference's ordered
        // alternatives, and fall back to closing at i when continuation fails.
        // Two successor states suffice; retain results only at actual quotes.
        let mut next = None;
        let mut after_one = 0;
        let mut after_two = 0;
        for (index, character) in sql.char_indices().rev() {
            let end = if character == quote {
                self.quotes.push((index, after_one));
                if next == Some(quote) && after_two != 0 {
                    after_two
                } else {
                    index + character.len_utf8()
                }
            } else if character == '\\'
                && matches!(quote, '\'' | '"')
                && next == Some(quote)
                && after_two != 0
            {
                after_two
            } else {
                after_one
            };
            after_two = after_one;
            after_one = end;
            next = Some(character);
        }
    }

    pub(crate) fn recognize(
        &self,
        sql: &str,
        start: usize,
        characters: &Characters,
    ) -> Option<(Kind, usize)> {
        let bytes = sql.as_bytes();
        match bytes[start] {
            b'$' => {
                let tag = self.dollar_openers.get(&start)?;
                let positions = self.dollar_closers.get(tag)?;
                let next = positions.partition_point(|&pos| pos < start + tag.len());
                positions
                    .get(next)
                    .map(|&pos| (Kind::Literal, pos + tag.len()))
            }
            b'/' if bytes.get(start + 1) == Some(&b'*') => {
                let hint = bytes.get(start + 2) == Some(&b'+');
                let after = start + if hint { 3 } else { 2 };
                let next = self.comment_closers.partition_point(|&pos| pos < after);
                self.comment_closers.get(next).map(|&pos| {
                    (
                        if hint {
                            Kind::CommentMultilineHint
                        } else {
                            Kind::CommentMultiline
                        },
                        pos + 2,
                    )
                })
            }
            b'[' => {
                if is_word_before(sql, start, characters)
                    || matches!(bytes.get(start.wrapping_sub(1)), Some(b']' | b')'))
                {
                    return None;
                }
                let next = self.brackets.partition_point(|&pos| pos <= start);
                let &close = self.brackets.get(next)?;
                (close > start + 1 && bytes[close] == b']').then_some((Kind::Name, close + 1))
            }
            _ => {
                let next = self
                    .quotes
                    .binary_search_by_key(&start, |&(pos, _)| pos)
                    .ok()?;
                let end = self.quotes[next].1;
                let character = sql[start..].chars().next()?;
                if end == 0 {
                    Some((Kind::Error, start + character.len_utf8()))
                } else {
                    let kind = match character {
                        '\'' => Kind::StringSingle,
                        '"' => Kind::StringSymbol,
                        _ => Kind::Name,
                    };
                    Some((kind, end))
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::Delimiters;
    use crate::{Kind, characters::Characters};

    #[test]
    fn recognizes_quoted_strings_and_bracketed_names() {
        // Arrange
        let characters = Characters::default();
        let cases = [
            ("'value'", Kind::StringSingle, 7),
            ("'it''s'", Kind::StringSingle, 7),
            ("'it\\'s'", Kind::StringSingle, 7),
            ("\"value\"", Kind::StringSymbol, 7),
            ("\"it\\\"s\"", Kind::StringSymbol, 7),
            ("\"it\"\"s\"", Kind::StringSymbol, 7),
            ("`value`", Kind::Name, 7),
            ("[value]", Kind::Name, 7),
        ];

        for (sql, expected_kind, expected_end) in cases {
            // Act
            let result = Delimiters::new(sql, &characters).recognize(sql, 0, &characters);

            // Assert
            assert_eq!(
                result,
                Some((expected_kind, expected_end)),
                "input: {sql:?}"
            );
        }
    }

    #[test]
    fn recognizes_comments_and_dollar_quoted_literals() {
        // Arrange
        let characters = Characters::default();
        let cases = [
            ("/* body */", Kind::CommentMultiline, 10),
            ("/*+ hint */", Kind::CommentMultilineHint, 11),
            ("$tag$body$tag$", Kind::Literal, 14),
        ];

        for (sql, expected_kind, expected_end) in cases {
            // Act
            let result = Delimiters::new(sql, &characters).recognize(sql, 0, &characters);

            // Assert
            assert_eq!(
                result,
                Some((expected_kind, expected_end)),
                "input: {sql:?}"
            );
        }
    }

    #[test]
    fn unterminated_delimiters_do_not_produce_a_delimited_token() {
        // Arrange
        let characters = Characters::default();
        let cases = ["/* unfinished", "[unfinished", "$tag$unfinished"];

        for sql in cases {
            // Act
            let result = Delimiters::new(sql, &characters).recognize(sql, 0, &characters);

            // Assert
            assert_eq!(result, None, "input: {sql:?}");
        }
    }

    #[test]
    fn unterminated_quote_consumes_only_the_opener_as_an_error() {
        // Arrange
        let sql = "'unfinished";
        let characters = Characters::default();

        // Act
        let result = Delimiters::new(sql, &characters).recognize(sql, 0, &characters);

        // Assert
        assert_eq!(result, Some((Kind::Error, 1)));
    }
}
