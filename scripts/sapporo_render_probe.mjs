// Used only by the Sapporo full-city review viewer.
export function createRenderProbe(map, output) {
  let active;
  let extension;
  const tickets = [];
  let status;
  let lastMemory = 0;

  function drain(gl) {
    if (!extension) return;
    if (gl.getParameter(extension.GPU_DISJOINT_EXT)) {
      for (const ticket of tickets.splice(0)) gl.deleteQuery(ticket.query);
      return;
    }
    while (tickets.length && gl.getQueryParameter(tickets[0].query, gl.QUERY_RESULT_AVAILABLE)) {
      const { query, gpu } = tickets.shift();
      gpu.push(gl.getQueryParameter(query, gl.QUERY_RESULT) / 1e6);
      gl.deleteQuery(query);
    }
  }

  function begin(gl) {
    extension ??= gl.getExtension('EXT_disjoint_timer_query_webgl2') ?? false;
    drain(gl);
    if (!active) return;
    let query;
    if (extension && tickets.length < 4 && active.cpu.length % 4 === 0) {
      query = gl.createQuery();
      if (query) gl.beginQuery(extension.TIME_ELAPSED_EXT, query);
    }
    return { started: performance.now(), query };
  }

  function end(gl, frame, info) {
    if (!frame) return;
    const elapsed = performance.now() - frame.started;
    if (frame.query) {
      gl.endQuery(extension.TIME_ELAPSED_EXT);
      tickets.push({ query: frame.query, gpu: active.gpu });
    }
    active.cpu.push(elapsed);
    active.draws.push(info.render.calls);
    active.triangles.push(info.render.triangles);
    if (performance.now() - lastMemory >= 200) {
      lastMemory = performance.now();
      active.memory.push({
        ...status(),
        gpuGeometryObjects: info.memory.geometries,
        gpuTextureObjects: info.memory.textures
      });
    }
  }

  function distribution(samples) {
    if (!samples.length) return null;
    const sorted = [...samples].sort((a, b) => a - b);
    const pick = fraction => Number(sorted[Math.ceil(sorted.length * fraction) - 1].toFixed(3));
    return { n: samples.length, median: pick(0.5), p95: pick(0.95), max: pick(1) };
  }

  async function waitFor(predicate, timeout) {
    const until = performance.now() + timeout;
    let since;
    while (performance.now() < until) {
      if (predicate()) {
        since ??= performance.now();
        if (performance.now() - since >= 750) return;
      } else {
        since = undefined;
      }
      await new Promise(resolve => setTimeout(resolve, 100));
    }
    throw new Error('Map and building tiles did not settle');
  }

  async function run({ status: tileStatus, position, motion, duration, expanding = false }) {
    status = tileStatus;
    const canvas = map.getCanvas();
    const gl = canvas.getContext('webgl2');
    const device = gl.getExtension('WEBGL_debug_renderer_info');
    const result = {
      browser: navigator.userAgent, visible: document.visibilityState,
      viewport: [canvas.clientWidth, canvas.clientHeight], framebuffer: [canvas.width, canvas.height],
      renderer: device ? gl.getParameter(device.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
      rows: []
    };
    const cases = expanding ? [['Expanding dolly', duration - 52, 12000, true]] : [
      ['Odori', 250, 5000, false], ['Panorama', duration, 5000, false], ['Dolly', duration - 17, 12000, true]
    ];
    const trials = [...cases, ...cases];
    for (const [name, time, ms, moving] of trials) {
      output.textContent = 'Preparing ' + name + ' (' + (result.rows.length + 1) + ' / ' + trials.length + ')';
      position(time);
      await waitFor(() => map.loaded() && status().pending === 0, 30000);
      const started = performance.now();
      const frameMs = [];
      let lastRender;
      const rendered = () => {
        const now = performance.now();
        if (lastRender !== undefined) frameMs.push(now - lastRender);
        lastRender = now;
      };
      map.on('render', rendered);
      active = { cpu: [], gpu: [], draws: [], triangles: [], memory: [] };
      lastMemory = 0;
      const stop = moving ? motion(time) : undefined;
      output.textContent = 'Measuring ' + name + ' (' + (result.rows.length + 1) + ' / ' + trials.length + ')';
      await new Promise(resolve => {
        const step = now => {
          if (now - started >= ms) {
            resolve();
            return;
          }
          if (!moving) map.triggerRepaint();
          requestAnimationFrame(step);
        };
        requestAnimationFrame(step);
      });
      map.off('render', rendered);
      stop?.();
      const sample = active;
      active = undefined;
      // Drive a few more renders so the last asynchronous timer results can retire.
      for (let i = 0; i < 8 && tickets.length; i++) {
        map.triggerRepaint();
        await new Promise(requestAnimationFrame);
        drain(gl);
      }
      const limits = {};
      for (const key of Object.keys(sample.memory[0] ?? {})) {
        limits[key] = [Math.min(...sample.memory.map(row => row[key])), Math.max(...sample.memory.map(row => row[key]))];
      }
      result.rows.push({
        name, time, frameMs: distribution(frameMs),
        buildingCpuMs: distribution(sample.cpu), buildingGpuMs: distribution(sample.gpu),
        calls: distribution(sample.draws), triangles: distribution(sample.triangles), ranges: limits
      });
    }
    result.gpuTimer = Boolean(extension);
    output.textContent = JSON.stringify(result, null, 2);
  }

  return { begin, end, run };
}
