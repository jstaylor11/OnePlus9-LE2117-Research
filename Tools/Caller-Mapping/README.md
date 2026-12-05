# Caller-mapping prototype

Preserves the December 4 source snapshot. Requires Python 3, Capstone 5.0.7, and pefile 2024.8.26 (recorded versions).

```powershell
py -m pip install capstone==5.0.7 pefile==2024.8.26
py Tools/Caller-Mapping/map_rwdevstate_calls.py "C:\Evidence\abl_b.decompressed-fv.bin" --compact
```

Supply the retained input identified in [the checkpoint report](../../Docs/ABL-Caller-Mapping-Checkpoint.md). The binary is excluded from Git. The script reads a local file and prints JSON; it does not execute firmware or access a device.

Options include --compact, --contexts, --disasm-start and --disasm-end. Output records the input SHA-256 without the local path. Full output can contain strings extracted from firmware. The prototype has unresolved zero-register constants, heuristic function boundaries, incomplete register tracking, and primary-buffer-only store candidates. See the report for interpretation limits.
