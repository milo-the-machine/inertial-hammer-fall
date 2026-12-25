// hammerfall.h - find the moment a gun's firing mechanism releases, using only a motion sensor.
//
// Input: 3-axis acceleration (mg) and 3-axis rotation rate (deg/s) from a sensor fixed to the gun.
// Output: one Event per sharp shove along the barrel, marked fired or not fired, with every number behind the decision.
// No microphone. No spectrum, pitch or frequency analysis. No learned model. No heap. Header only.
//
// Idea: the release shoves the frame suddenly ONE way along the barrel, and the frame springs straight back.
// Trigger reset shoves it the other way first. Taps and bumps shove it sideways, twist it, or leave it ringing.
//
// All windows are in milliseconds, so the same limits can be tried at any sample rate.
// Copyright 2026 James Meadlock. Written with Milo (milo-the-machine). SPDX-License-Identifier: Apache-2.0
#pragma once
#include <math.h>
#include <stdint.h>

namespace hammerfall {

struct Config {
  float hz = 986.2f;               // real sample rate of the sensor, measured, not the number on the data sheet
  float axis[3] = {0, -1, 0};      // unit vector, sensor frame: direction the acceleration reading jumps at release
  // limits (mg, or deg/s for twist)
  float jump = 450;                // sudden change along the barrel must exceed this
  float share = 0.55f;             // ... and exceed this fraction of the sudden change across the barrel
  float side = 1800;               // sudden change across the barrel must stay under this
  float back = 1400;               // the rebound along the barrel must exceed this
  float size = 8000;               // total size of the jolt must stay under this
  float twist = 160;               // rotation rate near the jolt must stay under this
  float calm = 1500;               // nothing sharper than this just before
  float plus = 1000;               // no shove the wrong way just before (that is a trigger reset)
  float after = 5000;              // not in the shaking that follows a much bigger knock
  // windows (ms)
  float step_ms = 3;               // "sudden" means: change over this long
  float peak_ms = 1;               // the jump must be the largest within this on each side
  float back_ms = 8;               // rebound must happen within this
  float wait_ms = 13;              // how long we wait after the jump before deciding (this is the delay)
  float hold_ms = 91;              // ignore further releases for this long
};

struct Event {
  uint32_t n;                      // sample index of the jump
  float jump, side, back, size, twist, calm, plus, after;
  bool fired;
};

// N: power of two, at least 0.12 s of samples. 512 covers up to about 4,400 readings a second, 1024 up to about 8,900.
// About 14.5 kB at N = 512, so make it static or global on a small chip, not a local variable.
template <int N = 512> class Detector {
  static_assert(N >= 64 && (N & (N - 1)) == 0, "N must be a power of two");
  float f_[N], c_[N][3], w_[N], j_[N], s_[N]; // along, across, rotation size, along-jump, across-jump
  uint32_t n_ = 0, last_ = 0; bool any_ = false, ok_ = false; Config k_;
  int step_, peak_, back_, wait_, hold_, m2_, m4_, m5_, m6_, m10_, m12_, m15_, m16_, m100_, warm_;
  int ms(float v) const { int r = (int)lroundf(v * k_.hz / 1000.f); return r < 1 ? 1 : r; }
  static int at(uint32_t i) { return (int)(i & (N - 1)); }
  static float len(const float *v) { return sqrtf(v[0]*v[0] + v[1]*v[1] + v[2]*v[2]); }
  static float median(float *v, int n) {
    for (int i = 1; i < n; i++) { float x = v[i]; int j = i - 1; while (j >= 0 && v[j] > x) { v[j+1] = v[j]; j--; } v[j+1] = x; }
    return v[n / 2];
  }
  float shove(uint32_t i) const { return sqrtf(j_[at(i)]*j_[at(i)] + s_[at(i)]*s_[at(i)]); }

 public:
  explicit Detector(const Config &c = Config()) { set(c); }
  const Config &config() const { return k_; }
  bool ok() const { return ok_; }   // false: this rate, wait, direction or ring size cannot work, and nothing will ever be reported
  void reset() { n_ = 0; any_ = false; }
  void set(const Config &c) {
    k_ = c; float L = len(k_.axis); if (L > 0) for (float &x : k_.axis) x /= L;
    step_ = ms(c.step_ms); peak_ = ms(c.peak_ms); back_ = ms(c.back_ms); wait_ = ms(c.wait_ms); hold_ = ms(c.hold_ms);
    m2_ = ms(2); m4_ = ms(4); m5_ = ms(5); m6_ = ms(6); m10_ = ms(10); m12_ = ms(12); m15_ = ms(15); m16_ = ms(16); m100_ = ms(101); warm_ = ms(203);
    ok_ = L > 0 && peak_ <= wait_ && back_ >= 2 && wait_ + m100_ + 1 < N;   // back_ < 2 means the sensor is too slow to see the rebound
    reset();
  }

  // Feed every sample, in order. Returns true when a sharp shove was judged; look at e.fired.
  bool push(const float acc_mg[3], const float gyro_dps[3], Event &e) {
    const uint32_t now = n_++; const int q = at(now); const float *u = k_.axis;
    f_[q] = acc_mg[0]*u[0] + acc_mg[1]*u[1] + acc_mg[2]*u[2];
    for (int d = 0; d < 3; d++) c_[q][d] = acc_mg[d] - f_[q]*u[d];
    w_[q] = len(gyro_dps); j_[q] = s_[q] = 0;
    if (now >= (uint32_t)step_) {
      const int p = at(now - step_); j_[q] = f_[q] - f_[p];
      float t[3]; for (int d = 0; d < 3; d++) t[d] = c_[q][d] - c_[p][d];
      s_[q] = len(t);
    }
    if (!ok_ || now < (uint32_t)warm_) return false;
    const uint32_t i = now - wait_;
    const float J = j_[at(i)];
    if (J <= k_.jump) return false;
    for (int k = 1; k <= peak_; k++) if (J < j_[at(i-k)] || J <= j_[at(i+k)]) return false;   // not the top of the jump

    e = Event(); e.n = i; e.jump = J; e.plus = -1e9f;
    for (int k = 0; k <= peak_; k++) e.side = fmaxf(e.side, s_[at(i-k)]);
    const int look_back = back_ < wait_ + 1 ? back_ : wait_ + 1;
    for (int k = 0; k < look_back; k++) e.back = fmaxf(e.back, f_[at(i)] - f_[at(i+k)]);
    for (int k = -m10_; k <= (m10_ < wait_ ? m10_ : wait_); k++) e.twist = fmaxf(e.twist, w_[at(i+k)]);
    for (uint32_t k = i - m12_; k < i - m4_; k++) e.calm = fmaxf(e.calm, shove(k));
    for (uint32_t k = i - m10_; k < i - m2_; k++) e.plus = fmaxf(e.plus, -j_[at(k)]);
    for (uint32_t k = i - m100_; k < i - m15_; k++) e.after = fmaxf(e.after, shove(k));
    // size of the whole jolt, measured from the resting reading 16 to 6 ms earlier
    float r[4]; const int nm = m16_ - m6_ + 1; float v[64]; const int hop = nm > 64 ? (nm + 63) / 64 : 1;
    for (int d = 0; d < 4; d++) { int m = 0; for (int k = 0; k < nm; k += hop) { int a = at(i - m16_ + k); v[m++] = d < 3 ? c_[a][d] : f_[a]; } r[d] = median(v, m); }
    for (int k = -m5_; k <= wait_; k++) {
      int a = at(i + k); float x[3]; for (int d = 0; d < 3; d++) x[d] = c_[a][d] - r[d];
      float g = f_[a] - r[3]; e.size = fmaxf(e.size, sqrtf(x[0]*x[0] + x[1]*x[1] + x[2]*x[2] + g*g));
    }
    e.fired = e.jump > k_.share * e.side && e.side < k_.side && e.back > k_.back && e.size < k_.size && e.twist < k_.twist
           && e.calm < k_.calm && e.plus < k_.plus && e.after < k_.after && (!any_ || i - last_ > (uint32_t)hold_);
    if (e.fired) { last_ = i; any_ = true; }
    return true;
  }
};

}  // namespace hammerfall
