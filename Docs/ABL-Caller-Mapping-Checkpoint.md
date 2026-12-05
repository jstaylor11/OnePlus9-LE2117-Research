# ABL caller mapping checkpoint

Research cutoff: December 4, 2026. Publication: December 5, 2026.

The preserved prototype reproduces 44 direct calls to RWDeviceState wrapper RVA `0x351E0`, all with length `0xA88`, plus three Reset_State calls at `0x17B8`, `0x22D08`, and `0x40528`. It resolves 38 write operations. Six operation values remain null because this version does not recognize zero-register moves; the preceding manual trace identifies those as reads.

The wrapper takes operation in w0, buffer in x1, and length in w2, adapting these to the provider interface's argument positions.

## Preliminary inventory

Buffer addresses are candidates recovered by incomplete linear register tracking. They require control-flow review.

| Call RVA | Recovered operation | Candidate buffer RVA |
| --- | --- | --- |
| `0x13d94` | unresolved | `0x81358` |
| `0x1a318` | write | `0x997e0` |
| `0x1a500` | write | `0x997e0` |
| `0x1a578` | write | `0x997e0` |
| `0x1c238` | write | `0x997e0` |
| `0x1c6b8` | write | `0x997e0` |
| `0x1cc3c` | write | `0x997e0` |
| `0x1d480` | write | `0x82548` |
| `0x1d4dc` | write | `0x82548` |
| `0x1d750` | write | `0x82548` |
| `0x1da10` | write | `0x82548` |
| `0x1dafc` | write | `0x82548` |
| `0x1dbe4` | write | `0x82548` |
| `0x1e688` | unresolved | `0x82548` |
| `0x1e6fc` | write | `0x82548` |
| `0x1e730` | write | `0x82548` |
| `0x1e764` | write | `0x82548` |
| `0x1e790` | write | `0x82548` |
| `0x1ebc4` | write | `0x82548` |
| `0x1ec74` | write | `0x82548` |
| `0x1eca0` | write | `0x82548` |
| `0x1eedc` | write | `0x82548` |
| `0x1efc4` | write | `0x82548` |
| `0x1f17c` | write | `0x82548` |
| `0x1f2e0` | write | `0x82548` |
| `0x1f39c` | write | `0x82548` |
| `0x1f4b8` | write | `0x82548` |
| `0x1f974` | write | `0x82548` |
| `0x1f9a8` | write | `0x82548` |
| `0x39ecc` | unresolved | `unresolved` |
| `0x401bc` | write | `0x997e0` |
| `0x402c0` | write | `0x997e0` |
| `0x40338` | unresolved | `0x997e0` |
| `0x403cc` | write | `0x997e0` |
| `0x404a0` | write | `0x997e0` |
| `0x404f4` | write | `0x997e0` |
| `0x40560` | write | `0x997e0` |
| `0x40650` | write | `unresolved` |
| `0x40850` | write | `0x997e0` |
| `0x40944` | unresolved | `0x997e0` |
| `0x40b78` | write | `0x997e0` |
| `0x40c9c` | write | `0x997e0` |
| `0x40d2c` | write | `0x997e0` |
| `0x43b7c` | unresolved | `unresolved` |

Nearby diagnostics suggest initialization, vendor settings, display configuration, ordinary/critical unlock state, rollback indexes, and user-key storage groups. Individual function and field names remain incomplete.

## Provenance and limits

The input decompressed FV is 639,176 bytes, SHA-256 `014c3bed7acd7920b6fa4336517942b12f664a593cf9d9c6ea5104e8882950a8`. Its first PE starts at offset 184. The PE SizeOfImage is 638,976 bytes, while the containing slice is 638,992 bytes because of trailing data. The [provider trace](VerifiedBootDxe-Provider-Trace.md) identifies the separately extracted PE.

The [preserved mapper](../Tools/Caller-Mapping/map_rwdevstate_calls.py) uses heuristic function boundaries and string proximity. It does not construct a control-flow graph, handle all register writes or call clobbers, merge branch states, or find indirect/tail calls. Function boundaries and labels can span unrelated code. Candidate stores in its JSON cover only the primary cached buffer at 0x997E0, may accumulate across branches, and are not precise per-call write sets. Missing offsets do not mean no modification. It does not enforce an input hash.

Issues #5, #6, and #7 remain open. Next validate actual stores and buffer identities for each caller, then map field semantics, cache reload, error propagation, and later writer ordering. Secure-world acceptance, runtime behavior, and complete unlocking remain unproved.
