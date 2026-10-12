/**
 * Steady reveal of streamed text.
 *
 * Gemini delivers tokens in bursts, so showing them as they land reads as jumpy and too
 * fast to follow. The pacer buffers incoming text and releases it at a fixed rate in
 * characters per second, independent of how fast the network delivers.
 */

/** About 8 words a second: comfortably readable as it appears. */
export const REVEAL_CHARS_PER_SECOND = 45;

export class TextPacer {
  private buffer = "";
  private carry = 0;
  private lastTick: number | null = null;

  private readonly charsPerSecond: number;

  constructor(charsPerSecond = REVEAL_CHARS_PER_SECOND) {
    this.charsPerSecond = charsPerSecond;
  }

  get pending(): number {
    return this.buffer.length;
  }

  push(text: string): void {
    this.buffer += text;
  }

  /** Drop whatever has not been shown yet (the reader pressed Stop). */
  clear(): void {
    this.buffer = "";
    this.carry = 0;
    this.lastTick = null;
  }

  /** The text to show at time `now` (ms). Returns "" when nothing is due. */
  tick(now: number): string {
    if (this.buffer.length === 0) {
      // Idle: forget the clock, so text arriving later is not released as one burst.
      this.carry = 0;
      this.lastTick = null;
      return "";
    }
    if (this.lastTick === null) this.lastTick = now;
    this.carry += ((now - this.lastTick) * this.charsPerSecond) / 1000;
    this.lastTick = now;

    const count = Math.min(Math.floor(this.carry), this.buffer.length);
    this.carry -= count;
    const out = this.buffer.slice(0, count);
    this.buffer = this.buffer.slice(count);
    return out;
  }
}
