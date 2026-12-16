"""Inspect the requested Mach-O slice of every macOS binary at build time."""

import posixpath
import struct

MACHINES = {"arm64": 0x0100000C, "x64": 0x01000007}


def commands(raw, cpu):
    """Support little-endian Mach-O 64 and both kinds of universal binaries."""
    data = memoryview(raw)
    if data[:4] in (b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf"):
        fmt = ">IIQQII" if data[3] == 0xBF else ">IIIII"
        for i in range(struct.unpack_from(">I", data, 4)[0]):
            arch, _, start, size, *_ = struct.unpack_from(fmt, data, 8 + i * struct.calcsize(fmt))
            if arch == cpu:
                data = data[start : start + size]
                break
    if data[:4] != b"\xcf\xfa\xed\xfe" or struct.unpack_from("<I", data, 4)[0] != cpu:
        raise ValueError("Missing target architecture")
    offset = 32
    for _ in range(struct.unpack_from("<I", data, 16)[0]):
        cmd, size = struct.unpack_from("<II", data, offset)
        if size < 8 or offset + size > len(data):
            raise ValueError("Invalid Mach-O load command")
        yield cmd & 0x7FFFFFFF, data[offset : offset + size]
        offset += size


def metadata(data, cpu):
    links, rpaths, deployment = [], [], None
    for cmd, payload in commands(data, cpu):
        if cmd in (0xC, 0x1F, 0x23, 0x1C):  # Required loads, re-exports and LC_RPATH
            index = struct.unpack_from("<I", payload, 8)[0]
            name = bytes(payload[index:]).split(b"\0", 1)[0].decode()
            if cmd == 0x1C:
                rpaths.append(name)
            elif not name.startswith(("/System/Library/", "/usr/lib/")):
                links.append(name)
        elif cmd in (0x24, 0x32):  # LC_VERSION_MIN_MACOSX / LC_BUILD_VERSION
            v = struct.unpack_from("<I", payload, 12 if cmd == 0x32 else 8)[0]
            deployment = (v >> 16, (v >> 8) & 255, v & 255)
    return deployment, rpaths, links


def check(files, arch):
    """Reject incompatible OS floors and absent candidates for local dependencies.

    This is an archive check. dyld, signing and actual inference still need a Mac.
    """
    exe = "runtime/bin/python3.13"
    records = {}
    for path, data in files.items():
        if path != exe and not path.endswith((".dylib", ".so")):
            continue
        try:
            records[path] = metadata(data, MACHINES[arch])
        except (struct.error, ValueError) as exc:
            raise ValueError(f"Invalid binary {path}: {exc}") from exc

    def resolve(path, name):
        return posixpath.normpath(
            name.replace("@loader_path", posixpath.dirname(path)).replace(
                "@executable_path", "runtime/bin"
            )
        )

    for path, (version, rpaths, links) in records.items():
        limit = (13, 4, 0) if "/onnxruntime/" in path else (13, 0, 0)
        if not version or version > limit:
            raise ValueError(f"macOS deployment target {version} in {path} exceeds {limit}")
        candidates = [resolve(path, r) for r in rpaths] + [resolve(exe, r) for r in records[exe][1]]
        for link in links:
            if link.startswith("@rpath/"):
                possible = [resolve(path, link.replace("@rpath", r)) for r in candidates]
            else:
                possible = [resolve(path, link)]
            if not any(f in files for f in possible):
                raise ValueError(f"Missing macOS dependency {link} for {path}")
    print(f"Checked {len(records)} macOS {arch} binaries and their required libraries.", flush=True)
