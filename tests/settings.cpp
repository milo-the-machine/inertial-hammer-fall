// The detector must refuse settings that cannot work instead of failing silently.
// Copyright 2026 James Meadlock. Written with Milo (milo-the-machine). SPDX-License-Identifier: Apache-2.0
#include "../src/hammerfall.h"
#include <cstdio>
using namespace hammerfall;
static int bad = 0;
static void check(const char *n, bool c) { printf("%s%s\n", c ? "pass  " : "FAIL  ", n); bad += !c; }
template <int N> static bool ok(float hz, float wait = 13, float peak = 1) { Config c; c.hz = hz; c.wait_ms = wait; c.peak_ms = peak; static Detector<N> d; d.set(c); return d.ok(); }
int main() {
  check("our own rate is accepted", ok<512>(986.2f));
  check("6,664 a second is refused with 512 slots, accepted with 1,024", !ok<512>(6664) && ok<1024>(6664));
  check("100 a second is refused: too slow to see the rebound", !ok<512>(100));
  check("a wait shorter than the peak window is refused", !ok<512>(986.2f, 1, 3));
  Config z; z.axis[1] = 0; static Detector<> d(z); check("a missing direction is refused", !d.ok());
  return bad;
}
