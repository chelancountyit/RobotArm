/**
 * gcode.js
 * Parses standard Cartesian Drawing G-code (G0, G1, G2, G3, G90, G91, M280)
 * and subdivides straight lines & arcs into fine segments (e.g., 1.5 mm) for:
 *   - surface = 'desk' (Ground / Desk XY plane @ Z=oz, pen lifts +Z, Pitch = -90 deg)
 *   - surface = 'wall' (Vertical Wall @ Y=oy plane, X left/right & Z vertical lane @ Z=oz, pen retracts -Y, Pitch = 0 deg!)
 */

export function parseCartesianGcode(gcodeText, {
  surface = 'desk', // 'desk' | 'wall'
  originOffset = { x: 0, y: 285, z: 0 },
  scale = 1.0,
  segmentMm = 1.5,
  penUpZ = 15,
  penDownZ = 0,
} = {}) {
  const isWall = surface === 'wall';
  const xyScale = Number.isFinite(scale) && scale > 0 ? scale : 1.0;
  const lines = (gcodeText || '').split(/\r?\n/);
  let absMode = true;

  // Work in local 2D artwork coordinates (u = G-code X, v = G-code Y, lift = G-code Z lift >= 0)
  // Then map (u * scale, v * scale, lift) -> 3D Robot Workspace (x, y, z):
  //   - Desk (Ground): x = ox + u*s, y = oy + v*s,    z = oz + lift  (penDown when lift <= 1.0)
  //   - Wall (Y-Plane): x = ox + u*s, y = oy - lift,  z = oz + v*s   (Y = wall plane, Z = vertical lane!)
  const mapToWorld = (u, v, lift, rapid = false) => {
    const su = u * xyScale;
    const sv = v * xyScale;
    const penDown = lift <= penDownZ + 1.0;
    if (isWall) {
      return {
        x: originOffset.x + su,
        y: originOffset.y - lift,
        z: originOffset.z + sv,
        u: su,
        v: sv,
        rapid,
        penDown,
      };
    }
    return {
      x: originOffset.x + su,
      y: originOffset.y + sv,
      z: originOffset.z + lift,
      u: su,
      v: sv,
      rapid,
      penDown,
    };
  };

  let cur = { u: 0, v: 0, lift: penUpZ };
  const waypoints = [mapToWorld(cur.u, cur.v, cur.lift, true)];

  for (const rawLine of lines) {
    const semi = rawLine.indexOf(';');
    const parenRemoved = (semi >= 0 ? rawLine.slice(0, semi) : rawLine).replace(/\([^)]*\)/g, '').trim();
    if (!parenRemoved) continue;

    const tokens = parenRemoved.toUpperCase().split(/\s+/);
    const cmd = tokens[0];

    if (cmd === 'G90') {
      absMode = true;
      continue;
    }
    if (cmd === 'G91') {
      absMode = false;
      continue;
    }

    const params = {};
    for (let i = 1; i < tokens.length; i++) {
      const code = tokens[i][0];
      const val = parseFloat(tokens[i].slice(1));
      if (!Number.isNaN(val)) params[code] = val;
    }

    if (cmd === 'M280' || cmd === 'M3' || cmd === 'M5') {
      const nextLift = (cmd === 'M5' || (params.S !== undefined && params.S <= 30))
        ? penUpZ
        : penDownZ;
      cur = { ...cur, lift: nextLift };
      waypoints.push(mapToWorld(cur.u, cur.v, cur.lift, nextLift > penDownZ + 1));
      continue;
    }

    if (cmd === 'G0' || cmd === 'G00' || cmd === 'G1' || cmd === 'G01') {
      const isRapid = cmd === 'G0' || cmd === 'G00';
      const nu = params.X !== undefined ? (absMode ? params.X : cur.u + params.X) : cur.u;
      const nv = params.Y !== undefined ? (absMode ? params.Y : cur.v + params.Y) : cur.v;
      const nLift = params.Z !== undefined ? (absMode ? params.Z : cur.lift + params.Z) : cur.lift;

      const dist = Math.hypot((nu - cur.u) * xyScale, (nv - cur.v) * xyScale, nLift - cur.lift);
      const steps = Math.max(1, Math.ceil(dist / segmentMm));

      for (let s = 1; s <= steps; s++) {
        const t = s / steps;
        waypoints.push(mapToWorld(
          cur.u + (nu - cur.u) * t,
          cur.v + (nv - cur.v) * t,
          cur.lift + (nLift - cur.lift) * t,
          isRapid
        ));
      }
      cur = { u: nu, v: nv, lift: nLift };
    } else if (cmd === 'G2' || cmd === 'G02' || cmd === 'G3' || cmd === 'G03') {
      const cw = cmd === 'G2' || cmd === 'G02';
      const nu = params.X !== undefined ? (absMode ? params.X : cur.u + params.X) : cur.u;
      const nv = params.Y !== undefined ? (absMode ? params.Y : cur.v + params.Y) : cur.v;
      const nLift = params.Z !== undefined ? (absMode ? params.Z : cur.lift + params.Z) : cur.lift;
      const cu = cur.u + (params.I || 0);
      const cv = cur.v + (params.J || 0);

      const radius = Math.hypot(cur.u - cu, cur.v - cv);
      if (radius > 0.1) {
        let startAng = Math.atan2(cur.v - cv, cur.u - cu);
        let endAng = Math.atan2(nv - cv, nu - cu);
        let sweep = endAng - startAng;

        if (cw && sweep >= 0) sweep -= Math.PI * 2;
        if (!cw && sweep <= 0) sweep += Math.PI * 2;

        const arcLen = Math.abs(sweep) * radius * xyScale;
        const steps = Math.max(4, Math.ceil(arcLen / segmentMm));
        for (let s = 1; s <= steps; s++) {
          const t = s / steps;
          const ang = startAng + sweep * t;
          waypoints.push(mapToWorld(
            cu + radius * Math.cos(ang),
            cv + radius * Math.sin(ang),
            cur.lift + (nLift - cur.lift) * t,
            false
          ));
        }
      }
      cur = { u: nu, v: nv, lift: nLift };
    }
  }

  return waypoints;
}

