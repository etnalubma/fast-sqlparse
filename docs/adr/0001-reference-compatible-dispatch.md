# Preserve reference behavior through compatibility dispatch

Milestone 1 preserves sqlparse 0.6.0 behavior, including its full input contract and observable quirks, rather than imposing a cleaner SQL grammar or a strings-only API. The package depends on `sqlparse==0.6.0` at runtime: ordinary supported strings use the native engine, while customized default lexers and inputs unsuitable for UTF-8 spans use the reference implementation. This accepts dependency and dispatch overhead to preserve compatibility; concurrent lexer mutation and arbitrary monkeypatching are outside the guaranteed contract.

Customization detection must account for supported lexer configuration methods and mutations of registered keyword dictionaries. Dispatch overhead is part of end-to-end benchmarks, and exact supported detection boundaries will be specified before implementation.
