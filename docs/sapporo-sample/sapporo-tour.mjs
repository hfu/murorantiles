// Play the authored camera on the existing Sapporo map.
export function attachSapporoTour(map, controls, data, camera) {
  const { play, speed, chapters, position, caption } = controls;
  const script = camera.parseShotScript({ shots: data.shots });
  const duration = script.shots.reduce((seconds, shot) => seconds + shot.duration_s, 0);
  const [targetLng, targetLat, targetHeight] = data.dollyTarget ?? [];
  const groundAt = (lng, lat) => lng === targetLng && lat === targetLat ? targetHeight
    : map.queryTerrainElevation({ lng, lat }, { exaggerated: false });
  let player;
  let time = 0;
  let rate = 1;
  let restoreHeight;

  chapters.replaceChildren(...data.chapters.map((chapter, index) => new Option(chapter.name, index)));

  function holdHeight() {
    if (restoreHeight) return;
    const clamped = map.getCenterClampedToGround();
    map.setCenterClampedToGround(false);
    restoreHeight = () => map.setCenterClampedToGround(clamped);
  }

  function paintProgress(seconds) {
    time = seconds;
    position.value = Math.round(time / duration * Number(position.max));
    const index = data.chapters.findLastIndex(chapter => chapter.start <= time + 0.0001);
    chapters.value = String(Math.max(0, index));
    const label = Math.floor(time) + ' / ' + Math.round(duration) + ' s';
    if (caption.textContent !== label) caption.textContent = label;
  }

  function seek(seconds) {
    paintProgress(seconds);
    if (player) {
      player.seek(time);
      return;
    }
    holdHeight();
    const { timeline, restore } = camera.timelineOnMap(map, script, groundAt);
    try {
      const { camera: pose } = camera.sampleTimeline(timeline, time);
      map.jumpTo(camera.mapViewOf(pose, map.getCanvas().clientHeight, map.getMaxPitch()));
    } finally {
      restore();
    }
  }

  const canvas = map.getContainer();
  for (const type of ['pointerdown', 'wheel', 'keydown', 'touchstart']) {
    canvas.addEventListener(type, () => {
      player?.();
      restoreHeight?.();
      restoreHeight = undefined;
    }, { capture: true, passive: true });
  }

  position.addEventListener('input', () => seek(Number(position.value) / Number(position.max) * duration));
  chapters.addEventListener('change', () => seek(data.chapters[Number(chapters.value)].start + 0.001));
  speed.addEventListener('click', () => {
    const rates = [0.5, 1, 2, 4];
    rate = rates[(rates.indexOf(rate) + 1) % rates.length];
    speed.textContent = rate + '×';
    speed.setAttribute('aria-label', 'Playback speed ' + rate + '×');
    player?.setRate(rate);
  });

  play.addEventListener('click', () => {
    if (player) {
      player();
      return;
    }
    if (time >= duration - 0.001) time = 0;
    holdHeight();
    play.textContent = '■ Stop';
    play.setAttribute('aria-label', 'Stop the tour');
    player = camera.playShots(map, script, {
      groundAt,
      rate,
      onFrame: paintProgress,
      onEnd(reason) {
        player = undefined;
        play.textContent = reason === 'done' ? '↻ Replay' : '▶ Play';
        play.setAttribute('aria-label', 'Play the tour');
        if (reason === 'done') caption.textContent = 'Tour complete';
      }
    });
    player.seek(time);
  });

  for (const control of [play, speed, chapters, position]) control.disabled = false;
  paintProgress(0);
}
