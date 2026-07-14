import { describe, expect, it } from "vitest";

import { floatToPcm16, inputLevel, Pcm16Resampler } from "../audio/pcm";

describe("PCM conversion", () => {
  it("resamples 48 kHz mono input to 16 kHz PCM16 across chunks", () => {
    const resampler = new Pcm16Resampler(48_000);
    let outputSamples = 0;
    for (let offset = 0; offset < 48_000; offset += 128) {
      const length = Math.min(128, 48_000 - offset);
      const input = Float32Array.from({ length }, (_, index) =>
        Math.sin(((offset + index) / 48_000) * Math.PI * 2 * 440),
      );
      outputSamples += resampler.push(input).length;
    }
    expect(outputSamples).toBeGreaterThanOrEqual(15_999);
    expect(outputSamples).toBeLessThanOrEqual(16_000);
  });

  it("clamps samples and reports a bounded input level", () => {
    expect(floatToPcm16(-2)).toBe(-32768);
    expect(floatToPcm16(2)).toBe(32767);
    expect(inputLevel(Float32Array.of(0.5, -0.5))).toBe(1);
    expect(inputLevel(new Float32Array())).toBe(0);
  });
});
