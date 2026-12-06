use pyo3::prelude::*;
use pyo3::types::PyList;

const DEFAULT_MAX_GROUPING_DEPTH: usize = 100;
const DEFAULT_MAX_GROUPING_TOKENS: usize = 10_000;

fn is_owned_sql_object(object: &Bound<'_, PyAny>) -> PyResult<bool> {
    let module = object
        .get_type()
        .getattr("__module__")?
        .extract::<String>()?;
    Ok(module == "fast_sqlparse.sql")
}

fn type_path(token: &Bound<'_, PyAny>) -> PyResult<Option<Vec<String>>> {
    let token_type = token.getattr("ttype")?;
    if token_type.is_none() {
        return Ok(None);
    }
    Ok(Some(token_type.extract::<Vec<String>>()?))
}

fn matches_type_path(path: &[String], expected: &[&str]) -> bool {
    path.len() == expected.len()
        && expected
            .iter()
            .enumerate()
            .all(|(index, part)| path[index] == *part)
}

fn is_identifier_list_type(path: &[String]) -> bool {
    [
        &["Literal", "Number"][..],
        &["Literal", "Number", "Integer"][..],
        &["Literal", "Number", "Float"][..],
        &["Literal", "String"][..],
        &["Literal", "String", "Single"][..],
        &["Literal", "String", "Symbol"][..],
        &["Name"][..],
        &["Name", "Placeholder"][..],
        &["Keyword"][..],
        &["Comment"][..],
        &["Wildcard"][..],
    ]
    .iter()
    .any(|expected| matches_type_path(path, expected))
}

fn collect_lists(
    token_list: &Bound<'_, PyAny>,
    token_list_class: &Bound<'_, PyAny>,
    identifier_list_class: &Bound<'_, PyAny>,
    depth: usize,
    postorder: &mut Vec<Py<PyAny>>,
) -> PyResult<bool> {
    if depth > DEFAULT_MAX_GROUPING_DEPTH
        || !token_list.is_instance(token_list_class)?
        || !is_owned_sql_object(token_list)?
    {
        return Ok(false);
    }

    let tokens = match token_list.getattr("tokens")?.cast_into::<PyList>() {
        Ok(tokens) => tokens,
        Err(_) => return Ok(false),
    };
    if tokens.len() > DEFAULT_MAX_GROUPING_TOKENS {
        return Ok(false);
    }

    for child in tokens.iter() {
        if !is_owned_sql_object(&child)? {
            return Ok(false);
        }
        if !child.getattr("is_group")?.extract::<bool>()? {
            // Validate the built-in token type representation before mutation.
            let _ = type_path(&child)?;
            continue;
        }
        if !child.is_instance(token_list_class)? {
            return Ok(false);
        }
        if !child.is_instance(identifier_list_class)?
            && !collect_lists(
                &child,
                token_list_class,
                identifier_list_class,
                depth + 1,
                postorder,
            )?
        {
            return Ok(false);
        }
    }

    postorder.push(token_list.clone().unbind());
    Ok(true)
}

fn is_valid_member(
    token: Option<&Bound<'_, PyAny>>,
    semantic_classes: &Bound<'_, PyAny>,
) -> PyResult<bool> {
    let Some(token) = token else {
        return Ok(false);
    };
    if token.is_instance(semantic_classes)? {
        return Ok(true);
    }
    Ok(type_path(token)?.is_some_and(|path| is_identifier_list_type(&path)))
}

fn is_delimiter(
    token_list: &Bound<'_, PyAny>,
    token: Option<&Bound<'_, PyAny>>,
    delimiter_classes: &Bound<'_, PyAny>,
) -> PyResult<bool> {
    let Some(token) = token else {
        return Ok(false);
    };
    if !token_list.is_instance(delimiter_classes)? {
        return Ok(false);
    }
    let tokens = token_list.getattr("tokens")?.cast_into::<PyList>()?;
    if tokens.is_empty() {
        return Ok(false);
    }
    Ok(token.is(&tokens.get_item(0)?) || token.is(&tokens.get_item(tokens.len() - 1)?))
}

fn is_comma(token: &Bound<'_, PyAny>) -> PyResult<bool> {
    let Some(path) = type_path(token)? else {
        return Ok(false);
    };
    if path.as_slice() != ["Punctuation"] {
        return Ok(false);
    }
    Ok(token.getattr("value")?.extract::<String>()? == ",")
}

fn process_list(
    token_list: &Bound<'_, PyAny>,
    identifier_list_class: &Bound<'_, PyAny>,
    semantic_classes: &Bound<'_, PyAny>,
    delimiter_classes: &Bound<'_, PyAny>,
) -> PyResult<()> {
    let tokens = token_list.getattr("tokens")?.cast_into::<PyList>()?;
    let mut index = 0;
    let mut previous_index = None;
    let mut previous: Option<Py<PyAny>> = None;

    while index < tokens.len() {
        let token = tokens.get_item(index)?;
        if token.getattr("is_whitespace")?.extract::<bool>()? {
            index += 1;
            continue;
        }

        if is_comma(&token)? {
            let mut next_index = index + 1;
            while next_index < tokens.len()
                && tokens
                    .get_item(next_index)?
                    .getattr("is_whitespace")?
                    .extract::<bool>()?
            {
                next_index += 1;
            }
            let following = if next_index < tokens.len() {
                Some(tokens.get_item(next_index)?)
            } else {
                None
            };
            let previous_bound = previous.as_ref().map(|item| item.bind(token.py()));
            let valid = previous_index.is_some()
                && is_valid_member(previous_bound, semantic_classes)?
                && is_valid_member(following.as_ref(), semantic_classes)?
                && !is_delimiter(token_list, previous_bound, delimiter_classes)?
                && !is_delimiter(token_list, following.as_ref(), delimiter_classes)?;

            if let (Some(start), true) = (previous_index, valid) {
                let end = next_index;
                let grouped = token_list.call_method1(
                    "group_tokens",
                    (identifier_list_class, start, end, true, true),
                )?;
                previous_index = Some(start);
                previous = Some(grouped.unbind());
                index = start + 1;
                continue;
            }
        }

        previous_index = Some(index);
        previous = Some(token.unbind());
        index += 1;
    }
    Ok(())
}

#[pyfunction]
pub(crate) fn group_identifier_list_candidate(
    token_list: &Bound<'_, PyAny>,
    token_list_class: &Bound<'_, PyAny>,
    identifier_list_class: &Bound<'_, PyAny>,
    semantic_classes: &Bound<'_, PyAny>,
    delimiter_classes: &Bound<'_, PyAny>,
) -> PyResult<bool> {
    let mut postorder = Vec::new();
    if !collect_lists(
        token_list,
        token_list_class,
        identifier_list_class,
        0,
        &mut postorder,
    )? {
        return Ok(false);
    }

    let py = token_list.py();
    for current in postorder {
        process_list(
            current.bind(py),
            identifier_list_class,
            semantic_classes,
            delimiter_classes,
        )?;
    }
    Ok(true)
}
