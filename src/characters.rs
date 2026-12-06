//! Character classes captured from the running Python interpreter once at import.
use pyo3::prelude::*;
use pyo3::types::PyBytes;

#[derive(Clone)]
#[pyclass(frozen)]
pub(crate) struct Characters {
    words: Vec<(u32, u32)>,
    digits: Vec<(u32, u32)>,
    prefixed_initials: Vec<(u32, u32)>,
    whitespace: Vec<(u32, u32)>,
}

#[cfg(test)]
impl Default for Characters {
    fn default() -> Self {
        Self {
            words: Vec::new(),
            digits: vec![(0x660, 0x66a)],
            prefixed_initials: Vec::new(),
            whitespace: vec![(0x9, 0xe), (0x20, 0x21)],
        }
    }
}

impl Characters {
    pub(crate) fn from_python(py: Python<'_>) -> PyResult<Self> {
        // Python indexes this string by code point, including surrogate code points.
        // Only match offsets cross into Rust; the string itself never does.
        // Decode a compact UTF-32 buffer instead of allocating a million Python
        // character objects while constructing the initialization alphabet.
        let codepoints: Vec<u8> = (0..=0x10ffff_u32).flat_map(u32::to_le_bytes).collect();
        let alphabet =
            PyBytes::new(py, &codepoints).call_method1("decode", ("utf-32-le", "surrogatepass"))?;
        let re = py.import("re")?;
        let ranges = |pattern: &str| -> PyResult<Vec<(u32, u32)>> {
            re.call_method1("finditer", (pattern, &alphabet))?
                .try_iter()?
                .map(|matched| {
                    let matched = matched?;
                    Ok((
                        matched.call_method0("start")?.extract()?,
                        matched.call_method0("end")?.extract()?,
                    ))
                })
                .collect()
        };
        Ok(Self {
            words: ranges(r"\w+")?,
            digits: ranges(r"\d+")?,
            prefixed_initials: ranges(r"(?i)[A-ZÀ-Ü]+")?,
            whitespace: ranges(r"\s+")?,
        })
    }

    fn contains(ranges: &[(u32, u32)], character: char) -> bool {
        let value = u32::from(character);
        let index = ranges.partition_point(|&(_, end)| end <= value);
        ranges.get(index).is_some_and(|&(start, _)| start <= value)
    }

    pub(crate) fn word(&self, character: char) -> bool {
        if character.is_ascii() {
            return character.is_ascii_alphanumeric() || character == '_';
        }
        Self::contains(&self.words, character)
    }

    pub(crate) fn digit(&self, character: char) -> bool {
        if character.is_ascii() {
            return character.is_ascii_digit();
        }
        Self::contains(&self.digits, character)
    }

    pub(crate) fn prefixed_initial(&self, character: char) -> bool {
        if character.is_ascii() {
            return character.is_ascii_alphabetic();
        }
        Self::contains(&self.prefixed_initials, character)
    }

    pub(crate) fn whitespace(&self, character: char) -> bool {
        Self::contains(&self.whitespace, character)
    }
}
