#!/usr/bin/env python3
"""Validate the K1C-NG slicer profiles (Cura, OrcaSlicer, PrusaSlicer).

Standard library only.  Run from anywhere:

    python3 profiles/tools/validate_profiles.py
    python3 profiles/tools/validate_profiles.py --root /usr/share/k1c-ng/slicer-profiles
    python3 profiles/tools/validate_profiles.py --cura-resources "/path/to/cura/resources"

Checks
  * every expected file exists and parses (JSON, Cura container INI / zip,
    OrcaSlicer user-preset JSON / zip, PrusaSlicer config bundle INI);
  * K1C geometry and hardware limits (220 x 220 x 250 mm, 0.4 mm nozzle,
    600 mm/s, 20000 mm/s^2, 10 mm/s Z, nozzle <= 300 C, bed <= 100 C, no
    chamber heater, no M600/G29/M420/M141 in start/end G-code, only the
    stock START_PRINT / END_PRINT macros);
  * G-code placeholders expand to numbers with the real placeholders of each
    slicer, and the proven macro calls are present;
  * the field-tested Cura PLA 0.20 mm baseline is preserved in Cura and mapped
    to the OrcaSlicer and PrusaSlicer PLA profiles;
  * flow sanity: width x layer height x speed x flow stays inside the
    per-material volumetric limits of the K1C hotend;
  * no private data (user paths, private IPv4 addresses, MAC addresses) in the
    shipped profile files.

Exit code 0 = all checks passed, 1 = at least one failure.
"""
import argparse
import configparser
import io
import json
import os
import re
import sys
import zipfile

CURA_DEFINITION = "creality_k1c_k1cng"
ORCA_MACHINE = "K1C-NG 0.4 nozzle"
PS_PRINTER = "K1C-NG 0.4 nozzle"

# Expected material model (shared by the three slicers).
# temps C, bed (other, first), max volumetric flow mm3/s, retraction mm / mm/s.
MATERIALS = {
    "PLA": dict(nozzle=225, nozzle_first=225, bed=45, bed_first=55, flow=0.97,
                flow_first=1.05, max_flow=14.0, fan_min=100, fan_max=100,
                retract=0.8, retract_speed=40, pa=0.04, exhaust=(0, 0, 0)),
    "PETG": dict(nozzle=235, nozzle_first=240, bed=75, bed_first=75, flow=0.95,
                 flow_first=1.00, max_flow=10.0, fan_min=30, fan_max=60,
                 retract=0.8, retract_speed=40, pa=0.04, exhaust=(0, 0, 0)),
    "ABS": dict(nozzle=250, nozzle_first=250, bed=95, bed_first=100, flow=0.95,
                flow_first=1.00, max_flow=11.0, fan_min=10, fan_max=30,
                retract=0.8, retract_speed=40, pa=0.04, exhaust=(1, 30, 60)),
    "ASA": dict(nozzle=250, nozzle_first=255, bed=95, bed_first=100, flow=0.95,
                flow_first=1.00, max_flow=10.0, fan_min=10, fan_max=30,
                retract=0.8, retract_speed=40, pa=0.04, exhaust=(1, 30, 60)),
    "TPU": dict(nozzle=225, nozzle_first=225, bed=45, bed_first=45, flow=1.00,
                flow_first=1.00, max_flow=4.5, fan_min=40, fan_max=60,
                retract=0.5, retract_speed=25, pa=0.02, exhaust=(0, 0, 0)),
}

CURA_PROFILES = {
    "K1C-NG PLA 0.20 Standard": ("PLA", 0.2, 0.2),
    "K1C-NG PLA 0.20 Standard (Tree Support)": ("PLA", 0.2, 0.2),
    "K1C-NG PLA 0.16 Fine": ("PLA", 0.16, 0.2),
    "K1C-NG PLA 0.28 Draft": ("PLA", 0.28, 0.24),
    "K1C-NG PETG 0.20 Standard": ("PETG", 0.2, 0.2),
    "K1C-NG ABS 0.20 Standard": ("ABS", 0.2, 0.2),
    "K1C-NG ASA 0.20 Standard": ("ASA", 0.2, 0.2),
    "K1C-NG TPU 0.20 Standard": ("TPU", 0.2, 0.2),
}

ORCA_FILAMENT_PARENTS = {"PLA": "Generic PLA @System", "PETG": "Generic PETG @System",
                         "ABS": "Generic ABS @System", "ASA": "Generic ASA @System",
                         "TPU": "Generic TPU @System"}
ORCA_PROCESS = {
    "K1C-NG 0.16mm Fine @K1C-NG": ("0.16mm Optimal @Creality K1C", 0.16, 0.20),
    "K1C-NG 0.20mm Standard @K1C-NG": ("0.20mm Standard @Creality K1C", 0.20, 0.20),
    "K1C-NG 0.28mm Draft @K1C-NG": ("0.24mm Draft @Creality K1C", 0.28, 0.24),
}
ORCA_FILAMENTS = {("K1C-NG %s @K1C-NG" % m): m for m in MATERIALS}
ORCA_FORBIDDEN_ENVELOPE = ("type", "instantiation", "setting_id", "filament_id",
                           "printer_model", "renamed_from", "include")

PS_PRINTS = {"K1C-NG 0.16mm Fine": 0.16, "K1C-NG 0.20mm Standard": 0.20,
             "K1C-NG 0.28mm Draft": 0.28}
PS_FILAMENTS = {("K1C-NG %s" % m): m for m in MATERIALS}

# Geometry / limits of the K1C (Kalico config and K1C stock printer.cfg).
BED_X, BED_Y, BED_Z = 220.0, 220.0, 250.0
MAX_VELOCITY, MAX_ACCEL, MAX_Z_VELOCITY, MAX_Z_ACCEL = 600.0, 20000.0, 10.0, 300.0
NOZZLE_RATED, BED_RATED = 300.0, 100.0

FORBIDDEN_GCODE = [
    (re.compile(r"^\s*G29\b", re.I), "G29 (not configured: START_PRINT probes the mesh)"),
    (re.compile(r"^\s*M420\b", re.I), "M420 (Marlin mesh command, not Klipper)"),
    (re.compile(r"^\s*M600\b", re.I), "M600 (no M600 macro on K1C-NG)"),
    (re.compile(r"^\s*M141\b", re.I), "M141 (no chamber heater on the K1C)"),
    (re.compile(r"^\s*M303\b", re.I), "M303 (PID tuning in a print profile)"),
]


class Report:
    def __init__(self):
        self.passed = 0
        self.failed = []
        self.skipped = []

    def check(self, cond, msg):
        if cond:
            self.passed += 1
        else:
            self.failed.append(msg)
        return bool(cond)

    def eq(self, got, want, msg):
        return self.check(got == want, "%s: got %r, expected %r" % (msg, got, want))

    def skip(self, msg):
        self.skipped.append(msg)

    def section(self, name):
        print("== %s" % name)


def gcode_lines(text):
    """Return the effective G-code lines (escape sequences expanded, comments
    and blank lines dropped, ';' comments stripped)."""
    text = text.replace("\\n", "\n")
    out = []
    for raw in text.splitlines():
        line = raw.split(";", 1)[0].strip()
        if line:
            out.append(line)
    return out


def check_gcode_hygiene(rep, text, where):
    for line in gcode_lines(text):
        for rx, what in FORBIDDEN_GCODE:
            if rx.match(line):
                rep.check(False, "%s: forbidden command %s in %r" % (where, what, line))


def parse_ini(text, strict=True):
    cp = configparser.ConfigParser(interpolation=None, strict=strict)
    cp.optionxform = str
    cp.read_string(text)
    return cp


def to_float(v, default=None):
    try:
        return float(str(v).strip())
    except (TypeError, ValueError):
        return default


# ---------------------------------------------------------------------------
# Cura
# ---------------------------------------------------------------------------

