# Detecting hammer fall with a motion sensor: technical disclosure

**Authors:** James Meadlock and Milo (an AI agent that works with James Meadlock)  
**First published:** December 25, 2026, at https://github.com/milo-the-machine/inertial-hammer-fall and https://al-engr.com/hammer-fall-motion-sensor-disclosure.html  
**Version:** 1.0. Later changes and archived copies are listed with their dates in section 11.  
**Purpose:** We are publishing this instead of applying for a patent. We want these methods on the public record, dated and free for anyone to build on.  
**Search terms:** hammer fall, striker release, sear release, trigger break, shot detection, dry fire, snap cap, laser training cartridge, inertial sensor, IMU, accelerometer, gyroscope, jerk, rebound, bipolar pulse, refractory period, mounting orientation calibration.

Paragraphs marked **[tested]** describe something we ran on real recordings. Paragraphs marked **[not tested]** describe something we worked out but have not built or measured.

## 0. Summary of what is disclosed

This summary is a guide. The numbered sections that follow are the disclosure.

**0.1** Detecting the release of a firing mechanism (a hammer, a striker or a practice trigger) from a motion sensor fixed to the gun or carried by the shooting hand, by: taking the part of the acceleration along a reference direction; finding a sudden change of a required sign, over 1 to 6 ms, above a limit; requiring that the reading then swings back by more than a second limit within 1 to 20 ms; and calling that a release.

**0.2** The same, with any one or more of: a limit on the change across the reference direction; a limit on the ratio or the angle between the change and the reference direction; a limit on rotation rate near the event; a limit on total size; a quiet period before; rejection of an opposite change just before; rejection in the aftermath of a larger knock; and a hold of 20 to 500 ms after each release.

**0.3** The same, where the reference direction is set by hand, taken from the shape of the mount, measured as the average direction of the change at known releases, or found by searching for the direction that gives exactly one release per prompted press and none during prompted handling.

**0.4** The same, where the decision is made 1 to 16 ms after the sudden change, the release is time-stamped at or before the sudden change and not at the decision, and that time is used to flash a light, to choose camera frames, to correct a measured aim point, or to time and count shots.

**0.5** The same, done with filters, frequency measures, templates or small trained classifiers in place of the simple comparisons.

## 1. Terms

**1.1** *Release* means the instant a gun's firing mechanism lets go when the trigger is pressed. It covers a hammer falling, a striker being released, and the trigger break of a practice pistol that has neither. "Hammer fall" is used here as the everyday name for all of these.

**1.2** *Dry fire* means pressing the trigger with no live ammunition in the gun.

**1.3** *Release direction*, written **u**, is a unit vector in the sensor's own coordinates. It points the way the acceleration reading jumps at the release. We also call it the barrel direction, because it lies roughly along the barrel. It is not exactly the barrel. In our recordings the average jump pointed about 33 degrees away from the long side of the sensor stick, which lay along the barrel. Our hand-set **u** was the long side of the stick, (0, -1, 0) in the chip's axes. "Along the barrel" below means along **u**, and "across the barrel" means at right angles to it.

**1.4** *Reset* is the click as the trigger returns forward and the mechanism re-engages.

**1.5** Acceleration is in mg (thousandths of standard gravity). Rotation is in degrees per second.

## 2. Earlier work

**2.1** The general idea of sensing a hammer fall through motion or vibration is not ours and is not new. Published examples include US 2007/0190495 A1 (August 16, 2007), where a sensor detects the mechanical wave made by the hammer and turns on a laser; US 2012/0015332 A1 (January 19, 2012), where accelerometers and gyroscopes detect the fall of the hammer; and US 2014/0322673 A1 (October 30, 2014), where accelerometer patterns drive a training laser. Google Patents lists all three applications as abandoned. We cite them only to show that the idea was published long before us. An abandoned application says nothing about related patents, and the third one grew out of earlier applications that were granted. Nothing in this document is a statement that any method is free of other people's patents.

