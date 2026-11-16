# Valid, unambiguous tool identifiers

**Upstream as-is.**

Code mode preserves existing camelCase conversions, sanitizes remaining separators, and prefixes digit-leading identifiers.
Its prompt and REPL use the same collision-safe mapping, reserving original tool names, and honor a host-assigned `code_name` in tool metadata when the host resolves a larger catalog.
Robin assigns identifiers across its full tool set so tools found through search and installed tools cannot shadow one another.
Drop this change once upstream supports this naming and host-assigned identifiers.
