//! Experimental native rules over a single snapshot of Python-owned token trees.

mod model;
mod rules;

use model::{Arena, Class, Type, Word};
use pyo3::prelude::*;
use rules::{Rule, aliased_value, name, period_end};

fn bounds(
    arena: &Arena<'_>,
    parent: usize,
    rule: Rule,
    previous: usize,
    current: usize,
    following: Option<usize>,
) -> (usize, usize) {
    let children = &arena.nodes[parent].children;
    match rule {
        Rule::Arrays => (previous, current),
        Rule::Period => {
            let end = following.filter(|index| period_end(&arena.nodes[children[*index]]));
            (previous, end.unwrap_or(current))
        }
        Rule::Typed | Rule::TypedExtend => (current, following.expect("validated next")),
        Rule::Assignment => {
            let next = following.expect("validated next");
            let semicolon = children
                .iter()
                .enumerate()
                .skip(next + 1)
                .find(|(_, id)| arena.nodes[**id].matches(Type::Punctuation, Word::Semicolon))
                .map(|(index, _)| index);
            (previous, semicolon.unwrap_or(next))
        }
        _ => (previous, following.expect("validated next")),
    }
}

fn eligible(
    arena: &Arena<'_>,
    parent: usize,
    rule: Rule,
    previous: Option<(usize, usize)>,
    following: Option<usize>,
) -> bool {
    let Some((_, previous)) = previous else {
        return false;
    };
    let next = following.map(|index| arena.nodes[parent].children[index]);
    rule.previous(&arena.nodes[previous])
        && rule.following(next.map(|id| &arena.nodes[id]))
        && !arena.delimiter(parent, previous)
        && next.is_none_or(|id| !arena.delimiter(parent, id))
}

fn generic(arena: &mut Arena<'_>, parent: usize, rule: Rule, depth: usize) -> PyResult<()> {
    arena.limits(parent, depth)?;
    let original = arena.nodes[parent].children.clone();
    let mut offset: i128 = 0;
    let mut previous = None;
    for (index, id) in original.into_iter().enumerate() {
        // Python's snapshot offset may decrease after a reversed assignment slice.
        // usize fits i128 on the accepted Linux x86-64 boundary.
        let position = index as i128 - offset;
        if position < 0 {
            continue;
        }
        let current = usize::try_from(position).map_err(|_| {
            pyo3::exceptions::PyOverflowError::new_err("grouping index exceeds native range")
        })?;
        if arena.nodes[id].whitespace {
            continue;
        }
        if let Some((start, end, grouped)) =
            visit(arena, parent, rule, id, current, depth, previous)?
        {
            offset += end as i128 - start as i128;
            previous = Some((start, grouped));
            continue;
        }
        previous = Some((current, id));
    }
    Ok(())
}

