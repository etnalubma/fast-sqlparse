// Audit-only: include the pinned splitter unchanged, using its original token type.
// configure.py substitutes a caller-supplied path; see ../../NOTICE.md.
mod lexer { pub use sqlparse::Token; }
mod tokens { pub use sqlparse::TokenType; }
#[path = "@SPLITTER_PATH@"]
mod splitter;
use std::io::{self, BufRead};
use serde_json::{json, Value};
use sqlparse::{Token, TokenType as T};

fn main() {
    for line in io::stdin().lock().lines() {
        let input: Vec<(String, String)> = serde_json::from_str(&line.unwrap()).unwrap();
        let tokens = input.into_iter().map(|(kind, value)| {
            let typ = match kind.as_str() {
                "Whitespace" => T::Whitespace, "Newline" => T::Newline,
                "CommentSingle" => T::CommentSingle, "CommentSingleHint" => T::CommentSingleHint,
                "CommentMultiline" => T::CommentMultiline, "CommentMultilineHint" => T::CommentMultilineHint,
                "StringSingle" => T::StringSingle, "StringSymbol" => T::StringSymbol,
                "Literal" => T::Literal, "NamePlaceholder" => T::NamePlaceholder,
                "Command" => T::Command, "Name" => T::Name, "NameBuiltin" => T::NameBuiltin,
                "NumberInteger" => T::NumberInteger, "NumberFloat" => T::NumberFloat,
                "NumberHexadecimal" => T::NumberHexadecimal, "Punctuation" => T::Punctuation,
                "Assignment" => T::Assignment, "Wildcard" => T::Wildcard,
                "Operator" => T::Operator, "OperatorComparison" => T::OperatorComparison,
                "Keyword" => T::Keyword, "KeywordDML" => T::KeywordDML,
                "KeywordDDL" => T::KeywordDDL, "KeywordCTE" => T::KeywordCTE,
                "KeywordOrder" => T::KeywordOrder, "KeywordTZCast" => T::KeywordTZCast,
                "Error" => T::Error,
                // Transition-only mapping: upstream has no exact DCL variant.
                "KeywordDCL" => T::Keyword,
                _ => panic!("unmapped {kind}"),
            };
            Token::new(typ, value)
        }).collect();
        let statements: Vec<String> = splitter::StatementSplitter::default().process(tokens)
            .into_iter().map(|s| s.into_iter().map(|t| t.value).collect()).collect();
        let output: Value = json!(statements);
        println!("{output}");
    }
}
