// Runs the detector over a recording: little-endian float32, 6 per sample (acc x y z in mg, gyro x y z in deg/s).
// usage: replay file.f32 [name=value ...]     names: hz ax ay az jump share side back size twist calm plus after step wait backms hold peak
// Copyright 2026 James Meadlock. Written with Milo (milo-the-machine). SPDX-License-Identifier: Apache-2.0
#include "../src/hammerfall.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
int main(int argc, char **argv) {
  if (argc < 2) { fprintf(stderr, "usage: replay file.f32 [name=value ...]\n"); return 2; }
  hammerfall::Config c;
  struct { const char *n; float *v; } K[] = {{"hz",&c.hz},{"ax",&c.axis[0]},{"ay",&c.axis[1]},{"az",&c.axis[2]},{"jump",&c.jump},{"share",&c.share},{"side",&c.side},
    {"back",&c.back},{"size",&c.size},{"twist",&c.twist},{"calm",&c.calm},{"plus",&c.plus},{"after",&c.after},{"step",&c.step_ms},{"wait",&c.wait_ms},{"backms",&c.back_ms},{"hold",&c.hold_ms},{"peak",&c.peak_ms}};
  for (int i = 2; i < argc; i++) {
    char *eq = strchr(argv[i], '='); bool ok = false;
    if (eq) for (auto &k : K) if (!strncmp(argv[i], k.n, eq - argv[i]) && strlen(k.n) == (size_t)(eq - argv[i])) { *k.v = strtof(eq + 1, nullptr); ok = true; }
    if (!ok) { fprintf(stderr, "unknown setting: %s\n", argv[i]); return 2; }
  }
  static hammerfall::Detector<2048> d(c); hammerfall::Event e; float s[6];
  if (!d.ok()) fprintf(stderr, "these settings cannot work at this rate; nothing will be reported\n");
  FILE *f = fopen(argv[1], "rb"); if (!f) { perror(argv[1]); return 1; }
  while (fread(s, 4, 6, f) == 6) if (d.push(s, s + 3, e))
    printf("%u %.1f %.1f %.1f %.1f %.1f %.1f %.1f %.1f %d\n", e.n, e.jump, e.side, e.back, e.size, e.twist, e.calm, e.plus, e.after, e.fired);
  fclose(f);
}