fn visit(
    arena: &mut Arena<'_>,
    parent: usize,
    rule: Rule,
    id: usize,
    current: usize,
    depth: usize,
    previous: Option<(usize, usize)>,
) -> PyResult<Option<(usize, usize, usize)>> {
    if rule != Rule::Arrays && arena.nodes[id].group() && arena.nodes[id].class != rule.class() {
        generic(arena, id, rule, depth + 1)?;
    }
    if !rule.matches(&arena.nodes[id]) {
        return Ok(None);
    }
    let following = arena.next(parent, current);
    if !eligible(arena, parent, rule, previous, following) {
        return Ok(None);
    }
    let (start, end) = bounds(
        arena,
        parent,
        rule,
        previous.expect("validated previous").0,
        current,
        following,
    );
    if rule == Rule::Operator {
        arena.set_operator(id)?;
    }
    let grouped = arena.apply(parent, rule.class(), start, end, rule.extend())?;
    Ok(Some((start, end, grouped)))
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Decorated {
    Identifier,
    Order,
    Aliased,
    Comments,
}

fn target(arena: &Arena<'_>, id: usize, pass: Decorated) -> bool {
    let node = &arena.nodes[id];
    match pass {
        Decorated::Identifier => name(node),
        Decorated::Order => node.kind == Type::Order,
        Decorated::Aliased => aliased_value(node),
        Decorated::Comments => node.class == Class::Comment,
    }
}

fn local(arena: &mut Arena<'_>, parent: usize, pass: Decorated) -> PyResult<()> {
    let mut index = 0;
    while index < arena.nodes[parent].children.len() {
        let id = arena.nodes[parent].children[index];
        if target(arena, id, pass) {
            index = local_match(arena, parent, index, pass)?;
        }
        index += 1;
    }
    Ok(())
}

fn preceding(arena: &Arena<'_>, parent: usize, index: usize) -> Option<usize> {
    arena.nodes[parent].children[..index]
        .iter()
        .enumerate()
        .rev()
        .find(|(_, id)| !arena.nodes[**id].whitespace)
        .map(|(index, _)| index)
}

fn local_match(
    arena: &mut Arena<'_>,
    parent: usize,
    index: usize,
    pass: Decorated,
) -> PyResult<usize> {
    if pass == Decorated::Identifier {
        arena.apply(parent, Class::Identifier, index, index, false)?;
        return Ok(index);
    }
    if matches!(pass, Decorated::Aliased) {
        if let Some(next) = arena.next(parent, index)
            && arena.nodes[arena.nodes[parent].children[next]].class == Class::Identifier
        {
            arena.apply(parent, Class::Identifier, index, next, true)?;
        }
        return Ok(index);
    }
    local_previous(arena, parent, index, pass)
}

fn local_previous(
    arena: &mut Arena<'_>,
    parent: usize,
    index: usize,
    pass: Decorated,
) -> PyResult<usize> {
    let Some(previous) = preceding(arena, parent, index) else {
        return Ok(index);
    };
    let node = &arena.nodes[arena.nodes[parent].children[previous]];
    let valid = if pass == Decorated::Order {
        node.class == Class::Identifier || node.number()
    } else {
        node.group()
    };
    if !valid {
        return Ok(index);
    }
    let class = if pass == Decorated::Order {
        Class::Identifier
    } else {
        Class::List
    };
    arena.apply(parent, class, previous, index, pass != Decorated::Order)?;
    Ok(previous)
}

fn decorated(arena: &mut Arena<'_>, parent: usize, pass: Decorated) -> PyResult<()> {
    let children = arena.nodes[parent].children.clone();
    for id in children {
        let node = &arena.nodes[id];
        let excluded = matches!(pass, Decorated::Identifier | Decorated::Order)
            && node.class == Class::Identifier;
        if node.group() && !excluded {
            decorated(arena, id, pass)?;
        }
    }
    local(arena, parent, pass)
}

fn run(arena: &mut Arena<'_>, root: usize, selection: Option<u8>) -> PyResult<()> {
    for index in 10..=23 {
        if selection.is_some_and(|selected| selected != index) {
            continue;
        }
        match index {
            10 => generic(arena, root, Rule::Period, 0)?,
            11 => generic(arena, root, Rule::Arrays, 0)?,
            12 => decorated(arena, root, Decorated::Identifier)?,
            13 => decorated(arena, root, Decorated::Order)?,
            14 => generic(arena, root, Rule::Typecast, 0)?,
            15 => generic(arena, root, Rule::Tzcast, 0)?,
            16 => {
                generic(arena, root, Rule::Typed, 0)?;
                generic(arena, root, Rule::TypedExtend, 0)?;
            }
            17 => generic(arena, root, Rule::Operator, 0)?,
            18 => generic(arena, root, Rule::Comparison, 0)?,
            19 => generic(arena, root, Rule::As, 0)?,
            20 => decorated(arena, root, Decorated::Aliased)?,
            21 => generic(arena, root, Rule::Assignment, 0)?,
            22 => decorated(arena, root, Decorated::Comments)?,
            23 => generic(arena, root, Rule::IdentifierList, 0)?,
            _ => unreachable!("cluster pass range"),
        }
    }
    Ok(())
}

#[pyfunction]
#[pyo3(signature = (statement, sql, types, error, selection=None))]
pub(crate) fn group_cluster_candidate<'py>(
    statement: &Bound<'py, PyAny>,
    sql: &Bound<'py, PyAny>,
    types: &Bound<'py, PyAny>,
    error: &Bound<'py, PyAny>,
    selection: Option<u8>,
) -> PyResult<bool> {
    if selection.is_some_and(|index| !(10..=23).contains(&index)) {
        return Ok(false);
    }
    let mut arena = Arena::new(sql, types, error)?;
    let Some(root) = arena.snapshot(statement, 0)? else {
        return Ok(false);
    };
    run(&mut arena, root, selection)?;
    Ok(true)
}