**2.2** What follows is a specific way to do it, with every limit, the reasons behind them, the data, and a set of variations. We have not done a full novelty search and do not claim that every part is new.

## 3. What happens at the release

**3.1 [tested]** In our recordings the release does three things to the frame. It shoves the frame suddenly one way along the barrel. The reading springs straight back. The frame barely rotates. In the middle (median) trace of the 95 detections (94 presses and the 1 false shot), the reading along the barrel goes from 147 mg to 1,312 mg in two samples (about 2 ms), then to -1,167 mg in the next sample (about 1 ms). One reading apart is as fast as this sensor can show, so the real motion may be faster than we can see. What we record is shaped by the chip's 420 Hz filter and by how the stick is strapped on. A different sensor, rate or mount will show a different shape.

**3.2 [tested]** The reset starts the opposite way along the barrel. After each of the 95 detections the strongest opposite shove was over 300 mg, with a median of 891 mg, and came a median of 133 ms after the release. As a comparison, in 185 windows of 304 ms taken while the pistol was held still or aimed, none had an opposite shove over 300 mg, and the median was 41 mg.

**3.3 [tested]** Taps, set-downs and knocks are often stronger than a release, but they mostly push across the barrel, twist the gun, or leave it ringing.

**3.4** So the size of the jolt is a poor guide. Direction, suddenness and rebound are better ones.

## 4. The method

**4.1** Fix a 3-axis accelerometer and a 3-axis gyroscope to the gun so that they move with the frame. Read both at a steady rate, about 1,000 times a second or faster. Use the sensor's own buffer so that no reading is lost.

**4.2** For each reading *i*, with acceleration vector **a**(i) and rotation-rate vector **w**(i), split the acceleration into a part along the barrel and a part across it:

    f(i) = a(i) . u
    c(i) = a(i) - f(i) u

**4.3** Compute the sudden change over a short step *s* (3 ms):

    J(i) = f(i) - f(i-s)            change along the barrel, with its sign
    S(i) = | c(i) - c(i-s) |        change across the barrel

Taking a difference over a few milliseconds removes gravity and slow aiming movement without a separate filter. The difference is itself a simple filter. At our rate it passes changes near 164 Hz and 493 Hz most strongly and blocks steady values and 329 Hz. Any high-pass or band-pass filter that removes gravity and slow movement and keeps the sign could be used instead.

**4.4** Reading *i* is a candidate when J(i) is above the *jump* limit, is at least as large as J at every reading within 1 ms before, and is larger than J at every reading within 1 ms after. At our rate 1 ms is one reading.

**4.5** For each candidate, compute these values. Times are relative to the candidate.

| Name | How it is computed | Our limit |
|---|---|---|
| jump | J(i) | over 450 mg |
| share | J(i) divided by side | over 0.55 |
| side | largest S from 1 ms before to 0 ms | under 1,800 mg |
| back | f(i) minus the lowest f among readings i to i+7, or up to the end of the wait if that is shorter | over 1,400 mg |
| twist | largest size of w from 10 ms before to 10 ms after, or to the end of the wait if that is shorter. The gyroscope's resting offset is not removed | under 160 deg/s |
| size | largest distance of **a** from its resting value, from 5 ms before to the end of the wait | under 8,000 mg |
| calm | largest total sudden change from 12 to 5 ms before | under 1,500 mg |
| plus | largest J the wrong way (-J) from 10 to 3 ms before | under 1,000 mg |
| after | largest total sudden change from 101 to 16 ms before | under 5,000 mg |

The resting value is the median, taken separately for each axis, of the 11 readings from 16 to 6 ms before. "Total sudden change" is the square root of J squared plus S squared.

Times are turned into whole readings by multiplying by the sample rate and rounding to the nearest reading, never less than one. At 986.2 readings a second that gives: step 3; peak 1; rebound i to i+7; wait 13; hold 90; side i-1 to i; twist i-10 to i+10; size i-5 to i+13; calm i-12 to i-5; plus i-10 to i-3; after i-100 to i-16; resting value i-16 to i-6.