/**
 * Built-in Cartesian G-code test patterns (centered around local drawing origin 0,0)
 */
export const SAMPLE_GCODE_PATTERNS = {
  square: `; Calibration Square + Diagonals (70x70 mm)
G90
G0 X-35 Y-35 Z15
G1 Z0 F1500
G1 X35 Y-35 F2200
G1 X35 Y35
G1 X-35 Y35
G1 X-35 Y-35
G1 X35 Y35
G0 Z15
G0 X-35 Y35
G1 Z0
G1 X35 Y-35
G0 Z15
G0 X0 Y0`,

  circle: `; Precision Circle + Crosshair (R=38 mm)
G90
G0 X38 Y0 Z15
G1 Z0 F1800
G2 X-38 Y0 I-38 J0
G2 X38 Y0 I38 J0
G0 Z15
G0 X-44 Y0
G1 Z0
G1 X44 Y0
G0 Z15
G0 X0 Y-44
G1 Z0
G1 X0 Y44
G0 Z15
G0 X0 Y0`,

  star: `; 5-Point Geometric Star
G90
G0 X0 Y42 Z15
G1 Z0 F2000
G1 X24.7 Y-34.0
G1 X-39.9 Y13.0
G1 X39.9 Y13.0
G1 X-24.7 Y-34.0
G1 X0 Y42
G0 Z15
G0 X0 Y0`,

  spiral: (() => {
    const lines = ['; Archimedean Spiral Test', 'G90', 'G0 X0 Y0 Z15', 'G1 Z0 F2200'];
    const turns = 3.5;
    const maxR = 40;
    const totalSteps = 140;
    for (let i = 1; i <= totalSteps; i++) {
      const t = i / totalSteps;
      const ang = t * turns * Math.PI * 2;
      const r = t * maxR;
      lines.push(`G1 X${(r * Math.cos(ang)).toFixed(2)} Y${(r * Math.sin(ang)).toFixed(2)}`);
    }
    lines.push('G0 Z15', 'G0 X0 Y0');
    return lines.join('\n');
  })(),

  wide_mural: (() => {
    const lines = [
      '; Full-Reach 7-Axis Wrap-Around Stadium Mural (720 x 235 mm!)',
      '; Uses Left Wing, Front Stadium & Right Wing as J7 Rail auto-dodges & glides!',
      'G90',
    ];
    // Left Wing Panel (X=-310, Y=-175 -> World Y=110mm beside the rail!)
    const panels = [
      { cx: -305, cy: -155, r: 44 },
      { cx: -175, cy: 0,    r: 42 },
      { cx: 0,    cy: 5,    r: 44 },
      { cx: 175,  cy: 0,    r: 42 },
      { cx: 305,  cy: -155, r: 44 },
    ];
    for (const p of panels) {
      lines.push(`G0 X${(p.cx - p.r).toFixed(1)} Y${(p.cy - p.r).toFixed(1)} Z15`);
      lines.push('G1 Z0 F2600');
      lines.push(`G1 X${(p.cx + p.r).toFixed(1)} Y${(p.cy - p.r).toFixed(1)}`);
      lines.push(`G1 X${(p.cx + p.r).toFixed(1)} Y${(p.cy + p.r).toFixed(1)}`);
      lines.push(`G1 X${(p.cx - p.r).toFixed(1)} Y${(p.cy + p.r).toFixed(1)}`);
      lines.push(`G1 X${(p.cx - p.r).toFixed(1)} Y${(p.cy - p.r).toFixed(1)}`);
      lines.push('G0 Z15');
      // Star inside each panel
      const sr = p.r * 0.78;
      const pts5 = [90, -54, 162, 18, -126, 90].map((deg) => {
        const rad = (deg * Math.PI) / 180;
        return { x: p.cx + sr * Math.cos(rad), y: p.cy + sr * Math.sin(rad) };
      });
      lines.push(`G0 X${pts5[0].x.toFixed(1)} Y${pts5[0].y.toFixed(1)} Z15`);
      lines.push('G1 Z0');
      for (let k = 1; k < pts5.length; k++) {
        lines.push(`G1 X${pts5[k].x.toFixed(1)} Y${pts5[k].y.toFixed(1)}`);
      }
      lines.push('G0 Z15');
    }
    // Connecting panoramic arch across all 5 stations!
    lines.push('G0 X-305.0 Y-155.0 Z15', 'G1 Z0');
    lines.push('G1 X-175.0 Y0.0', 'G1 X0.0 Y5.0', 'G1 X175.0 Y0.0', 'G1 X305.0 Y-155.0');
    lines.push('G0 Z15', 'G0 X0 Y0');
    return lines.join('\n');
  })(),
};