def validate_cura(rep, root, cura_resources):
    rep.section("Cura: printer definition")
    ddir = os.path.join(root, "cura", "definitions")
    edir = os.path.join(root, "cura", "extruders")
    vdir = os.path.join(root, "cura", "variants")
    pdir = os.path.join(root, "cura", "profiles")
    dpath = os.path.join(ddir, CURA_DEFINITION + ".def.json")
    epath = os.path.join(edir, CURA_DEFINITION + "_extruder_0.def.json")
    vpath = os.path.join(vdir, CURA_DEFINITION + "_0.4.inst.cfg")
    for p in (dpath, epath, vpath):
        rep.check(os.path.isfile(p), "missing Cura file: %s" % p)
    if not all(os.path.isfile(p) for p in (dpath, epath, vpath)):
        return

    d = json.load(open(dpath, encoding="utf-8"))
    rep.eq(d.get("version"), 2, "Cura definition version")
    rep.eq(d.get("inherits"), "creality_base", "Cura definition inherits")
    rep.check(bool(d.get("name")), "Cura definition name")
    md = d.get("metadata", {})
    ov = d.get("overrides", {})
    rep.eq(md.get("visible"), True, "Cura metadata.visible")
    rep.eq(md.get("has_variants"), True, "Cura metadata.has_variants")
    rep.eq(md.get("quality_definition"), "creality_base", "Cura quality_definition")
    rep.eq(md.get("preferred_quality_type"), "standard", "Cura preferred_quality_type")
    rep.eq(md.get("preferred_variant_name"), "0.4mm Nozzle", "Cura preferred_variant_name")
    rep.eq(md.get("preferred_material"), "generic_pla", "Cura preferred_material")
    rep.eq(md.get("machine_extruder_trains"), {"0": CURA_DEFINITION + "_extruder_0"},
           "Cura machine_extruder_trains")
    rep.eq(md.get("file_formats"), "text/x-gcode", "Cura file_formats")
    rep.check("MachineSettingsAction" in md.get("first_start_actions", []), "Cura first_start_actions")

    def dval(key):
        return ov.get(key, {}).get("default_value")

    def val(key):
        return ov.get(key, {}).get("value")

    rep.eq(dval("machine_width"), 220, "Cura machine_width")
    rep.eq(dval("machine_depth"), 220, "Cura machine_depth")
    rep.eq(dval("machine_height"), 250, "Cura machine_height")
    rep.eq(dval("machine_heated_bed"), True, "Cura machine_heated_bed")
    rep.eq(val("gantry_height"), 45, "Cura gantry_height")
    poly = dval("machine_head_with_fans_polygon")
    rep.check(isinstance(poly, list) and len(poly) == 4 and all(len(p) == 2 for p in poly),
              "Cura machine_head_with_fans_polygon")
    rep.eq(val("machine_max_acceleration_x"), 20000, "Cura max accel X")
    rep.eq(val("machine_max_acceleration_y"), 20000, "Cura max accel Y")
    rep.eq(val("machine_max_acceleration_z"), 300, "Cura max accel Z")
    rep.eq(val("machine_max_acceleration_e"), 5000, "Cura max accel E")
    rep.eq(val("machine_max_feedrate_x"), 600, "Cura max feedrate X")
    rep.eq(val("machine_max_feedrate_y"), 600, "Cura max feedrate Y")
    rep.eq(val("machine_max_feedrate_z"), 10, "Cura max feedrate Z")
    rep.eq(val("machine_max_feedrate_e"), 100, "Cura max feedrate E")
    rep.eq(val("machine_max_jerk_xy"), 20, "Cura max jerk XY")
    rep.eq(val("machine_max_jerk_z"), 5, "Cura max jerk Z")
    rep.eq(val("machine_max_jerk_e"), 10, "Cura max jerk E")
    rep.eq(dval("retraction_amount"), 0.8, "Cura retraction_amount")
    rep.eq(dval("retraction_speed"), 40, "Cura retraction_speed")
    rep.check(not ov.get("machine_center_is_zero", {}).get("default_value", False),
              "Cura origin must not be centre")

    # Start G-code: proven sequence, 0.4 pressure advance, Cura placeholders.
    start = dval("machine_start_gcode") or ""
    end = dval("machine_end_gcode") or ""
    lines = [l.strip() for l in start.splitlines() if l.strip()]
    rep.check(lines[:2] == ["M140 S0", "M104 S0"],
              "Cura start G-code must zero Cura's preheat first (M140 S0, M104 S0)")
    rep.check(any(l == "START_PRINT EXTRUDER_TEMP={material_print_temperature_layer_0} "
                          "BED_TEMP={material_bed_temperature_layer_0}" for l in lines),
              "Cura start G-code START_PRINT call with layer-0 placeholders")
    rep.check(any(l == "SET_PRESSURE_ADVANCE ADVANCE=0.04" for l in lines),
              "Cura start G-code SET_PRESSURE_ADVANCE ADVANCE=0.04 (proven baseline)")
    rep.check(end.strip() == "END_PRINT", "Cura end G-code is END_PRINT")
    rep.check(not re.search(r"\{(?!material_print_temperature_layer_0\}|material_bed_temperature_layer_0\})",
                            start.replace("{material_print_temperature_layer_0}", "")
                            .replace("{material_bed_temperature_layer_0}", "")),
              "Cura start G-code has unknown placeholder")
    check_gcode_hygiene(rep, start + "\n" + end, "Cura start/end G-code")
    # Placeholder expansion sanity.
    expanded = start.replace("{material_print_temperature_layer_0}", "225").replace(
        "{material_bed_temperature_layer_0}", "55")
    exp_lines = [l.strip() for l in expanded.splitlines() if l.strip()]
    rep.check("START_PRINT EXTRUDER_TEMP=225 BED_TEMP=55" in exp_lines,
              "Cura placeholders expand to START_PRINT EXTRUDER_TEMP=225 BED_TEMP=55")
    rep.check("{" not in expanded and "}" not in expanded, "Cura placeholder expansion leaves no braces")

    # Extruder definition.
    e = json.load(open(epath, encoding="utf-8"))
    rep.eq(e.get("inherits"), "fdmextruder", "Cura extruder inherits")
    rep.eq(e.get("metadata"), {"machine": CURA_DEFINITION, "position": "0"}, "Cura extruder metadata")
    rep.eq(e.get("overrides", {}).get("machine_nozzle_size", {}).get("default_value"), 0.4,
           "Cura extruder nozzle size")
    rep.eq(e.get("overrides", {}).get("material_diameter", {}).get("default_value"), 1.75,
           "Cura extruder filament diameter")
    rep.eq(e.get("overrides", {}).get("extruder_nr", {}).get("default_value"), 0, "Cura extruder number")

    # Variant container.
    vp = parse_ini(open(vpath, encoding="utf-8").read())
    rep.eq(vp.get("general", "definition"), CURA_DEFINITION, "Cura variant definition")
    rep.eq(vp.get("general", "name"), "0.4mm Nozzle", "Cura variant name")
    rep.eq(vp.get("general", "version"), "4", "Cura variant version")
    rep.eq(vp.get("metadata", "type"), "variant", "Cura variant type")
    rep.eq(vp.get("metadata", "hardware_type"), "nozzle", "Cura variant hardware_type")
    rep.eq(vp.get("values", "machine_nozzle_size"), "0.4", "Cura variant machine_nozzle_size")

    # Optional: verify keys against an installed Cura's fdmprinter.def.json.
    known_cura_keys = None
    if cura_resources:
        fdm = os.path.join(cura_resources, "definitions", "fdmprinter.def.json")
        if os.path.isfile(fdm):
            known_cura_keys = set()

            def walk(node):
                for k, v in node.items():
                    if isinstance(v, dict):
                        if "type" in v and ("default_value" in v or "options" in v or "value" in v):
                            known_cura_keys.add(k)
                        if "children" in v:
                            walk(v["children"])
            walk(json.load(open(fdm, encoding="utf-8"))["settings"])
            base = os.path.join(cura_resources, "definitions", "creality_base.def.json")
            rep.check(os.path.isfile(base), "Cura resources: creality_base.def.json not found in %s" % cura_resources)
            missing_ov = [k for k in ov if k not in known_cura_keys]
            rep.check(not missing_ov, "Cura definition overrides unknown keys: %s" % missing_ov)
        else:
            rep.skip("Cura resources: fdmprinter.def.json not found, key check skipped")

    # Profiles.
    rep.section("Cura: .curaprofile files")
    found = sorted(f for f in os.listdir(pdir) if f.endswith(".curaprofile")) if os.path.isdir(pdir) else []
    rep.check(set(found) == {n + ".curaprofile" for n in CURA_PROFILES},
              "Cura profiles: found %s" % found)
    for fname in found:
        name = fname[:-len(".curaprofile")]
        path = os.path.join(pdir, fname)
        if name not in CURA_PROFILES:
            continue
        mat, layer, layer0 = CURA_PROFILES[name]
        m = MATERIALS[mat]
        tree = name.endswith("(Tree Support)")
        try:
            with zipfile.ZipFile(path) as z:
                names = z.namelist()
                rep.eq(len(names), 2, "%s: number of containers in the .curaprofile zip" % name)
                containers = []
                for n in names:
                    text = z.read(n).decode("utf-8")
                    cp = parse_ini(text)
                    containers.append((n, cp))
        except Exception as exc:  # noqa: BLE001
            rep.check(False, "%s: cannot read .curaprofile: %s" % (name, exc))
            continue
        glob = [cp for n, cp in containers if not cp.has_option("metadata", "position")]
        extr = [cp for n, cp in containers if cp.has_option("metadata", "position")]
        if not rep.check(len(glob) == 1 and len(extr) == 1,
                         "%s: need one global and one extruder container" % name):
            continue
        g, x = glob[0], extr[0]
        for label, cp in (("global", g), ("extruder", x)):
            rep.eq(cp.get("general", "version"), "4", "%s %s: version" % (name, label))
            rep.eq(cp.get("general", "name"), name, "%s %s: name" % (name, label))
            rep.eq(cp.get("general", "definition"), "creality_base", "%s %s: definition" % (name, label))
            rep.eq(cp.get("metadata", "type"), "quality_changes", "%s %s: type" % (name, label))
            rep.eq(cp.get("metadata", "quality_type"), "standard", "%s %s: quality_type" % (name, label))
            rep.eq(cp.get("metadata", "setting_version"), "27", "%s %s: setting_version" % (name, label))
            rep.check(cp.has_section("values") and len(cp.items("values")) > 10,
                      "%s %s: [values] missing or too small" % (name, label))
            rep.check(cp.get("metadata", "type") == "quality_changes",
                      "%s %s: metadata type" % (name, label))
        rep.eq(x.get("metadata", "position"), "0", "%s: extruder position" % name)
        gv, xv = dict(g.items("values")), dict(x.items("values"))

        # Keys every profile must define, and the container they belong in
        # (matching how Cura 5.14 exports quality_changes containers).
        for key in ("layer_height", "layer_height_0", "material_bed_temperature",
                    "material_bed_temperature_layer_0", "acceleration_enabled",
                    "jerk_enabled", "adhesion_type", "support_enable",
                    "retraction_combing", "bridge_settings_enabled"):
            rep.check(key in gv, "%s: global value %s missing" % (name, key))
        for key in ("material_print_temperature", "material_print_temperature_layer_0",
                    "material_initial_print_temperature", "material_final_print_temperature",
                    "material_flow", "material_flow_layer_0", "line_width",
                    "wall_line_width_0", "wall_line_width_x", "infill_line_width",
                    "skin_line_width", "speed_print", "speed_wall_0", "speed_wall_x",
                    "speed_infill", "speed_topbottom", "speed_travel", "speed_print_layer_0",
                    "speed_travel_layer_0", "acceleration_print", "acceleration_wall_0",
                    "acceleration_wall_x", "acceleration_infill", "acceleration_topbottom",
                    "acceleration_print_layer_0", "acceleration_travel", "acceleration_travel_layer_0",
                    "retraction_enable", "retraction_amount", "retraction_speed",
                    "retraction_retract_speed", "retraction_prime_speed", "retraction_hop_enabled",
                    "retraction_hop", "cool_fan_enabled", "cool_fan_speed_min", "cool_fan_speed_max",
                    "cool_fan_full_layer", "infill_sparse_density", "infill_pattern",
                    "infill_sparse_thickness", "wall_line_count", "top_layers", "bottom_layers",
                    "bridge_wall_speed", "bridge_skin_speed", "z_seam_type",
                    "optimize_wall_printing_order", "initial_layer_line_width_factor"):
            rep.check(key in xv, "%s: extruder value %s missing" % (name, key))

        def gnum(k):
            return to_float(gv.get(k))

        def xnum(k):
            return to_float(xv.get(k))

        # Layer heights and widths.
        rep.check(abs((gnum("layer_height") or -1) - layer) < 0.005,
                  "%s: layer_height %s != %s" % (name, gv.get("layer_height"), layer))
        rep.check(abs((gnum("layer_height_0") or -1) - layer0) < 0.005,
                  "%s: layer_height_0 %s != %s" % (name, gv.get("layer_height_0"), layer0))
        lw = xnum("line_width")
        rep.check(lw is not None and 0.32 <= lw <= 0.56, "%s: line_width %s outside 0.32..0.56" % (name, lw))
        rep.check(tree or abs(lw - (0.42 if layer == 0.2 else lw)) < 1e-6 or layer != 0.2,
                  "%s: 0.20 profiles must keep the proven 0.42 line width" % name)
        for k in ("wall_line_width_0", "wall_line_width_x", "infill_line_width",
                  "skin_line_width", "roofing_line_width"):
            w = xnum(k)
            rep.check(w is not None and 0.32 <= w <= 0.56, "%s: %s=%s outside 0.32..0.56" % (name, k, w))
        rep.check((xnum("infill_sparse_thickness") or 0) > 0, "%s: infill_sparse_thickness" % name)
        rep.check(abs((xnum("infill_sparse_thickness") or 0) - layer) < 0.03,
                  "%s: infill_sparse_thickness should follow the layer height" % name)
        init_w = (lw or 0.0) * (xnum("initial_layer_line_width_factor") or 0.0) / 100.0
        rep.check(0.44 <= init_w <= 0.56, "%s: first layer line width %.3f outside 0.44..0.56" % (name, init_w))

        # Temperatures.
        rep.check(abs((gnum("material_bed_temperature") or -1) - m["bed"]) < 0.01,
                  "%s: bed temp %s != %s" % (name, gv.get("material_bed_temperature"), m["bed"]))
        rep.check(abs((gnum("material_bed_temperature_layer_0") or -1) - m["bed_first"]) < 0.01,
                  "%s: first layer bed temp %s != %s" % (name, gv.get("material_bed_temperature_layer_0"), m["bed_first"]))
        nozzle_delta = 0
        if name == "K1C-NG PLA 0.16 Fine":
            nozzle_delta = -5
        elif name == "K1C-NG PLA 0.28 Draft":
            nozzle_delta = 5
        rep.check(abs((xnum("material_print_temperature") or -1) - (m["nozzle"] + nozzle_delta)) < 0.01,
                  "%s: nozzle temp %s != %s" % (name, xv.get("material_print_temperature"), m["nozzle"] + nozzle_delta))
        rep.check(abs((xnum("material_print_temperature_layer_0") or -1) - (m["nozzle_first"] + nozzle_delta)) < 0.01,
                  "%s: first layer nozzle temp %s != %s" % (name, xv.get("material_print_temperature_layer_0"), m["nozzle_first"] + nozzle_delta))
        for k in ("material_print_temperature", "material_print_temperature_layer_0",
                  "material_initial_print_temperature", "material_final_print_temperature"):
            t = xnum(k)
            rep.check(t is not None and 180 <= t <= NOZZLE_RATED,
                      "%s: %s=%s outside the nozzle range 180..300 C" % (name, k, t))
        for k in ("material_bed_temperature", "material_bed_temperature_layer_0"):
            t = gnum(k)
            rep.check(t is not None and 35 <= t <= BED_RATED,
                      "%s: %s=%s outside the bed range 35..100 C" % (name, k, t))

        # Flow.
        rep.check(abs((xnum("material_flow") or -1) - m["flow"] * 100) < 0.6,
                  "%s: material_flow %s != %s" % (name, xv.get("material_flow"), m["flow"] * 100))
        rep.check(abs((xnum("material_flow_layer_0") or -1) - m["flow_first"] * 100) < 0.6,
                  "%s: material_flow_layer_0 %s != %s" % (name, xv.get("material_flow_layer_0"), m["flow_first"] * 100))
        for k in ("material_flow", "material_flow_layer_0"):
            f = xnum(k)
            rep.check(f is not None and 90 <= f <= 110, "%s: %s=%s outside 90..110%%" % (name, k, f))

        # Speeds / accelerations against the Klipper [printer] limits.
        for k in ("speed_print", "speed_wall_0", "speed_wall_x", "speed_wall_x_roofing",
                  "speed_infill", "speed_topbottom", "speed_support", "speed_prime_tower",
                  "skirt_brim_speed", "speed_print_layer_0", "speed_travel",
                  "speed_travel_layer_0", "speed_z_hop", "bridge_wall_speed", "bridge_skin_speed",
                  "speed_support_bottom", "speed_support_infill", "speed_support_interface",
                  "speed_support_roof"):
            s = xnum(k)
            rep.check(s is not None and 0 < s <= MAX_VELOCITY,
                      "%s: %s=%s outside 0..600 mm/s" % (name, k, s))
        rep.check((xnum("speed_z_hop") or 99) <= MAX_Z_VELOCITY, "%s: speed_z_hop above Z limit" % name)
        for k in ("acceleration_print", "acceleration_infill", "acceleration_prime_tower",
                  "acceleration_support", "acceleration_support_bottom", "acceleration_support_infill",
                  "acceleration_support_interface", "acceleration_support_roof", "acceleration_wall",
                  "acceleration_wall_0", "acceleration_wall_x", "acceleration_wall_x_roofing",
                  "acceleration_topbottom", "acceleration_print_layer_0", "acceleration_skirt_brim",
                  "acceleration_travel", "acceleration_travel_layer_0"):
            a = xnum(k)
            rep.check(a is not None and 0 < a <= MAX_ACCEL,
                      "%s: %s=%s outside 0..20000 mm/s^2" % (name, k, a))
        rep.check((xnum("acceleration_print_layer_0") or 1e9) <= 2000,
                  "%s: first-layer acceleration should be conservative" % name)
        rep.eq(gv.get("acceleration_enabled"), "true", "%s: acceleration_enabled" % name)
        rep.eq(gv.get("jerk_enabled"), "false", "%s: jerk_enabled (Klipper SCV governs)" % name)

        # Flow sanity: widest line x layer x fastest extrusion speed x flow.
        widths = [xnum(k) for k in ("wall_line_width_0", "wall_line_width_x", "infill_line_width",
                                    "skin_line_width", "roofing_line_width", "support_line_width")]
        speeds = [xnum(k) for k in ("speed_print", "speed_wall_0", "speed_wall_x", "speed_infill",
                                    "speed_topbottom", "speed_support", "speed_support_infill")]
        if all(v is not None for v in widths + speeds) and xnum("material_flow") is not None and xnum("speed_print_layer_0") is not None and xnum("material_flow_layer_0") is not None:
            peak = max(widths) * layer * max(speeds) * (xnum("material_flow") / 100.0)
            rep.check(peak <= m["max_flow"] * 1.03,
                      "%s: peak flow %.2f mm3/s exceeds the %s limit of %.1f mm3/s"
                      % (name, peak, mat, m["max_flow"]))
            # First layer: initial line width x layer_0 x first-layer speed x first-layer flow.
            first = init_w * layer0 * xnum("speed_print_layer_0") * (xnum("material_flow_layer_0") / 100.0)
            rep.check(first <= m["max_flow"] * 1.03,
                      "%s: first-layer flow %.2f mm3/s exceeds %.1f mm3/s" % (name, first, m["max_flow"]))
        else:
            rep.check(False, "%s: widths/speeds/flow incomplete, cannot check volumetric flow" % name)

        # Retraction, cooling, adhesion, shells.
        rep.eq(xv.get("retraction_enable"), "true", "%s: retraction_enable" % name)
        rep.check(abs((xnum("retraction_amount") or -1) - m["retract"]) < 0.01,
                  "%s: retraction_amount %s != %s" % (name, xv.get("retraction_amount"), m["retract"]))
        rep.check(abs((xnum("retraction_speed") or -1) - m["retract_speed"]) < 0.01,
                  "%s: retraction_speed %s != %s" % (name, xv.get("retraction_speed"), m["retract_speed"]))
        rep.eq(xv.get("retraction_hop_enabled"), "true", "%s: z-hop enabled" % name)
        rep.check(abs((xnum("retraction_hop") or -1) - 0.4) < 0.01, "%s: z-hop 0.4 mm" % name)
        rep.eq(gv.get("retraction_combing"), "no_outer_surfaces", "%s: retraction_combing" % name)
        rep.eq(xv.get("cool_fan_enabled"), "true", "%s: cool_fan_enabled" % name)
        rep.check(abs((xnum("cool_fan_speed_min") or -1) - m["fan_min"]) < 0.01,
                  "%s: cool_fan_speed_min %s != %s" % (name, xv.get("cool_fan_speed_min"), m["fan_min"]))
        rep.check(abs((xnum("cool_fan_speed_max") or -1) - m["fan_max"]) < 0.01,
                  "%s: cool_fan_speed_max %s != %s" % (name, xv.get("cool_fan_speed_max"), m["fan_max"]))
        rep.eq(gv.get("support_enable"), "True" if tree else "False", "%s: support_enable" % name)
        rep.eq(gv.get("adhesion_type"), "brim" if (tree or mat in ("ABS", "ASA")) else "skirt",
               "%s: adhesion_type" % name)
        if tree:
            rep.eq(gv.get("support_structure"), "tree", "%s: support_structure" % name)
        rep.eq(xv.get("infill_pattern"), "grid", "%s: infill_pattern" % name)
        rep.eq(xv.get("infill_sparse_density"), "50", "%s: infill density (proven baseline 50%%)" % name)
        rep.eq(xv.get("top_bottom_pattern"), "lines", "%s: top_bottom_pattern" % name)
        rep.eq(xv.get("z_seam_type"), "sharpest_corner", "%s: z_seam_type" % name)
        rep.eq(xv.get("wall_line_count"), "2", "%s: wall_line_count" % name)
        exp_layers = {"0.16": ("5", "5"), "0.2": ("4", "4"), "0.28": ("4", "3")}[("%g" % layer)]
        rep.eq(xv.get("top_layers"), exp_layers[0], "%s: top_layers" % name)
        rep.eq(xv.get("bottom_layers"), exp_layers[1], "%s: bottom_layers" % name)
        rep.eq(xv.get("optimize_wall_printing_order"), "true", "%s: optimize_wall_printing_order" % name)
        rep.eq(gv.get("bridge_settings_enabled"), "true", "%s: bridge_settings_enabled" % name)

        if known_cura_keys is not None:
            unknown = sorted(k for k in list(gv) + list(xv) if k not in known_cura_keys)
            rep.check(not unknown, "%s: keys unknown to this Cura: %s" % (name, unknown))

        # Field-proven baseline lock for the main Cura profile.
        if name == "K1C-NG PLA 0.20 Standard":
            proven = {
                "material_print_temperature": "225", "material_print_temperature_layer_0": "225",
                "material_flow": "97", "material_flow_layer_0": "105",
                "speed_print": "150", "speed_wall_0": "150", "speed_wall_x": "150",
                "speed_wall_x_roofing": "100", "speed_infill": "150", "speed_topbottom": "100",
                "speed_support": "75", "skirt_brim_speed": "40", "speed_print_layer_0": "50",
                "speed_travel": "500", "speed_travel_layer_0": "150",
                "bridge_wall_speed": "45", "bridge_skin_speed": "35", "bridge_skin_speed_2": "50",
                "bridge_skin_speed_3": "60",
                "acceleration_print": "8000", "acceleration_infill": "8000",
                "acceleration_support": "8000", "acceleration_prime_tower": "8000",
                "acceleration_wall": "3000", "acceleration_wall_0": "3000", "acceleration_wall_x": "3000",
                "acceleration_topbottom": "2000", "acceleration_print_layer_0": "1000",
                "acceleration_skirt_brim": "1000", "acceleration_travel": "8000",
                "acceleration_travel_layer_0": "1000",
                "line_width": "0.42", "wall_line_width_0": "0.42", "wall_line_width_x": "0.45",
                "wall_thickness": "0.87", "infill_line_width": "0.42", "skin_line_width": "0.42",
                "roofing_line_width": "0.42", "support_line_width": "0.42",
                "initial_layer_line_width_factor": "110", "wall_line_count": "2",
                "top_bottom_thickness": "0.8", "top_thickness": "0.8", "bottom_thickness": "0.8",
                "retraction_amount": "0.8", "retraction_speed": "40", "retraction_retract_speed": "40",
                "retraction_prime_speed": "40", "retraction_hop": "0.4", "retraction_min_travel": "1.0",
                "retraction_combing_max_distance": "5", "retract_at_layer_change": "true",
                "retraction_hop_only_when_collides": "false",
                "cool_fan_speed_min": "100", "cool_fan_speed_max": "100", "cool_fan_full_layer": "2",
                "cool_min_layer_time": "10", "cool_min_layer_time_fan_speed_max": "15",
                "cool_min_speed": "20", "bridge_fan_speed": "100",
                "infill_sparse_density": "50", "infill_pattern": "grid", "infill_sparse_thickness": "0.2",
                "z_seam_type": "sharpest_corner", "optimize_wall_printing_order": "true",
                "wall_0_wipe_dist": "0.2", "infill_wipe_dist": "0.2",
            }
            for k, v in proven.items():
                rep.eq(xv.get(k), v, "proven Cura PLA baseline: %s" % k)
            proven_g = {"layer_height": "0.2", "layer_height_0": "0.2",
                        "material_bed_temperature": "45", "material_bed_temperature_layer_0": "55",
                        "acceleration_enabled": "true", "jerk_enabled": "false",
                        "adhesion_type": "skirt", "support_enable": "False",
                        "bridge_settings_enabled": "true", "bridge_wall_min_length": "2",
                        "retraction_combing": "no_outer_surfaces",
                        "travel_retract_before_outer_wall": "force_retracted"}
            for k, v in proven_g.items():
                rep.eq(gv.get(k), v, "proven Cura PLA baseline (global): %s" % k)
        if tree:
            rep.eq(gv.get("support_structure"), "tree", "tree variant: support_structure")
            rep.eq(gv.get("material_bed_temperature"), "45", "tree variant: bed temp")
            rep.eq(gv.get("material_bed_temperature_layer_0"), "55", "tree variant: first layer bed temp")