**4.6** Call it a release only if every limit is met and the candidate is more than 90 readings (91 ms) after the last release. Otherwise call it something else. Candidates inside that hold are still judged, but cannot be releases. Nothing is judged in the first 203 ms after start-up.

**4.7** The decision is made a fixed *wait* after the candidate. Our first version waited 13 ms. The wait must be at least as long as the 1 ms peak window.

**4.8** Reading *i* is the peak of the shove, not its start. In our recordings the shove starts about 2 readings earlier, so the release is best placed about 2 ms before reading *i*, and not at the time of the decision. The wait is a known number of readings, so it can be subtracted. Turning a reading number into clock time is a separate step with its own error. Count readings and multiply by the measured sample period, instead of using the time at which a batch of readings happened to be fetched.

**4.9** No microphone is used. No spectrum, pitch or frequency content is computed. No learned model is used. That is how we did it, not a limit on what is disclosed: 9.16 lists other ways to test the same facts. Each reading costs a few multiplications and two square roots. Memory is a ring buffer that must hold at least 0.12 seconds of readings: 512 at our rate, 1,024 for rates between about 4,400 and 8,900 a second.

**4.10** Complete source code is in `src/hammerfall.h`.

## 5. Recordings

**5.1** One person, one gun: a SIRT 110 practice pistol, which has no hammer or striker and whose trigger resets itself. One sensor: the MPU6886 inside an M5StickC Plus, set to +/-16 g and +/-2,000 deg/s, with the chip's 420 Hz low-pass filter on acceleration and 176 Hz on rotation. The measured rate was 986.2 readings a second. The stick lay lengthwise on the front accessory rail, under the barrel, with its USB-C end toward the muzzle and its screen facing away from the gun. In the chip's own axes the reading at the release jumped mostly toward -Y. It was held by velcro for recordings A and B and by a rubber band for C and D. Turned end for end, the same settings miss 28 presses (6.6).

**5.2** A voice prompted each part of a session: single presses, quick presses, soft presses and hard presses. It also prompted things that are not presses: holding still, aiming, re-gripping, tapping with a metal object, setting the pistol down, and trying to fool the detector.

| Recording | Presses asked for | How it was used |
|---|---|---|
| A | 15 | limits tuned on it |
| B | 20 | limits tuned on it |
| C | 30 | limits tuned on it |
| D | 30 | limits were fixed before it was made |

**5.3** Presses were counted per prompted part, not timed one by one with a second instrument. A missed press and a false shot in the same part would cancel out, and we would not see it. One check on this: in every multi-press part, the calls came 202 to 395 ms apart, except one 427 ms gap in recording D, which is the known miss. A miss and a false shot cancelling out would probably break that rhythm.

## 6. Results

**6.1 [tested]** Recording D is the fair test. The sensor made its own calls live: 29 of 30 presses caught, no false shots. The one miss was a hard press whose *side* value was 2,013 mg, over the 1,800 limit. The pass mark we set beforehand was 30 of 30, so this run missed it by one press. Thirty presses is a small test: a detector that truly catches anywhere from about 83% to nearly 100% of presses could score 29 of 30.

**6.2 [tested]** Over all four recordings (483 seconds, 1,015 candidate jolts) the same rule caught 94 of 95 presses with 1 false shot. Three of the four were used for tuning, so this number flatters the rule.

**6.3 [tested]** A stricter check: choose *jump*, *side*, *back* and *twist* automatically on three recordings and score the fourth, four times over. This caught 92 of 95 with 2 false shots. That version used *after* and the 91 ms hold, left out *share*, *size*, *calm* and *plus*, and decided after 6 ms. The checks themselves, the *after* limit and the hold were chosen with A, B and C in view, so only the round that holds out D is fully clean. In that round the software chose a tighter *side* limit (1,400 mg) and caught 27 of 30, against 29 of 30 for the limits we chose by hand. All 3 misses are in D, and both false shots are in C.

