"""Small ASCII OpenFOAM readers and writers for the canopy CHT scripts (no OpenFOAM Python bindings needed)."""
import re

import numpy as np

HDR = "FoamFile {{ version 2.0; format ascii; class {cls}; location \"{loc}\"; object {obj}; }}\n"


def read_boundary(path):
    s = open(path, "rb").read().decode("latin-1")
    body = s[s.rfind("\n(") + 2: s.rfind(")")]
    out = []
    for m in re.finditer(r"\n\s*([A-Za-z0-9_.]+)\s*\n\s*\{(.*?)\n\s*\}", body, re.S):
        txt = m.group(2)

        def g(k):
            r = re.search(r"\b" + k + r"\s+([^;]+);", txt)
            return r.group(1).strip() if r else ""
        out.append({"name": m.group(1), "type": g("type"), "nFaces": int(g("nFaces") or 0),
                    "startFace": int(g("startFace") or 0), "neighbourRegion": g("neighbourRegion"),
                    "samplePatch": g("samplePatch"), "inGroups": g("inGroups")})
    return out


def _parse_list(txt, i, vector):
    """Parse 'N ( ... )' starting at txt[i]; return array and the index after ')'."""
    m = re.compile(r"\s*(\d+)\s*\(").match(txt, i)
    n = int(m.group(1))
    j = m.end()
    if vector:
        end = txt.index("\n)", j) if n else txt.index(")", j)
        arr = np.array(re.findall(r"\(([^()]*)\)", txt[j:end]), dtype=object)
        arr = np.array([[float(x) for x in a.split()] for a in arr]) if n else np.zeros((0, 3))
        return arr.reshape(n, 3), end + 2
    end = txt.index(")", j)
    arr = np.array(txt[j:end].split(), dtype=float)
    return arr, end + 1


def read_field(path):
    """Internal field and boundary values (arrays, or a uniform value) of an ASCII volField."""
    s = open(path, "rb").read().decode("latin-1")
    vector = bool(re.search(r"class\s+\w*VectorField", s[:3000]))
    out = {"internal": None, "boundary": {}}
    m = re.search(r"internalField\s+(uniform|nonuniform)\s+", s)
    if m.group(1) == "uniform":
        out["internal"] = s[m.end(): s.index(";", m.end())]
    else:
        k = s.index("List<", m.end())
        k = s.index(">", k) + 1
        out["internal"], _ = _parse_list(s, k, vector)
    bf = s[s.index("boundaryField"):]
    for pm in re.finditer(r"\n    ([A-Za-z0-9_.]+)\s*\n    \{", bf):
        blk_end = bf.index("\n    }", pm.end())
        blk = bf[pm.end():blk_end]
        vm = re.search(r"\bvalue\s+(uniform|nonuniform)\s+", blk)
        if not vm:
            continue
        if vm.group(1) == "uniform":
            out["boundary"][pm.group(1)] = blk[vm.end(): blk.index(";", vm.end())]
        else:
            k = blk.index(">", vm.end()) + 1
            out["boundary"][pm.group(1)], _ = _parse_list(blk, k, vector)
    return out


def fmt_list(a):
    a = np.asarray(a)
    if a.ndim == 1:
        return "nonuniform List<scalar> %d\n(\n%s\n)" % (len(a), "\n".join("%.6g" % x for x in a))
    return "nonuniform List<vector> %d\n(\n%s\n)" % (len(a), "\n".join("(%.6g %.6g %.6g)" % tuple(x) for x in a))


def write_field(path, obj, cls, dim, internal, boundary, loc="0"):
    """boundary: {patch or regex: dict-body string}; internal: string like 'uniform 300' or an array."""
    it = internal if isinstance(internal, str) else fmt_list(internal)
    txt = HDR.format(cls=cls, loc=loc, obj=obj) + "dimensions %s;\ninternalField %s;\nboundaryField\n{\n" % (dim, it)
    for k, v in boundary.items():
        key = ('"%s"' % k) if any(c in k for c in ".*|()") else k
        txt += "    %s\n    {\n%s\n    }\n" % (key, "\n".join("        " + ln for ln in v.strip().splitlines()))
    txt += "}\n"
    open(path, "w").write(txt)