# ---------------------------------------------------------------------------
# OrcaSlicer
# ---------------------------------------------------------------------------

def version_ok(v):
    return isinstance(v, str) and re.match(r"^\d+\.\d+\.\d+(\.\d+)?$", v) is not None


def validate_orca(rep, root):
    rep.section("OrcaSlicer: user preset JSON files")
    base = os.path.join(root, "orcaslicer")
    expect = {"machine": [ORCA_MACHINE], "process": list(ORCA_PROCESS), "filament": list(ORCA_FILAMENTS)}
    all_docs = {}
    for kind, names in expect.items():
        d = os.path.join(base, kind)
        found = sorted(f[:-5] for f in os.listdir(d) if f.endswith(".json")) if os.path.isdir(d) else []
        rep.eq(found, sorted(names), "Orca %s preset files" % kind)
        id_key = {"machine": "printer_settings_id", "process": "print_settings_id",
                  "filament": "filament_settings_id"}[kind]
        for name in names:
            path = os.path.join(d, name + ".json")
            if not os.path.isfile(path):
                continue
            try:
                doc = json.load(open(path, encoding="utf-8"))
            except Exception as exc:  # noqa: BLE001
                rep.check(False, "Orca %s: invalid JSON: %s" % (name, exc))
                continue
            all_docs[name] = doc
            where = "Orca %s" % name
            # Envelope (importable user preset).
            rep.eq(doc.get("name"), name, "%s: name" % where)
            rep.eq(doc.get("from"), "User", "%s: from" % where)
            rep.eq(doc.get(id_key), name, "%s: %s" % (where, id_key))
            rep.check("is_custom_defined" in doc, "%s: is_custom_defined" % where)
            rep.check(version_ok(doc.get("version")), "%s: version %r" % (where, doc.get("version")))
            rep.check(isinstance(doc.get("inherits"), str) and doc["inherits"], "%s: inherits" % where)
            for bad in ORCA_FORBIDDEN_ENVELOPE:
                rep.check(bad not in doc, "%s: system-only key %r must not be in a user preset" % (where, bad))
            bad_types = [k for k, v in doc.items()
                         if not (isinstance(v, str) or (isinstance(v, list) and all(isinstance(i, str) for i in v)))]
            rep.check(not bad_types, "%s: non-string values in %s" % (where, bad_types))

    # ---- machine ----
    m = all_docs.get(ORCA_MACHINE)
    if m:
        rep.eq(m.get("inherits"), "Creality K1C 0.4 nozzle", "Orca machine: inherits")
        rep.eq(m.get("gcode_flavor"), "klipper", "Orca machine: gcode_flavor")
        rep.eq(m.get("printable_area"), ["0x0", "220x0", "220x220", "0x220"], "Orca machine: printable_area")
        rep.eq(m.get("printable_height"), "250", "Orca machine: printable_height")
        rep.eq(m.get("nozzle_diameter"), ["0.4"], "Orca machine: nozzle_diameter")
        rep.eq(m.get("nozzle_type"), "hardened_steel", "Orca machine: nozzle_type")
        rep.eq(m.get("printer_variant"), "0.4", "Orca machine: printer_variant")
        rep.eq(m.get("auxiliary_fan"), "1", "Orca machine: auxiliary_fan (K1C side fan, P2)")
        rep.eq(m.get("support_air_filtration"), "1", "Orca machine: support_air_filtration (P3 -> fan1 on K1C-NG)")
        rep.eq(m.get("support_chamber_temp_control"), "0", "Orca machine: no chamber heater")
        rep.eq(m.get("machine_pause_gcode"), "PAUSE", "Orca machine: pause gcode")
        rep.eq(m.get("manual_filament_change"), "0", "Orca machine: manual_filament_change")
        rep.eq(m.get("default_print_profile"), "K1C-NG 0.20mm Standard @K1C-NG", "Orca machine: default_print_profile")
        rep.eq(m.get("default_filament_profile"), ["K1C-NG PLA @K1C-NG"], "Orca machine: default_filament_profile")
        limits = {
            "machine_max_speed_x": 600, "machine_max_speed_y": 600, "machine_max_speed_z": 10,
            "machine_max_speed_e": 100,
            "machine_max_acceleration_x": 20000, "machine_max_acceleration_y": 20000,
            "machine_max_acceleration_z": 300, "machine_max_acceleration_e": 5000,
            "machine_max_acceleration_extruding": 20000, "machine_max_acceleration_travel": 20000,
            "machine_max_acceleration_retracting": 5000,
            "machine_max_jerk_x": 20, "machine_max_jerk_y": 20, "machine_max_jerk_z": 5,
            "machine_max_jerk_e": 10,
        }
        for k, want in limits.items():
            v = m.get(k)
            rep.check(isinstance(v, list) and len(v) == 2 and all(to_float(i) == want for i in v),
                      "Orca machine: %s=%r, expected [%s, %s]" % (k, v, want, want))
        # Retraction settings are single-value lists in the K1C parent preset.
        for k, want in (("retraction_length", 0.8), ("retraction_speed", 40),
                        ("deretraction_speed", 40), ("z_hop", 0.4)):
            v = m.get(k)
            rep.check(isinstance(v, list) and len(v) >= 1 and all(to_float(i) == want for i in v),
                      "Orca machine: %s=%r, expected %s" % (k, v, want))
        start, end = m.get("machine_start_gcode", ""), m.get("machine_end_gcode", "")
        rep.check("START_PRINT EXTRUDER_TEMP=[nozzle_temperature_initial_layer] "
                  "BED_TEMP=[bed_temperature_initial_layer_single]" in start,
                  "Orca machine: START_PRINT call with Orca placeholders")
        rep.check(any(l.strip() == "M83" for l in gcode_lines(start)),
                  "Orca machine: M83 (relative extrusion) present")
        rep.eq(end.strip(), "END_PRINT", "Orca machine: end G-code is END_PRINT")
        for label, text in (("start", start), ("end", end), ("change_filament", m.get("change_filament_gcode", "")),
                            ("layer_change", m.get("layer_change_gcode", "")),
                            ("before_layer_change", m.get("before_layer_change_gcode", ""))):
            check_gcode_hygiene(rep, text, "Orca machine %s gcode" % label)
        # Orca placeholder expansion sanity.
        expanded = start.replace("[nozzle_temperature_initial_layer]", "225").replace(
            "[bed_temperature_initial_layer_single]", "55")
        exp_lines = gcode_lines(expanded)
        rep.check("START_PRINT EXTRUDER_TEMP=225 BED_TEMP=55" in exp_lines,
                  "Orca placeholders expand to START_PRINT EXTRUDER_TEMP=225 BED_TEMP=55")
        rep.check("[" not in "\n".join(exp_lines) and "]" not in "\n".join(exp_lines),
                  "Orca machine: unknown placeholder left in start G-code")
        rep.check("TIMELAPSE_TAKE_FRAME" in m.get("layer_change_gcode", ""),
                  "Orca machine: TIMELAPSE_TAKE_FRAME hint in layer change G-code")
        # No Orca auto-emitted heating in Klipper flavor: the macro must be called.
        rep.check("M109" not in "\n".join(gcode_lines(start)) and "M190" not in "\n".join(gcode_lines(start)),
                  "Orca machine: start G-code must let START_PRINT heat and wait")

    # ---- filaments ----
    fil = {}
    for name, mat in ORCA_FILAMENTS.items():
        doc = all_docs.get(name)
        if not doc:
            continue
        fil[mat] = doc
        exp = MATERIALS[mat]
        where = "Orca filament %s" % name
        rep.eq(doc.get("inherits"), ORCA_FILAMENT_PARENTS[mat], "%s: inherits" % where)
        rep.eq(doc.get("compatible_printers"), [ORCA_MACHINE], "%s: compatible_printers" % where)
        for k, v in doc.items():
            if isinstance(v, list) and k not in ("compatible_printers", "filament_notes"):
                rep.check(len(v) == 1, "%s: %s must hold exactly one value for the 0.4 mm single-extruder printer" % (where, k))

        def one(key):
            v = doc.get(key)
            return v[0] if isinstance(v, list) and len(v) == 1 else None

        def num(key):
            return to_float(one(key))

        rep.check(num("nozzle_temperature") == exp["nozzle"], "%s: nozzle_temperature %s" % (where, one("nozzle_temperature")))
        rep.check(num("nozzle_temperature_initial_layer") == exp["nozzle_first"],
                  "%s: nozzle_temperature_initial_layer %s" % (where, one("nozzle_temperature_initial_layer")))
        rep.check(abs((num("filament_max_volumetric_speed") or -1) - exp["max_flow"]) < 0.01,
                  "%s: filament_max_volumetric_speed %s != %s" % (where, one("filament_max_volumetric_speed"), exp["max_flow"]))
        rep.check(abs((num("filament_flow_ratio") or -1) - exp["flow"]) < 0.001,
                  "%s: filament_flow_ratio %s != %s" % (where, one("filament_flow_ratio"), exp["flow"]))
        for plate in ("cool_plate_temp", "eng_plate_temp", "hot_plate_temp", "textured_plate_temp"):
            rep.check(num(plate) == exp["bed"], "%s: %s=%s != %s" % (where, plate, one(plate), exp["bed"]))
            rep.check(num(plate + "_initial_layer") == exp["bed_first"],
                      "%s: %s_initial_layer=%s != %s" % (where, plate, one(plate + "_initial_layer"), exp["bed_first"]))
        rep.check(num("fan_min_speed") == exp["fan_min"] and num("fan_max_speed") == exp["fan_max"],
                  "%s: fan_min/max %s/%s != %s/%s" % (where, one("fan_min_speed"), one("fan_max_speed"), exp["fan_min"], exp["fan_max"]))
        rep.check(num("additional_cooling_fan_speed") == 0, "%s: auxiliary fan off by default" % where)
        rep.check(abs((num("filament_retraction_length") or -1) - exp["retract"]) < 0.01,
                  "%s: filament_retraction_length %s != %s" % (where, one("filament_retraction_length"), exp["retract"]))
        rep.check(abs((num("filament_retraction_speed") or -1) - exp["retract_speed"]) < 0.01,
                  "%s: filament_retraction_speed %s != %s" % (where, one("filament_retraction_speed"), exp["retract_speed"]))
        rep.check(abs((num("filament_z_hop") or -1) - 0.4) < 0.01, "%s: z hop 0.4 mm" % where)
        rep.eq(one("enable_pressure_advance"), "1", "%s: enable_pressure_advance" % where)
        rep.check(abs((num("pressure_advance") or -1) - exp["pa"]) < 0.005, "%s: pressure_advance %s != %s" % (where, one("pressure_advance"), exp["pa"]))
        ex = [str(x) for x in exp["exhaust"]]
        rep.eq([one("activate_air_filtration"), one("during_print_exhaust_fan_speed"),
                one("complete_print_exhaust_fan_speed")], ex, "%s: exhaust fan (M106 P3 -> fan1) settings" % where)

        # Limits.
        rep.check(180 <= num("nozzle_temperature") <= NOZZLE_RATED, "%s: nozzle temp inside 180..300 C" % where)
        rep.check(180 <= num("nozzle_temperature_initial_layer") <= NOZZLE_RATED, "%s: first layer nozzle temp inside 180..300 C" % where)
        for plate in ("cool_plate_temp", "eng_plate_temp", "hot_plate_temp", "textured_plate_temp"):
            rep.check(35 <= num(plate) <= BED_RATED, "%s: %s inside 35..100 C" % (where, plate))
            rep.check(35 <= num(plate + "_initial_layer") <= BED_RATED, "%s: %s_initial_layer inside 35..100 C" % (where, plate))
        rep.check(num("nozzle_temperature_range_low") <= num("nozzle_temperature") <= num("nozzle_temperature_range_high"),
                  "%s: nozzle temperature inside its range" % where)
        rep.check(0 <= num("fan_min_speed") <= num("fan_max_speed") <= 100, "%s: fan speeds sane" % where)

    # ---- processes ----
    proc = {}
    for name, (parent, layer, layer0) in ORCA_PROCESS.items():
        doc = all_docs.get(name)
        if not doc:
            continue
        proc[name] = doc
        where = "Orca process %s" % name
        rep.eq(doc.get("inherits"), parent, "%s: inherits" % where)
        rep.eq(doc.get("compatible_printers"), [ORCA_MACHINE], "%s: compatible_printers" % where)
        rep.check(abs((to_float(doc.get("layer_height")) or -1) - layer) < 0.005, "%s: layer_height" % where)
        rep.check(abs((to_float(doc.get("initial_layer_print_height")) or -1) - layer0) < 0.005,
                  "%s: initial_layer_print_height" % where)
        rep.eq(doc.get("enable_support"), "0", "%s: supports off by default" % where)
        rep.eq(doc.get("enable_prime_tower"), "0", "%s: no prime tower" % where)
        rep.eq(doc.get("enable_arc_fitting"), "0", "%s: arc fitting off (no [gcode_arcs] in stock config)" % where)
        rep.eq(doc.get("exclude_object"), "1", "%s: exclude_object" % where)
        rep.eq(doc.get("gcode_label_objects"), "1", "%s: gcode_label_objects" % where)
        rep.eq(doc.get("wall_loops"), "2", "%s: wall_loops" % where)
        rep.eq(doc.get("sparse_infill_density"), "50%", "%s: sparse infill density (proven baseline)" % where)
        rep.eq(doc.get("sparse_infill_pattern"), "grid", "%s: sparse infill pattern" % where)
        rep.eq(doc.get("top_surface_pattern"), "monotonicline", "%s: top surface pattern" % where)
        rep.eq(doc.get("bottom_surface_pattern"), "monotonic", "%s: bottom surface pattern" % where)
        rep.eq(doc.get("skirt_loops"), "2", "%s: skirt loops (maps Cura skirt)" % where)
        rep.eq(doc.get("brim_width"), "5", "%s: brim width" % where)
        rep.eq(doc.get("skirt_speed"), "40", "%s: skirt speed" % where)
        for k in ("outer_wall_speed", "inner_wall_speed", "sparse_infill_speed",
                  "internal_solid_infill_speed", "top_surface_speed", "gap_infill_speed",
                  "support_speed", "support_interface_speed", "travel_speed",
                  "initial_layer_speed", "initial_layer_infill_speed", "initial_layer_travel_speed",
                  "skirt_speed", "bridge_speed", "overhang_2_4_speed", "overhang_3_4_speed",
                  "overhang_4_4_speed"):
            s = to_float(doc.get(k))
            rep.check(s is not None and 0 < s <= MAX_VELOCITY, "%s: %s=%r outside 0..600 mm/s" % (where, k, doc.get(k)))
        for k in ("default_acceleration", "outer_wall_acceleration", "inner_wall_acceleration",
                  "sparse_infill_acceleration", "internal_solid_infill_acceleration",
                  "top_surface_acceleration", "initial_layer_acceleration", "travel_acceleration",
                  "bridge_acceleration"):
            a = to_float(doc.get(k))
            rep.check(a is not None and 0 < a <= MAX_ACCEL, "%s: %s=%r outside 0..20000 mm/s^2" % (where, k, doc.get(k)))
        for k in ("default_jerk", "outer_wall_jerk", "inner_wall_jerk", "infill_jerk",
                  "top_surface_jerk", "initial_layer_jerk", "travel_jerk"):
            rep.eq(doc.get(k), "5", "%s: %s = Klipper square_corner_velocity 5" % (where, k))
        # first_layer_flow_ratio only exists in newer OrcaSlicer builds; the first-layer
        # squish is mapped through initial_layer_line_width instead (readable by 2.3+).
        rep.check("first_layer_flow_ratio" not in doc,
                  "%s: first_layer_flow_ratio is not available in OrcaSlicer 2.3; use the line width" % where)
        rep.eq(doc.get("accel_to_decel_enable"), "1", "%s: accel_to_decel_enable" % where)
        rep.eq(doc.get("accel_to_decel_factor"), "50%", "%s: accel_to_decel_factor" % where)

        # Geometry limits and PLA flow sanity (filament_flow_ratio 0.97, first layer 1.08).
        widths = [to_float(doc.get(k)) for k in ("line_width", "outer_wall_line_width", "inner_wall_line_width",
                                                "sparse_infill_line_width", "internal_solid_infill_line_width",
                                                "top_surface_line_width", "support_line_width")]
        rep.check(all(w is not None and 0.32 <= w <= 0.60 for w in widths),
                  "%s: line widths outside 0.32..0.60 mm: %s" % (where, widths))
        init_w = to_float(doc.get("initial_layer_line_width"))
        rep.check(init_w is not None and 0.46 <= init_w <= 0.56, "%s: initial_layer_line_width %s" % (where, init_w))
        # First-layer volume per mm: initial width x 0.97 flow must match the proven
        # Cura first layer (0.462 mm x 1.05 = 0.485) for 0.20/0.16 mm, 0.52 for 0.28 mm.
        want_first = {"K1C-NG 0.16mm Fine @K1C-NG": 0.483, "K1C-NG 0.20mm Standard @K1C-NG": 0.485,
                      "K1C-NG 0.28mm Draft @K1C-NG": 0.520}[name]
        rep.check(init_w is not None and abs(init_w * 0.97 - want_first) <= 0.012,
                  "%s: first-layer volume (width %.3f x flow 0.97 = %.3f) does not match %.3f"
                  % (where, init_w or 0, (init_w or 0) * 0.97, want_first))
        rep.check(layer0 <= 0.6 * 0.4 + 1e-9, "%s: first layer height <= 0.24" % where)
        speeds = [to_float(doc.get(k)) for k in ("outer_wall_speed", "inner_wall_speed", "sparse_infill_speed",
                                                "internal_solid_infill_speed", "top_surface_speed", "gap_infill_speed",
                                                "support_speed", "support_interface_speed")]
        first_flow = 0.97
        first_speeds = [to_float(doc.get("initial_layer_speed")), to_float(doc.get("initial_layer_infill_speed"))]
        if all(v is not None for v in widths + speeds + first_speeds + [init_w]):
            peak_other = max(widths) * layer * max(speeds) * 0.97
            peak_first = init_w * layer0 * max(first_speeds) * first_flow
            rep.check(peak_other <= 14.0 * 1.03, "%s: peak PLA flow %.2f mm3/s above 14 mm3/s" % (where, peak_other))
            rep.check(peak_first <= 14.0 * 1.03, "%s: first layer PLA flow %.2f mm3/s above 14 mm3/s" % (where, peak_first))
        else:
            rep.check(False, "%s: widths/speeds incomplete, cannot check volumetric flow" % where)

    # Proven baseline mapped to Orca 0.20 Standard.
    std = proc.get("K1C-NG 0.20mm Standard @K1C-NG")
    if std:
        mapped = {
            "layer_height": "0.2", "initial_layer_print_height": "0.2",
            "line_width": "0.42", "outer_wall_line_width": "0.42", "inner_wall_line_width": "0.45",
            "sparse_infill_line_width": "0.42", "internal_solid_infill_line_width": "0.42",
            "top_surface_line_width": "0.42", "support_line_width": "0.42",
            "initial_layer_line_width": "0.50",
            "outer_wall_speed": "150", "inner_wall_speed": "150", "sparse_infill_speed": "150",
            "internal_solid_infill_speed": "150", "top_surface_speed": "100", "gap_infill_speed": "100",
            "support_speed": "75", "support_interface_speed": "100", "travel_speed": "500",
            "initial_layer_speed": "50", "initial_layer_infill_speed": "50",
            "initial_layer_travel_speed": "150", "bridge_speed": "35",
            "default_acceleration": "8000", "outer_wall_acceleration": "3000",
            "inner_wall_acceleration": "3000", "sparse_infill_acceleration": "8000",
            "internal_solid_infill_acceleration": "8000", "top_surface_acceleration": "2000",
            "initial_layer_acceleration": "1000", "travel_acceleration": "8000",
        }
        for k, v in mapped.items():
            rep.eq(std.get(k), v, "Orca PLA 0.20 baseline mapping: %s" % k)
        rep.eq(std.get("top_shell_layers"), "4", "Orca PLA 0.20: top layers")
        rep.eq(std.get("bottom_shell_layers"), "4", "Orca PLA 0.20: bottom layers")
        rep.eq(std.get("top_shell_thickness"), "0.8", "Orca PLA 0.20: top thickness")

    # ---- zip bundle ----
    rep.section("OrcaSlicer: zip bundle")
    zpath = os.path.join(base, "K1C-NG-OrcaSlicer.zip")
    rep.check(os.path.isfile(zpath), "missing Orca zip %s" % zpath)
    if os.path.isfile(zpath):
        try:
            with zipfile.ZipFile(zpath) as z:
                rep.check(z.testzip() is None, "Orca zip CRC check")
                names = z.namelist()
                rep.eq(len(names), len(ORCA_MACHINE and expect["machine"]) + len(expect["process"]) + len(expect["filament"]),
                       "Orca zip entry count")
                rep.check("bundle_structure.json" not in names, "Orca zip must not carry bundle_structure.json")
                for n in names:
                    rep.check("/" not in n and "\\" not in n, "Orca zip entry %r must be a flat name" % n)
                    doc = json.loads(z.read(n).decode("utf-8"))
                    nm = doc.get("name")
                    on_disk = os.path.join(base, "machine", n) if n in [x + ".json" for x in expect["machine"]] else (
                        os.path.join(base, "process", n) if n in [x + ".json" for x in expect["process"]] else
                        os.path.join(base, "filament", n))
                    rep.check(os.path.isfile(on_disk), "Orca zip entry %r matches an on-disk preset" % n)
                    if os.path.isfile(on_disk):
                        rep.check(open(on_disk, "rb").read() == z.read(n), "Orca zip entry %r identical to preset file" % n)
                rep.check(len(set(names)) == len(names), "Orca zip entries unique")
        except Exception as exc:  # noqa: BLE001
            rep.check(False, "Orca zip unreadable: %s" % exc)