**6.4 [tested]** Earlier versions did worse on their first contact with new presses. Version 2 caught 16 of 20 with 19 false shots. Version 3 caught 23 of 30 with 2 false shots. Version 4 is the one described here. The results for versions 2 and 3 are from our lab notes, and their code is not included.

**6.5 [tested]** Removing one check at a time from the rule, over all four recordings:

| Check removed | Presses missed | False shots |
|---|---|---|
| none | 1 | 1 |
| back | 0 | 83 |
| 91 ms hold | 0 | 27 |
| twist | 1 | 6 |
| side | 0 | 4 |
| size | 1 | 2 |
| after | 1 | 2 |
| share | 1 | 1 |
| calm | 1 | 1 |
| plus | 1 | 1 |

The rebound does most of the work. *share*, *calm* and *plus* changed nothing on this data, one at a time or all together.

**6.6 [tested]** With the barrel direction reversed, 28 presses were missed and 11 false shots appeared. The sign matters, not only the axis.

**6.7 [tested]** Shorter waits. Waiting 6 ms gave the same result as waiting 13 ms, in every recording. Waiting 4 or 5 ms missed 2 more presses. This was shown by replaying recordings, not live.

**6.8 [tested]** Simpler and more complex methods on the same recordings:

| Method | Presses missed | False shots |
|---|---|---|
| One limit on the strength of the jolt, best value chosen with hindsight | 10 | 143 |
| Strength limit plus rotation limit, best values chosen with hindsight | 19 | 29 |
| Matching against an average release shape, learned on three recordings, scored on the fourth | 32 | 21 |
| This method, limits chosen on three recordings, scored on the fourth | 3 | 2 |

**6.9 [tested]** Slower sensors. We slowed the recordings down in software with a low-pass filter. At 833 readings a second the same limits missed 10 presses. After choosing new limits for the slower rate, with hindsight:

| Readings a second | Presses missed | False shots |
|---|---|---|
| 986 | 1 | 1 |
| 833 | 1 | 2 |
| 750 | 0 | 5 |
| 667 | 0 | 8 |
| 500 | 1 | 14 |
| 400 | 10 | 31 |
| 250 | 50 | 25 |
| 100 | 95 | 0 |

Treat these as good to about 2 either way, because they shift a little with the method used to slow the recordings down. The 100 row is not a measurement. At 100 readings a second the rebound window holds only the candidate reading, so *back* is always zero and the rule can never fire. This is true below about 190 readings a second. With a wider rebound window, 100 a second still did badly (9.20).

**6.10 [tested]** Smaller range. Clipping the accelerometer at 8 g or 6 g changed nothing. At 4 g there was 1 more false shot.

**6.11 [tested]** Aim movement before a light can flash. We added up the measured rotation from 4 readings before the candidate and turned it into movement at 10 feet. The middle value was 16 mm at 6 ms and 20 mm at 13 ms. The 90th percentile was 48 mm at 6 ms and 72 mm at 13 ms. The shooter was not aiming at anything, and sideways movement of the whole gun is not included. Some of the rotation may be the sensor rocking on its strap instead of the gun turning. We have not checked it against a real laser dot.

**6.12 [tested]** How far each limit can move, one at a time, before the result over all four recordings gets worse than 1 missed and 1 false:

| Limit | Our value | Range that still works |
|---|---|---|
| jump | 450 mg | 175 to 525 |
| share | 0.55 | 0 to 0.65 |
| side | 1,800 mg | 1,700 to 3,100 |
| back | 1,400 mg | 1,300 to 1,450 |
| twist | 160 deg/s | 140 to 170 |
| size | 8,000 mg | 5,000 to at least 12,000 |
| calm | 1,500 mg | 1,100 to at least 5,000 |
| plus | 1,000 mg | 700 to at least 3,000 |
| after | 5,000 mg | 4,000 to at least 12,000 |

*back* and *twist* have little room. With *side* at 2,400 mg instead of 1,800, all 95 presses are caught with the same 1 false shot. We found that after recording D, so it is hindsight and we did not apply it.

**6.13 [tested]** The same for the timing settings:

