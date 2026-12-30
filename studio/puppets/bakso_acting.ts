// bakso_acting.ts - pose sheet for "Bakso Raksasa yang Mengejar Joko".
// Characters are the kit cast unchanged (TODOS); only the poses/acting are written for this story.
// Joko = mozo, anak = monaguillo, ibu = herrera/campesina, Pak RT = viejo, warga = vecino/molinero.
import { sale } from "./out";
import { g } from "./engine";
import { figura, Pose } from "./figure";
import { TODOS } from "./cast";

const W = 600, H = 930, X0 = 300, Y0 = 900, K = 2;

const POSES: Record<string, Pose> = {
  stand: { giro: 22, giroCabeza: 8, inclina: -3, cara: { ojos: "luna", boca: "sonrisa", cejas: [0, -4, 0, 0.02] },
    mI: { en: [-0.46, -1.28], codo: 1, delante: true }, mD: { en: [0.5, -1.24], codo: 1, delante: true }, pI: [-0.14, 0], pD: [0.14, 0] },
  walk_a: { giro: 42, giroCabeza: 18, inclina: -6, cara: { ojos: "luna", boca: "sonrisa" },
    mI: { en: [-0.34, -1.42], codo: 1, delante: true }, mD: { en: [0.58, -1.3], codo: -1, delante: true }, pI: [-0.34, 0], pD: [0.3, -0.05] },
  walk_b: { giro: 42, giroCabeza: 18, inclina: -6, baja: 0.03, cara: { ojos: "luna", boca: "sonrisa" },
    mI: { en: [-0.1, -1.3], codo: -1, delante: true }, mD: { en: [0.36, -1.44], codo: 1, delante: true }, pI: [0.26, -0.05], pD: [-0.3, 0] },
  push: { giro: 48, giroCabeza: 20, inclina: -12, cara: { ojos: "luna", boca: "sonrisa", cejas: [4, 4, 0, 0] },
    mI: { en: [0.62, -1.34], codo: 1, delante: true }, mD: { en: [0.74, -1.2], codo: 1, delante: true }, pI: [-0.36, 0], pD: [0.28, -0.04] },
  run_a: { giro: 58, giroCabeza: 30, inclina: -16, cara: { ojos: "plato", boca: "grito", cejas: [10, 10, 0, 0.03] },
    mI: { en: [-0.62, -1.7], codo: -1, delante: true }, mD: { en: [0.66, -1.05], codo: 1, delante: true }, pI: [-0.5, -0.08], pD: [0.44, 0] },
  run_b: { giro: 58, giroCabeza: 30, inclina: -16, baja: 0.05, cara: { ojos: "plato", boca: "grito", cejas: [10, 10, 0, 0.03] },
    mI: { en: [-0.2, -1.0], codo: 1, delante: true }, mD: { en: [0.3, -1.78], codo: -1, delante: true }, pI: [0.4, 0], pD: [-0.46, -0.08] },
  shock: { giro: 14, giroCabeza: 4, inclina: 6, cara: { ojos: "plato", boca: "o", cejas: [-8, -8, 0.04, 0.04] },
    mI: { en: [-0.72, -2.05], codo: -1, delante: true }, mD: { en: [0.72, -2.05], codo: 1, delante: true }, pI: [-0.2, 0], pD: [0.2, 0] },
  point: { giro: 30, giroCabeza: 14, inclina: -8, cara: { ojos: "duro", boca: "grito", cejas: [12, 12, 0, 0] },
    mI: { en: [-0.5, -1.2], codo: 1, delante: true }, mD: { en: [0.92, -1.86], codo: 1, delante: true, dedo: -70 }, pI: [-0.22, 0], pD: [0.2, 0] },
  laugh: { giro: 18, giroCabeza: 6, inclina: 4, cabeza: { rot: -6 }, cara: { ojos: "arco", boca: "risa", cejas: [-6, -6, 0.02, 0.02] },
    mI: { en: [-0.66, -1.62], codo: -1, delante: true }, mD: { en: [0.66, -1.62], codo: 1, delante: true }, pI: [-0.18, 0], pD: [0.18, 0] },
  pinch: { giro: 16, giroCabeza: 4, inclina: -2, cara: { ojos: "cerrado", boca: "dientes", cejas: [8, 8, 0, 0] },
    mI: { en: [-0.46, -1.24], codo: 1, delante: true }, mD: { en: [0.34, -2.28], codo: 1, delante: true }, pI: [-0.16, 0], pD: [0.16, 0] },
  serve: { giro: 26, giroCabeza: 10, inclina: -8, cara: { ojos: "luna", boca: "risa" },
    mI: { en: [0.3, -1.5], codo: 1, delante: true }, mD: { en: [0.72, -1.56], codo: 1, delante: true }, pI: [-0.18, 0], pD: [0.2, 0] },
  fall: { giro: 20, giroCabeza: 8, inclina: 10, cara: { ojos: "plato", boca: "panico", cejas: [-10, -10, 0.04, 0.04] },
    mI: { en: [-0.8, -1.9], codo: -1, delante: true }, mD: { en: [0.8, -1.7], codo: 1, delante: true }, pI: [-0.3, 0], pD: [0.3, 0] },
};

const CAST = ["mozo", "monaguillo", "herrera", "campesina", "viejo", "vecino", "molinero"];
for (const n of CAST) {
  for (const [pn, pose] of Object.entries(POSES)) {
    const d = figura(TODOS[n], pose);
    sale(`${n}_${pn}`, W * K, H * K, g(d.svg, `transform="scale(${K}) translate(${X0} ${Y0})"`));
  }
}
