# Legged Tactile

Does a sense of touch help a quadruped walk on slippery or sticky ground? This repository adds simulated foot sensors to a Unitree A1 and compares walking policies with and without them across seven ground frictions, from extreme ice (μ = 0.01) to extra sticky (μ = 5.0).

<img src="media/gifs/mixed_glue.gif" width="100%">

*Left: proprioception only (joint encoders and IMU). Right: proprioception plus all four foot sensors. Mixed terrain, glue-like friction (μ = 3.0).*

The original 2025 code and recordings were lost. This is a re-implementation; what survived is in [`original_2025_configs/`](original_2025_configs) and [`media/original_2025/`](media/original_2025).

## Overview

Each foot can carry four sensors: a contact switch (FSR on/off), a pressure reading (FSR resistance), a slip sensor (shear force and slip speed) and a vibration sensor (foot-tip accelerometer). I trained six PPO policies in Isaac Lab with [robot_lab](https://github.com/fan-ziqi/robot_lab): proprioception only, each sensor alone, and all four together. Each policy is tested on a mixed course of stairs, rocky steps, rough ground, slopes and flat ground, with 128 robots per friction for 20 s.

## Findings

- **Touch helps when the ground has grip.** The gains come from wet to extra-sticky ground. Averaged over all seven frictions, all four sensors cut velocity-tracking error by 9 % (0.62 → 0.56 m/s) and increase distance walked by 39 % (4.2 → 5.8 m).
- **A contact switch gives most of the benefit.** The one-bit sensor alone reaches 0.58 m/s.
- **On ice, no sensor helps.** With μ = 0.01 to 0.05 the feet cannot push hard enough to follow the command. The slip-sensor policy becomes overly cautious and walks less far than proprioception alone.
- **Dead sensors are a failure mode.** If every sensor reads "no contact", the all-sensor policy stands still (0.03 m in 20 s). In training, no contact only happened in the air. Noisy sensors have no measurable cost.

## Results

**Tracking error on the mixed course [m/s], lower is better.** Bold: significantly better than proprioception only; ▼: significantly worse (95 % bootstrap CI over robots).

| | extreme ice<br>μ 0.01 | ice<br>μ 0.05 | wet<br>μ 0.2 | regular<br>μ 0.8 | sticky<br>μ 2.0 | glue<br>μ 3.0 | extra sticky<br>μ 5.0 | all |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| proprioception only | 0.77 | 0.70 | 0.58 | 0.48 | 0.58 | 0.60 | 0.62 | 0.62 |
| + FSR on/off | 0.76 | **0.65** | **0.48** | **0.43** | **0.54** | 0.58 | 0.59 | **0.58** |
| + FSR resistance | 0.80 ▼ | 0.72 | 0.57 | 0.47 | 0.55 | 0.58 | 0.59 | 0.61 |
| + slip (shear N) | 0.78 | 0.74 ▼ | 0.60 | 0.47 | **0.54** | 0.57 | **0.57** | 0.61 |
| + vibrotactile | 0.78 | 0.69 | 0.57 | 0.51 | 0.58 | 0.60 | 0.62 | 0.62 |
| + all tactile | 0.78 | 0.69 | **0.49** | **0.41** | **0.51** | **0.54** | **0.53** | **0.56** |

Distance, fall rate, foot slip, sensor faults, and flat and rough terrain are in [`results/tables.md`](results/tables.md).

| proprioception only · all tactile | |
|---|---|
| <img src="media/gifs/mixed_extreme_ice.gif" width="100%"> | **extreme ice**<br>μ = 0.01<br><br>1.3 → 1.3 m |
| <img src="media/gifs/mixed_ice.gif" width="100%"> | **ice**<br>μ = 0.05<br><br>3.1 → 3.1 m |
| <img src="media/gifs/mixed_wet.gif" width="100%"> | **wet**<br>μ = 0.2<br><br>5.0 → 7.1 m |
| <img src="media/gifs/mixed_regular.gif" width="100%"> | **regular**<br>μ = 0.8<br><br>7.1 → 9.9 m |
| <img src="media/gifs/mixed_sticky.gif" width="100%"> | **sticky**<br>μ = 2.0<br><br>4.7 → 6.9 m |
| <img src="media/gifs/mixed_glue.gif" width="100%"> | **glue**<br>μ = 3.0<br><br>4.3 → 6.2 m |
| <img src="media/gifs/mixed_extra_sticky.gif" width="100%"> | **extra sticky**<br>μ = 5.0<br><br>3.9 → 6.3 m |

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
@misc{anaxolotl2026leggedtactile,
  author       = {Fay, Kehlani},
  title        = {Legged Tactile: Foot Touch Sensing for Quadruped Locomotion on Ice, Glue and Everything in Between},
  year         = {2026},
  howpublished = {Blog post / code repository, \url{https://github.com/An-Axolotl/legged-tactile}}
}
```

## License

MIT, except [`original_2025_configs/`](original_2025_configs) (derived from robot_lab, Apache-2.0).
