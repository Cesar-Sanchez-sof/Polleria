/**
 * Sonidos de aviso generados con Web Audio (sin archivos de audio).
 * Solo se ejecuta en el navegador; si el navegador bloquea el audio, falla en silencio.
 */

export type AlertSoundKind = "ready" | "reminder";

const TONES: Record<
  AlertSoundKind,
  ReadonlyArray<{ freq: number; start: number; duration: number }>
> = {
  // Pedido listo para entregar: dos notas ascendentes.
  ready: [
    { freq: 880, start: 0, duration: 0.18 },
    { freq: 1175, start: 0.22, duration: 0.28 },
  ],
  // Recordatorio de bebida: una nota grave más suave.
  reminder: [{ freq: 660, start: 0, duration: 0.3 }],
};

const MASTER_GAIN = 0.25;
let sharedContext: AudioContext | null = null;

export function playAlertSound(kind: AlertSoundKind): void {
  if (typeof window === "undefined") return;
  try {
    const Ctor =
      window.AudioContext ??
      (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!Ctor) return;
    sharedContext ??= new Ctor();
    const ctx = sharedContext;
    void ctx.resume();

    for (const tone of TONES[kind]) {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      const startAt = ctx.currentTime + tone.start;
      osc.type = "sine";
      osc.frequency.value = tone.freq;
      gain.gain.setValueAtTime(MASTER_GAIN, startAt);
      gain.gain.exponentialRampToValueAtTime(0.001, startAt + tone.duration);
      osc.connect(gain).connect(ctx.destination);
      osc.start(startAt);
      osc.stop(startAt + tone.duration);
    }
  } catch {
    // Audio bloqueado por el navegador: el toast visual sigue informando.
  }
}
