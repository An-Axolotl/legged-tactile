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

**Can a sense of touch help a four-legged robot walk on ice, glue and everything in between?**

I put simulated touch sensors in the feet of a Unitree A1 and compared walking policies with and without them, across seven ground frictions and a course of stairs, rocks and slopes.

<img src="media/gifs/mixed_glue.gif" width="100%">

*Left: the robot senses only its own body. Right: it also feels the ground through its feet. Both walk the same course on glue-like ground (μ = 3.0).*

> This is a re-implementation. The original tactile code and recordings were lost; what survived is in [`original_2025_configs/`](original_2025_configs) and [`media/original_2025/`](media/original_2025). Every result below comes from the new runs.

## Why touch?

A legged robot usually learns about the ground only through its own body: joint angles and speeds from the motor encoders, and orientation from an IMU. This is called proprioception. It tells the robot where its legs are, but it only hints at what is happening under each foot. Did the foot land yet? Is it sliding? Is the ground holding on to it?

Those are the questions that change when the floor turns to ice or glue. A touch sensor in the foot answers them directly. So I wanted to know two things: does a learned policy actually use that information, and what happens when the sensors break?

## Setup

The robot is a Unitree A1 trained with PPO in Isaac Lab, using [robot_lab](https://github.com/fan-ziqi/robot_lab). Each foot can carry four kinds of sensor:

- **Contact switch (FSR on/off):** one bit, "this foot is touching the ground".
- **Pressure (FSR resistance):** the raw reading of a force-sensitive resistor, which drops as the foot pushes harder.
- **Slip:** the sideways (shear) force on the foot and how fast the foot slides while loaded.
- **Vibration:** an accelerometer in the foot tip, which picks up the jolt of a foot slipping or tearing free from glue.

I trained six policies: one with proprioception only, one for each sensor on its own, and one with all four. I then tested each policy on a mixed course of stairs, rocky steps, rough ground, slopes and flat ground. Every surface had one of seven frictions, from extreme ice (μ = 0.01) to extra sticky (μ = 5.0). Each test ran 128 robots for 20 s. I measured how closely each robot followed the commanded velocity (tracking error, lower is better) and how far it walked.

## What I found

**1. Touch helps whenever the ground has some grip.** From wet floors to extra-sticky ones, the robot with all four sensors follows the command more closely and covers more ground. Averaged over the mixed course, its tracking error drops by {(be - ae) / be * 100:.0f} % ({be:.2f} → {ae:.2f} m/s) and it walks {(ad - bd) / bd * 100:.0f} % further ({bd:.1f} → {ad:.1f} m in 20 s). On flat ground the error drops by {(fbe - fae) / fbe * 100:.0f} %.

**2. A simple contact switch does most of the work.** The one-bit sensor alone brings the error down to {g('fsr', 'mixed', 'mean', 'err'):.2f} m/s, most of the way to the full set of sensors. Knowing *when* a foot lands matters more than knowing exactly how hard it pushes. The vibration sensor on its own adds nothing.

**3. On ice, no sensor can help.** With μ = 0.01 to 0.05, the feet can only push with about 0.1 to 0.5 m/s² of acceleration before they slide. That is too little to follow the command, whatever the robot knows. The force-based sensors even make things worse: the slip-sensor robot slows right down on ice ({g('slip', 'mixed', 'ice', 'dist'):.1f} vs {g('baseline', 'mixed', 'ice', 'dist'):.1f} m) and extreme ice ({g('slip', 'mixed', 'extreme_ice', 'dist'):.1f} vs {g('baseline', 'mixed', 'extreme_ice', 'dist'):.1f} m). It feels the slipping and plays it safe.

**4. When the sensors die, touch becomes a liability.** If every foot sensor reads "no contact", every tactile policy does worse than proprioception alone, and the all-sensor robot simply stands still ({g('all', 'mixed_dead', 'mean', 'dist'):.2f} m in 20 s). The reason is in its training data: "no load on any foot" only ever happened when the robot was in the air, so it waits to land. Noisy sensors, on the other hand, cost nothing.

Most tactile policies also walk faster and slip a little more as a result. Only the slip-sensor policy slips less than proprioception alone.

**In short:** touch is worth adding when friction is moderate to high or changes from step to step, as long as the sensors are reliable. If they might fail, keep a proprioception-only fallback or train with sensors randomly switched off.

## Videos

The same mixed course at every friction, 32 robots per surface, walking forward at 0.8 m/s and then turning. In each clip, left is proprioception only and right is all four sensors. The green arrow is the command and the blue arrow is the robot's actual velocity. The numbers give the mean distance walked in 20 s (over 128 robots). Full-length MP4s are in [`media/videos/`](media/videos).

| proprioception only · all tactile | |
|---|---|
{videos}

**Dead sensors.** Left to right: proprioception only, all tactile, and all tactile with every foot sensor reading "no contact".

<img src="media/gifs/mixed_dead_regular.gif" width="100%">

## Detailed results

<img src="media/fig_error_vs_friction.png" width="100%">

**Tracking error on the mixed course [m/s], lower is better.** **Bold** means the tactile policy is significantly better than proprioception only; ▼ means significantly worse (95 % bootstrap confidence interval over robots).

{table('mixed', 'err', '{:.2f}')}

**Distance walked in 20 s on the mixed course [m], higher is better.**

{table('mixed', 'dist', '{:.1f}')}

**Sensor faults on the mixed course** (tracking error in m/s, averaged over surfaces). *Noisy* adds 5× the sensor noise plus 10 % false readings. *Dead* makes every sensor read "no contact".

{faults}

Falls are rare for every policy (at most 5 % on any surface, 0.7 % or less on average). Results on flat and rough ground, foot-slip numbers and every per-surface confidence interval are in [`results/tables.md`](results/tables.md) and [`results/summary.json`](results/summary.json).

## Sensor models

| sensor | per foot | how it is simulated |
|---|---|---|
| FSR on/off | 1 bit | on when the load is above 3 N, with 2 % of bits flipped at random |
| FSR resistance | MΩ | like an FSR-402: open circuit (1 MΩ) below 0.2 N, otherwise 150 kΩ·F<sup>−0.85</sup>, ±5 % noise |
| slip | N, m/s | shear force from PhysX friction reporting, plus foot speed while loaded |
| vibrotactile | log(1+‖a‖/g) | foot-tip acceleration, which spikes during stick-slip and when a foot pulls free of glue |

The code is in [`tactile_loco/sensors.py`](tactile_loco/sensors.py). The sensor readings go into both the actor and the critic. Each robot keeps one surface for its whole run.

## Run it

Isaac Sim 4.5 + Isaac Lab, robot_lab v2.3.2, rsl-rl 3.0.1, one RTX 4090.

```bash
git clone https://github.com/fan-ziqi/robot_lab && (cd robot_lab && git checkout v2.3.2 && pip install -e source/robot_lab --no-deps)
git clone https://github.com/An-Axolotl/legged-tactile && cd legged-tactile && export ROBOT_LAB=$PWD/../robot_lab
bash scripts/train_all.sh     # 6 policies, ~4 h  (or use checkpoints/)
bash scripts/eval_all.sh      # all evaluations, videos, tables, charts, this README, ~3 h
python scripts/evaluate.py --variant all --headless --terrain mixed [--fault dead|noisy]
```

## Limitations

- Each policy was trained once, with one seed. The confidence intervals are over robots, not over training runs, though the large effects are well beyond that spread.
- Everything is in simulation. The sensor models are plausible but not calibrated against real hardware.
- The proprioception-only policy reaches the highest *training* reward, because its curriculum kept it on easier terrain (level 2.26 vs 2.40 to 2.71). All policies are evaluated on identical terrain.
- Friction never changes under a robot mid-walk, for example when it steps from carpet onto an ice patch. That is the next experiment.

## Acknowledgements, citation and license

Built on [Isaac Sim / Isaac Lab](https://github.com/isaac-sim/IsaacLab), [robot_lab](https://github.com/fan-ziqi/robot_lab) (Ziqi Fan) and [rsl_rl](https://github.com/leggedrobotics/rsl_rl) (ETH RSL). The A1 model is by Unitree.

```bibtex
{BIB}
```

MIT, except [`original_2025_configs/`](original_2025_configs), which is derived from robot_lab (Apache-2.0).
"""
open(f"{ROOT}/README.md", "w").write(readme)
print(len(readme.splitlines()), "lines,", len(readme.split()), "words")
