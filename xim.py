"""Inspect a XIM MATRIX export or generate a new copy from it."""

import argparse
import base64
import json
import re
import struct
import zlib
from pathlib import Path

import xim_fields as fields
import xim_settings
from xim_bindings import (action_word as step, body, check_movement, describe_action,
                          key, patch_row, presets_for, special)


START = fields.PREFIX["XMC"] + fields.BINDING_START
END = fields.PREFIX["XMC"] + fields.BINDING_END


def unpack(text):
    match = re.fullmatch(
        r"(>>> XIM MATRIX \[[^\r\n]+\] START COPY >>>)\s+"
        r"(XMC|XMMB):([A-Za-z0-9+/=]+):\2\s+<<< XIM MATRIX END COPY <<<",
        text.strip(),
    )
    if not match:
        raise ValueError("Expected one complete XMC or XMMB copy block")
    title, tag, encoded = match.groups()
    blob = base64.b64decode(encoded, validate=True)
    size = int.from_bytes(blob[:4], "big")
    if (tag == "XMC" and size != fields.PREFIX[tag] + fields.CONFIG_SIZE) or (tag == "XMMB" and not 25 <= size <= 272):
        raise ValueError(f"Unsupported {tag} size: {size}")
    stream = zlib.decompressobj()
    raw = stream.decompress(blob[4:], size + 1)
    if not stream.eof or stream.unused_data or len(raw) != size:
        raise ValueError("Invalid compressed data or size")
    name = tag.encode("utf-16-be")
    prefix = len(name).to_bytes(4, "big") + name
    version = int.from_bytes(raw[len(prefix):len(prefix) + 4], "big")
    if not raw.startswith(prefix) or version not in fields.EXPORT_VERSIONS:
        raise ValueError(f"Unsupported {tag} header or version: {version}")
    if tag == "XMMB" and raw[16] != size - 17:
        raise ValueError("Invalid XMMB length")
    return title, tag, raw


def split_records(tag, raw):
    block = raw[START:END] if tag == "XMC" else raw[17:]
    records = []
    while block and block[0]:
        if len(block) < 8:
            raise ValueError("Truncated binding header")
        count = block[3] >> 2
        length = max(8, 6 + 2 * count)
        if count > 50 or length > len(block):
            raise ValueError("Invalid binding action count or length")
        records.append(block[:length])
        block = block[length:]
    if tag == "XMMB" and (block or len(records) != 1):
        raise ValueError("Unexpected trailing data or record count")
    return records, block


def parse(text):
    title, tag, raw = unpack(text)
    records, tail = split_records(tag, raw)
    return title, tag, raw, records, tail


def validate_simple(record):
    if record[1] not in (0xC0, 0xC2, 0xC7):
        raise ValueError("Unsupported binding header or condition; use Manager for device import")
    flags = record[3] & 3, record[4:6]
    expected = (0, b"\0\0") if record[1] == 0xC7 else (2, b"\1\0")
    if not record[3] >> 2 or flags != expected:
        raise ValueError("Unsupported binding length or flags")


def decode(text):
    """Legacy strict API, also used to gate direct BLE adds. File edits use parse()."""
    title, tag, raw, records, tail = parse(text)
    if any(tail):
        raise ValueError("Unexpected trailing binding data")
    for record in records:
        validate_simple(record)
    return title, tag, raw, records


def read(path):
    return decode(Path(path).expanduser().read_text(encoding="utf-8-sig"))


def read_repository(path):
    db = Path(path).expanduser().read_bytes()
    if len(db) < 16 or db[:4] != b"XIMR":
        raise ValueError("REPO is not a XIMR game repository")
    base = 16 + struct.unpack_from("<I", db, 12)[0] * 8
    if base > len(db):
        raise ValueError("Truncated XIMR index")
    index = {key: base + pos for key, pos in struct.iter_unpack("<II", db[16:base])}
    return db, index


def inspect_fields(text, repo=None):
    title, tag, raw, records, tail = parse(text)
    if repo is not None and tag != "XMC":
        raise ValueError("Repository lookup requires a full XMC")
    return fields.inspect_export(title, tag, raw, records, tail, read_repository(repo) if repo is not None else None)


