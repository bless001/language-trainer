import { inputLevel, Pcm16Resampler } from "./pcm";

declare const sampleRate: number;
declare function registerProcessor(
  name: string,
  processorCtor: new () => AudioWorkletProcessor,
): void;

declare class AudioWorkletProcessor {
  readonly port: MessagePort;
  process(
    inputs: Float32Array[][],
    outputs: Float32Array[][],
    parameters: Record<string, Float32Array>,
  ): boolean;
}

class DeutschFlowCaptureProcessor extends AudioWorkletProcessor {
  private readonly resampler = new Pcm16Resampler(sampleRate);
  private pending: number[] = [];
  private levelTick = 0;

  process(inputs: Float32Array[][]): boolean {
    const input = inputs[0]?.[0];
    if (!input) return true;
    const converted = this.resampler.push(input);
    this.pending.push(...converted);
    while (this.pending.length >= 512) {
      const frame = Int16Array.from(this.pending.splice(0, 512));
      this.port.postMessage({ type: "audio", buffer: frame.buffer }, [frame.buffer]);
    }
    this.levelTick += 1;
    if (this.levelTick >= 4) {
      this.port.postMessage({ type: "level", value: inputLevel(input) });
      this.levelTick = 0;
    }
    return true;
  }
}

registerProcessor("deutschflow-capture", DeutschFlowCaptureProcessor);
