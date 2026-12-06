//! Private arena retaining the public Python objects, not replacing them.

use pyo3::prelude::*;
use pyo3::types::{PyBool, PyList, PyString};
use std::collections::{HashMap, HashSet};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum Class {
    Token,
    List,
    Statement,
    Identifier,
    IdentifierList,
    Parenthesis,
    SquareBrackets,
    Case,
    If,
    For,
    Begin,
    Over,
    Function,
    Where,
    Operation,
    Comparison,
    TypedLiteral,
    Assignment,
    Comment,
    Values,
}

const CLASSES: &[(Class, &str)] = &[
    (Class::Token, "Token"),
    (Class::List, "TokenList"),
    (Class::Statement, "Statement"),
    (Class::Identifier, "Identifier"),
    (Class::IdentifierList, "IdentifierList"),
    (Class::Parenthesis, "Parenthesis"),
    (Class::SquareBrackets, "SquareBrackets"),
    (Class::Case, "Case"),
    (Class::If, "If"),
    (Class::For, "For"),
    (Class::Begin, "Begin"),
    (Class::Over, "Over"),
    (Class::Function, "Function"),
    (Class::Where, "Where"),
    (Class::Operation, "Operation"),
    (Class::Comparison, "Comparison"),
    (Class::TypedLiteral, "TypedLiteral"),
    (Class::Assignment, "Assignment"),
    (Class::Comment, "Comment"),
    (Class::Values, "Values"),
];

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum Type {
    None,
    Other,
    Number,
    Integer,
    Float,
    Hex,
    NumberOther,
    String,
    Single,
    Symbol,
    Name,
    Placeholder,
    Builtin,
    Keyword,
    Dml,
    Ddl,
    Cte,
    Order,
    TzCast,
    Punctuation,
    Assignment,
    Wildcard,
    Operator,
    Comparison,
    Comment,
}