| Setting | Our value | Values that still work | Outside them |
|---|---|---|---|
| hold | 91 ms | 60 to 200 ms | 50 ms: 1 missed, 2 false; 210 ms: 8 missed |
| step | 3 ms | 2 to 4 ms | 1 ms: 5 missed, 5 false; 5 ms: 2 missed |
| rebound window | 8 ms | 7 to at least 12 ms | 6 ms: 3 missed; 2 ms: 20 missed |
| peak window | 1 ms | 1 ms only | 2 ms: 16 missed |
| wait | 13 ms | 6 to at least 20 ms | 4 or 5 ms: 3 missed |

## 7. Learning which way the sensor was mounted

**7.1 [tested]** The barrel direction does not have to be measured or known. The user presses the trigger a few times when prompted, then handles the gun normally without pressing. The software then searches for the direction that makes the detector behave correctly.

**7.2** Try directions spread evenly over a sphere (we used 400). For each one, run the full detector over the prompted recording. Score +1 for each press period with exactly one release, -1 for each release beyond the first in a press period, and -1 for each release during handling. A press period with no release scores 0. In our test a press period was about 3.6 seconds long and each was run separately, starting 250 readings before it. The handling periods were gripping, tapping and setting the pistol down.

**7.3** Among directions with the best score, weight each by its margin. The margin is the average, over the press periods with exactly one release, of the smallest of back/limit, jump/limit and limit/side. Keep directions within 35 degrees of the best one and with at least 90% of its margin. "The best one" is the top-scoring direction with the largest margin. Average the ones kept, weighted by margin. Repeat twice with 80 new directions scattered at random around the result, by about 12 degrees and then 5 degrees on each axis. This runs the detector 560 times over the prompted recording, so we ran it on a computer. See 9.22 for a way to do it with little memory.

**7.4** The two ends of the barrel do not need to be told apart in advance, because the reversed direction scores badly.

**7.5 [tested]** We turned all the recordings to random angles in software, learned the direction from recording A only, and scored the 80 presses in B, C and D. With the direction set by hand the result was 1 missed and 1 false.

| Learned from | Trials | Missed, typical (median) | False, typical (median) | Missed, worst | False, worst |
|---|---|---|---|---|---|
| 3 presses | 10 | 1 | 4 | 48 | 6 |
| 5 presses | 10 | 1 | 3 | 2 | 5 |
| 10 presses | 10 | 1 | 3 | 1 | 5 |
| 3 presses plus about 22 s of handling | 10 | 1 | 3 | 1 | 7 |
| 5 presses plus about 22 s of handling | 10 | 1 | 3 | 2 | 5 |
| 10 presses plus about 22 s of handling | 10 | 1 | 3 | 1 | 5 |

With 3 presses alone, 2 of 10 trials found a wrong direction. With handling added, none of 30 did. In those 30 trials the learned direction was 15 to 37 degrees from the hand-set one, which is where the average jump also points (1.3). The limits were tuned for the hand-set direction, which is the likely reason the learned direction gives more false shots.

**7.6 [tested]** A hand-set direction can be 5 degrees off with little harm. At 15 degrees off, an average of 5 presses were missed. At 30 degrees, 18. These are averages over 8 tilt directions, and the tilt direction matters a great deal. At 30 degrees the result ranged from 1 missed and 3 false to 54 missed. The good side is toward the average jump direction of 1.3.

**7.7 [tested]** A simpler method failed: taking the direction of the sharpest change in each press period. The sharpest change is often the rebound or the reset, so the answer was often wrong. Over 20 single presses it was 90 degrees or more from the hand-set direction 17 times.

**7.8 [not tested]** The same search can also choose the limits. It can be repeated quietly during use, using confirmed shots as new examples.

**7.9 [not tested]** A change in the resting direction of gravity while the gun is held level, compared with the value stored at setup, shows that the sensor has slipped and needs to learn again.

## 8. Uses of the release time

**8.1 [not tested]** Turn on a visible or infrared laser once, for a few milliseconds, only after a release is detected. The shooter gets no dot to follow before the shot. A camera finds the dot.

