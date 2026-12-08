// Compile locally with the pinned Michiyuki module and unshifted z15 Terrarium RGB tiles.
import { readFileSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const [modulePath, demDir, outputPath, samplesPath, variant] = process.argv.slice(2);
if (!modulePath || !demDir || !outputPath) {
  throw new Error('Pass the Michiyuki module, DEM directory, output JSON, and optional sample output');
}
if (variant && !['stop', 'roll', 'long'].includes(variant)) throw new Error('Use stop, roll or long for Sapporo');
const { compileTour, eyeOf, mapViewOf, parseShotScript } = await import(pathToFileURL(modulePath).href);
const input = JSON.parse(readFileSync(new URL('../docs/sapporo-sample/sapporo-tour-plan.json', import.meta.url)));
const size = 512;
const worldPixels = size * 2 ** 15;
const terrainTiles = new Map();
const deg = Math.PI / 180;

function elevationPixel(x, y) {
  const tile = Math.floor(x / size) + '-' + Math.floor(y / size);
  if (!terrainTiles.has(tile)) terrainTiles.set(tile, readFileSync(demDir + '/' + tile + '.rgb'));
  const pixels = terrainTiles.get(tile);
  const offset = ((y % size) * size + x % size) * 3;
  return pixels[offset] * 256 + pixels[offset + 1] + pixels[offset + 2] / 256 - 32768;
}

function ground(lng, lat) {
  const x = worldPixels * (lng + 180) / 360 - 0.5;
  const y = worldPixels * (1 - Math.asinh(Math.tan(lat * deg)) / Math.PI) / 2 - 0.5;
  const i = Math.floor(x), j = Math.floor(y);
  const u = x - i, v = y - j;
  const north = elevationPixel(i, j) * (1 - u) + elevationPixel(i + 1, j) * u;
  const south = elevationPixel(i, j + 1) * (1 - u) + elevationPixel(i + 1, j + 1) * u;
  return north * (1 - v) + south * v;
}

const options = { viewport: { width: 1280, height: 720 }, world: { ground } };
const eyeShot = (from, to, seconds) => ({ type: 'eye', from, to, duration_s: seconds, easing: 'easeInOut' });

function endEyes(shots) {
  const tour = compileTour({ shots }, options);
  return [0, tour.duration].map(t => eyeOf(tour.sample(t).camera));
}

function streetChapters(plan, variant) {
  const [parkStart, turn] = plan.odori;
  const [, brick, plaza] = plan.stationStreet;
  const aim = (eye, [lng, lat, height]) => {
    const east = (lng - eye.lng) * 111195 * Math.cos(eye.lat * deg);
    const north = (lat - eye.lat) * 111195;
    return { ...eye, bearing: Math.atan2(east, north) / deg,
      pitch: Math.min(82, Math.atan2(Math.hypot(east, north), eye.alt - ground(lng, lat) - height) / deg) };
  };
  const track = (path, radius = 0) => {
    // Give the endpoint a straight sightline without advancing the eye past it.
    const [lng, lat] = path.at(-1);
    const [prevLng, prevLat] = path.at(-2);
    const east = lng - prevLng, north = lat - prevLat;
    const length = Math.hypot(east * 111195 * Math.cos(path[0][1] * deg), north * 111195);
    const tail = [lng + east * plan.lead / length, lat + north * plan.lead / length];
    const points = [...path, tail];
    return {
      type: 'track', path: points.map(at => [...at, ground(...at)]),
      alt_m: plan.height, lead_m: plan.lead, level_gaze: true,
      // Change the framing while keeping the eye on the same route and timing.
      ...(variant === 'roll' ? { drops_m: points.map(() => plan.sightDrop) } : {}),
      motion: {
        cruise_mps: plan.speed, round_m: radius, lateral_accel_mps2: 1.2,
        accel_mps2: variant === 'roll' ? plan.acceleration : 1.8,
        heading_dps: variant === 'roll' ? plan.turnRate : 12
      }
    };
  };
  const north = variant === 'stop' ? track([turn, brick]) : track([parkStart, turn, brick], plan.cornerRadius);
  const [northStart, brickEye] = endEyes([north]);
  const stationStart = { ...aim(brickEye, [...plaza, 0]), pitch: brickEye.pitch };
  const brickView = aim(brickEye, plan.redBrick);
  const stationView = aim({ lng: plaza[0], lat: plaza[1], alt: ground(...plaza) + plan.stationHeight }, plan.station);
  const park = variant === 'stop' ? track([parkStart, turn]) : null;
  const brickPanSeconds = variant === 'roll' ? 15 : 13;
  return [
    { name: 'Odori Park', rawShots: park ? [park, eyeShot(endEyes([park])[1], northStart, 12), north] : [north] },
    { name: 'Red Brick Office', rawShots: [eyeShot(brickEye, brickView, brickPanSeconds), eyeShot(brickView, brickView, 3), eyeShot(brickView, stationStart, brickPanSeconds)] },
    { name: 'Sapporo Station · South Plaza', rawShots: [eyeShot(stationStart, stationView, 56), eyeShot(stationView, stationView, 4)] }
  ];
}

// Follow compiles to internal motion fields. Save the public shot-schema names.
function publicShot(shot) {
  if (shot.type !== 'track' || !shot.motion) return shot;
  const { motion, timing, ...fields } = shot;
  return { ...fields, motion: {
    cruise_mps: motion.cruise,
    lateral_accel_mps2: motion.lateralAccel,
    accel_mps2: motion.accel,
    heading_dps: motion.headingRate,
    round_m: motion.radius,
    time_scale: motion.timeScale
  } };
}

function sceneShots(scene) {
  if (scene.rawShots) return scene.rawShots;
  let tour;
  if (scene.dolly) {
    const { lookAt, bearing, pitch, from, to, seconds, hold } = scene.dolly;
    const look_at = { lng: lookAt[0], lat: lookAt[1] };
    const camera = range_m => ({ bearing, pitch, range_m });
    tour = compileTour(parseShotScript({ shots: [
      { type: 'hold', look_at, camera: camera(from), duration_s: 2, easing: 'linear' },
      { type: 'dolly', look_at, to: { range_m: to }, duration_s: seconds, easing: 'easeInOut' },
      { type: 'hold', look_at, camera: camera(to), duration_s: hold, easing: 'linear' }
    ] }), options);
  } else if (scene.follow) {
    const { path, height, pitch, speed } = scene.follow;
    tour = compileTour({
      title: scene.name, subjects: {}, lines: { street: { path } },
      beats: [{
        subject: scene.name,
        framing: { height_m: height, pitch_deg: pitch },
        motion: { type: 'follow', line: 'street', speed_mps: speed }
      }]
    }, options);
  } else {
    const beats = scene.eyes.map(({ at, height, seconds, bearing, pitch, speed }) => {
      if (scene.gaze) {
        const [lon, lat, targetHeight] = scene.gaze;
        const east = (lon - at[0]) * 111195 * Math.cos(at[1] * deg);
        const north = (lat - at[1]) * 111195;
        const drop = ground(...at) + height - ground(lon, lat) - targetHeight;
        bearing = (Math.atan2(east, north) / deg + 360) % 360;
        pitch = Math.min(81, Math.atan2(Math.hypot(east, north), drop) / deg);
      }
      return {
        subject: scene.name,
        framing: { height_m: height, pitch_deg: pitch },
        motion: { type: 'eye', at, bearing_deg: bearing, ...(speed ? { speed_mps: speed } : {}) },
        timing: { duration_s: seconds }
      };
    });
    tour = compileTour({ title: scene.name, subjects: {}, beats }, options);
  }
  if (tour.diagnostics.length) console.log(scene.name, tour.diagnostics);
  return tour.script.shots.map(publicShot);
}

function linkedChapters(plan, streets) {
  const [clock, tower] = plan.scenes;
  const hills = plan.scenes.at(-1);
  const [park, brick, station] = streets;
  const connections = plan.connections;
  const clockShots = sceneShots({ ...clock, eyes: connections.clockEyes });
  const towerShots = sceneShots({ ...tower, eyes: connections.towerEyes });
  const hillsShots = sceneShots({ ...hills, dolly: { ...hills.dolly, seconds: connections.finalDollySeconds } });
  const [hillTargetLng, hillTargetLat] = hills.dolly.lookAt;
  const toHills = {
    type: 'traverse', to_look_at: { lng: hillTargetLng, lat: hillTargetLat },
    camera: { range_m: hills.dolly.from, bearing: hills.dolly.bearing, pitch: hills.dolly.pitch },
    duration_s: connections.stationToHillsSeconds, easing: 'easeInOut'
  };
  const [lng, lat] = connections.westTurn.at;
  const westEye = {
    lng, lat, alt: ground(lng, lat) + connections.westTurn.height,
    bearing: connections.westTurn.bearing, pitch: connections.westTurn.pitch
  };
  return [
    { name: clock.name, rawShots: [...clockShots, eyeShot(endEyes(clockShots)[1], endEyes(towerShots)[0], connections.clockToTowerSeconds)] },
    { name: tower.name, rawShots: [...towerShots,
      eyeShot(endEyes(towerShots)[1], westEye, connections.towerToWestSeconds),
      eyeShot(westEye, endEyes(park.rawShots)[0], connections.descentSeconds)] },
    park,
    brick,
    { ...station, rawShots: [...station.rawShots, toHills] },
    { name: hills.name, rawShots: hillsShots }
  ];
}

const shots = [], chapters = [], samples = [];
let duration = 0;
const streetPlan = variant && JSON.parse(readFileSync(new URL('../docs/sapporo-sample/sapporo-street-plan.json', import.meta.url)));
const streets = variant && streetChapters(streetPlan, variant === 'stop' ? 'stop' : 'roll');
const scenes = variant === 'long' ? linkedChapters(input, streets) : streets || input.scenes;
for (const scene of scenes) {
  chapters.push({ name: scene.name, start: duration });
  const publicShots = sceneShots(scene);
  const tour = compileTour({ shots: publicShots }, options);
  const group = chapters.length - 1;
  const first = samples.length;
  const steps = Math.ceil(tour.duration * 20);
  for (let i = 0; i <= steps; i++) {
    const t = Math.min(tour.duration, i / 20);
    const { camera } = tour.sample(t);
    const eye = eyeOf(camera);
    const view = mapViewOf(camera, options.viewport.height, 82);
    samples.push({ ...eye, t: duration + t, group, agl: eye.alt - ground(eye.lng, eye.lat), view });
  }
  const clearance = Math.min(...samples.slice(first).map(pose => pose.agl));
  if (clearance < 5) throw new Error(scene.name + ' camera clearance is ' + clearance.toFixed(2) + ' m');
  const flight = tour.check().flight.shots.find(shot => shot.shot === -1);
  console.log(scene.name, tour.duration, 'seconds, min AGL', clearance.toFixed(2), 'm', flight);
  shots.push(...publicShots);
  duration += tour.duration;
}

const compiled = { title: variant && variant !== 'long' ? streetPlan.title : input.title, chapters, shots };
if (!variant || variant === 'long') {
  const dollyTarget = input.scenes.at(-1).dolly.lookAt;
  compiled.dollyTarget = [...dollyTarget, ground(...dollyTarget)];
}
if (variant === 'long') {
  const { segments } = compileTour({ shots }, options).timeline;
  const angleGap = (a, b) => Math.abs(((a - b + 540) % 360) - 180);
  let previous = eyeOf(segments[0].at(0));
  let maxGap = 0;
  for (const segment of segments) {
    const next = eyeOf(segment.at(0));
    const distance = Math.hypot((next.lng - previous.lng) * 81300, (next.lat - previous.lat) * 111195, next.alt - previous.alt);
    if (distance > 0.05 || angleGap(next.bearing, previous.bearing) > 0.05 || Math.abs(next.pitch - previous.pitch) > 0.05) {
      throw new Error('Discontinuous shot at ' + segment.start.toFixed(2) + ' s');
    }
    maxGap = Math.max(maxGap, distance);
    previous = eyeOf(segment.at(1));
  }
  console.log('Largest shot join', maxGap.toFixed(5), 'm');
}
writeFileSync(outputPath, JSON.stringify(compiled) + '\n');
if (samplesPath) writeFileSync(samplesPath, JSON.stringify(samples) + '\n');
console.log('Total', duration.toFixed(1), 'seconds');
