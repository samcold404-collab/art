import * as THREE from 'three';

const CSS = `.g3{position:relative;width:100%;height:100vh;overflow:hidden;background:#0e0719;color:#f5f0ff;font-family:system-ui,sans-serif}
.g3 canvas{display:block;touch-action:none;cursor:grab}
.g3-hint{position:absolute;bottom:18px;left:0;right:0;text-align:center;font-size:13px;opacity:.75;pointer-events:none}
.g3-panel{position:absolute;top:0;right:0;bottom:0;width:min(420px,100%);box-sizing:border-box;overflow:auto;padding:28px;background:rgba(30,14,56,.82);backdrop-filter:blur(18px);border-left:1px solid rgba(192,132,252,.4);box-shadow:0 0 50px rgba(124,58,237,.5)}
.g3-panel img{width:100%;max-height:45vh;object-fit:contain}
.g3 button,.g3 a.g3-btn{font:inherit;color:#fff;background:#7c3aed;border:0;border-radius:99px;padding:11px 20px;cursor:pointer;text-decoration:none;display:inline-block;box-shadow:0 0 22px rgba(192,132,252,.55)}
.g3-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:18px;padding:24px}
.g3-list img{width:100%;height:260px;object-fit:contain}`;

const el = (tag, text, cls) => { const e = document.createElement(tag); if (text) e.textContent = text; if (cls) e.className = cls; return e; };

