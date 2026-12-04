# VerifiedBootDxe provider and ABL relationship trace

Evidence date: December 4, 2026. Scope: read-only offline static analysis and evidence reconciliation. No phone command, flash, verified-boot bypass, or device-state change was attempted.

## Result

The captured Android 14 `VerifiedBootDxe` provider and current ABL/LinuxLoader are linked by one protocol GUID, a compatible interface revision, and direct ABL calls into the provider's Device State methods. The provider exposes ten function entries. The current ABL directly consumes `RWDeviceState` and `Reset_State`; its 44 direct `RWDeviceState` wrapper calls consistently use a `0xA88`-byte DeviceInfo boundary.

This trace establishes a static provider/consumer relationship. It does not establish an unlock route, verified-boot bypass, present backend selection, secure-world acceptance, rollback behavior, or safe persistent modification.

## Reconciled byte identities

- Captured XBL A and B are byte-identical: 6,291,456 bytes, SHA-256 `e4c65bf092378c21481495a615db9809d82bca53a1a78f561173345c4d773be2`.
- `VerifiedBootDxe` FFS GUID: `a25f5839-4d55-428f-8f0b-5ce1d565f53e`.
- Extracted provider PE: 94,208 bytes, SHA-256 `5ec2ea4a9f76b22cd7e7919095968001834c49ed2057195bfec5e6f5430ec30a`.
- Provider protocol GUID: `8e5eff91-21b6-47d3-af2b-c15a01e020ec` at provider RVA `0x150E8`.
- Provider interface RVA: `0x15230`; revision `0x10003`.
- Captured ABL B partition: SHA-256 `1ca8a9ef5cd629ba24938618c43ca3517727831a7eecdccf9ea0f5f5493188d1`, matching its saved reference.
- Decompressed LinuxLoader FFS GUID: `f536d559-459f-48fa-8bbc-43b554ecae8d`.
- Extracted LinuxLoader PE: 638,976 bytes, SHA-256 `85640ddc9c3cefbf2e7785467a1857a606128a6e87726dae2e250f267e081b8e`.

The proprietary binaries are not distributed in this repository.

## Provider interface table

The table beginning at provider RVA `0x15230` contains:

| Interface offset | Provider RVA | Static identification |
| ---: | ---: | --- |
| `+0x00` | value `0x10003` | Interface revision |
| `+0x08` | `0x1570` | `RWDeviceState` |
| `+0x10` | `0x14B0` | `DeviceInit` |
| `+0x18` | `0x2014` | `SendROT` |
| `+0x20` | `0x1B10` | `Send_Milestone` |
| `+0x28` | `0x254C` | `VerifyImage` |
| `+0x30` | `0x1CB8` | `Reset_State` |
| `+0x38` | `0x24A8` | `Is_Device_Secure` |
| `+0x40` | `0x2758` | `GetBootState` |
| `+0x48` | `0x27BC` | `GetCertFingerPrint` |
| `+0x50` | `0xA508` | Display-warning path; exact public name inferred from diagnostic and bitmap strings |

Names through `+0x48` are supported by the functions' diagnostic strings and behavior. The `+0x50` label remains an inference.

## ABL consumer relationship

The protocol GUID occurs once in the extracted current ABL/LinuxLoader PE at RVA `0x7A8C0`. Three direct code-reference groups were found:

1. ABL RVA `0x76D4` locates the protocol, stores the interface at ABL context offset `+0x430`, and later checks the interface revision against `0x10002`. The captured provider's `0x10003` revision satisfies that lower-bound check.
2. ABL function `0x351E0` re-locates the protocol and invokes interface `+0x08`, `RWDeviceState`.
3. ABL function `0x35998` re-locates the protocol and invokes interface `+0x30`, `Reset_State`.

There are 44 direct calls to the `0x351E0` wrapper in executable sections:

- 6 calls set operation 0, read.
- 38 calls set operation 1, write.
- All 44 set length `0xA88`.

There are three direct calls to the `0x35998` reset wrapper, at ABL RVAs `0x17B8`, `0x22D08`, and `0x40528`.

Within the bounded direct-reference scan, no ABL call site was found for the provider's `DeviceInit`, `SendROT`, `Send_Milestone`, `VerifyImage`, `Is_Device_Secure`, `GetBootState`, `GetCertFingerPrint`, or display-warning entries. This is not proof that no dynamically obtained or indirect path can call them.

