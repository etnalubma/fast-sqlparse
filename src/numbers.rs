//! The four numeric reference rules, in first-match order for every prefix.
use crate::{Kind, characters::Characters};

fn digit_end(sql: &str, mut index: usize, characters: &Characters) -> usize {
    for character in sql[index..].chars() {
        if !characters.digit(character) {
            break;
        }
        index += character.len_utf8();
    }
    index
}

fn boundary(sql: &str, index: usize, characters: &Characters) -> bool {
    sql[index..]
        .chars()
        .next()
        .is_some_and(|character| character == '_' || characters.prefixed_initial(character))
}

fn bounded_end(
    sql: &str,
    mut end: usize,
    minimum: usize,
    characters: &Characters,
) -> Option<usize> {
    while boundary(sql, end, characters) && end > minimum {
        end -= sql[..end].chars().next_back()?.len_utf8();
    }
    (end >= minimum && !boundary(sql, end, characters)).then_some(end)
}

fn hexadecimal_end(sql: &str, number_start: usize, characters: &Characters) -> Option<usize> {
    let suffix = sql.get(number_start..)?;
    if !suffix
        .get(..2)
        .is_some_and(|prefix| prefix.eq_ignore_ascii_case("0x"))
    {
        return None;
    }
    let mut end = number_start + 2;
    for character in sql[end..].chars() {
        if !character.is_ascii_hexdigit() && !characters.digit(character) {
            break;
        }
        end += character.len_utf8();
    }
    (end > number_start + 2).then_some(end)
}

fn exponent_end(sql: &str, start: usize, characters: &Characters) -> Option<usize> {
    let bytes = sql.as_bytes();
    if !matches!(bytes.get(start), Some(b'e' | b'E')) {
        return None;
    }
    let digits_start = start + 1 + usize::from(bytes.get(start + 1) == Some(&b'-'));
    let end = digit_end(sql, digits_start, characters);
    (end > digits_start).then_some(end)
}

pub(crate) fn recognize(sql: &str, start: usize, characters: &Characters) -> Option<(Kind, usize)> {
    let bytes = sql.as_bytes();
    let number_start = start + usize::from(bytes[start] == b'-');
    if let Some(end) = hexadecimal_end(sql, number_start, characters) {
        return Some((Kind::NumberHex, end));
    }
    let integer_end = digit_end(sql, number_start, characters);
    let has_integer = integer_end > number_start;
    let fraction_start = integer_end + usize::from(bytes.get(integer_end) == Some(&b'.'));
    let fraction_end = digit_end(sql, fraction_start, characters);
    let has_dot = fraction_start > integer_end;
    let has_fraction = fraction_end > fraction_start;

    // Exponents require an integer and, when present, a nonempty fraction.
    let exponent_start = if has_dot { fraction_end } else { integer_end };
    if has_integer
        && (!has_dot || has_fraction)
        && let Some(end) = exponent_end(sql, exponent_start, characters)
    {
        return Some((Kind::NumberFloat, end));
    }

    if boundary(sql, start, characters) {
        return None;
    }
    if has_dot && (has_integer || has_fraction) {
        let minimum = if has_integer {
            fraction_start
        } else {
            fraction_start + sql[fraction_start..].chars().next()?.len_utf8()
        };
        if let Some(end) = bounded_end(sql, fraction_end, minimum, characters) {
            return Some((Kind::NumberFloat, end));
        }
    }
    if has_integer {
        let minimum = number_start + sql[number_start..].chars().next()?.len_utf8();
        if let Some(end) = bounded_end(sql, integer_end, minimum, characters) {
            return Some((Kind::NumberInteger, end));
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::recognize;
    use crate::{Kind, characters::Characters};

    #[test]
    fn recognizes_representative_numeric_forms_and_byte_ends() {
        // Arrange
        let characters = Characters::default();
        let cases = [
            ("42", Kind::NumberInteger, 2),
            ("-42", Kind::NumberInteger, 3),
            ("12.5", Kind::NumberFloat, 4),
            (".5", Kind::NumberFloat, 2),
            ("1e-2", Kind::NumberFloat, 4),
            ("0xCAFE", Kind::NumberHex, 6),
        ];

        for (sql, expected_kind, expected_end) in cases {
            // Act
            let result = recognize(sql, 0, &characters);

            // Assert
            assert_eq!(
                result,
                Some((expected_kind, expected_end)),
                "input: {sql:?}"
            );
        }
    }

    #[test]
    fn incomplete_exponent_is_not_recognized_as_a_number() {
        // Arrange
        let sql = "1e";
        let characters = Characters::default();

        // Act
        let result = recognize(sql, 0, &characters);

        // Assert
        assert_eq!(result, None);
    }

    #[test]
    fn recognizes_unicode_decimal_digits_with_utf8_byte_end() {
        // Arrange
        let sql = "١٢";
        let characters = Characters::default();

        // Act
        let result = recognize(sql, 0, &characters);

        // Assert
        assert_eq!(result, Some((Kind::NumberInteger, sql.len())));
    }

    #[test]
    fn rejects_number_prefixes_attached_to_identifier_characters() {
        // Arrange
        let characters = Characters::default();
        let cases = ["1abc", "1_", "1e+"];

        for sql in cases {
            // Act
            let result = recognize(sql, 0, &characters);

            // Assert
            assert_eq!(result, None, "input: {sql:?}");
        }
    }
}