function canvasTexture(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'));
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

export function mountGallery(root, items) {
  document.head.append(el('style', CSS));
  root.classList.add('g3');
  if (!items.length) { root.append(el('p', 'No artworks yet.')); return; }

  let panel = null;
  function openPanel(a) {
    closePanel();
    panel = el('aside', '', 'g3-panel');
    const close = el('button', 'Close'); close.onclick = closePanel;
    const img = el('img'); img.src = a.image; img.alt = a.title;
    panel.append(close, img, el('h2', a.title));
    for (const [k, v] of [['Category', a.category], ['About', a.description], ['Skills used', a.skills], ['Size', a.size], ['Year', a.year], ['Status', a.status]])
      if (v) panel.append(el('p', `${k}: ${v}`));
    panel.append(el('h3', a.price ? `Estimated price: KSh ${a.price}` : 'Price on request'));
    if (a.interestUrl && !/sold|not for sale/i.test(a.status || '')) { const b = el('a', "I'm interested in this piece", 'g3-btn'); b.href = a.interestUrl; panel.append(b); }
    root.append(panel);
  }
  function closePanel() { panel?.remove(); panel = null; }

  let renderer;
  try { renderer = new THREE.WebGLRenderer({ antialias: true }); }
  catch {
    root.style.height = 'auto';
    const list = el('div', '', 'g3-list');
    for (const a of items) {
      const card = el('div'); const img = el('img'); img.src = a.image; img.alt = a.title;
      const b = el('button', a.title); b.onclick = () => { root.style.height = '100vh'; openPanel(a); };
      card.append(img, b); list.append(card);
    }
    root.append(list); return;
  }
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  root.append(renderer.domElement);
  const hint = el('div', 'Scroll or drag to walk · click a painting to step closer · click again for details', 'g3-hint');
  root.append(hint);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#100b1c');
  scene.fog = new THREE.Fog('#100b1c', 9, 30);
  const camera = new THREE.PerspectiveCamera(62, 1, 0.1, 60);

  // A ring-shaped hall: we walk a circle between an inner and an outer wall.
  const PATH = 11.3, OUTER = 14, INNER = 8.4, SLOTS = 40, STEP = Math.PI * 2 / SLOTS;
  const wallMap = canvasTexture(4, 256, c => {
    const g = c.createLinearGradient(0, 0, 0, 256);
    g.addColorStop(0, '#1b1230'); g.addColorStop(0.45, '#2c1f4a'); g.addColorStop(1, '#1a112d');
    c.fillStyle = g; c.fillRect(0, 0, 4, 256);
  });
  for (const [r, side] of [[OUTER, THREE.BackSide], [INNER, THREE.FrontSide]]) {
    const wall = new THREE.Mesh(new THREE.CylinderGeometry(r, r, 5.2, 240, 1, true), new THREE.MeshBasicMaterial({ map: wallMap, side }));
    wall.position.y = 0.4; scene.add(wall);
  }
  for (const [y, color, rx] of [[-2.2, '#171027', -Math.PI / 2], [3, '#0d0917', Math.PI / 2]]) {
    const m = new THREE.Mesh(new THREE.RingGeometry(INNER, OUTER, 240), new THREE.MeshBasicMaterial({ color }));
    m.position.y = y; m.rotation.x = rx; scene.add(m);
  }

  const radial = (inner, outer) => canvasTexture(128, 128, c => {
    const g = c.createRadialGradient(64, 64, 0, 64, 64, 64);
    g.addColorStop(0, inner); g.addColorStop(1, outer);
    c.fillStyle = g; c.fillRect(0, 0, 128, 128);
  });
  const glow = radial('rgba(226,196,255,.6)', 'rgba(124,58,237,0)');
  const shade = radial('rgba(0,0,0,.85)', 'rgba(0,0,0,0)');

  // Wrap a flat rectangle onto a wall so it lies flush against the curve.
  function hung(w, h, side, lift, y, material) {
    const r = side > 0 ? OUTER - lift : INNER + lift;
    const geo = new THREE.PlaneGeometry(w, h, 24, 1), p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const a = side * p.getX(i) / r;
      p.setXYZ(i, r * Math.cos(a), p.getY(i) + y, r * Math.sin(a));
    }
    return new THREE.Mesh(geo, new THREE.MeshBasicMaterial(material));
  }

  const loader = new THREE.TextureLoader(), textures = new Map(), slots = [], targets = [];
  const texture = a => {
    if (!textures.has(a.image)) textures.set(a.image, new Promise(done =>
      loader.load(a.image, t => { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; done(t); })));
    return textures.get(a.image);
  };

  function fill(slot, k) {
    const a = items[((k % items.length) + items.length) % items.length];
    slot.k = k;
    const draw = (map) => {
      if (slot.k !== k) return;
      for (const m of [...slot.group.children]) { m.geometry.dispose(); if (m.userData.own) m.material.map.dispose(); slot.group.remove(m); }
      const ratio = map ? map.image.width / map.image.height : 0.85;
      const w = Math.min(2.1, 1.9 * ratio), h = w / ratio, s = slot.side, y = 0.25;
      const art = hung(w, h, s, 0.07, y, map ? { map } : { color: '#222' });
      const label = hung(2, 0.25, s, 0.03, y - h / 2 - 0.38, { transparent: true, map: canvasTexture(512, 64, c => {
        c.fillStyle = '#e9ddff'; c.font = '32px Georgia'; c.textAlign = 'center'; c.fillText(a.title, 256, 42, 500);
      }) });
      label.userData.own = true;
      slot.group.add(
        hung(3.6, 2.6, s, 0.01, y + h / 2 + 0.1, { map: glow, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }),
        hung(w * 1.35, h * 1.3, s, 0.02, y - 0.15, { map: shade, transparent: true, depthWrite: false }),
        hung(w + 0.12, h + 0.12, s, 0.05, y, { color: '#c99a45' }),
        art, label);
      art.userData = { item: a, slot };
      slot.art = art;
    };
    draw();
    texture(a).then(draw);
  }

  for (let i = 0; i < SLOTS; i++) {
    const slot = { group: new THREE.Group(), side: i % 2 ? -1 : 1, k: null };
    scene.add(slot.group); slots.push(slot);
  }

  let walk = 0, goal = 0, look = 0, focus = null, down = null;
  const wrap = v => ((v % LENGTH) + LENGTH) % LENGTH;
  const back = () => { focus = null; closePanel(); };
  const move = d => { if (focus || panel) back(); goal += d; };
  const view = renderer.domElement, ray = new THREE.Raycaster();

  view.addEventListener('wheel', e => { e.preventDefault(); move(e.deltaY * 0.004); }, { passive: false });
  view.addEventListener('pointerdown', e => { down = { x: e.clientX, y: e.clientY, moved: 0 }; view.setPointerCapture(e.pointerId); });
  view.addEventListener('pointermove', e => {
    const box = view.getBoundingClientRect();
    look = ((e.clientX - box.left) / box.width - 0.5) * -0.5;
    if (!down) return;
    const dx = e.clientX - down.x, dy = e.clientY - down.y;
    down.moved += Math.abs(dx) + Math.abs(dy); down.x = e.clientX; down.y = e.clientY;
    if (down.moved > 6) move((dy - dx) * 0.01);
  });
  view.addEventListener('pointercancel', () => { down = null; });
  view.addEventListener('pointerup', e => {
    const tap = down && down.moved <= 6; down = null;
    if (!tap) return;
    const box = view.getBoundingClientRect();
    ray.setFromCamera(new THREE.Vector2((e.clientX - box.left) / box.width * 2 - 1, -(e.clientY - box.top) / box.height * 2 + 1), camera);
    const hit = ray.intersectObjects(slots.map(s => s.art).filter(Boolean))[0]?.object;
    if (!hit) back();
    else if (focus === hit) openPanel(hit.userData.item);
    else { closePanel(); focus = hit; goal = walk; }
  });
  addEventListener('keydown', e => {
    if (e.key === 'ArrowUp') move(1);
    else if (e.key === 'ArrowDown') move(-1);
    else if (e.key === 'Escape') back();
    else if (e.key === 'Enter' && focus) openPanel(focus.userData.item);
  });

  const resize = () => {
    const w = root.clientWidth, h = root.clientHeight;
    renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix();
  };
  new ResizeObserver(resize).observe(root); resize();

  const eye = new THREE.Vector3(), spot = new THREE.Vector3(), turn = new THREE.Quaternion(), mat = new THREE.Matrix4(), up = new THREE.Vector3(0, 1, 0);
  const at = (r, a) => [r * Math.cos(a), 0, -r * Math.sin(a)];
  renderer.setAnimationLoop(() => {
    walk += (goal - walk) * 0.08;
    slots.forEach((slot, i) => {
      const k = i + SLOTS * Math.ceil((walk - 4 - i) / SLOTS);
      if (slot.k !== k) fill(slot, k);
      slot.group.rotation.y = (k - walk) * STEP;
    });
    if (focus) {
      const { side, group } = focus.userData.slot, a = group.rotation.y, d = camera.aspect < 1 ? 4.6 : 3;
      const wallR = side > 0 ? OUTER : INNER;
      eye.set(...at(wallR - side * d, a)); eye.y = 0.15;
      spot.set(...at(wallR, a)); spot.y = 0.15;
    } else {
      eye.set(PATH, 0, 0);
      spot.set(PATH + 0.12 - Math.sin(look), 0, -Math.cos(look));
    }
    turn.setFromRotationMatrix(mat.lookAt(eye, spot, up));
    camera.position.lerp(eye, 0.07); camera.quaternion.slerp(turn, 0.07);
    renderer.render(scene, camera);
  });
  camera.position.set(PATH, 0, 0);
}
