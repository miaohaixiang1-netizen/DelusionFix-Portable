#!/usr/bin/env python3
"""
patch_larp.py -- in-place binary patch for larp.exe to unlock GTA VI
Ultimate Edition DLC (Xbox Series files, darner/VIctory-derivative loader).

Root cause: larp's XStore HLE hardcodes "the user owns no add-ons":
  - license_for(false, ...) returns an INVALID license handle for durables
  - is_license_valid() is true only for the VALID static handle
So every DLC entitlement check fails and all Ultimate content is hidden.

This patch changes two things in larp.exe:
  1) is_license_valid:  sete al (0F 94 C0) -> mov al,1 ; nop (B0 01 90)
     so any handle counts as valid.
  2) license_for(false) LEA of the INVALID static -> LEA of the VALID static,
     so durable-license queries actually return a VALID handle.

Both sites are found by byte signatures (not fixed offsets), so the patch
works across larp builds as long as the two code sequences are unchanged.

IMPORTANT: patch is in-place and does NOT touch the shader cache, so no
shader recompilation is needed. Verified: cache file count unchanged across
a patched launch.

Usage:
    python patch_larp.py <path-to-larp.exe>          # apply
    python patch_larp.py <path-to-larp.exe> --revert # restore from backup

A backup <larp.exe>.dlc-backup is created on first apply.
"""
import hashlib
import os
import shutil
import struct
import sys

# Signature 1: is_license_valid
#   48 8D 05 ?? ?? ?? ??     lea rax,[rip+VALID]
#   48 39 C2                 cmp rdx,rax
#   0F 94 C0                 sete al
#   C3                       ret
SIG1 = bytes.fromhex("488d05000000004839c20f94c0c3")
MASK1 = "xxx????xxxxxxx"
SETE_OFF = 10  # offset of '0F 94 C0' within the match
PATCH1 = bytes.fromhex("b00190")

# Signature 2: license_for(false) constructing the INVALID handle.
#   48 85 C0                 test rax,rax
#   74 39                    je <fail>
#   48 8B 4D 30              mov rcx,[rbp+0x30]
#   48 8D 15 ?? ?? ?? ??     lea rdx,[rip+INVALID]   <-- patch this disp32
#   48 89 10                 mov [rax],rdx
SIG2 = bytes.fromhex("4885c07439488b4d30488d1500000000488910")
MASK2 = "xxxxxxxxxxxx????xxx"
DISP2_OFF = 12  # offset of the disp32 within the match


def find_all(data, sig, mask):
    hits = []
    n = len(mask)
    start = 0
    first = sig[0]
    while True:
        i = data.find(first, start)
        if i < 0:
            break
        if i + n <= len(data) and all(
            m == "?" or data[i + j] == sig[j] for j, m in enumerate(mask)
        ):
            hits.append(i)
        start = i + 1
    return hits


def u32(b, off):
    return struct.unpack_from("<I", b, off)[0]


def main():
    if len(sys.argv) < 2:
        print("usage: python patch_larp.py <larp.exe> [--revert]")
        sys.exit(1)
    path = sys.argv[1]
    revert = "--revert" in sys.argv[2:]
    if not os.path.isfile(path):
        print(f"ERROR: file not found: {path}")
        sys.exit(1)

    backup = path + ".dlc-backup"

    if revert:
        if not os.path.isfile(backup):
            print(f"ERROR: backup not found: {backup}")
            sys.exit(1)
        shutil.copy2(backup, path)
        print(f"REVERTED: {path} restored from {backup}")
        return

    data = bytearray(open(path, "rb").read())
    orig = bytes(data)

    # --- locate signature 1 (mask covers both pristine sete and patched mov) ---
    # The two variant bytes at SETE_OFF are wildcards so an already-patched
    # binary is still found (idempotent re-runs).
    SIG1_ANY = bytes.fromhex("488d05000000004839c2000000c3")
    MASK1_ANY = "xxx????xxx???x"
    h1 = find_all(orig, SIG1_ANY, MASK1_ANY)
    if len(h1) != 1:
        print(f"ERROR: is_license_valid signature matches={len(h1)} (expected 1). "
              f"Unsupported larp build.")
        sys.exit(1)
    p1 = h1[0]
    sete = p1 + SETE_OFF
    if bytes(data[sete:sete + 3]) == PATCH1:
        print("[=] is_license_valid already patched")
    elif bytes(data[sete:sete + 3]) == bytes.fromhex("0f94c0"):
        data[sete:sete + 3] = PATCH1
        print(f"[+] is_license_valid patched at file offset 0x{sete:x}")
    else:
        print(f"ERROR: unexpected bytes at is_license_valid: {bytes(data[sete:sete+3]).hex()}")
        sys.exit(1)

    # VALID static address from signature 1's RIP-relative LEA.
    # File-offset arithmetic works because .text has a constant RVA-file delta
    # (vaddr 0x1000, raw 0x400): VA = imagebase + 0x1000 + (fo - 0x400).
    disp1 = struct.unpack_from("<i", orig, p1 + 3)[0]
    valid_va = 0x140000000 + 0x1000 + (p1 - 0x400) + 7 + disp1

    # --- locate signature 2 ---
    h2 = find_all(orig, SIG2, MASK2)
    if len(h2) != 1:
        print(f"ERROR: license_for(false) signature matches={len(h2)} (expected 1). "
              f"Unsupported larp build.")
        sys.exit(1)
    p2 = h2[0]
    disp_off = p2 + DISP2_OFF
    disp2 = struct.unpack_from("<i", orig, disp_off)[0]
    next_va = 0x140000000 + 0x1000 + (disp_off - 0x400) + 4
    cur_target = next_va + disp2
    new_disp = valid_va - next_va
    if not (-0x80000000 <= new_disp <= 0x7fffffff):
        print("ERROR: VALID static out of RIP-relative range")
        sys.exit(1)
    if cur_target == valid_va:
        print("[=] license_for(false) already patched")
    elif cur_target == valid_va - 1:  # INVALID static sits just before VALID
        data[disp_off:disp_off + 4] = struct.pack("<i", new_disp)
        print(f"[+] license_for(false) patched at file offset 0x{disp_off:x} "
              f"(target 0x{cur_target:x} -> 0x{valid_va:x})")
    else:
        print(f"ERROR: unexpected INVALID target 0x{cur_target:x} "
              f"(VALID=0x{valid_va:x})")
        sys.exit(1)

    if bytes(data) == orig:
        print("Nothing to do: already fully patched.")
        return

    if os.path.isfile(backup):
        with open(backup, "rb") as f:
            previous_backup = f.read()
        if previous_backup != orig:
            # Preserve a backup from a different build before making this
            # build's pre-patch copy the default restoration target.
            digest = hashlib.sha256(previous_backup).hexdigest()
            archive = backup + "." + digest
            if os.path.exists(archive):
                with open(archive, "rb") as f:
                    if f.read() != previous_backup:
                        raise RuntimeError("Existing archived backup does not match")
            else:
                shutil.copy2(backup, archive)
            print(f"[+] previous backup preserved: {archive}")
            shutil.copy2(path, backup)
            print(f"[+] current build backup saved: {backup}")
    else:
        shutil.copy2(path, backup)
        print(f"[+] backup saved: {backup}")
    open(path, "wb").write(data)
    changed = sum(a != b for a, b in zip(orig, data))
    print(f"OK: patched {changed} bytes in {path}")
    print(f"    sha256={hashlib.sha256(data).hexdigest()}")
    print("    Shader cache untouched -> no shader recompilation on next launch.")


if __name__ == "__main__":
    main()