## RWDeviceState backend relationship

At provider entry, operation is in `w1`, caller buffer in `x2`, and requested length in `w3`. Null buffer or zero length returns `EFI_INVALID_PARAMETER`. Operation 0 is read and operation 1 is write. There is no exact `0xA88` gate at provider entry, even though every direct ABL wrapper call uses that length.

Provider RVA `0x3850` locates SCM-like protocol GUID `77ed108d-8524-4b8b-9d2e-34987aecb9c1` and issues command `0x02000604` through interface `+0x38` to obtain a security word. RVA `0x3978` treats the device as secure only when `security_word & 0x8703` equals zero. RVA `0x390C` uses the stricter mask `0x8723`; the difference is bit `0x20`.

- If the initial selector is non-secure, `RWDeviceState` uses `devinfo` partition helpers directly.
- If the initial selector is secure, `RWDeviceState` uses the QSEE/keymaster path.
- A QSEE/keymaster failure falls back to `devinfo` only when the stricter `0x8723` check reports non-secure. Otherwise the error is returned.

External dependencies identified from exact GUID constants:

| Provider use | GUID |
| --- | --- |
| Hash protocol used by `vb_get_image_hash` | `55b1d734-c5e1-49db-9647-b16afb0e305b` |
| ASN.1/X.509 protocol used by initialization and verification | `408ec123-134e-4b80-9142-b89a0e08f8b3` |
| SCM-like security-state protocol | `77ed108d-8524-4b8b-9d2e-34987aecb9c1` |
| QSEE communication protocol | `a74862ce-680f-4fe1-a311-df41f4030391` |
| UUID passed with the `keymaster` application name | `882f8c2b-9646-435f-8de5-f208ff80c1bd` |

The final UUID's role as the keymaster TA/application UUID is strongly suggested by its call site but not independently named by a symbol.

Secure-backend requests `0x202` and `0x203` read and write a `0x1000`-byte buffer. `Reset_State` sends command `0x10E` through the same keymaster/QSEE command method. A secure write first reads the existing `0x1000` bytes, overlays `min(requested length, 0x1000)`, then writes the entire buffer.

The `devinfo` read helper at RVA `0x28E4` reads the full partition and copies the requested prefix to the caller. The write helper at RVA `0x2A90` rejects a requested length larger than the partition, otherwise reads the full partition, overlays the requested prefix, and writes the full partition.

For the ABL's `0xA88` calls, both backends preserve bytes after offset `0xA88`. A contract asymmetry remains: the `devinfo` path rejects oversized writes, while the secure path can truncate an over-`0x1000` request without an equivalent entry rejection.

## Runtime-log reconciliation

The retained `abl_log` contains 131 exact `Succeed using rpmb` messages, 15 exact `Succeed using devinfo` messages, and 30 matching non-secure security-state messages, including state `0x78`. The bounded failure expression used by the saved analysis had zero matches.

The captured log is byte-identical to the retained September 26 copy. It proves that both backend-success paths occurred historically, but not which backend handled the current boot, when each message occurred, or whether the current provider produced every retained record.

## Retained defect boundary

At provider RVAs `0x19A0` and `0x19AC`, secure-buffer allocation failure logs an error, clears the eventual status register at `0x19BC`, and can reach cleanup with a success status despite no transfer. This is a static control-flow finding only; it was not fault-injected or reproduced on hardware.

## Blockers and limits

1. No live secure-world response was collected. The current security word, selected backend, keymaster acceptance rules, rollback/RPMB semantics, and write atomicity remain unknown.
2. Historical runtime-log records have no authenticated per-record timestamp or boot linkage.
3. The provider and ABL bytes are tied to the captured storage history, but the complete release's signature chain, runtime driver-selection order, and cross-component ABI are not independently proved beyond the observed protocol revision and calls.
4. The direct-reference scan is bounded and cannot exclude dynamically obtained or indirect consumers.
5. Nothing here establishes an unlock route, verified-boot bypass, safe persistent modification, downgrade compatibility, or complete recovery path.

## Safe continuation

The next strictly offline step is to map the 44 ABL `RWDeviceState` callers to named DeviceInfo fields and lifecycle phases while keeping the `0xA88` boundary, primary/backup ordering, and error propagation explicit.
