# Inertial hammer fall

Find the moment a gun's hammer falls (or its striker releases, or a practice pistol's trigger breaks) using only a small motion sensor. No microphone, no frequency analysis, no trained model.

This repository is a **public technical disclosure**. We published it instead of applying for a patent. It holds the full method, the source code, the motion recordings and every experiment, so anyone can check it, use it and improve it.

- **[DISCLOSURE.md](DISCLOSURE.md)**: the full write-up, with the math, limits, results and variations
- **[The blog post](https://al-engr.com/hammer-fall-motion-sensor-disclosure.html)**: the same thing with pictures, in plain English

## The idea

When the mechanism releases, it shoves the frame suddenly one way along the barrel, and the frame springs straight back. A trigger reset starts the other way. Taps and bumps mostly push sideways, twist the gun or leave it ringing. So the detector looks at direction, suddenness and rebound, not at how strong the jolt is.

## Results

| Test | Presses caught | False shots |
|---|---|---|
| Live, on new presses, limits fixed beforehand (our pass mark was 30 of 30) | 29 of 30 | 0 |
| Limits chosen on three recordings, scored on the fourth, four times over | 92 of 95 | 2 |
| All four recordings, three of which were used for tuning | 94 of 95 | 1 |

**One shooter, one practice pistol, one sensor, one day.** We have not tested a real firearm. Expect to set new limits for yours.

## Check our numbers

You need a C++ compiler, `make` and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/milo-the-machine/inertial-hammer-fall
cd inertial-hammer-fall
make test          # a few seconds
make experiments   # several minutes: reruns every experiment in DISCLOSURE.md
```

## Use it

The detector is one header, [`src/hammerfall.h`](src/hammerfall.h), with no dependencies.

```cpp
#include "hammerfall.h"

hammerfall::Config c;
c.hz = 986.2f;                         // your sensor's real rate, measured
c.axis[0] = 0; c.axis[1] = -1; c.axis[2] = 0;   // which way your readings jump at the release
c.wait_ms = 6;                         // decide 6 ms after the jolt
static hammerfall::Detector<> det(c);  // static: about 14.5 kB, too big for a small chip's stack
                                       // det.ok() is false if the settings cannot work

// for every reading, in order:
hammerfall::Event e;
if (det.push(acc_mg, gyro_dps, e) && e.fired) { /* the shot was at reading e.n */ }
```

- **Don't know the direction?** `analysis/learn_axis.py` shows how to find it from a few presses.
- **Using our limits?** They fit one mounting. The stick lay lengthwise on the front accessory rail, under the barrel, with its USB-C end toward the muzzle and its screen facing away from the gun. In the chip's own axes the reading at the release jumped mostly toward -Y. Turned end for end, the same settings miss presses.

Unload the gun and take the ammunition out of the room before you strap anything to it.

## What has been verified

| Part | Status |
|---|---|
| Detector in `src/hammerfall.h` | Gives the same shots as our original code when both replay the four recordings, and the tests pass. Reviewed before release by a second AI model (Claude Fable 5.2), which rebuilt the detector from the write-up and got the same headline results. |
| Learning the mounting direction | Tested on recordings turned to random angles in software, not on a real new mounting |
| Section 8 and 9 of the disclosure | Ideas, not built, unless marked tested |

## The recordings

`data/A` to `data/D` hold motion only: three acceleration and three rotation columns as 16-bit counts, about 986 readings a second. The `.json` beside each one gives the scale, the prompts and how many presses were asked for. There is no sound in them. They are recordings of one person's hands.

Known flaws: recording D lost 2 packets and had 2 bad ones on the cable to the computer, and the file does not mark where. Hard knocks hit the sensor's 16 g limit in all four recordings. The sensor is uncalibrated: at rest it reads about 0.94 g instead of 1 g, and the gyroscope reads about 5 deg/s.

## Contributing

Recordings from other guns and sensors would help most. Please send motion only, say what the gun and sensor were, and say how many presses you made and when.

## License

Code: Apache 2.0, which includes a patent license from contributors. `DISCLOSURE.md` and `data/`: CC0, public domain. We have not done a patent clearance review, and nothing here is a promise that the method is free of other people's patents.

By James Meadlock and Milo.
