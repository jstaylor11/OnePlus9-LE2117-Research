#!/usr/bin/env python3
"""Read-only ARM64 call-site mapper for the captured LE2117 LinuxLoader PE."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import pefile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from capstone.arm64 import ARM64_OP_IMM, ARM64_OP_REG


WRAPPER_RVA = 0x351E0
RESET_WRAPPER_RVA = 0x35998


def load_pe(path: Path):
    outer = path.read_bytes()
    mz = outer.find(b"MZ")
    if mz < 0:
        raise ValueError("No PE image found")
    raw = outer[mz:]
    pe = pefile.PE(data=raw)
    image = bytearray(pe.OPTIONAL_HEADER.SizeOfImage)
    headers = min(len(raw), pe.OPTIONAL_HEADER.SizeOfHeaders)
    image[:headers] = raw[:headers]
    for section in pe.sections:
        start = section.VirtualAddress
        payload = section.get_data()
        image[start : start + len(payload)] = payload
    return outer, raw, pe, bytes(image), mz


def collect_strings(image: bytes):
    strings = {}
    for match in re.finditer(rb"[\x20-\x7e]{5,}", image):
        strings[match.start()] = match.group().decode("ascii", errors="replace")
    for match in re.finditer(rb"(?:[\x20-\x7e]\x00){5,}", image):
        strings[match.start()] = match.group().decode("utf-16-le", errors="replace")
    return strings


def nearest_string(strings, address, max_delta=4):
    for start, value in strings.items():
        if start <= address <= start + max_delta:
            return start, value
    return None


def disassemble(pe, image):
    text = next(s for s in pe.sections if s.Name.rstrip(b"\0") == b".text")
    start = text.VirtualAddress
    size = text.Misc_VirtualSize
    md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
    md.detail = True
    md.skipdata = True
    return list(md.disasm(image[start : start + size], start))


def direct_target(ins):
    if ins.mnemonic not in ("bl", "b") or not ins.operands:
        return None
    op = ins.operands[0]
    return op.imm if op.type == ARM64_OP_IMM else None


def likely_function_start(instructions, index):
    floor = max(0, index - 300)
    candidates = []
    for i in range(floor, index + 1):
        ins = instructions[i]
        text = f"{ins.mnemonic} {ins.op_str}"
        if ins.mnemonic == "stp" and "x29, x30, [sp" in ins.op_str and "!" in ins.op_str:
            candidates.append((i, ins.address, "frame"))
        elif ins.mnemonic in ("pacibsp", "paciasp"):
            candidates.append((i, ins.address, "pac"))
    if candidates:
        return candidates[-1]
    for i in range(index - 1, floor - 1, -1):
        if instructions[i].mnemonic == "ret":
            return i + 1, instructions[i + 1].address, "after-ret"
    return floor, instructions[floor].address, "window"


def register_string_refs(instructions, start_index, end_index, strings):
    pages = {}
    refs = []
    for ins in instructions[start_index:end_index]:
        if ins.mnemonic == "adrp" and len(ins.operands) >= 2:
            if ins.operands[0].type == ARM64_OP_REG and ins.operands[1].type == ARM64_OP_IMM:
                pages[ins.operands[0].reg] = (ins.operands[1].imm, ins.address)
        elif ins.mnemonic == "adr" and len(ins.operands) >= 2 and ins.operands[1].type == ARM64_OP_IMM:
            hit = nearest_string(strings, ins.operands[1].imm)
            if hit:
                refs.append({"instruction_rva": ins.address, "target_rva": hit[0], "text": hit[1]})
        elif ins.mnemonic == "add" and len(ins.operands) >= 3 and ins.operands[2].type == ARM64_OP_IMM:
            source = ins.operands[1].reg if ins.operands[1].type == ARM64_OP_REG else None
            origin = pages.get(source)
            if origin and ins.address - origin[1] <= 48:
                target = origin[0] + ins.operands[2].imm
                hit = nearest_string(strings, target)
                if hit:
                    refs.append({"instruction_rva": ins.address, "target_rva": hit[0], "text": hit[1]})
    unique = []
    seen = set()
    for ref in refs:
        key = (ref["instruction_rva"], ref["target_rva"])
        if key not in seen:
            unique.append(ref)
            seen.add(key)
    return unique


def context(instructions, index, before=18, after=8):
    rows = []
    for j in range(max(0, index - before), min(len(instructions), index + after + 1)):
        ins = instructions[j]
        rows.append({
            "rva": ins.address,
            "text": f"{ins.mnemonic} {ins.op_str}",
            "is_call": j == index,
        })
    return rows


def constant_before(instructions, index, register_name, limit=12):
    """Recover simple mov/movz constants assigned shortly before a call."""
    for j in range(index - 1, max(-1, index - limit - 1), -1):
        ins = instructions[j]
        if not ins.operands or ins.operands[0].type != ARM64_OP_REG:
            continue
        if ins.reg_name(ins.operands[0].reg) != register_name:
            continue
        if ins.mnemonic in ("mov", "movz") and len(ins.operands) >= 2 and ins.operands[1].type == ARM64_OP_IMM:
            return ins.operands[1].imm
        return None
    return None


def symbolic_state(instructions, start_index, end_index, image):
    regs = {}
    stores = []
    width_by_mnemonic = {"strb": 1, "strh": 2, "str": None, "stp": None}
    for ins in instructions[start_index:end_index]:
        ops = ins.operands
        if ins.mnemonic in ("adrp", "adr") and len(ops) >= 2 and ops[0].type == ARM64_OP_REG and ops[1].type == ARM64_OP_IMM:
            regs[ins.reg_name(ops[0].reg)] = ops[1].imm
        elif ins.mnemonic in ("add", "sub") and len(ops) >= 3 and ops[0].type == ARM64_OP_REG and ops[1].type == ARM64_OP_REG and ops[2].type == ARM64_OP_IMM:
            dst = ins.reg_name(ops[0].reg)
            src = ins.reg_name(ops[1].reg)
            value = regs.get(src)
            regs.pop(dst, None)
            if value is not None:
                regs[dst] = value + (ops[2].imm if ins.mnemonic == "add" else -ops[2].imm)
        elif ins.mnemonic in ("mov", "movz") and len(ops) >= 2 and ops[0].type == ARM64_OP_REG:
            dst = ins.reg_name(ops[0].reg)
            regs.pop(dst, None)
            if ops[1].type == ARM64_OP_REG:
                src = ins.reg_name(ops[1].reg)
                if src in regs:
                    regs[dst] = regs[src]
            elif ops[1].type == ARM64_OP_IMM:
                regs[dst] = ops[1].imm
        elif ins.mnemonic.startswith("ldr") and ops and ops[0].type == ARM64_OP_REG:
            regs.pop(ins.reg_name(ops[0].reg), None)

        if ins.mnemonic in width_by_mnemonic and len(ops) >= 2 and getattr(ops[-1], "type", None) == 3:
            mem = ops[-1].mem
            base = ins.reg_name(mem.base)
            base_value = regs.get(base)
            if base_value is not None:
                width = width_by_mnemonic[ins.mnemonic]
                if width is None and ops[0].type == ARM64_OP_REG:
                    width = 4 if ins.reg_name(ops[0].reg).startswith("w") else 8
                stores.append({"instruction_rva": ins.address, "target_rva": base_value + mem.disp, "width": width, "text": f"{ins.mnemonic} {ins.op_str}"})
    return regs, stores


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    parser.add_argument("--contexts", action="store_true")
    parser.add_argument("--compact", action="store_true")
    parser.add_argument("--disasm-start", type=lambda x: int(x, 0))
    parser.add_argument("--disasm-end", type=lambda x: int(x, 0))
    args = parser.parse_args()

    outer, raw, pe, image, mz = load_pe(args.image)
    instructions = disassemble(pe, image)
    strings = collect_strings(image)
    if args.disasm_start is not None:
        end = args.disasm_end if args.disasm_end is not None else args.disasm_start + 0x100
        for ins in instructions:
            if args.disasm_start <= ins.address < end:
                print(f"{ins.address:08x}: {ins.mnemonic:<8} {ins.op_str}")
        return
    calls = []
    for index, ins in enumerate(instructions):
        if ins.mnemonic != "bl" or direct_target(ins) != WRAPPER_RVA:
            continue
        start_index, start_rva, method = likely_function_start(instructions, index)
        refs = register_string_refs(instructions, start_index, min(len(instructions), index + 80), strings)
        regs, stores = symbolic_state(instructions, start_index, index, image)
        device_stores = []
        for store in stores:
            if 0x997E0 <= store["target_rva"] < 0x997E0 + 0xA88:
                store = dict(store)
                store["deviceinfo_offset"] = store["target_rva"] - 0x997E0
                device_stores.append(store)
        row = {
            "call_rva": ins.address,
            "function_start_rva": start_rva,
            "function_start_method": method,
            "operation_w0": constant_before(instructions, index, "w0", 24),
            "buffer_x1_rva": regs.get("x1"),
            "length_w2": constant_before(instructions, index, "w2", 24),
            "deviceinfo_stores_before_call": device_stores,
            "nearby_strings": refs,
        }
        if args.contexts:
            row["context"] = context(instructions, index)
        calls.append(row)

    reset_calls = [ins.address for ins in instructions if ins.mnemonic == "bl" and direct_target(ins) == RESET_WRAPPER_RVA]
    result = {
        "input_sha256": hashlib.sha256(outer).hexdigest(),
        "outer_bytes": len(outer),
        "pe_offset": mz,
        "pe_bytes": len(raw),
        "pe_size_of_image": pe.OPTIONAL_HEADER.SizeOfImage,
        "rw_wrapper_rva": WRAPPER_RVA,
        "rw_calls": calls,
        "rw_call_count": len(calls),
        "reset_wrapper_rva": RESET_WRAPPER_RVA,
        "reset_calls": reset_calls,
    }
    if args.compact:
        compact = []
        for call in calls:
            compact.append({
                "call_rva": call["call_rva"],
                "function_start_rva": call["function_start_rva"],
                "operation": call["operation_w0"],
                "buffer_rva": call["buffer_x1_rva"],
                "length": call["length_w2"],
                "modified_offsets": sorted({x["deviceinfo_offset"] for x in call["deviceinfo_stores_before_call"]}),
                "strings": [x["text"] for x in call["nearby_strings"] if any(k in x["text"].lower() for k in ("device info", "unlock", "rollback", "userkey", "user key", "aging", "verity", "devkmsg", "logcat", "display", "uart", "warm_reset", "oproot", "training", "kmemleak", "rebootcount", "project", "prj_", "magic"))],
            })
        print(json.dumps({"input_sha256": result["input_sha256"], "rw_call_count": len(compact), "calls": compact, "reset_calls": reset_calls}, indent=2))
        return
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
