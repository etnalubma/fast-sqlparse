// Retained audit adapter. See ../NOTICE.md for source/test provenance.
use std::io::{self, BufRead};
use serde_json::{json, Value};

fn statements(parser: &sqlparse::Parser, sql: &str) -> Vec<String> {
    parser.parse_multi_no_grouping(sql).into_iter()
        .map(|tokens| tokens.into_iter().map(|t| t.value).collect()).collect()
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    for line in io::stdin().lock().lines() {
        let input: Value = serde_json::from_str(&line.unwrap()).unwrap();
        let result = std::panic::catch_unwind(|| {
            let parser = sqlparse::Parser::new();
            if let Some(sequence) = input.get("sequence") {
                return json!({"sequence": sequence.as_array().unwrap().iter()
                    .map(|s| statements(&parser, s.as_str().unwrap())).collect::<Vec<_>>()});
            }
            let sql = input["sql"].as_str().unwrap();
            let tokens: Vec<_> = parser.parse_no_grouping(sql).into_iter()
                .map(|t| (format!("{:?}", t.typ), t.value)).collect();
            json!({"tokens": tokens, "statements": statements(&parser, sql)})
        }).unwrap_or_else(|_| json!({"panic": true}));
        println!("{result}");
    }
}