def encode(title, tag, raw, records):
    block = b"".join(records)
    if tag == "XMC":
        if len(block) > END - START:
            raise ValueError("Bindings exceed the available space")
        _, tail = split_records(tag, raw)
        if any(tail) and len(block) + len(tail) != END - START:
            raise ValueError("Cannot resize bindings with an unclassified nonzero tail")
        raw = raw[:START] + (block + tail if any(tail) else block.ljust(END - START, b"\0")) + raw[END:]
    else:
        if len(records) != 1 or len(block) > 255:
            raise ValueError("XMMB requires one record of at most 255 bytes")
        raw = raw[:16] + bytes([len(block)]) + block
    payload = base64.b64encode(len(raw).to_bytes(4, "big") + zlib.compress(raw)).decode()
    text = f"{title}\n{tag}:{payload}:{tag}\n<<< XIM MATRIX END COPY <<<\n"
    if parse(text)[:4] != (title, tag, raw, records):
        raise ValueError("Generated export did not round-trip")
    return text


def describe(word, platform=None):
    return describe_action(fields.action(int.from_bytes(word, "little"), platform))


def binding(spec, platform=None, presets=None):
    if spec.startswith("@"):
        _, tag, _, records, _ = parse(Path(spec[1:]).expanduser().read_text(encoding="utf-8-sig"))
        if tag != "XMMB" or records[0][1] & 7 == 7 or special(records[0][0]):
            raise ValueError("Use one digital XMMB binding without an input-specific threshold")
        return records[0][1:]
    spec = spec.upper()
    if presets and spec in presets:
        patch = presets[spec]
    else:
        sequence = "," in spec or spec.startswith(("PRESS:", "RELEASE:", "TAP:", "WAIT:"))
        actions = spec.split("," if sequence else "+")
        if not sequence and len(set(actions)) != len(actions):
            raise ValueError("Duplicate held actions")
        patch = {"condition": "Press" if sequence else "Held", "actions": actions}
    return body(patch, platform)


def edits(pairs, convert):
    result = {}
    for pair in pairs:
        name, _, value = pair.partition("=")
        input_id = key(name)
        if not value or input_id in result:
            raise ValueError(f"Invalid or repeated assignment: {pair}")
        result[input_id] = convert(value)
    return result


def change(tag, records, moves, binds):
    ids = [r[0] for r in records]
    if any(ids.count(k) != 1 for k in moves):
        raise ValueError("Each moved input must exist exactly once")
    if any(ids.count(k) > 1 for k in binds):
        raise ValueError("Multiple bindings for that input; select one with --row")
    if any(special(k) for k in (*moves, *moves.values(), *binds)):
        raise ValueError("Use --row for analog or threshold inputs")
    for r in records:
        if not binds or (tag != "XMMB" and (r[0] not in binds or r[0] in moves)):
            continue
        if r[1] not in (0xc0, 0xc2) or r[2] & 15 != 15 or r[3] & 3 != 2 or r[4:6] != b"\1\0":
            raise ValueError("Use --row to edit a binding with custom flags or thresholds")
    targets = [moves.get(k, k) for k in ids]
    if any(targets.count(k) > 1 for k in moves.values()) or set(moves.values()) & binds.keys():
        raise ValueError("Conflicting inputs. For a swap, move both keys together.")
    if tag == "XMMB" and binds:
        if records[0][1] & 7 == 7 or special(ids[0]):
            raise ValueError("Cannot replace an analog or threshold mapping")
        if moves or len(binds) != 1:
            raise ValueError("Use one move or one replacement for XMMB")
        return [bytes([k]) + body for k, body in binds.items()]
    result = []
    for k, old in zip(targets, records):
        if old[1] & 7 == 7 and (old[0] in moves or k in binds):
            raise ValueError("Cannot replace an analog mapping")
        result.append(bytes([k]) + binds.get(k, old[1:]))
    result.extend(bytes([k]) + body for k, body in binds.items() if k not in targets)
    check_movement(records, result)
    return result


