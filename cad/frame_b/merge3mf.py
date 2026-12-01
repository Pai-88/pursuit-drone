# Merge a companion object into its host object inside a Bambu 3MF (the CLI keeps them as separate objects, and the
# slicer refuses two touching objects), so a two-material part prints as ONE object with two parts. Used by plates.py.
import re


def merge_parts(data, host_tag, comp_tag, comp_extruder):
    """data: {name: bytes} of the 3MF. host_tag / comp_tag: substrings of the object names. Returns data (modified)."""
    ms = data["Metadata/model_settings.config"].decode()
    objs = {m.group(1): m.group(0) for m in re.finditer(r'  <object id="(\d+)">.*?\n  </object>\n', ms, re.S)}
    hid = next(i for i, b in objs.items() if re.search(rf'key="name" value="[^"]*{host_tag}[^"]*"', b))
    cid = next(i for i, b in objs.items() if re.search(rf'key="name" value="[^"]*{comp_tag}[^"]*"', b))
    part = re.search(r'    <part .*?</part>\n', objs[cid], re.S).group(0)
    part = part.replace('subtype="normal_part"', 'subtype="normal_part"', 1)
    part = re.sub(r'(    <part [^>]*>\n)', rf'\1      <metadata key="extruder" value="{comp_extruder}"/>\n', part, count=1)
    newhost = objs[hid].replace("  </object>\n", part + "  </object>\n")
    ms = ms.replace(objs[hid], newhost).replace(objs[cid], "")
    ms = re.sub(rf'    <model_instance>\s*<metadata key="object_id" value="{cid}"/>.*?</model_instance>\n', "", ms, flags=re.S)
    data["Metadata/model_settings.config"] = ms.encode()
    md = data["3D/3dmodel.model"].decode()
    comp = re.search(rf'  <object id="{cid}" .*?<components>\n(.*?)   </components>\n  </object>\n', md, re.S)
    md = md.replace(comp.group(0), "")
    md = re.sub(rf'(  <object id="{hid}" .*?<components>\n.*?)(   </components>)', lambda m: m.group(1) + comp.group(1) + m.group(2), md, count=1, flags=re.S)
    md = re.sub(rf'  <item objectid="{cid}" [^>]*/>\n', "", md)
    data["3D/3dmodel.model"] = md.encode()
    return data


def name_objects_by_part(data):
    """Assemble-list imports name objects 'assemble_N'; give each object its first part's name (plates.py keys on it)."""
    ms = data["Metadata/model_settings.config"].decode()

    def fix(m):
        blk = m.group(0)
        part = re.search(r'<part [^>]*>\s*(?:<metadata key="extruder"[^>]*/>\s*)?<metadata key="name" value="([^"]+)"/>', blk)
        return re.sub(r'(<object id="\d+">\s*<metadata key="name" value=")assemble_\d+(")', rf'\g<1>{part.group(1)}\g<2>', blk, count=1) if part else blk
    ms = re.sub(r'  <object id="\d+">.*?\n  </object>\n', fix, ms, flags=re.S)
    data["Metadata/model_settings.config"] = ms.encode()
    return data