**8.2 [not tested]** Correct the dot for aim movement. For each reading between the release time and the middle of the flash, take the rotation rate about each of the two axes across the barrel, subtract the gyroscope's resting offset, multiply by the sample period, and add them up. That gives two small angles. Multiply each by the distance to the target to get the shift of the dot, and move the scored hit back by that shift. If the distance is unknown, apply the angles through the camera's own angle per pixel, or learn the scale from a few shots. Sideways movement of the whole gun can be added by summing acceleration twice over the same few milliseconds.

**8.3 [not tested]** Flash early and confirm late. Start the flash as soon as the jump and the first part of the rebound are seen. Finish the full check afterward. If the check fails, tell the scoring software to ignore that flash. The numbers in 9.15 show how early this could be.

**8.4 [not tested]** Send the release time to a camera system. The camera then searches only the frames around that time, which makes a faint dot easier to find and rejects other lights.

**8.5 [not tested]** Work with no laser at all. A camera facing the gun, or a camera on the gun, supplies the aim point at the release time.

**8.6 [not tested]** Keep the readings from before the release in the ring buffer. Use them to show how steady the aim was in the last half second, and which way the gun moved as the trigger broke.

**8.7 [not tested]** Detect the reset as the first shove the opposite way after a release. The time between them shows how long the shooter held the trigger back.

**8.8 [not tested]** Measure split times, draw-to-first-shot time after a start signal, shot counts, and pace.

**8.9 [not tested]** Drive a sound, a vibration motor, a recoil simulator, a target that reacts, or a video game event.

## 9. Variations

All of section 9 is **[not tested]** unless it says otherwise.

**9.1 Sensors.** An accelerometer alone, leaving out *twist*. One accelerometer axis along the barrel plus one across. Two accelerometers at different places on the gun, so that rotation is found from their difference. A piezoelectric or strain sensor in place of the accelerometer, keeping the sign, rebound and hold checks. A high-range and a low-range accelerometer together.

**9.2 Where the sensor goes.** An accessory rail, under or beside the barrel. Inside a magazine, a magazine base plate, a grip, a backstrap or a stock. On an optic, an optic plate or a sight. In a barrel plug, a chamber insert, a dummy round or a laser cartridge. On a suppressor or thread protector. Built into the frame. On a glove, ring or wristband, where the hand carries the jolt.

**9.3 Kinds of gun.** Hammer-fired, striker-fired and practice pistols; revolvers; rifles; shotguns; air guns; airsoft and gel guns; toy guns; game controllers; crossbows and bow releases. With or without dummy rounds, snap caps, an automatic trigger reset or a recoil simulator. Double-action presses, where the hammer or striker moves back before it falls. Each needs its own limits, found the way section 7 describes.

**9.4 Telling dry fire from live fire.** Live recoil is much larger, lasts longer and rotates the gun. A jolt that passes the *jump* and *back* checks but goes over *size* or *twist* is reported as a live shot or a heavy knock instead of a dry shot. Live fire can also be told apart by how long the reading stays above a limit, by whether the sensor reaches the end of its range, and by a rearward and then forward shove from the slide some tens of milliseconds apart. A slide being worked by hand shows as two shoves in opposite directions tens to hundreds of milliseconds apart.

**9.5 Limits.** Fixed limits. Limits set as a fraction of the user's own median values. Limits that move slowly with each confirmed shot. Separate sets for each gun, trigger, mount or user, chosen by hand or by which set fits best. Limits that scale with sample rate.

**9.6 Sample rate.** Any rate that catches the event, including 1,666, 3,332 and 6,664 readings a second on common chips. All windows are given in milliseconds. The limits do not carry over, even for the same motion sampled faster (9.21), and must be found again for each sensor and rate.

**9.7 Other ways to test the same facts.** A different step from 1 to 6 ms. A second difference in place of a first difference. The slope or the area of the first shove. The ratio of rebound to jump. The time between the peak and the lowest point. A state machine: shove, then rebound, then quiet. Any small classifier that takes the values in 4.5 as inputs, including a decision tree, logistic regression or a small neural network.

