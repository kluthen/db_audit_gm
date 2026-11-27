"""Transformer script of the copy's export node (v1.1 chunk 9b): builds the
night's export in memory, `options["mib"]` MiB touched page by page, and
writes nothing. On a std.s server (256 MiB, and as much swap where the
host has swap: Docker's default) the run is killed out of memory before
it ends; on std.m or mem.s (512 MiB, with its swap) it completes."""

PAGE = 4096


def run(conns, options, log):
    """Holds `mib` MiB at once; returns the rows written, none."""
    mib = int(options.get("mib", 640))
    buf = bytearray(mib * 1024 * 1024)
    for i in range(0, len(buf), PAGE):
        buf[i] = 1
    log(f"export built, {mib} MiB")
    return 0