# ---------------------------------------------------------------------------
# PrusaSlicer
# ---------------------------------------------------------------------------

def parse_ps_bundle(text):
    """Strict parser for a PrusaSlicer config bundle. Returns {section: [(k, v), ...]}."""
    sections = {}
    order = []
    current = None
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.lstrip().startswith("#") or line.lstrip().startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1]
            if current in sections:
                raise ValueError("duplicate section %r at line %d" % (current, lineno))
            sections[current] = []
            order.append(current)
            continue
        if current is None:
            raise ValueError("value outside a section at line %d" % lineno)
        if "=" not in line:
            raise ValueError("line %d is not 'key = value': %r" % (lineno, raw))
        k, v = line.split("=", 1)
        k = k.strip()
        if not re.match(r"^[a-z0-9_]+$", k):
            raise ValueError("bad key %r at line %d" % (k, lineno))
        sections[current].append((k, v.strip()))
    return sections, order


def validate_prusa(rep, root):
    rep.section("PrusaSlicer: config bundle")
    path = os.path.join(root, "prusaslicer", "K1C-NG-PrusaSlicer-config-bundle.ini")
    rep.check(os.path.isfile(path), "missing PrusaSlicer bundle %s" % path)
    if not os.path.isfile(path):
        return
    text = open(path, encoding="utf-8").read()
    try:
        sections, order = parse_ps_bundle(text)
    except ValueError as exc:
        rep.check(False, "PrusaSlicer bundle syntax: %s" % exc)
        return
    rep.check(True, "PrusaSlicer bundle syntax")

    sec = {name: dict(kv) for name, kv in sections.items()}
    names = set(sec)
    rep.check("presets" in sec, "PrusaSlicer bundle: [presets] section missing")
    for p in PS_PRINTS:
        rep.check("print:" + p in names, "PrusaSlicer bundle: print section %r missing" % p)
    for f in PS_FILAMENTS:
        rep.check("filament:" + f in names, "PrusaSlicer bundle: filament section %r missing" % f)
    rep.check("printer:" + PS_PRINTER in names, "PrusaSlicer bundle: printer section missing")

    # [presets] cross references.
    presets = sec.get("presets", {})
    rep.check(presets.get("print") in PS_PRINTS, "PrusaSlicer presets.print")
    rep.check(presets.get("filament") in PS_FILAMENTS, "PrusaSlicer presets.filament")
    rep.eq(presets.get("printer"), PS_PRINTER, "PrusaSlicer presets.printer")

    # ---- printer ----
    p = sec.get("printer:" + PS_PRINTER)
    if p:
        w = "PrusaSlicer printer"
        rep.eq(p.get("bed_shape"), "0x0,220x0,220x220,0x220", "%s: bed_shape" % w)
        rep.eq(p.get("max_print_height"), "250", "%s: max_print_height" % w)
        rep.eq(p.get("nozzle_diameter"), "0.4", "%s: nozzle_diameter" % w)
        rep.eq(p.get("gcode_flavor"), "klipper", "%s: gcode_flavor" % w)
        rep.eq(p.get("autoemit_temperature_commands"), "0", "%s: autoemit_temperature_commands" % w)
        rep.eq(p.get("printer_technology"), "FFF", "%s: printer_technology" % w)
        rep.eq(p.get("use_relative_e_distances"), "1", "%s: use_relative_e_distances" % w)
        rep.eq(p.get("start_gcode"), "START_PRINT EXTRUDER_TEMP=[first_layer_temperature] BED_TEMP=[first_layer_bed_temperature]",
               "%s: start_gcode" % w)
        rep.eq(p.get("end_gcode"), "END_PRINT", "%s: end_gcode" % w)
        rep.eq(p.get("pause_print_gcode"), "PAUSE", "%s: pause_print_gcode" % w)
        rep.check("M600" not in "\n".join(gcode_lines(p.get("color_change_gcode", ""))),
                  "%s: color change must not emit M600" % w)
        for k in ("start_gcode", "end_gcode", "color_change_gcode", "before_layer_gcode", "layer_gcode"):
            check_gcode_hygiene(rep, p.get(k, ""), "%s %s" % (w, k))
        rep.eq(to_float(p.get("machine_max_feedrate_x")), 600.0, "%s: machine_max_feedrate_x" % w)
        rep.eq(to_float(p.get("machine_max_feedrate_y")), 600.0, "%s: machine_max_feedrate_y" % w)
        rep.eq(to_float(p.get("machine_max_feedrate_z")), 10.0, "%s: machine_max_feedrate_z" % w)
        rep.eq(to_float(p.get("machine_max_feedrate_e")), 100.0, "%s: machine_max_feedrate_e" % w)
        rep.eq(to_float(p.get("machine_max_acceleration_extruding")), 20000.0, "%s: machine_max_acceleration_extruding" % w)
        rep.eq(to_float(p.get("machine_max_acceleration_travel")), 20000.0, "%s: machine_max_acceleration_travel" % w)
        rep.eq(to_float(p.get("machine_max_acceleration_x")), 20000.0, "%s: machine_max_acceleration_x" % w)
        rep.eq(to_float(p.get("machine_max_acceleration_y")), 20000.0, "%s: machine_max_acceleration_y" % w)
        rep.eq(to_float(p.get("machine_max_acceleration_z")), 300.0, "%s: machine_max_acceleration_z" % w)
        rep.eq(to_float(p.get("machine_max_acceleration_e")), 5000.0, "%s: machine_max_acceleration_e" % w)
        rep.eq(to_float(p.get("machine_max_acceleration_retracting")), 5000.0, "%s: machine_max_acceleration_retracting" % w)
        rep.eq(to_float(p.get("machine_max_jerk_x")), 5.0, "%s: machine_max_jerk_x = Klipper SCV 5" % w)
        rep.eq(to_float(p.get("machine_max_jerk_y")), 5.0, "%s: machine_max_jerk_y = Klipper SCV 5" % w)
        rep.eq(to_float(p.get("retract_length")), 0.8, "%s: retract_length" % w)
        rep.eq(to_float(p.get("retract_speed")), 40.0, "%s: retract_speed" % w)
        rep.eq(to_float(p.get("retract_lift")), 0.4, "%s: retract_lift (z-hop)" % w)
        rep.eq(p.get("retract_before_wipe"), "70%", "%s: retract_before_wipe" % w)
        rep.eq(p.get("default_print_profile"), '"K1C-NG 0.20mm Standard"', "%s: default_print_profile" % w)
        rep.eq(p.get("default_filament_profile"), '"K1C-NG PLA"', "%s: default_filament_profile" % w)
        # Placeholder expansion sanity.
        exp = p.get("start_gcode", "").replace("[first_layer_temperature]", "225").replace(
            "[first_layer_bed_temperature]", "55")
        rep.eq(exp, "START_PRINT EXTRUDER_TEMP=225 BED_TEMP=55", "PrusaSlicer placeholders expand in start_gcode")
        rep.check("[" not in exp and "]" not in exp, "PrusaSlicer start_gcode: no leftover placeholders")
        rep.check("M109" not in "\n".join(gcode_lines(p.get("start_gcode", ""))) and
                  "M190" not in "\n".join(gcode_lines(p.get("start_gcode", ""))),
                  "%s: start_gcode must let START_PRINT heat and wait" % w)

    # ---- prints ----
    for name, layer in PS_PRINTS.items():
        d = sec.get("print:" + name)
        if not d:
            continue
        w = "PrusaSlicer print %s" % name
        rep.eq(d.get("inherits"), "", "%s: inherits (standalone preset)" % w)
        rep.eq(d.get("compatible_printers"), '"%s"' % PS_PRINTER, "%s: compatible_printers" % w)
        rep.check(abs((to_float(d.get("layer_height")) or -1) - layer) < 0.005, "%s: layer_height" % w)
        fh = to_float(d.get("first_layer_height"))
        rep.check(fh is not None and 0.16 <= fh <= 0.26, "%s: first_layer_height %s" % (w, fh))
        rep.eq(d.get("perimeters"), "2", "%s: perimeters" % w)
        exp_layers = {0.16: ("5", "5"), 0.2: ("4", "4"), 0.28: ("4", "3")}[layer]
        rep.eq(d.get("top_solid_layers"), exp_layers[0], "%s: top_solid_layers" % w)
        rep.eq(d.get("bottom_solid_layers"), exp_layers[1], "%s: bottom_solid_layers" % w)
        rep.eq(d.get("fill_density"), "50%", "%s: fill_density (proven baseline)" % w)
        rep.eq(d.get("fill_pattern"), "grid", "%s: fill_pattern" % w)
        rep.eq(d.get("top_fill_pattern"), "monotoniclines", "%s: top_fill_pattern" % w)
        rep.eq(d.get("bottom_fill_pattern"), "monotonic", "%s: bottom_fill_pattern" % w)
        rep.eq(d.get("skirts"), "2", "%s: skirts (maps Cura skirt)" % w)
        rep.eq(d.get("skirt_distance"), "2", "%s: skirt_distance" % w)
        rep.eq(d.get("brim_width"), "0", "%s: brim_width" % w)
        rep.eq(d.get("support_material"), "0", "%s: supports off by default" % w)
        rep.eq(d.get("wipe_tower"), "0", "%s: wipe_tower" % w)
        rep.eq(d.get("gcode_label_objects"), "1", "%s: gcode_label_objects" % w)
        rep.eq(d.get("default_acceleration"), "8000", "%s: default_acceleration (proven)" % w)
        rep.eq(d.get("perimeter_acceleration"), "3000", "%s: perimeter_acceleration (proven)" % w)
        rep.eq(d.get("external_perimeter_acceleration"), "3000", "%s: external_perimeter_acceleration" % w)
        rep.eq(d.get("infill_acceleration"), "8000", "%s: infill_acceleration (proven)" % w)
        rep.eq(d.get("solid_infill_acceleration"), "8000", "%s: solid_infill_acceleration" % w)
        rep.eq(d.get("top_solid_infill_acceleration"), "2000", "%s: top_solid_infill_acceleration (proven)" % w)
        rep.eq(d.get("first_layer_acceleration"), "1000", "%s: first_layer_acceleration (proven)" % w)
        rep.eq(d.get("bridge_acceleration"), "1000", "%s: bridge_acceleration" % w)
        rep.eq(d.get("travel_speed"), "500", "%s: travel_speed (proven)" % w)
        rep.eq(d.get("max_volumetric_speed"), "0", "%s: max_volumetric_speed uses the filament value" % w)
        rep.eq(d.get("enable_dynamic_overhang_speeds"), "1", "%s: enable_dynamic_overhang_speeds" % w)
        widths = [to_float(d.get(k)) for k in ("extrusion_width", "perimeter_extrusion_width",
                                              "external_perimeter_extrusion_width", "infill_extrusion_width",
                                              "solid_infill_extrusion_width", "top_infill_extrusion_width",
                                              "support_material_extrusion_width")]
        rep.check(all(x is not None and 0.32 <= x <= 0.60 for x in widths), "%s: extrusion widths %s" % (w, widths))
        fw = to_float(d.get("first_layer_extrusion_width"))
        rep.check(fw is not None and 0.42 <= fw <= 0.56, "%s: first_layer_extrusion_width %s" % (w, fw))
        speeds = [to_float(d.get(k)) for k in ("perimeter_speed", "external_perimeter_speed", "infill_speed",
                                              "solid_infill_speed", "top_solid_infill_speed", "gap_fill_speed",
                                              "bridge_speed", "support_material_speed", "travel_speed",
                                              "first_layer_speed", "small_perimeter_speed", "max_print_speed",
                                              "overhang_speed_0", "overhang_speed_1", "overhang_speed_2",
                                              "overhang_speed_3")]
        rep.check(all(x is not None and 0 < x <= MAX_VELOCITY for x in speeds), "%s: speeds %s" % (w, speeds))
        accels = [to_float(d.get(k)) for k in ("default_acceleration", "perimeter_acceleration",
                                               "external_perimeter_acceleration", "infill_acceleration",
                                               "solid_infill_acceleration", "top_solid_infill_acceleration",
                                               "first_layer_acceleration", "bridge_acceleration")]
        rep.check(all(x is not None and 0 < x <= MAX_ACCEL for x in accels), "%s: accelerations %s" % (w, accels))
        # PLA flow: widest width x layer x fastest extrusion speed x 0.97.
        ext_speeds = [to_float(d.get(k)) for k in ("perimeter_speed", "external_perimeter_speed", "infill_speed",
                                                   "solid_infill_speed", "gap_fill_speed", "support_material_speed")]
        rep.check(all(x is not None for x in widths + ext_speeds + [fw, fh]),
                  "%s: every width, speed and layer height is numeric and present" % w)
        if all(x is not None for x in widths + ext_speeds + [fw, fh]):
            peak = max(widths) * layer * max(ext_speeds) * 0.97
            rep.check(peak <= 14.0 * 1.03, "%s: peak PLA flow %.2f mm3/s above 14 mm3/s" % (w, peak))
            first = fw * fh * (to_float(d.get("first_layer_speed")) or 0) * 0.97
            rep.check(first <= 14.0 * 1.03, "%s: first-layer PLA flow %.2f mm3/s above 14 mm3/s" % (w, first))

    std = sec.get("print:K1C-NG 0.20mm Standard")
    if std:
        for k, v in {"layer_height": "0.2", "first_layer_height": "0.2",
                     "perimeter_speed": "150", "external_perimeter_speed": "150",
                     "infill_speed": "150", "solid_infill_speed": "150",
                     "top_solid_infill_speed": "100", "gap_fill_speed": "100",
                     "first_layer_speed": "50", "bridge_speed": "35",
                     "perimeter_extrusion_width": "0.45", "external_perimeter_extrusion_width": "0.42",
                     "infill_extrusion_width": "0.42", "solid_infill_extrusion_width": "0.42",
                     "top_infill_extrusion_width": "0.42", "extrusion_width": "0.42",
                     "first_layer_extrusion_width": "0.5"}.items():
            rep.eq(std.get(k), v, "PrusaSlicer PLA 0.20 baseline mapping: %s" % k)

    # ---- filaments ----
    for name, mat in PS_FILAMENTS.items():
        d = sec.get("filament:" + name)
        if not d:
            continue
        exp = MATERIALS[mat]
        w = "PrusaSlicer filament %s" % name
        rep.eq(d.get("inherits"), "", "%s: inherits (standalone preset)" % w)
        rep.eq(d.get("compatible_printers"), '"%s"' % PS_PRINTER, "%s: compatible_printers" % w)
        rep.eq(d.get("filament_type"), mat, "%s: filament_type" % w)
        rep.eq(to_float(d.get("filament_diameter")), 1.75, "%s: filament_diameter" % w)
        rep.check(to_float(d.get("temperature")) == exp["nozzle"], "%s: temperature %s" % (w, d.get("temperature")))
        rep.check(to_float(d.get("first_layer_temperature")) == exp["nozzle_first"],
                  "%s: first_layer_temperature %s" % (w, d.get("first_layer_temperature")))
        rep.check(to_float(d.get("bed_temperature")) == exp["bed"], "%s: bed_temperature %s" % (w, d.get("bed_temperature")))
        rep.check(to_float(d.get("first_layer_bed_temperature")) == exp["bed_first"],
                  "%s: first_layer_bed_temperature %s" % (w, d.get("first_layer_bed_temperature")))
        rep.check(abs((to_float(d.get("extrusion_multiplier")) or -1) - exp["flow"]) < 0.001,
                  "%s: extrusion_multiplier %s != %s" % (w, d.get("extrusion_multiplier"), exp["flow"]))
        rep.check(abs((to_float(d.get("filament_max_volumetric_speed")) or -1) - exp["max_flow"]) < 0.01,
                  "%s: filament_max_volumetric_speed %s != %s" % (w, d.get("filament_max_volumetric_speed"), exp["max_flow"]))
        rep.eq(to_float(d.get("min_fan_speed")), float(exp["fan_min"]), "%s: min_fan_speed" % w)
        rep.eq(to_float(d.get("max_fan_speed")), float(exp["fan_max"]), "%s: max_fan_speed" % w)
        rep.eq(d.get("cooling"), "1", "%s: cooling" % w)
        rep.eq(d.get("fan_always_on"), "1", "%s: fan_always_on" % w)
        # Limits.
        rep.check(180 <= to_float(d.get("temperature")) <= NOZZLE_RATED, "%s: nozzle temp inside 180..300 C" % w)
        rep.check(180 <= to_float(d.get("first_layer_temperature")) <= NOZZLE_RATED, "%s: first layer nozzle temp inside 180..300 C" % w)
        rep.check(35 <= to_float(d.get("bed_temperature")) <= BED_RATED, "%s: bed temp inside 35..100 C" % w)
        rep.check(35 <= to_float(d.get("first_layer_bed_temperature")) <= BED_RATED, "%s: first layer bed temp inside 35..100 C" % w)
        rep.check(0.90 <= to_float(d.get("extrusion_multiplier")) <= 1.05, "%s: extrusion_multiplier inside 0.90..1.05" % w)
        rep.check(0 <= to_float(d.get("min_fan_speed")) <= to_float(d.get("max_fan_speed")) <= 100, "%s: fan speeds sane" % w)
        start_g = d.get("start_filament_gcode", "")
        check_gcode_hygiene(rep, start_g, "%s start_filament_gcode" % w)
        check_gcode_hygiene(rep, d.get("end_filament_gcode", ""), "%s end_filament_gcode" % w)
        gl = gcode_lines(start_g)
        if mat in ("ABS", "ASA"):
            rep.check(any(l.upper().startswith("M106 P3 S") for l in gl),
                      "%s: ABS/ASA starts the exhaust fan via M106 P3 (routed to fan1 on K1C-NG)" % w)
            m106 = [l for l in gl if l.upper().startswith("M106 P3 S")]
            pwm = to_float(m106[0].split()[-1][1:]) if m106 else None
            rep.check(pwm is not None and 0 < pwm <= 128, "%s: M106 P3 PWM %s outside 1..128 (moderate filtration)" % (w, pwm))
        else:
            rep.check(not any("P3" in l.upper() for l in gl), "%s: must not drive the exhaust fan" % w)
        if mat == "PLA":
            rep.eq(d.get("temperature"), "225", "PrusaSlicer PLA baseline: temperature 225")
            rep.eq(d.get("bed_temperature"), "45", "PrusaSlicer PLA baseline: bed 45")
            rep.eq(d.get("first_layer_bed_temperature"), "55", "PrusaSlicer PLA baseline: first layer bed 55")
            rep.eq(d.get("extrusion_multiplier"), "0.97", "PrusaSlicer PLA baseline: extrusion_multiplier 0.97")
            rep.eq(d.get("min_fan_speed"), "100", "PrusaSlicer PLA baseline: min fan 100")
            rep.eq(d.get("max_fan_speed"), "100", "PrusaSlicer PLA baseline: max fan 100")
            rep.eq(d.get("disable_fan_first_layers"), "1", "PrusaSlicer PLA baseline: fan off first layer")
            rep.eq(d.get("filament_max_volumetric_speed"), "14", "PrusaSlicer PLA baseline: 14 mm3/s")
        if mat == "TPU":
            rep.eq(d.get("filament_retract_length"), "0.5", "PrusaSlicer TPU: 0.5 mm retraction")
            rep.eq(d.get("filament_retract_speed"), "25", "PrusaSlicer TPU: 25 mm/s retraction")