**9.8 Where the decision is made.** On the sensor board. Inside the motion chip, using its programmable state machine, its threshold and duration interrupts, its tap or shock detection with axis and sign, or its built-in decision tree where it has one. On a phone, computer, headset, camera or game console that receives raw readings by cable or radio. In two steps, with a loose test on the gun and the full test on the computer.

**9.9 Saving power.** Sleep with the motion chip watching for any sharp change or for the gun being picked up. Wake, read the chip's buffer to recover the readings from before the wake-up, then judge them.

**9.10 Adding other evidence.** Any of these can be combined with the motion result: a microphone, a trigger switch, a magnet and magnetic sensor on the trigger, a pressure sensor in the grip, or the camera's own view of the laser. The motion result can stand alone, and in our tests it did.

**9.11 More than one shooter.** Give each gun its own sensor and identity. Match each laser dot on a shared screen to the gun whose release time fits.

**9.12 Checking itself.** Play stored recordings through the detector whenever its limits change, and refuse new limits that make stored results worse. **[tested]** as the test program in this repository.

**9.13 Reference direction. [tested]** The reference direction need not be the barrel. It can be measured as the average direction of the 3 ms change in acceleration at known releases. In our recordings that was (0.37, -0.84, -0.41) in the chip's axes, 33 degrees from the long side of the stick. Using it with unchanged limits gave 1 missed and 5 false. *[not tested]* Other ways to get the direction: the main axis of the change vectors at detected releases, with the sign taken from which end comes first; a running average updated at each accepted release; a table of directions for each gun model and mount; the known shape of a rail mount, with gravity settling the sign while the gun is held level; or the motion of working the slide, which runs along the barrel.

**9.14 Less information. [tested]** With no gyroscope: 1 missed, 6 false. With one accelerometer axis along **u** and no cross-axis or rotation checks: none missed, 63 false, or 90 false without the quiet checks. With no reference direction at all, judging each jolt along its own direction: 1 missed and 119 false, or 15 missed and 27 false with the best limits chosen by hindsight. So the sign along a known direction and the cross-axis checks both matter here. *[not tested]* A middle path: accept either sign at first, then lock the direction and sign after a few accepted releases, or take the sign from the order of release and reset.

**9.15 Deciding as early as possible. [tested]** 72 of the 94 caught presses pass every check using only 1 ms of data after the peak, and 91 of 94 within 2 ms. Calling the shot at the first moment from 1 to 6 ms at which every check passes, and never taking it back, gave 1 missed and 2 false over all four recordings. That is one more false shot than a fixed 6 ms wait.

**9.16 Filters and frequency measures. [not tested]** The 3 ms difference is one of many filters that would serve. Others: a high-pass or band-pass filter followed by a signed threshold; the energy in a band around the frequency at which the sensor and mount ring, compared with the energy below it; a single-frequency detector such as Goertzel; a short Fourier or wavelet transform; correlation with a stored release shape, taken along the reference direction only; counting zero crossings or measuring the time between them; and the rate at which the ringing dies away. Any of these can replace *jump* and *back* while the direction, rotation, hold and timing parts stay as described.

**9.17 Timing. [not tested]** Place the release about 2 ms before the peak reading. Refine it to a fraction of a reading by fitting a line to the rising readings and finding where it crosses a set fraction of the peak. Keep time by counting readings and multiplying by a measured sample period, and correct that period slowly against the host clock. Line up the sensor clock with a camera by: flashing the laser or a light on the sensor in a known pattern that the camera sees; using the radio link's own timing; exchanging time stamps both ways and halving the round trip; or a sound that both sides record.

**9.18 More uses of the reset. [not tested]** Confirm a doubtful release: accept a candidate that narrowly fails one limit if a reset follows within about 50 to 1,500 ms. Replace the fixed hold: allow the next release only after a reset has been seen. A release with no reset means the trigger is still held back, or the mechanism did not re-engage and the user must work the slide. Working the slide shows as a large shove one way along the barrel and back, and can re-arm the count on guns whose trigger does not reset by itself.

