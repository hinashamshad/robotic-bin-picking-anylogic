#!/usr/bin/env python3
"""Checks that every element path (parent/child tag chain, with Class/Type attributes) used in our
ALP also occurs in reference AnyLogic 8.9.x project files. Paths are compared from the nearest
'anchor' element (e.g. Rectangle, Control[Type], Variable[Class]) so nesting depth does not matter."""
import sys, xml.etree.ElementTree as ET, collections
def key(e):
    a = e.get("Class") or e.get("Type")
    return e.tag + (f"[{a}]" if a else "")
def paths(root, maxlen=3):
    out = set()
    def walk(e, chain):
        chain = (chain + [key(e)])[-maxlen:]
        out.add("/".join(chain))
        for c in e: walk(c, chain)
    walk(root, [])
    return out
ours = paths(ET.parse(sys.argv[1]).getroot())
ref = set()
for f in sys.argv[2:]:
    ref |= paths(ET.parse(f).getroot())
missing = sorted(p for p in ours if p not in ref)
print(f"{len(ours)} distinct 3-level element paths in model; {len(missing)} not found in {len(sys.argv)-2} reference files")
for p in missing: print("  ", p)
