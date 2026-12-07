# Legged Tactile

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

**1. Touch helps whenever the ground has some grip.** From wet floors to extra-sticky ones, the robot with all four sensors follows the command more closely and covers more ground. Averaged over the mixed course, its tracking error drops by 9 % (0.62 → 0.56 m/s) and it walks 39 % further (4.2 → 5.8 m in 20 s). On flat ground the error drops by 21 %.

**2. A simple contact switch does most of the work.** The one-bit sensor alone brings the error down to 0.58 m/s, most of the way to the full set of sensors. Knowing *when* a foot lands matters more than knowing exactly how hard it pushes. The vibration sensor on its own adds nothing.

**3. On ice, no sensor can help.** With μ = 0.01 to 0.05, the feet can only push with about 0.1 to 0.5 m/s² of acceleration before they slide. That is too little to follow the command, whatever the robot knows. The force-based sensors even make things worse: the slip-sensor robot slows right down on ice (1.7 vs 3.1 m) and extreme ice (0.7 vs 1.3 m). It feels the slipping and plays it safe.

**4. When the sensors die, touch becomes a liability.** If every foot sensor reads "no contact", every tactile policy does worse than proprioception alone, and the all-sensor robot simply stands still (0.03 m in 20 s). The reason is in its training data: "no load on any foot" only ever happened when the robot was in the air, so it waits to land. Noisy sensors, on the other hand, cost nothing.

Most tactile policies also walk faster and slip a little more as a result. Only the slip-sensor policy slips less than proprioception alone.

**In short:** touch is worth adding when friction is moderate to high or changes from step to step, as long as the sensors are reliable. If they might fail, keep a proprioception-only fallback or train with sensors randomly switched off.

## Videos

The same mixed course at every friction, 32 robots per surface, walking forward at 0.8 m/s and then turning. In each clip, left is proprioception only and right is all four sensors. The green arrow is the command and the blue arrow is the robot's actual velocity. The numbers give the mean distance walked in 20 s (over 128 robots). Full-length MP4s are in [`media/videos/`](media/videos).

| proprioception only · all tactile | |
|---|---|
| <img src="media/gifs/mixed_extreme_ice.gif" width="100%"> | **extreme ice**<br>μ = 0.01<br><br>1.3 → 1.3 m |
| <img src="media/gifs/mixed_ice.gif" width="100%"> | **ice**<br>μ = 0.05<br><br>3.1 → 3.1 m |
| <img src="media/gifs/mixed_wet.gif" width="100%"> | **wet**<br>μ = 0.2<br><br>5.0 → 7.1 m |
| <img src="media/gifs/mixed_regular.gif" width="100%"> | **regular**<br>μ = 0.8<br><br>7.1 → 9.9 m |
| <img src="media/gifs/mixed_sticky.gif" width="100%"> | **sticky**<br>μ = 2.0<br><br>4.7 → 6.9 m |
| <img src="media/gifs/mixed_glue.gif" width="100%"> | **glue**<br>μ = 3.0<br><br>4.3 → 6.2 m |
| <img src="media/gifs/mixed_extra_sticky.gif" width="100%"> | **extra sticky**<br>μ = 5.0<br><br>3.9 → 6.3 m |

**Dead sensors.** Left to right: proprioception only, all tactile, and all tactile with every foot sensor reading "no contact".

<img src="media/gifs/mixed_dead_regular.gif" width="100%">

## Detailed results

<img src="media/fig_error_vs_friction.png" width="100%">

**Tracking error on the mixed course [m/s], lower is better.** **Bold** means the tactile policy is significantly better than proprioception only; ▼ means significantly worse (95 % bootstrap confidence interval over robots).

| | extreme ice<br>μ 0.01 | ice<br>μ 0.05 | wet<br>μ 0.2 | regular<br>μ 0.8 | sticky<br>μ 2.0 | glue<br>μ 3.0 | extra sticky<br>μ 5.0 | all |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| proprioception only | 0.77 | 0.70 | 0.58 | 0.48 | 0.58 | 0.60 | 0.62 | 0.62 |
| + FSR on/off | 0.76 | **0.65** | **0.48** | **0.43** | **0.54** | 0.58 | 0.59 | **0.58** |
| + FSR resistance | 0.80 ▼ | 0.72 | 0.57 | 0.47 | 0.55 | 0.58 | 0.59 | 0.61 |
| + slip (shear N) | 0.78 | 0.74 ▼ | 0.60 | 0.47 | **0.54** | 0.57 | **0.57** | 0.61 |
| + vibrotactile | 0.78 | 0.69 | 0.57 | 0.51 | 0.58 | 0.60 | 0.62 | 0.62 |
| + all tactile | 0.78 | 0.69 | **0.49** | **0.41** | **0.51** | **0.54** | **0.53** | **0.56** |

**Distance walked in 20 s on the mixed course [m], higher is better.**

| | extreme ice<br>μ 0.01 | ice<br>μ 0.05 | wet<br>μ 0.2 | regular<br>μ 0.8 | sticky<br>μ 2.0 | glue<br>μ 3.0 | extra sticky<br>μ 5.0 | all |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| proprioception only | 1.3 | 3.1 | 5.0 | 7.1 | 4.7 | 4.3 | 3.9 | 4.2 |
| + FSR on/off | **2.3** | **4.4** | **7.8** | **8.7** | **6.0** | 5.0 | **4.7** | **5.5** |
| + FSR resistance | 0.9 | 2.6 | 5.3 | **8.5** | **6.3** | **5.4** | **5.2** | **4.9** |
| + slip (shear N) | 0.7 ▼ | 1.7 ▼ | 4.3 ▼ | 7.6 | **6.0** | 5.2 | **5.0** | 4.4 |
| + vibrotactile | 1.3 | 3.2 | 5.1 | 6.6 | 5.1 | 4.6 | 4.2 | 4.3 |
| + all tactile | 1.3 | 3.1 | **7.1** | **9.9** | **6.9** | **6.2** | **6.3** | **5.8** |

**Sensor faults on the mixed course** (tracking error in m/s, averaged over surfaces). *Noisy* adds 5× the sensor noise plus 10 % false readings. *Dead* makes every sensor read "no contact".

| | sensors OK | noisy | dead | distance with dead sensors |
|---|---:|---:|---:|---:|
| + FSR on/off | 0.577 | 0.570 | 0.744 ▼ | 1.27 m |
| + FSR resistance | 0.609 | 0.612 | 0.798 ▼ | 0.11 m |
| + slip (shear N) | 0.610 | 0.615 | 0.719 ▼ | 1.82 m |
| + vibrotactile | 0.622 | 0.622 | 0.675 ▼ | 2.98 m |
| + all tactile | 0.562 | 0.570 | 0.800 ▼ | 0.03 m |
| *proprioception only* | 0.620 | – | – | 4.20 m |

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
@misc{anaxolotl2026leggedtactile,
  author       = {Fay, Kehlani},
  title        = {Legged Tactile: Foot Touch Sensing for Quadruped Locomotion on Ice, Glue and Everything in Between},
  year         = {2026},
  howpublished = {Blog post / code repository, \url{https://github.com/An-Axolotl/legged-tactile}}
}
```

MIT, except [`original_2025_configs/`](original_2025_configs), which is derived from robot_lab (Apache-2.0).
