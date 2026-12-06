//! Reference-compatible statement state transitions over borrowed token spans.
use crate::{
    Kind, LexToken, characters::Characters, emit_statement, first_whitespace_word, is_keyword,
};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Block {
    Begin,
    Declare,
    For,
    While,
    Loop,
    If,
    Case,
}

#[derive(Default)]
pub(super) struct SplitState {
    level: i32,
    blocks: Vec<Block>,
    seen_begin: bool,
    pending_loop: Option<Block>,
    is_create: bool,
    consume_ws: bool,
}

impl SplitState {
    fn reset(&mut self) {
        self.level = 0;
        self.blocks.clear();
        self.seen_begin = false;
        self.pending_loop = None;
        self.is_create = false;
        self.consume_ws = false;
    }

    pub(super) fn emits_before(&self, kind: Kind) -> bool {
        // Only these exact token types are consumed after a boundary. Newlines,
        // hints and multiline comments start the next statement instead.
        self.consume_ws && !matches!(kind, Kind::Whitespace | Kind::CommentSingle)
    }

    fn push(&mut self, block: Block) {
        self.blocks.push(block);
        self.level += 1;
    }

    fn close_begin(&mut self) {
        self.seen_begin = false;
        if self.blocks.last() == Some(&Block::Begin) {
            self.blocks.pop();
            self.level -= 1;
        }
    }

    fn punctuation(&mut self, value: &str) -> bool {
        match value {
            ";" => {
                self.pending_loop = None;
                if self.seen_begin {
                    self.close_begin();
                }
            }
            "(" => self.level += 1,
            // Keep negative levels: later openings balance unmatched closers.
            ")" => self.level -= 1,
            _ => return false,
        }
        true
    }

    fn begin(&mut self) {
        self.seen_begin = true;
        if self.blocks.last() == Some(&Block::Declare) {
            self.blocks.pop();
            self.blocks.push(Block::Begin);
        } else {
            self.push(Block::Begin);
        }
    }

    fn opening_keyword(&mut self, value: &str) -> bool {
        match value {
            "BEGIN" => self.begin(),
            value if value.starts_with("CREATE") => self.is_create = true,
            "TRANSACTION" | "WORK" | "DISTRIBUTED" | "DEFERRED" | "IMMEDIATE" | "EXCLUSIVE"
                if self.seen_begin =>
            {
                self.close_begin()
            }
            "DECLARE" => {
                if self.blocks.is_empty() && self.is_create {
                    self.push(Block::Declare);
                }
            }
            _ => return false,
        }
        true
    }

    fn nested_keyword(&mut self, value: &str) {
        match value {
            "FOR" => self.pending_loop = Some(Block::For),
            "WHILE" => self.pending_loop = Some(Block::While),
            "LOOP" | "DO" => {
                if let Some(block) = self.pending_loop.take() {
                    self.push(block);
                } else if value == "LOOP" {
                    self.push(Block::Loop);
                }
            }
            "IF" => self.push(Block::If),
            "CASE" => self.push(Block::Case),
            _ => {}
        }
    }

    fn closing_keyword(&mut self, value: &str) {
        let matched = matches!(
            (value, self.blocks.last()),
            ("END IF", Some(Block::If))
                | ("END FOR", Some(Block::For))
                | ("END WHILE", Some(Block::While))
                | ("END LOOP", Some(Block::Loop | Block::For | Block::While))
                | ("END CASE", Some(Block::Case))
        );
        if matched || value == "END" {
            self.blocks.pop();
            // Bare END decrements the level even without an open block.
            self.level -= 1;
        }
    }

    fn keyword(&mut self, value: &str) {
        if !self.opening_keyword(value) {
            if self.blocks.contains(&Block::Begin) {
                self.nested_keyword(value);
            }
            self.closing_keyword(value);
        }
        // END must clear seen_begin too, including in nested DECLARE HANDLER
        // blocks, or the next semicolon incorrectly closes the enclosing BEGIN.
        if value != "BEGIN" {
            self.seen_begin = false;
        }
    }

    fn transition(&mut self, kind: Kind, value: &str) {
        if kind == Kind::Punctuation && self.punctuation(value) {
            // Parentheses clear the reference's BEGIN transaction probe too.
            // A semicolon must apply its close-before-clear transition first.
            self.seen_begin = false;
            return;
        }
        if is_keyword(kind) {
            self.keyword(&value.to_ascii_uppercase());
            return;
        }
        if !matches!(
            kind,
            Kind::Whitespace | Kind::Newline | Kind::CommentSingle | Kind::CommentMultiline
        ) {
            // The reference uses exact tuple membership here: hint descendants
            // clear BEGIN's transaction probe, unlike their base comment types.
            self.seen_begin = false;
        }
    }

    fn boundary(&self, kind: Kind, value: &str, characters: &Characters) -> bool {
        if kind == Kind::Punctuation && value == ";" {
            return self.level <= 0 && !self.blocks.contains(&Block::Begin);
        }
        // Case and whitespace follow the raw reference token, not its uppercase.
        is_keyword(kind) && first_whitespace_word(value, characters) == "GO"
    }

    pub(super) fn accept(&mut self, kind: Kind, value: &str, characters: &Characters) {
        self.transition(kind, value);
        self.consume_ws |= self.boundary(kind, value, characters);
    }
}

pub(super) fn split_tokens(
    sql: &str,
    tokens: &[LexToken],
    strip_semicolon: bool,
    characters: &Characters,
) -> Vec<String> {
    let mut result = Vec::new();
    let mut statement_start = 0;
    let mut state = SplitState::default();
    for (index, token) in tokens.iter().enumerate() {
        let value = &sql[token.start..token.end];
        if state.emits_before(token.kind) {
            emit_statement(
                sql,
                &tokens[statement_start..index],
                strip_semicolon,
                characters,
                &mut result,
            );
            statement_start = index;
            state.reset();
        }
        state.accept(token.kind, value, characters);
    }
    if tokens[statement_start..]
        .iter()
        .any(|token| !matches!(token.kind, Kind::Whitespace | Kind::Newline))
    {
        emit_statement(
            sql,
            &tokens[statement_start..],
            strip_semicolon,
            characters,
            &mut result,
        );
    }
    result
}
