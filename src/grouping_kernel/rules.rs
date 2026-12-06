//! Reference predicates for the cohesive expression/identifier cluster.

use super::model::{Class, Node, Type, Word};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum Rule {
    Period,
    Arrays,
    Typecast,
    Tzcast,
    Typed,
    TypedExtend,
    Operator,
    Comparison,
    As,
    Assignment,
    IdentifierList,
}

impl Rule {
    pub fn class(self) -> Class {
        match self {
            Self::Typed | Self::TypedExtend => Class::TypedLiteral,
            Self::Operator => Class::Operation,
            Self::Comparison => Class::Comparison,
            Self::Assignment => Class::Assignment,
            Self::IdentifierList => Class::IdentifierList,
            _ => Class::Identifier,
        }
    }

    pub fn extend(self) -> bool {
        !matches!(self, Self::Typed | Self::Operator | Self::Comparison)
    }

    pub fn matches(self, token: &Node) -> bool {
        match self {
            Self::Period => {
                token.matches(Type::Punctuation, Word::Dot)
                    || token.matches(Type::Operator, Word::Arrow)
            }
            Self::Arrays => token.class == Class::SquareBrackets,
            Self::Typecast => token.matches(Type::Punctuation, Word::Cast),
            Self::Tzcast => token.kind == Type::TzCast,
            Self::Typed => {
                token.kind == Type::Builtin || token.matches(Type::Keyword, Word::Timestamp)
            }
            Self::TypedExtend => token.class == Class::TypedLiteral,
            Self::Operator => matches!(token.kind, Type::Operator | Type::Wildcard),
            Self::Comparison => token.kind == Type::Comparison,
            Self::As => token.keyword && token.word == Word::As,
            Self::Assignment => token.matches(Type::Assignment, Word::Assign),
            Self::IdentifierList => token.matches(Type::Punctuation, Word::Comma),
        }
    }

    pub fn previous(self, token: &Node) -> bool {
        match self {
            Self::Period => {
                name(token) || matches!(token.class, Class::SquareBrackets | Class::Identifier)
            }
            Self::Arrays => {
                name(token)
                    || matches!(
                        token.class,
                        Class::SquareBrackets | Class::Identifier | Class::Function
                    )
            }
            Self::Operator => operator_value(token),
            Self::Comparison => comparison_value(token),
            Self::As => token.word == Word::Null || !token.keyword,
            Self::Assignment => token.kind != Type::Keyword,
            Self::IdentifierList => list_value(token),
            _ => true,
        }
    }

    pub fn following(self, token: Option<&Node>) -> bool {
        let Some(token) = token else {
            return matches!(self, Self::Period | Self::Arrays);
        };
        match self {
            Self::Tzcast => {
                token.whitespace
                    || token.matches(Type::Keyword, Word::As)
                    || token.kind == Type::Single
            }
            Self::Typed => token.kind == Type::Single,
            Self::TypedExtend => token.matches(Type::Keyword, Word::Extend),
            Self::Operator => operator_value(token),
            Self::Comparison => comparison_value(token),
            Self::As => !matches!(token.kind, Type::Dml | Type::Ddl | Type::Cte),
            Self::Assignment => token.kind != Type::Keyword,
            Self::IdentifierList => list_value(token),
            _ => true,
        }
    }
}

pub(super) fn name(token: &Node) -> bool {
    matches!(token.kind, Type::Name | Type::Symbol)
}

pub(super) fn period_end(token: &Node) -> bool {
    matches!(token.class, Class::SquareBrackets | Class::Function)
        || matches!(
            token.kind,
            Type::Name | Type::Symbol | Type::Wildcard | Type::Single
        )
}

fn comparison_value(token: &Node) -> bool {
    token.scalar()
        || matches!(
            token.class,
            Class::Parenthesis
                | Class::Function
                | Class::Identifier
                | Class::Operation
                | Class::TypedLiteral
        )
        || (token.keyword && token.word == Word::Null)
}

fn operator_value(token: &Node) -> bool {
    token.scalar()
        || matches!(
            token.class,
            Class::SquareBrackets
                | Class::Parenthesis
                | Class::Function
                | Class::Identifier
                | Class::Operation
                | Class::TypedLiteral
        )
        || token.matches(Type::Keyword, Word::Current)
}

fn list_value(token: &Node) -> bool {
    token.scalar()
        || matches!(
            token.class,
            Class::Function
                | Class::Case
                | Class::Identifier
                | Class::Comparison
                | Class::IdentifierList
                | Class::Operation
        )
        || matches!(token.kind, Type::Keyword | Type::Comment | Type::Wildcard)
}

pub(super) fn aliased_value(token: &Node) -> bool {
    token.number()
        || matches!(
            token.class,
            Class::Parenthesis
                | Class::Function
                | Class::Case
                | Class::Identifier
                | Class::Operation
                | Class::Comparison
        )
}