fn classify_type(value: &Bound<'_, PyAny>) -> PyResult<Option<Type>> {
    let parts = match value.extract::<Vec<String>>() {
        Ok(parts) => parts,
        Err(error)
            if error.is_instance_of::<pyo3::exceptions::PyUnicodeEncodeError>(value.py()) =>
        {
            return Ok(None);
        }
        Err(error) => return Err(error),
    };
    let path = parts.iter().map(String::as_str).collect::<Vec<_>>();
    Ok(Some(match path.as_slice() {
        ["Literal", "Number"] => Type::Number,
        ["Literal", "Number", "Integer"] => Type::Integer,
        ["Literal", "Number", "Float"] => Type::Float,
        ["Literal", "Number", "Hexadecimal"] => Type::Hex,
        ["Literal", "String"] => Type::String,
        ["Literal", "String", "Single"] => Type::Single,
        ["Literal", "String", "Symbol"] => Type::Symbol,
        ["Name"] => Type::Name,
        ["Name", "Placeholder"] => Type::Placeholder,
        ["Name", "Builtin"] => Type::Builtin,
        ["Keyword"] => Type::Keyword,
        ["Keyword", "DML"] => Type::Dml,
        ["Keyword", "DDL"] => Type::Ddl,
        ["Keyword", "CTE"] => Type::Cte,
        // group_order uses hierarchical token membership, unlike the exact
        // tuple-membership predicates used by the other cluster passes.
        ["Keyword", "Order", ..] => Type::Order,
        ["Keyword", "TZCast"] => Type::TzCast,
        ["Punctuation"] => Type::Punctuation,
        ["Assignment"] => Type::Assignment,
        ["Wildcard"] => Type::Wildcard,
        ["Operator"] => Type::Operator,
        ["Operator", "Comparison"] => Type::Comparison,
        ["Comment"] => Type::Comment,
        ["Literal", "Number", ..] => Type::NumberOther,
        _ => Type::Other,
    }))
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum Word {
    Other,
    Dot,
    Arrow,
    Cast,
    Comma,
    Assign,
    Semicolon,
    As,
    Null,
    Timestamp,
    Current,
    Extend,
}

fn word(object: &Bound<'_, PyAny>) -> PyResult<Word> {
    let normalized = object.getattr(pyo3::intern!(object.py(), "normalized"))?;
    let string = normalized.cast::<pyo3::types::PyString>()?;
    let value = match string.to_str() {
        Ok(value) => value,
        Err(error)
            if error.is_instance_of::<pyo3::exceptions::PyUnicodeEncodeError>(object.py()) =>
        {
            // A surrogate-containing string cannot equal any ASCII rule marker.
            // Retain the original Python string; only this classification is Other.
            return Ok(Word::Other);
        }
        Err(error) => return Err(error),
    };
    Ok(match value {
        "." => Word::Dot,
        "->" | "->>" => Word::Arrow,
        "::" => Word::Cast,
        "," => Word::Comma,
        ":=" => Word::Assign,
        ";" => Word::Semicolon,
        "AS" => Word::As,
        "NULL" => Word::Null,
        "TIMESTAMP" => Word::Timestamp,
        "CURRENT_DATE" | "CURRENT_TIME" | "CURRENT_TIMESTAMP" => Word::Current,
        "DAY" | "HOUR" | "MINUTE" | "MONTH" | "SECOND" | "YEAR" => Word::Extend,
        _ => Word::Other,
    })
}

fn flags(object: &Bound<'_, PyAny>) -> PyResult<Option<[bool; 3]>> {
    let py = object.py();
    let names = [
        pyo3::intern!(py, "is_group"),
        pyo3::intern!(py, "is_whitespace"),
        pyo3::intern!(py, "is_keyword"),
    ];
    let mut result = [false; 3];
    for (index, name) in names.into_iter().enumerate() {
        let value = object.getattr(name)?;
        let Ok(value) = value.cast::<PyBool>() else {
            return Ok(None);
        };
        result[index] = value.is_true();
    }
    Ok(Some(result))
}

fn plain_strings(object: &Bound<'_, PyAny>) -> PyResult<bool> {
    let py = object.py();
    for name in [pyo3::intern!(py, "value"), pyo3::intern!(py, "normalized")] {
        if !object
            .getattr(name)?
            .get_type()
            .is(py.get_type::<PyString>())
        {
            return Ok(false);
        }
    }
    Ok(true)
}

pub(super) struct Node {
    pub object: Py<PyAny>,
    pub class: Class,
    pub kind: Type,
    pub word: Word,
    pub whitespace: bool,
    pub keyword: bool,
    pub children: Vec<usize>,
}

impl Node {
    pub fn matches(&self, kind: Type, word: Word) -> bool {
        self.kind == kind && self.word == word
    }

    pub fn group(&self) -> bool {
        self.class != Class::Token
    }

    pub fn number(&self) -> bool {
        matches!(
            self.kind,
            Type::Number | Type::Integer | Type::Float | Type::Hex | Type::NumberOther
        )
    }

    pub fn scalar(&self) -> bool {
        matches!(
            self.kind,
            Type::Number
                | Type::Integer
                | Type::Float
                | Type::String
                | Type::Single
                | Type::Symbol
                | Type::Name
                | Type::Placeholder
        )
    }
}

pub(super) struct Arena<'py> {
    pub nodes: Vec<Node>,
    pub py: Python<'py>,
    classes: Vec<(Class, Bound<'py, PyAny>)>,
    operator: Bound<'py, PyAny>,
    error: Bound<'py, PyAny>,
    token_type_class: Bound<'py, PyAny>,
    type_cache: HashMap<usize, Type>,
    seen: HashSet<usize>,
    seen_lists: HashSet<usize>,
}

impl<'py> Arena<'py> {
    pub fn new(
        sql: &Bound<'py, PyAny>,
        types: &Bound<'py, PyAny>,
        error: &Bound<'py, PyAny>,
    ) -> PyResult<Self> {
        let classes = CLASSES
            .iter()
            .map(|(class, name)| Ok((*class, sql.getattr(*name)?)))
            .collect::<PyResult<Vec<_>>>()?;
        Ok(Self {
            nodes: Vec::new(),
            py: sql.py(),
            classes,
            operator: types.getattr("Operator")?,
            error: error.clone(),
            token_type_class: types.getattr("_TokenType")?,
            type_cache: HashMap::new(),
            seen: HashSet::new(),
            seen_lists: HashSet::new(),
        })
    }

    fn token_type(&mut self, object: &Bound<'py, PyAny>) -> PyResult<Option<Type>> {
        let value = object.getattr(pyo3::intern!(self.py, "ttype"))?;
        if value.is_none() {
            return Ok(Some(Type::None));
        }
        if !value.get_type().is(&self.token_type_class) {
            return Ok(None);
        }
        let key = value.as_ptr() as usize;
        if let Some(kind) = self.type_cache.get(&key) {
            return Ok(Some(*kind));
        }
        let Some(kind) = classify_type(&value)? else {
            return Ok(None);
        };
        self.type_cache.insert(key, kind);
        Ok(Some(kind))
    }

    pub fn snapshot(
        &mut self,
        object: &Bound<'py, PyAny>,
        depth: usize,
    ) -> PyResult<Option<usize>> {
        if depth > 100 {
            return Ok(None);
        }
        if !self.seen.insert(object.as_ptr() as usize) {
            return Ok(None);
        }
        let actual_type = object.get_type();
        let Some(class) = self
            .classes
            .iter()
            .find_map(|(class, ty)| actual_type.is(ty).then_some(*class))
        else {
            return Ok(None);
        };
        let Some(flags) = flags(object)? else {
            return Ok(None);
        };
        if flags[0] != (class != Class::Token) {
            return Ok(None);
        }
        if !plain_strings(object)? {
            return Ok(None);
        }
        let Some(kind) = self.token_type(object)? else {
            return Ok(None);
        };
        let id = self.nodes.len();
        self.nodes.push(Node {
            object: object.clone().unbind(),
            class,
            kind,
            word: word(object)?,
            whitespace: flags[1],
            keyword: flags[2],
            children: Vec::new(),
        });
        if class == Class::Token {
            return Ok(Some(id));
        }
        let tokens = match object.getattr("tokens")?.cast_into::<PyList>() {
            Ok(tokens) => tokens,
            Err(_) => return Ok(None),
        };
        if tokens.len() > 10_000
            || !tokens.get_type().is(self.py.get_type::<PyList>())
            || !self.seen_lists.insert(tokens.as_ptr() as usize)
        {
            return Ok(None);
        }
        let mut children = Vec::with_capacity(tokens.len());
        for child in tokens.iter() {
            let Some(child) = self.snapshot(&child, depth + 1)? else {
                return Ok(None);
            };
            children.push(child);
        }
        self.nodes[id].children = children;
        Ok(Some(id))
    }

    pub fn limits(&self, id: usize, depth: usize) -> PyResult<()> {
        let message = if depth > 100 {
            Some("Maximum grouping depth exceeded (100).")
        } else if self.nodes[id].children.len() > 10_000 {
            Some("Maximum number of tokens exceeded (10000).")
        } else {
            None
        };
        if let Some(message) = message {
            return Err(PyErr::from_value(self.error.call1((message,))?));
        }
        Ok(())
    }

    pub fn next(&self, parent: usize, from: usize) -> Option<usize> {
        self.nodes[parent]
            .children
            .iter()
            .enumerate()
            .skip(from + 1)
            .find(|(_, id)| !self.nodes[**id].whitespace)
            .map(|(index, _)| index)
    }

    pub fn delimiter(&self, parent: usize, token: usize) -> bool {
        let node = &self.nodes[parent];
        if !matches!(
            node.class,
            Class::Parenthesis
                | Class::SquareBrackets
                | Class::Case
                | Class::If
                | Class::For
                | Class::Begin
        ) {
            return false;
        }
        node.children.first() == Some(&token) || node.children.last() == Some(&token)
    }

    pub fn apply(
        &mut self,
        parent: usize,
        class: Class,
        start: usize,
        end: usize,
        extend: bool,
    ) -> PyResult<usize> {
        let first = self.nodes[parent]
            .children
            .get(start)
            .copied()
            .ok_or_else(|| pyo3::exceptions::PyIndexError::new_err("list index out of range"))?;
        let stop = end.saturating_add(1).min(self.nodes[parent].children.len());
        // Python slices clamp an end before start to an empty slice. In the
        // extension case even an empty reversed range must retain the group.
        let range_end = stop.max(start);
        let children = self.nodes[parent].children[start..range_end].to_vec();
        let class_object = &self
            .classes
            .iter()
            .find(|(kind, _)| *kind == class)
            .expect("group class is registered")
            .1;
        let grouped = self.nodes[parent].object.bind(self.py).call_method1(
            pyo3::intern!(self.py, "group_tokens"),
            (class_object, start, end, true, extend),
        )?;
        let extends = extend
            && (self.nodes[first].class == class
                || (class == Class::List && self.nodes[first].group()));
        let id = if extends {
            let append_start = start + 1;
            let append_end = stop.max(append_start);
            let appended = self.nodes[parent].children[append_start..append_end].to_vec();
            self.nodes[first].children.extend(appended);
            self.nodes[parent].children.drain(append_start..append_end);
            first
        } else {
            let id = self.nodes.len();
            let normalized = word(&grouped)?;
            self.nodes.push(Node {
                object: grouped.unbind(),
                class,
                kind: Type::None,
                word: normalized,
                whitespace: false,
                keyword: false,
                children,
            });
            self.nodes[parent].children.splice(start..range_end, [id]);
            id
        };
        Ok(id)
    }

    pub fn set_operator(&mut self, token: usize) -> PyResult<()> {
        self.nodes[token]
            .object
            .bind(self.py)
            .setattr("ttype", &self.operator)?;
        self.nodes[token].kind = Type::Operator;
        Ok(())
    }
}
