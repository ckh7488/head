"""Replay the two normal-mass 6 V scenarios from the published MuJoCo model.

Run `python -B scripts/verify_v21_simulation.py` with NumPy and MuJoCo 4.2.0.
The CAD metadata supplies the joint locations. No CAD export is performed.
"""

import json
import sys
from pathlib import Path

if __package__:
    from . import sim_v21_6axis_mujoco as sim
else:
    import sim_v21_6axis_mujoco as sim


ROOT = Path(__file__).resolve().parents[1]
# The static pose used by the original 6 V report, in degrees.
HOLD = dict(neckyaw=45.0, neckpitch=20.0, eyeyaw=25.0, eyepitch=-20.0, eyelid=58.0, jaw=18.0)


def main():
    directory = ROOT / "simulation"
    xml = (directory / "r5_v21_head_6axis_6V.xml").read_text(encoding="utf-8")
    reference = json.loads((directory / "측정-mujoco-6axis-6V.json").read_text(encoding="utf-8"))
    meta = json.loads((ROOT / "cad" / "skull_meta_v2.json").read_text(encoding="utf-8"))
    ik = sim.make_ik_solvers(meta)
    print(f"MuJoCo {sim.mujoco.__version__} (reference {reference['mujoco_version']})")
    if reference["neck_voltage_V"] != 6.0:
        raise ValueError("Expected the 6 V reference report")

    failed = False
    for key, duration, pose in (
        ("scenario_A_normal", 4.0, None),
        ("scenario_C_static_hold_normal", 1.0, HOLD),
    ):
        result, _, _ = sim.run_sim(xml, ik, duration=duration, static_cmds=pose, voltage=6.0)
        # run_sim applies the same rounding as the archived JSON report.
        if result != reference[key]:
            failed = True
            print(f"MISMATCH {key}", file=sys.stderr)
            for label, data in (("expected", reference[key]), ("actual", result)):
                print(label, json.dumps(data, sort_keys=True), file=sys.stderr)
        else:
            rms = result["axes"]["neckpitch"]["rms_Nmm"]
            print(f"MATCH {key} (neck pitch RMS {rms:.1f} N mm)")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
