"""Regenerate README.md from results/summary.json (every number in the README comes from here)."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(f"{ROOT}/results/summary.json"))
SURF = ["extreme_ice", "ice", "wet", "regular", "sticky", "glue", "extra_sticky"]
MU = {"extreme_ice": 0.01, "ice": 0.05, "wet": 0.2, "regular": 0.8, "sticky": 2.0, "glue": 3.0, "extra_sticky": 5.0}
V = ["baseline", "fsr", "resistance", "slip", "vibro", "all"]
LAB = {"baseline": "proprioception only", "fsr": "+ FSR on/off", "resistance": "+ FSR resistance",
       "slip": "+ slip (shear N)", "vibro": "+ vibrotactile", "all": "+ all tactile"}


def g(v, c, s, k):
    return S[f"{v}|{c}|{s}"][k]


def cell(v, c, s, k, fmt):
    r = S[f"{v}|{c}|{s}"]
    x = fmt.format(r[k])
    t = r.get(f"{k}_diff", [0, 0, 0, ""])[3]
    return f"**{x}**" if t == "tactile better" else f"{x} ▼" if t == "proprioception better" else x


def table(c, k, fmt):
    rows = ["| | " + " | ".join(f"{s.replace('_', ' ')}<br>μ {MU[s]}" for s in SURF) + " | all |",
            "|---|" + "---:|" * (len(SURF) + 1)]
    for v in V:
        rows.append(f"| {LAB[v]} | " + " | ".join(cell(v, c, s, k, fmt) for s in SURF + ["mean"]) + " |")
    return "\n".join(rows)


def pct(a, b):
    return f"{(a - b) / b * 100:+.0f} %".replace("-", "−")


be, ae = g("baseline", "mixed", "mean", "err"), g("all", "mixed", "mean", "err")
bd, ad = g("baseline", "mixed", "mean", "dist"), g("all", "mixed", "mean", "dist")
fbe, fae = g("baseline", "flat", "mean", "err"), g("all", "flat", "mean", "err")

videos = "\n".join(
    f"| <img src=\"media/gifs/mixed_{s}.gif\" width=\"100%\"> | **{s.replace('_', ' ')}**<br>μ = {MU[s]}<br><br>"
    f"{g('baseline', 'mixed', s, 'dist'):.1f} → {g('all', 'mixed', s, 'dist'):.1f} m |"
    for s in SURF)

faults = ["| | sensors OK | noisy | dead | distance with dead sensors |", "|---|---:|---:|---:|---:|"]
for v in V[1:]:
    faults.append(f"| {LAB[v]} | {g(v, 'mixed', 'mean', 'err'):.3f} | {g(v, 'mixed_noisy', 'mean', 'err'):.3f} | "
                  f"{g(v, 'mixed_dead', 'mean', 'err'):.3f} ▼ | {g(v, 'mixed_dead', 'mean', 'dist'):.2f} m |")
faults.append(f"| *proprioception only* | {be:.3f} | – | – | {bd:.2f} m |")
faults = "\n".join(faults)

BIB = r"""@misc{anaxolotl2026leggedtactile,
  author       = {Fay, Kehlani},
  title        = {Legged Tactile: Foot Touch Sensing for Quadruped Locomotion on Ice, Glue and Everything in Between},
  year         = {2026},
  howpublished = {Blog post / code repository, \url{https://github.com/An-Axolotl/legged-tactile}}
}"""

readme = f"""# Legged Tactile

Does a sense of touch help a quadruped walk on slippery or sticky ground? This repository adds simulated foot sensors to a Unitree A1 and compares walking policies with and without them across seven ground frictions, from extreme ice (μ = 0.01) to extra sticky (μ = 5.0).

<img src="media/gifs/mixed_glue.gif" width="100%">

*Left: proprioception only (joint encoders and IMU). Right: proprioception plus all four foot sensors. Mixed terrain, glue-like friction (μ = 3.0).*

The original 2025 code and recordings were lost. This is a re-implementation; what survived is in [`original_2025_configs/`](original_2025_configs) and [`media/original_2025/`](media/original_2025).

## Overview

Each foot can carry four sensors: a contact switch (FSR on/off), a pressure reading (FSR resistance), a slip sensor (shear force and slip speed) and a vibration sensor (foot-tip accelerometer). I trained six PPO policies in Isaac Lab with [robot_lab](https://github.com/fan-ziqi/robot_lab): proprioception only, each sensor alone, and all four together. Each policy is tested on a mixed course of stairs, rocky steps, rough ground, slopes and flat ground, with 128 robots per friction for 20 s.

## Findings

- **Touch helps when the ground has grip.** The gains come from wet to extra-sticky ground. Averaged over all seven frictions, all four sensors cut velocity-tracking error by {(be - ae) / be * 100:.0f} % ({be:.2f} → {ae:.2f} m/s) and increase distance walked by {(ad - bd) / bd * 100:.0f} % ({bd:.1f} → {ad:.1f} m).
- **A contact switch gives most of the benefit.** The one-bit sensor alone reaches {g('fsr', 'mixed', 'mean', 'err'):.2f} m/s.
- **On ice, no sensor helps.** With μ = 0.01 to 0.05 the feet cannot push hard enough to follow the command. The slip-sensor policy becomes overly cautious and walks less far than proprioception alone.
- **Dead sensors are a failure mode.** If every sensor reads "no contact", the all-sensor policy stands still ({g('all', 'mixed_dead', 'mean', 'dist'):.2f} m in 20 s). In training, no contact only happened in the air. Noisy sensors have no measurable cost.

## Results

**Tracking error on the mixed course [m/s], lower is better.** Bold: significantly better than proprioception only; ▼: significantly worse (95 % bootstrap CI over robots).

{table('mixed', 'err', '{:.2f}')}

Distance, fall rate, foot slip, sensor faults, and flat and rough terrain are in [`results/tables.md`](results/tables.md).

| proprioception only · all tactile | |
|---|---|
{videos}

## Sensor models

| sensor | per foot | model |
|---|---|---|
| FSR on/off | 1 bit | load > 3 N, 2 % bit flips |
| FSR resistance | MΩ | FSR-402: open (1 MΩ) below 0.2 N, else 150 kΩ·F<sup>−0.85</sup>, ±5 % noise |
| slip | N, m/s | shear force from PhysX friction reporting, foot speed while loaded |
| vibrotactile | log(1+‖a‖/g) | foot-tip acceleration |

Implementation: [`tactile_loco/sensors.py`](tactile_loco/sensors.py). Sensor readings are given to both the actor and the critic.

## Usage

Isaac Sim 4.5, Isaac Lab, robot_lab v2.3.2, rsl-rl 3.0.1. Tested on one RTX 4090.

```bash
git clone https://github.com/fan-ziqi/robot_lab && (cd robot_lab && git checkout v2.3.2 && pip install -e source/robot_lab --no-deps)
git clone https://github.com/An-Axolotl/legged-tactile && cd legged-tactile && export ROBOT_LAB=$PWD/../robot_lab
bash scripts/train_all.sh     # 6 policies, ~4 h (or use checkpoints/)
bash scripts/eval_all.sh      # evaluations, videos, tables and this README, ~3 h
python scripts/evaluate.py --variant all --headless --terrain mixed [--fault dead|noisy]
```

## Limitations

- One training seed per policy; confidence intervals are over robots, not training runs.
- Simulation only. The sensor models are not calibrated against hardware.
- Friction is fixed for each robot's whole run.

## Acknowledgements

Built on [Isaac Lab](https://github.com/isaac-sim/IsaacLab), [robot_lab](https://github.com/fan-ziqi/robot_lab) and [rsl_rl](https://github.com/leggedrobotics/rsl_rl). A1 model by Unitree.

## Citation

```bibtex
{BIB}
```

## License

MIT, except [`original_2025_configs/`](original_2025_configs) (derived from robot_lab, Apache-2.0).
"""
open(f"{ROOT}/README.md", "w").write(readme)
print(len(readme.splitlines()), "lines,", len(readme.split()), "words")