def edit_rows(tag, records, patches, platform):
    result = records.copy()
    seen = set()
    for pair in patches:
        index, sep, body = pair.partition("=")
        if not sep:
            raise ValueError("Use --row NUMBER=JSON or --row new=JSON")
        patch = json.loads(body)
        if index == "new" and tag == "XMC":
            result.append(patch_row(None, patch, platform))
        else:
            i = int(index) - 1
            if not 0 <= i < len(records) or i in seen:
                raise ValueError(f"Unknown or repeated row: {index}")
            seen.add(i)
            result[i] = patch_row(records[i], patch, platform)
    check_movement(records, result)
    return result


def summary(report, records, presets, profile):
    print(report["title"], report["tag"], len(records), "binding" if len(records) == 1 else "bindings")
    config = report.get("config")
    platform = None
    if config:
        platform = config["platform"]["value"]
        game = config["gameUID"]
        print("Game:", game.get("label", game["value"]), "| Platform:", config["platform"]["label"],
              "| Aim:", ", ".join(report["aimSources"]) or "none",
              "| Inputs:", ", ".join(report["inputFamilies"]) or "none",
              "| Movement:", ", ".join(report["movementLayouts"]) or "not specified")
        if profile:
            print("Optional game notes:", f"games/{profile}.md")
    names = {binding(name, platform, presets): name for name in presets}
    for i, (r, row) in enumerate(zip(records, report["mappingBindingList"], strict=True), 1):
        labels = [describe_action(a) for a in row["actions"]]
        flags = [row["conditionName"], row["activationName"]]
        for field in ("groupSlot", "categorySlot", "modifierTable"):
            if row[field] is not None:
                flags.append(f"{field}={row[field]}")
        if r[1:] in names:
            flags.append(names[r[1:]])
        print(i, row.get("movementKeys", row["inputName"]), "/".join(flags), ", ".join(labels), r.hex(" "))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("--fields", action="store_true", help="Inspect all stored fields as JSON (read-only)")
    parser.add_argument("--repo", type=Path, help="Local XIMR for game names and calibration")
    parser.add_argument("--move", action="append", default=[], metavar="OLD=NEW")
    parser.add_argument("--bind", action="append", default=[], metavar="KEY=ACTION")
    parser.add_argument("--row", action="append", default=[], metavar="NUMBER=JSON",
                        help="Patch a one-based binding row or append with new=JSON")
    parser.add_argument("--set", action="append", default=[], metavar="FIELD=VALUE", dest="settings",
                        help="Set a supported config, Hip or ADS field in displayed units")
    parser.add_argument("-o", "--output", type=Path)
    args = parser.parse_args()
    editing = bool(args.move or args.bind or args.row or args.settings)
    if args.fields and (editing or args.output):
        parser.error("--fields is read-only; omit edits and -o")
    if args.row and (args.move or args.bind):
        parser.error("Use --row separately from --move and --bind")
    if editing != bool(args.output):
        parser.error("Use -o NEW_FILE with edits; omit -o for inspection")
    try:
        text = Path(args.source).expanduser().read_text(encoding="utf-8-sig")
        title, tag, raw, records, tail = parse(text)
        if args.repo and tag != "XMC":
            raise ValueError("Repository lookup requires a full XMC")
        repo = read_repository(args.repo) if args.repo else None
        report = fields.inspect_export(title, tag, raw, records, tail, repo)
        if args.fields:
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return
        if args.settings:
            title, raw = xim_settings.update(title, raw, report, args.settings)
            report = fields.inspect_export(title, tag, raw, records, tail, repo)
        config = report.get("config")
        platform = config["platform"]["value"] if config else None
        presets, profile = presets_for(config)
        if args.output:
            if args.row:
                records = edit_rows(tag, records, args.row, platform)
            elif args.move or args.bind:
                binds = edits(args.bind, lambda spec: binding(spec, platform, presets))
                records = change(tag, records, edits(args.move, key), binds)
            text = encode(title, tag, raw, records)
            report = fields.inspect_export(*parse(text), repo)
            with args.output.expanduser().open("x", encoding="utf-8") as out:
                out.write(text)
        summary(report, records, presets, profile)
    except (ValueError, OSError, zlib.error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
