const overlay = document.querySelector("[data-intro-overlay]");

if (!overlay) {
  throw new Error("Intro overlay not found");
}

const replayButtons = document.querySelectorAll("[data-replay-intro]");
const skipButton = overlay.querySelector("[data-intro-skip]");
const logoContainer = overlay.querySelector("[data-intro-logo]");
const nameContainer = overlay.querySelector("[data-intro-name]");
const work = overlay.querySelector("[data-intro-work]");
const thumbnails = overlay.querySelector("[data-intro-thumbnails]");
const skills = overlay.querySelector("[data-intro-skills]");
const copy = overlay.querySelector("[data-intro-copy]");
const canvas = overlay.querySelector("[data-intro-canvas]");

const storageKey = "manahil-portfolio-intro-played";

const escapeHtml = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;",
  })[character]);

const loadLogo = async () => {
  const logoUrl = document.querySelector(".brand img")?.src || "/static/brand/logo.svg";
  if (!logoUrl.endsWith(".svg")) {
    logoContainer.innerHTML = `<img src="${escapeHtml(logoUrl)}" alt="">`;
    return;
  }
  try {
    const response = await fetch(logoUrl);
    if (!response.ok) throw new Error("Logo unavailable");
    const svg = await response.text();
    logoContainer.innerHTML = svg;
  } catch {
    logoContainer.innerHTML = `<img src="${escapeHtml(logoUrl)}" alt="">`;
  }
};

const typeName = (name) => {
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    nameContainer.textContent = name;
    return Promise.resolve();
  }
  nameContainer.textContent = "";
  return new Promise((resolve) => {
    let index = 0;
    const interval = window.setInterval(() => {
      nameContainer.textContent = name.slice(0, index + 1);
      index += 1;
      if (index >= name.length) {
        window.clearInterval(interval);
        resolve();
      }
    }, 90);
  });
};

const finishIntro = () => {
  window.sessionStorage.setItem(storageKey, "true");
  overlay.classList.add("is-hidden");
  overlay.setAttribute("aria-hidden", "true");
  window.setTimeout(() => {
    overlay.style.display = "none";
  }, 520);
};

const startTunnel = async (artworks) => {
  if (!artworks.length) return;
  let THREE;
  try {
    THREE = await import("https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js");
  } catch {
    canvas.hidden = true;
    return;
  }

  canvas.hidden = false;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0x080511, 0.018);
  const camera = new THREE.PerspectiveCamera(48, 1, 0.1, 100);
  camera.position.z = 9;

  const loader = new THREE.TextureLoader();
  const cards = [];
  artworks.slice(0, 12).forEach((artwork, index) => {
    const texture = loader.load(artwork.image);
    texture.colorSpace = THREE.SRGBColorSpace;
    const card = new THREE.Mesh(
      new THREE.PlaneGeometry(2.2, 2.8),
      new THREE.MeshBasicMaterial({ map: texture, side: THREE.DoubleSide })
    );
    const angle = (index / 12) * Math.PI * 2;
    card.position.set(Math.cos(angle) * 5, Math.sin(angle) * 2.8, -index * 2.2);
    card.lookAt(0, 0, camera.position.z);
    scene.add(card);
    cards.push(card);
  });

  const resize = () => {
    const rect = canvas.getBoundingClientRect();
    renderer.setSize(rect.width, rect.height, false);
    camera.aspect = rect.width / rect.height;
    camera.updateProjectionMatrix();
  };
  resize();

  let velocity = 0.12;
  let frame = 0;
  const animate = () => {
    frame += 1;
    camera.position.z -= velocity;
    cards.forEach((card) => card.rotation.z += 0.002);
    renderer.render(scene, camera);
    if (frame < 260) requestAnimationFrame(animate);
  };
  animate();
};

const runIntro = async () => {
  overlay.style.display = "grid";
  overlay.classList.remove("is-hidden");
  overlay.setAttribute("aria-hidden", "false");
  document.body.classList.add("intro-is-playing");

  let data = { name: "Manahil Mohamed", artworks: [] };
  try {
    const response = await fetch("/intro/data.json", { headers: { Accept: "application/json" } });
    if (response.ok) data = await response.json();
  } catch {
    // The supplied name remains usable if the JSON endpoint is temporarily unavailable.
  }

  await loadLogo();
  const marks = logoContainer.querySelectorAll(".mark");
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  if (!window.gsap) {
    marks.forEach((mark) => {
      mark.style.strokeDashoffset = "0";
    });
  } else if (!reduceMotion) {
    window.gsap.to(marks, {
      strokeDashoffset: 0,
      duration: 1.8,
      stagger: 0.16,
      ease: "power2.out",
    });
  } else {
    marks.forEach((mark) => {
      mark.style.strokeDashoffset = "0";
    });
  }

  await typeName(data.name);
  work.hidden = false;
  thumbnails.innerHTML = data.artworks
    .map(
      (artwork) =>
        `<img src="${escapeHtml(artwork.image)}" alt="${escapeHtml(artwork.alt)}" loading="eager">`
    )
    .join("");

  if (window.gsap && !reduceMotion) {
    await new Promise((resolve) => {
      window.gsap.timeline({ onComplete: resolve })
        .to(work, { autoAlpha: 1, duration: 0.5 })
        .from(thumbnails.children, { y: 30, opacity: 0, scale: 0.8, stagger: 0.1, duration: 0.7 })
        .to(work, { autoAlpha: 0, duration: 0.45, delay: 1.2 })
        .set(skills, { autoAlpha: 1 })
        .from(overlay.querySelectorAll(".intro-depth-card"), {
          z: -800,
          rotateY: 35,
          opacity: 0,
          stagger: 0.12,
          duration: 1,
        })
        .to(skills, { autoAlpha: 0, duration: 0.45, delay: 1 })
        .call(() => {
          canvas.hidden = false;
          void startTunnel(data.artworks);
        })
        .set(copy, { autoAlpha: 1 })
        .from(copy.querySelectorAll(".intro-pills a, .intro-lines p"), {
          y: 18,
          opacity: 0,
          stagger: 0.12,
          duration: 0.7,
        })
        .to(overlay.querySelector(".intro-logo-lockup"), {
          y: "-38vh",
          scale: 0.45,
          duration: 1.1,
          ease: "power2.inOut",
        }, "<")
        .to(copy, { opacity: 0, duration: 0.8, delay: 1.4 })
        .call(finishIntro);
    });
  } else {
    window.setTimeout(finishIntro, 220);
  }
};

skipButton.addEventListener("click", finishIntro);
replayButtons.forEach((button) => button.addEventListener("click", runIntro));

const isHome = document.body.dataset.page === "home";
if (isHome && window.sessionStorage.getItem(storageKey) !== "true") {
  overlay.removeAttribute("aria-hidden");
  runIntro();
} else {
  overlay.setAttribute("aria-hidden", "true");
  overlay.style.display = "none";
}