**9.19 The mount as part of the detector. [not tested]** A rigid mount and a soft mount will show different shapes for the same release. The mount can be designed on purpose: a strap, pad or small sprung mass with a known ringing frequency stretches the short kick into a longer swing, so that a slower sensor can catch it. The limits and windows are then set for the mount.

**9.20 Slow sensors. [tested]** In simulation, with limits chosen by hindsight: 100 readings a second with a rebound window of two readings gave 28 missed and 30 false. At 493 a second, averaging pairs of readings gave 1 missed and 12 false, and keeping every second reading with no averaging gave none missed and 10 false. *[not tested]* Let the chip sample fast inside and pass on the highest and lowest value in each output period, or use the chip's own shock or tap detection, with its axis and sign, as a first test and confirm on the host.

**9.21 Faster sensors. [tested]** In simulation, our recordings filled in to 2, 4, 6 and 8 times the rate, with unchanged limits, gave 9 or 10 missed and 7 or 8 false. The limits depend on where the readings fall on the motion, so they must be found again at each rate.

**9.22 Learning with little memory. [not tested]** The detector only looks at a short stretch before a candidate and the wait after it. So the direction search does not need the whole prompted recording. Store a short window around each reading whose total change exceeds a low limit, with its time and which prompt was active, and run the search over those windows. Or send the recording to a phone or computer, search there, and send back the direction and limits.

**9.23 Another signal as the teacher during setup. [not tested]** During setup only, take the true release times from another source: a practice pistol's own laser seen by a camera, a laser cartridge, a microphone, a switch on the trigger, or prompts. Use them to label the motion data and to choose the direction and limits. Then run on motion alone.

**9.24 Arithmetic. [not tested]** Work in raw sensor counts with whole numbers. Compare squared sizes so that no square root is needed. The *share* test is close to asking that the change vector lie within about 61 degrees of **u**, and can be written as an angle or a cosine instead of a ratio.

**9.25 Reporting how sure it is. [not tested]** Report, with each release, the smallest of its margins against the limits. Use two levels, sure and maybe. Let the application decide what to do with a maybe, for example wait for the reset (9.18) or for the camera to see the dot.

**9.26 What the motion says about the shooter. [not tested]** From the readings kept before the release: how much the gun moved in the last 100 to 500 ms, and in which direction, as a measure of jerking the trigger or flinching. From the readings after: how soon and how far the gun moved, as a measure of follow-through. From the time between the first movement of a long press and the release: whether the press was double-action or single-action.

**9.27 Running fast only when needed. [not tested]** Run the sensor slowly while the gun hangs at the side or sits in a holster. Switch to the fast rate when gravity and rotation show that the gun has been raised. Switch back after it is lowered.

## 10. Known limits

**10.1** One shooter, one practice pistol, one sensor, one day. No real firearm, hammer-fired or striker-fired, has been tested. Expect to set new limits for each.

**10.2** Not tested: drops, working a slide, holsters, dummy rounds, automatic trigger resets, live fire, battery power, and radio links.

**10.3** The slower rates in 6.9 and the smaller ranges in 6.10 were simulated from one sensor's recordings. A real chip may behave differently.

**10.4** The random angles in 7.5 were made in software. A real new mounting also changes how firmly the sensor is held.

## 11. Changes

**December 25, 2026:** first published, version 1.0.

**December 25, 2026:** added links to copies saved by the Internet Archive on the day of publication. No other change.

- Blog post: https://web.archive.org/web/20261225180022/https://al-engr.com/hammer-fall-motion-sensor-disclosure.html
- Repository: https://web.archive.org/web/20261225180045/https://github.com/milo-the-machine/inertial-hammer-fall
- This document, version 1.0: https://web.archive.org/web/20261225180107/https://raw.githubusercontent.com/milo-the-machine/inertial-hammer-fall/v1.0/DISCLOSURE.md
