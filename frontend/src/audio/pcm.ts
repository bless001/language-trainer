export class Pcm16Resampler {
  private readonly ratio: number;
  private sourceBuffer: number[] = [];
  private sourcePosition = 0;

  constructor(sourceSampleRate: number, targetSampleRate = 16_000) {
    if (sourceSampleRate < targetSampleRate || targetSampleRate <= 0) {
      throw new Error("The source sample rate must be at least the target sample rate.");
    }
    this.ratio = sourceSampleRate / targetSampleRate;
  }

  push(input: Float32Array): Int16Array {
    this.sourceBuffer.push(...input);
    const output: number[] = [];
    while (this.sourcePosition + 1 < this.sourceBuffer.length) {
      const leftIndex = Math.floor(this.sourcePosition);
      const fraction = this.sourcePosition - leftIndex;
      const left = this.sourceBuffer[leftIndex] ?? 0;
      const right = this.sourceBuffer[leftIndex + 1] ?? left;
      const sample = left + (right - left) * fraction;
      output.push(floatToPcm16(sample));
      this.sourcePosition += this.ratio;
    }

    const consumed = Math.min(Math.floor(this.sourcePosition), this.sourceBuffer.length);
    if (consumed > 0) {
      this.sourceBuffer = this.sourceBuffer.slice(consumed);
      this.sourcePosition -= consumed;
    }
    return Int16Array.from(output);
  }
}

export function floatToPcm16(sample: number): number {
  const clamped = Math.max(-1, Math.min(1, sample));
  return clamped < 0 ? Math.round(clamped * 32768) : Math.round(clamped * 32767);
}

export function inputLevel(samples: Float32Array): number {
  if (samples.length === 0) return 0;
  let sum = 0;
  for (const sample of samples) sum += sample * sample;
  return Math.min(1, Math.sqrt(sum / samples.length) * 3);
}
