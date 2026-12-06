# fast-sqlparse

SQL tokenization, splitting, parsing and formatting with behavior defined by a pinned reference implementation.

## Language

**Reference behavior**:
The observable behavior of the adopted reference, currently sqlparse 0.6.1, including input handling, token boundaries, splitting quirks, and failures. Historical evidence retains its recorded reference version.
_Avoid_: Generic SQL correctness

**Default lexer configuration**:
The unmodified token recognition rules and keyword classifications supplied by the reference version.

**Custom lexer configuration**:
A change to the reference lexer's recognition rules or keyword classifications, including changes to registered keyword dictionaries.

**Splitting equivalence**:
Equality of the complete ordered list of statement strings produced for the same input and options.

**Tokenization equivalence**:
Equality of the complete ordered sequence of token types and exact token values for the same input.

**Acceptance workload**:
The frozen collection of representative batch-splitting cases used to evaluate the milestone's speedup target.

**Native routing**:
Selection of the native engine to execute a specified operation or processing stage. A native stage alone does not establish fully native processing of its containing operation.
_Avoid_: Native eligibility (when actual execution is meant)

**Compatibility fallback**:
Execution by the successor-owned Python implementation to preserve reference behavior outside an operation's native input or configuration boundary. Historical reports may describe an earlier upstream-backed fallback.

**Fully native processing path**:
A route in which all required SQL-processing stages of the specified operation execute natively; compatible Python result objects may still be created at the public boundary.
_Avoid_: Native parsing (when only scanning is native)

**Hybrid processing path**:
A route combining native and Python SQL-processing stages within one operation, such as native scanning followed by Python grouping.

**Script repetition**:
One occurrence of a workload's complete script template within a batch; it may contain multiple returned statements and internal semicolons.
_Avoid_: Statement count (when counting repeated templates)

**Returned statement count**:
The number of statement strings in a splitting result, distinct from script repetitions and the number of semicolons in the input.

**Behavioral compatibility**:
Agreement with adopted reference behavior across the supported surface, including results, errors, and observable object interactions.
_Avoid_: SQL correctness (when reference agreement is meant)

**API coverage**:
The set of reference operations and extension contracts supported by the successor, with explicit exclusions and deferred surfaces.

**Native coverage**:
The supported operations and input/configuration cases demonstrated to execute through the native engine.
_Avoid_: Compatibility coverage (when execution backend is meant)

**Maintenance ownership**:
Responsibility for investigating and maintaining all supported behavior, including behavior executed outside the native engine.

**Heuristic grouping**:
The reference's organization of lexical tokens into inspectable statement structures, without establishing SQL validity or semantic meaning.
_Avoid_: Semantic parsing