# ---------------------------------------------------------------------------
# Private data scan
# ---------------------------------------------------------------------------

PRIVATE_PATTERNS = [
    (re.compile(r"[A-Za-z]:\\Users\\", re.I), "Windows user profile path"),
    (re.compile(r"/Users/[A-Za-z0-9_.-]+/"), "macOS user profile path"),
    (re.compile(r"/home/[A-Za-z0-9_.-]+/"), "Linux home path"),
    (re.compile(r"\bPat\s+Woodward\b", re.I), "private name"),
    (re.compile(r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b"), "private IPv4 address"),
    (re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b"), "MAC address"),
]
PRIVATE_SUFFIXES = (".json", ".ini", ".cfg", ".md", ".py", ".txt", ".bb", "")


def scan_private(rep, paths):
    rep.section("Private data scan")
    for path in paths:
        if not os.path.isfile(path):
            continue
        if path.endswith((".curaprofile", ".zip")):
            try:
                with zipfile.ZipFile(path) as z:
                    blobs = [(n, z.read(n).decode("utf-8", "replace")) for n in z.namelist()]
            except Exception:  # noqa: BLE001
                continue
        else:
            blobs = [(os.path.basename(path), open(path, encoding="utf-8", errors="replace").read())]
        for label, text in blobs:
            for rx, what in PRIVATE_PATTERNS:
                m = rx.search(text)
                rep.check(m is None, "private data (%s) in %s: %r" % (what, path, m.group(0) if m else ""))


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=None,
                    help="profiles directory (default: the repository's profiles/ next to this script)")
    ap.add_argument("--cura-resources", default=None,
                    help="optional Cura resources directory (contains definitions/fdmprinter.def.json) "
                         "to verify the Cura keys against an installed Cura")
    ap.add_argument("--docs", default=None, help="optional docs/SLICER-PROFILES.md to scan for private data too")
    args = ap.parse_args()

    root = args.root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if not os.path.isdir(root):
        print("profiles directory not found: %s" % root, file=sys.stderr)
        return 2
    rep = Report()
    print("validating K1C-NG slicer profiles in %s" % root)

    validate_cura(rep, root, args.cura_resources)
    validate_orca(rep, root)
    validate_prusa(rep, root)

    files = []
    for dirpath, _dirs, filenames in os.walk(root):
        for fn in filenames:
            files.append(os.path.join(dirpath, fn))
    docs = args.docs
    if docs is None:
        candidate = os.path.join(os.path.dirname(os.path.abspath(root)), "docs", "SLICER-PROFILES.md")
        if os.path.isfile(candidate):
            docs = candidate
    if docs:
        if os.path.isfile(docs):
            files.append(docs)
        else:
            rep.check(False, "docs file not found: %s" % docs)
    scan_private(rep, sorted(files))

    print()
    print("checks passed: %d, failed: %d, skipped: %d" % (rep.passed, len(rep.failed), len(rep.skipped)))
    for s in rep.skipped:
        print("  SKIP: %s" % s)
    if rep.failed:
        print("FAILURES:")
        for f in rep.failed:
            print("  FAIL: %s" % f)
        return 1
    print("OK: all K1C-NG slicer profile checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
